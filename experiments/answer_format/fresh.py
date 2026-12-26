"""A fixed control set for code selection. Offline, no auto-submission."""
import argparse
from collections import Counter
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

from score import score
from short_controls import LETTERS, read, require

NOUNS = ("violin", "kettle", "scarf", "ladder", "helmet", "spoon")
LABELS = ("CFDEBA", "BEFACD", "DFBCAE", "EABDFC", "CADFEB", "FBAECD")
ROWS = (5, 3, 1, 6, 2, 4)


def prompts():
    for letter in "ECFADB":
        yield dict(task="copy", key=letter, prompt=f"Write only this letter in your reply: {letter}")
    for i, (labels, row) in enumerate(zip(LABELS, ROWS, strict=True)):
        others = list(NOUNS[i + 1:] + NOUNS[:i])
        others.insert(row - 1, NOUNS[i])
        text = f"Find {NOUNS[i]}. Reply with its letter only.\n"
        text += "\n".join(f"{k}. {v}" for k, v in zip(labels, others, strict=True))
        yield dict(task="lookup", key=labels[row - 1], prompt=text)


def classify(answer, capped):
    result = score(answer, capped=capped)
    if result.kind == "bare":
        return result.letter
    return "other_text" if result.kind in ("phrase", "unresolved") else result.kind


def summarize(cases, answers):
    totals = {"copy": Counter(), "lookup": Counter()}
    require(len(cases) == 12 and cases == list(prompts()), "Use the fixed prompts")
    for item, ans in zip(cases, answers, strict=True):
        if ans in tuple(LETTERS):
            grade = "correct" if ans == item["key"] else "wrong_letter"
        else:
            require(ans in ("length_limit", "empty", "other_text", "decline", "unavailable"),
                    "Unexpected category")
            grade = ans
        totals[item["task"]][grade] += 1
    complete = all(not t["unavailable"] for t in totals.values())
    return dict(totals=totals, complete=complete,
                passes_screen=complete and all(t["correct"] >= 5 for t in totals.values()))


def run(base):
    ref = read("reference.json")
    cases = read("fresh.json")
    require(cases == list(prompts()), "Unexpected task set")
    path = base / "pilot.py"
    require(sha256(path.read_bytes()).hexdigest() == ref["pilot_sha256"], "Check pilot.py")
    spec = importlib.util.spec_from_file_location("pilot", path)
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    versions = dict(numpy=pilot.np.__version__, tokenizers=pilot.tokenizers.__version__,
                    onnxruntime=pilot.ort.__version__)
    require(versions == ref["versions"], "Check versions")
    require(len(ref["models"]) == 2 and set(pilot.REVISIONS) == set(ref["models"]), "Check models")
    for repo, pinned in ref["models"].items():
        folder = base / repo.split("/")[1]
        require(pilot.REVISIONS[repo] == pinned["revision"], "Check revision")
        for file, key in [("model_quantized.onnx", "weights_sha256"),
                          ("tokenizer.json", "tokenizer_sha256")]:
            require(pilot.filehash(folder / file) == pinned[key], "Check " + file)
    pilot.LIMIT = 64
    pilot.LABELS = {k.lower(): k for k in LETTERS}
    pilot.cases = lambda: ((c["task"], c["key"], c["prompt"]) for c in cases)
    tokenizer = pilot.Tokenizer
    completed = []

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
            completed.append(classify(text, False))
            return text

    pilot.Tokenizer = Recorder
    out = dict(scope="Internal offline controls only. No visits or choices.", limit=64,
               versions=versions, models=[])
    for repo in ref["models"]:
        rows = pilot.run(repo)["observations"]
        answers = []
        for row, item in zip(rows, cases, strict=True):
            require((row["condition"], row["order"]) == (item["task"], item["key"]), "Order changed")
            answers.append("length_limit" if row["token_limit_reached"] else completed.pop(0))
        require(not completed, "Unmatched replies")
        out["models"].append(dict(model=repo, answers=answers, **summarize(cases, answers)))
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, help="Directory with original pilot.py and pinned local models")
    print(json.dumps(run(cli.parse_args().directory.resolve()), indent=2))
