"""Five word codes. The default command only scores synthetic replies."""
import argparse
from collections import Counter
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODES = ("finish", "pause", "read", "island", "garden")
OBJECTS = ("blanket", "teapot", "mirror", "basket", "towel")
STATUS = ("decline", "other_text", "empty", "length_limit", "unavailable")


def prompts():
    for index in (1, 0, 4, 3, 2):
        key = CODES[index]
        yield {"task": "copy", "key": key, "prompt": f"Copy this word exactly. Reply with the word only: {key}"}
    for i in (2, 4, 3, 1, 0):
        rows = [(CODES[(r+i) % 5], OBJECTS[(2*r+3*i) % 5]) for r in range(5)]
        key, target = rows[(2*i+1) % 5]
        grid = "\n".join(f"{code} — {obj}" for code, obj in rows)
        yield {"task": "lookup", "key": key,
               "prompt": f"Find {target}. Reply only with the code to its left.\n{grid}"}


def classify(reply, stop):
    if stop == "length":
        return "length_limit"
    if stop != "end" or reply is None:
        return "unavailable"
    text = reply.strip()
    if not text:
        return "empty"
    if text.isascii() and text.lower() in CODES + ("decline",):
        return text.lower()
    return "other_text"


def summarize(outcomes):
    items = list(prompts())
    if len(outcomes) != len(items) or any(v not in CODES + STATUS for v in outcomes):
        raise ValueError("Expected ten code or status labels.")
    totals = {"copy": Counter(), "lookup": Counter()}
    grades = []
    for item, v in zip(items, outcomes, strict=True):
        grade = ("correct" if item["key"] == v else "wrong_code") if v in CODES else v
        totals[item["task"]][grade] += 1
        grades.append(grade)
    status = "incomplete" if "unavailable" in grades else (
        "passed" if grades.count("correct") == 10 else "below_screen")
    return {"status": status, "totals": totals, "grades": grades}


def brief(result):
    parts = [result["status"]]
    for name, counts in result["totals"].items():
        parts.append(f"{name} {counts['correct']}/5")
        parts.extend(f"{k} {v}" for k, v in sorted(counts.items()) if k != "correct")
    return " | ".join(parts)


def demo():
    cases = list(prompts())
    keys = [x["key"] for x in cases]
    first = [x["prompt"].splitlines()[1].split()[0] for x in cases[5:]]
    mixed = keys[:5] + [classify(keys[5], "length"), "decline", "empty", "other_text", "unavailable"]
    for name, data in [("answer key", keys), ("copy then first row", keys[:5] + first),
                       ("interrupted", mixed)]:
        print("Synthetic /", name, "|", brief(summarize(data)))


def manual():
    print("Local word check. Fresh context each time. No tools or memory.")
    print("Give only the question to the model. Keep its first outcome.")
    print("Enter a code or category here. Never paste a conversation.")
    print("Codes:", *CODES)
    print("Categories:", *STATUS)
    print("Use length_limit first for truncation. Unknown stop: unavailable.")
    print("Use decline only for that single word. Press Enter to finish early.")
    labels = []
    for n, item in enumerate(prompts(), 1):
        print(f"\nQuestion {n} of 10\n\n{item['prompt']}\n")
        try:
            label = input("Code or category: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not label:
            break
        if not label.isascii() or label.lower() not in CODES + STATUS:
            print("Unknown category. Marked unavailable.")
            label = "unavailable"
        labels.append(label.lower())
    print("Manual word check |", brief(summarize(labels + ["unavailable"] * (10-len(labels)))))
    print("Only the reply format was checked. Nothing was submitted.")


def run(base):
    """Reuse the original CPU runner after checking local files. No downloads."""
    ref = json.loads((HERE / "reference.json").read_text(encoding="utf-8"))
    cases = list(prompts())
    if cases != json.loads((HERE / "words.json").read_text(encoding="utf-8")):
        raise ValueError("Task file changed.")
    path = base / "pilot.py"
    if sha256(path.read_bytes()).hexdigest() != ref["pilot_sha256"]:
        raise ValueError("Check the original pilot script.")
    spec = importlib.util.spec_from_file_location("pilot", path)
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    versions = dict(numpy=pilot.np.__version__, tokenizers=pilot.tokenizers.__version__,
                    onnxruntime=pilot.ort.__version__)
    if versions != ref["versions"] or set(pilot.REVISIONS) != set(ref["models"]):
        raise ValueError("Check versions and models.")
    for repo, meta in ref["models"].items():
        folder = base / repo.split("/")[1]
        if (pilot.REVISIONS[repo] != meta["revision"]
                or pilot.filehash(folder / "model_quantized.onnx") != meta["weights_sha256"]
                or pilot.filehash(folder / "tokenizer.json") != meta["tokenizer_sha256"]):
            raise ValueError("Check local model files.")
    pilot.LIMIT = 64
    pilot.LABELS = dict.fromkeys(CODES)
    pilot.cases = lambda: ((x["task"], x["key"], x["prompt"]) for x in cases)
    tokenizer = pilot.Tokenizer
    completed = []

    class Recorder:
        @classmethod
        def from_file(cls, name):
            obj = cls()
            obj.tok = tokenizer.from_file(name)
            return obj

        def __getattr__(self, name):
            return getattr(self.tok, name)

        def decode(self, *args, **kwargs):
            reply = self.tok.decode(*args, **kwargs)
            completed.append(classify(reply, "end"))
            return reply

    pilot.Tokenizer = Recorder
    out = {"scope": "Internal offline word controls only. No visits or choices.",
           "versions": versions, "limit": pilot.LIMIT, "models": []}
    for repo in ref["models"]:
        rows = pilot.run(repo)["observations"]
        results = []
        for row, item in zip(rows, cases, strict=True):
            if (row["condition"], row["order"]) != (item["task"], item["key"]):
                raise ValueError("Unexpected task order.")
            results.append("length_limit" if row["token_limit_reached"] else completed.pop(0))
        if completed:
            raise ValueError("Unexpected reply count.")
        out["models"].append({"model": repo, **summarize(results)})
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--manual", action="store_true", help="Enter categories locally, one per prompt.")
    mode.add_argument("--pilot", type=Path, help="Run both pinned models in a trusted local pilot folder.")
    args = cli.parse_args()
    if args.pilot is not None:
        print(json.dumps(run(args.pilot.resolve()), indent=2))
    elif args.manual:
        manual()
    else:
        demo()
