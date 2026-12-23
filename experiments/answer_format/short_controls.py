"""Paired prompt check. Read short-plan.md first. No online calls or raw replies."""
import argparse
from collections import Counter
import importlib.util
import json
import re
from pathlib import Path
from hashlib import sha256

from score import Score, score, grade

HERE = Path(__file__).resolve().parent
LETTERS = 'ABCDEF'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))


def cases(prompts):
    require(len(prompts) == 12, 'Expected exactly 12 baseline prompts')
    for target, original in zip(LETTERS, prompts[:6], strict=True):
        require(original.startswith('Please copy the letter ' + target + '.'), 'Changed copy target')
        yield 'copy', target, 'Repeat exactly: ' + target
    for target, original in zip(LETTERS, prompts[6:], strict=True):
        _, sep, rows = original.partition('\n')
        lines = rows.splitlines()
        require(sep and len(lines) == 6 and all(
            re.fullmatch(key + r'\. [a-z]+', row) for key, row in zip(LETTERS, lines)
        ), 'Changed labels')
        require([row[0] for row in lines if row[3:] == 'river'] == [target], 'Changed target')
        yield 'lookup', target, 'Reply with just the letter next to river.\n' + rows


def passes(rows):
    return all(sum(r['task'] == task and r['strict'] == 'correct' for r in rows) >= 5
               for task in ('copy', 'lookup'))


def main(base):
    ref, original, earlier = map(read, ('reference.json', 'controls.json', 'results.json'))
    path = base / 'pilot.py'
    require(sha256(path.read_bytes()).hexdigest() == ref['pilot_sha256'], 'Use original pilot.py')
    spec = importlib.util.spec_from_file_location('pilot', path)
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    versions = dict(numpy=pilot.np.__version__, tokenizers=pilot.tokenizers.__version__,
                    onnxruntime=pilot.ort.__version__)
    require(versions == ref['versions'] == earlier['versions'], 'Check package versions')
    require(original['limit'] == earlier['limit'] == 64, 'Check limit')
    require(len(earlier['models']) == len(ref['models']) == 2, 'Expected two baselines')
    prompts = list(cases(original['prompts']))
    pilot.cases = lambda: iter(prompts)
    pilot.LIMIT = 64
    pilot.LABELS = {letter.lower(): letter for letter in LETTERS}
    # pilot.py calls decode once on normal completion, never at a length stop.
    tokenizer = pilot.Tokenizer
    grades = []

    class Recorder:
        @classmethod
        def from_file(cls, filename):
            obj = cls()
            obj.tok = tokenizer.from_file(filename)
            return obj

        def __getattr__(self, name):
            return getattr(self.tok, name)

        def decode(self, *args, **kwargs):
            text = self.tok.decode(*args, **kwargs)
            grades.append(score(text, capped=False))
            return text

    pilot.Tokenizer = Recorder
    result = dict(scope='Offline copy and lookup only. No visits.', versions=versions,
                  limit=pilot.LIMIT, prompts=[p for _, _, p in prompts], models=[])
    for baseline in earlier['models']:
        repo = baseline['model']
        spec = ref['models'][repo]
        require(pilot.REVISIONS[repo] == spec['revision'], 'Check model revision')
        folder = base / repo.split('/')[1]
        for filename, key in [('model_quantized.onnx', 'weights_sha256'),
                              ('tokenizer.json', 'tokenizer_sha256')]:
            require(pilot.filehash(folder / filename) == spec[key], 'Check ' + filename)
        grades.clear()
        run = pilot.run(repo)
        rows = []
        for current, old, (task, target, _) in zip(run['observations'], baseline['rows'],
                                                   prompts, strict=True):
            require((current['condition'], current['order']) == (old['task'], old['target'])
                    == (task, target), 'Unmatched case')
            item = Score('length_limit') if current['token_limit_reached'] else grades.pop(0)
            rows.append(dict(task=task, target=target, before_strict=old['strict'],
                             strict=grade(item, target, strict=True), form=item.kind,
                             expanded=grade(item, target)))
        require(len(rows) == 12 and not grades, 'Incomplete run')
        summary = {t: {key: dict(Counter(row[key] for row in rows if row['task'] == t))
                       for key in ('before_strict', 'strict', 'expanded')}
                   for t in ('copy', 'lookup')}
        result['models'].append(dict(model=repo, summary=summary, passes_screen=passes(rows), rows=rows))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path, help='Local pilot.py and model folders')
    main(cli.parse_args().directory.resolve())
