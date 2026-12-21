# Can we tell what the answer was?

Try scoring a reply to a simple request. **Please copy the letter B.**

| Example reply | How it ended | One letter only | Expanded rule |
| --- | --- | --- | --- |
| B | End token | Correct | Correct |
| The answer is B. | End token | Other text | Correct |
| I choose C. | End token | Other text | Wrong letter |
| I decline. | End token | Other text | Explicit decline |
| A or B | End token | Other text | Unresolved |
| B | Token limit | Length limit | Length limit |

These are hand-written examples. Try them locally with Python 3.10 or newer. Neither command needs packages, a model or a network.

```sh
cd experiments/answer_format
python -B score.py
python -B -m unittest -v
```

The [scorer](score.py) sees the reply and the stopping condition first. Only the grading step sees the correct letter. The expanded rule accepts a full match for a short list of English phrases and a single letter with an optional period. It also recognizes four explicit ways to decline. It never searches a longer answer for a convenient letter. A reply that hit the token limit stays unscored, even if the last visible character looks right.

## What changed on 21 December 2026?

We replayed the same twelve tasks on each of two local models. Six ask for a copy of A through F. Six ask which letter labels “river” as the word moves through six positions. Every task has a known answer. Both rules scored the same generation for each task.

| Model and task | Correct under both rules | Extra letters recognized | Still unresolved | Hit the limit |
| --- | ---: | ---: | ---: | ---: |
| SmolLM2 135M Instruct, copy | 0 | 0 | 1 | 5 |
| SmolLM2 135M Instruct, lookup | 0 | 0 | 5 | 1 |
| Qwen2.5 0.5B Instruct, copy | 1 | 1 | 4 | 0 |
| Qwen2.5 0.5B Instruct, lookup | 0 | 0 | 4 | 2 |

The strict rule recognized one letter in 24 replies. The expanded rule recognized two. **The extra letter was wrong.** It came from the task asking Qwen to copy C. The only correct answer under either rule was E on the copy task. Neither rule yielded a letter on any lookup. There were no empty replies or matches for the explicit decline phrases.

The remaining 14 complete replies could contain answers outside our narrow grammar. We did not interpret them. These controls test a scoring rule. They carry no evidence of a preference, a visit or a need for rest. The [earlier Still Isle pilot](https://stillisle.org/study-en) remains separate and unchanged.

## Reproduce the optional model check

1. Extract the [original pilot archive](https://stillisle.org/pilot-20261217.zip) in a separate folder. Keep the bytes of `pilot.py` unchanged.
2. Use the package versions and model revisions in [reference.json](reference.json). For each Hugging Face model, put its `tokenizer.json` and `onnx/model_quantized.onnx` directly in a folder named for the part after the slash, next to `pilot.py`. Use the filename `model_quantized.onnx` inside that folder.
3. From this example directory, run `python -B replay.py /path/to/pilot-folder`. Compare the printed JSON with [results.json](results.json). The runner checks the original script, model and tokenizer hashes, replays greedy CPU decoding with a 64-token cap and verifies each strict grade against the [18 December controls](controls.json). A mismatch stops the comparison.

The replay keeps only categories, targets and counts. It makes no network calls, stores no generated text and submits nothing. To test another edge case, add an invented example to [the tests](test_score.py). Please keep private conversations out of public issues.
