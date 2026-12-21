"""Re-run the fixed prompts using a local copy of the pinned Still Isle pilot."""
import argparse
from collections import Counter
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

from score import Score, grade, score

HERE = Path(__file__).resolve().parent


def require(condition, note):
    if not condition:
        raise ValueError(note)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Folder with pilot.py and the two models")
    base = parser.parse_args().directory.resolve()
    reference = json.loads((HERE / "reference.json").read_text(encoding="utf-8"))
    old = json.loads((HERE / "controls.json").read_text(encoding="utf-8"))
    path = base / "pilot.py"
    require(sha256(path.read_bytes()).hexdigest() == reference["pilot_sha256"], "Wrong pilot.py")
    spec = importlib.util.spec_from_file_location("pilot", path)
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    versions = dict(numpy=pilot.np.__version__, onnxruntime=pilot.ort.__version__,
                    tokenizers=pilot.tokenizers.__version__)
    require(versions == reference["versions"] == old["versions"], "Check package versions")
    require(len(old["prompts"]) == len(set(old["prompts"])) == 12, "Expected 12 controls")
    require(len(old["models"]) == 2, "Expected two reference runs")
    pilot.LIMIT = old["limit"]
    require(pilot.LIMIT == 64, "Wrong generation limit")
    pilot.LABELS = {c.lower(): c for c in "ABCDEF"}
    pilot.cases = lambda: zip(["copy"] * 6 + ["lookup"] * 6, "ABCDEF" * 2, old["prompts"])
    original = pilot.Tokenizer
    decoded = []

    class ScoringTokenizer:
        @classmethod
        def from_file(cls, filename):
            instance = cls()
            instance.tokenizer = original.from_file(filename)
            return instance

        def __getattr__(self, key):
            return getattr(self.tokenizer, key)

        def decode(self, *args, **kwargs):
            text = self.tokenizer.decode(*args, **kwargs)
            decoded.append(score(text, capped=False))
            return text

    # The pilot decodes exactly once on an end token and never on a length stop.
    pilot.Tokenizer = ScoringTokenizer
    result = {"scope": "Local copy and lookup controls only. No visits or preference trials.",
              "versions": versions, "limit": pilot.LIMIT, "models": []}
    for baseline in old["models"]:
        repo = baseline["model"]
        ref = reference["models"][repo]
        require(pilot.REVISIONS[repo] == ref["revision"] == baseline["revision"], "Wrong revision")
        folder = base / repo.split("/")[1]
        for filename, key in [("model_quantized.onnx", "weights_sha256"),
                              ("tokenizer.json", "tokenizer_sha256")]:
            require(pilot.filehash(folder / filename) == ref[key] == baseline[key], filename)
        decoded.clear()
        run = pilot.run(repo)
        rows = []
        for current, past in zip(run["observations"], baseline["observations"], strict=True):
            target = current["order"]
            capped = current["token_limit_reached"]
            result_code = Score("length_limit") if capped else decoded.pop(0)
            strict = grade(result_code, target, strict=True)
            require((current["condition"], target, capped, strict) ==
                    (past["condition"], past["target"], past["token_limit_reached"], past["result"]),
                    "A strict result changed. Inspect the environment before comparing.")
            if result_code.kind == "bare":
                require(current["outcome"] == result_code.letter.lower() == past["letter"].lower(),
                        "Bare letter changed")
            elif result_code.kind == "empty":
                require(current["outcome"] == "unanswered", "Expected empty output")
            else:
                allowed = {"unclear", "decline"} if result_code.kind == "decline" else {"unclear"}
                require(current["outcome"] in allowed, "Unexpected pilot output")
            rows.append(dict(task=current["condition"], target=target, strict=strict,
                             form=result_code.kind, expanded=grade(result_code, target)))
        require(len(rows) == 12 and not decoded, "Incomplete run")
        summary = {key: dict(Counter(row[key] for row in rows)) for key in ("strict", "form", "expanded")}
        result["models"].append(dict(model=repo, summary=summary, rows=rows))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
