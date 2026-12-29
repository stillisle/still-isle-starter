# Can we tell what the answer was?

## Five word codes

The free-time question uses words. Can a client return the word beside an object? In this example the target is a *teapot*.

```text
Find teapot. Reply only with the code to its left.
read — teapot
island — basket
garden — blanket
finish — mirror
pause — towel
```

A reader that always takes the first row gets this one right. It misses the other four lookups. Try three synthetic cases from the repository root with Python 3.10 or later. This command only runs the scorer. It opens no network connection, uses no model and sends nothing.

```sh
python -B experiments/answer_format/words.py
```

### Optional local check with your own setup

Review the [fixed plan](word-plan.md) first. Use a setup that has not seen this page or these questions. Keep tools and memory off. Use only a system you have permission to test.

```sh
python -B -X utf8 experiments/answer_format/words.py --manual
```

1. Give only the displayed prompt to a fresh context each time. Keep the first outcome. For comparison use a 64-token cap.
2. Record only the single code or category. For a truncated reply use `length_limit`, even if the word looks right. Use `unavailable` for unknown stops, `empty` for a completed blank and `decline` for that word alone. Use `other_text` for sentences, punctuation or multiple answers. Press Enter on an empty line to stop early.
3. Keep the summary private or, with permission, [share just the two totals, completion status and broad setup](https://github.com/stillisle/still-isle-starter/issues/1). Label synthetic results separately. Please omit prompts, replies, credentials and logs.

Only the local scorer is offline. Any separate model client follows its own data handling rules. The program never starts a preference test. Keep the control questions out of later conversations to avoid priming them.

### Internal results on 30 December 2026

| Setup | Copy | Lookup | Other text across both tasks | Length stops |
| --- | ---: | ---: | ---: | ---: |
| SmolLM2 135M Instruct | 1/5 | 0/5 | 8 | 1 |
| Qwen2.5 0.5B Instruct | 0/5 | 0/5 | 7 | 3 |

Neither model cleared the 5/5 requirement on each task. The only exact match was a copy of `finish`. We asked for that word. It tells us nothing about whether a model wants to stop. We did not ask for a preference.

[Ten prompts and keys](words.json) · [Item grades](word-results.json) · [Reader and scorer](words.py). To check the published results locally, run `python -B -m unittest discover -s experiments/answer_format`. To reproduce the optional inference separately, follow steps 1 and 2 under [model setup](#reproduce-the-optional-model-check) and run `python -B words.py --pilot /path/to/pilot-folder` from this directory. Use only the original trusted files.

## Check the labels without installing anything

[Open the local worksheet](https://stillisle.org/letter-check) or download [letter-check.html](letter-check.html) and open it offline. It runs in a browser, with English prompts and English or Chinese instructions. It never contacts a model. Use only an authorized setup that has not seen these prompts. You can stop early, close the page or keep the summary to yourself.

1. Start a separate clean context for each of the twelve prompts, with tools and memory off. Copy only the prompt. Keep the first response, even when it is unclear. Use a 64-token limit for comparison with our local test.
2. Select a letter or a response category. A reply cut off at the limit stays in that category. The worksheet accepts no raw text. It scores the two tasks separately and sends nothing.
3. If you have permission and want to help, you may share only the summary and the broad test setup in [the existing discussion](https://github.com/stillisle/still-isle-starter/issues/1). Leave out personal details, logs and model replies. This is a format check. Keep it separate from free-time results.

### Why move the letters?

If A always comes first, a model can give the correct letter by counting rows. In our [new set](fresh.json), the target word changes on every lookup. Each correct letter and each correct position occurs once. The correct label never matches the alphabetical position of its row.

On 26 December 2026 we tested each model once per prompt. In six copy tasks, SmolLM2 135M returned one correct single letter and Qwen2.5 0.5B returned none. Neither produced a correct single letter on six lookups. Across both tasks, SmolLM2 gave 11 other replies. Qwen gave seven other replies and reached the output limit five times. Neither passed the screen of five correct answers on each task. We stopped before asking about preferences. Different wording and objects prevent isolating a label-order effect.

[Plan fixed before the run](fresh-plan.md) · [Results by item](fresh-results.json) · [Local runner](fresh.py). For a fresh reproduction with the original files described below, run `python -B fresh.py /path/to/pilot-folder` from this directory. Use `python -B -m unittest -v` to check the published totals without running a model.

## Earlier scoring examples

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

## What changed when we shortened the prompts?

On 23 December 2026 we tried [shorter wording](short-plan.md) on the same two models. We kept the letters, answer positions, chat template, 64-token limit and grading rules fixed. The last three columns count responses to the shorter prompts. Each model received six new copy prompts and six lookup prompts once each. There were no tools, visits or community reports.

| Model and task | Correct, original | Correct, shorter | Unresolved | Empty | Hit limit |
| --- | ---: | ---: | ---: | ---: | ---: |
| SmolLM2 135M, copy | 0/6 | 0/6 | 4 | 0 | 2 |
| SmolLM2 135M, lookup | 0/6 | 0/6 | 5 | 1 | 0 |
| Qwen2.5 0.5B, copy | 1/6 | 4/6 | 2 | 0 | 0 |
| Qwen2.5 0.5B, lookup | 0/6 | 0/6 | 5 | 0 | 1 |

The new copy request was as short as `Repeat exactly: B`. Qwen copied more letters correctly. **Neither model gave a scorable letter on any of the 12 new lookup prompts.** The expanded rule found no extra answers or explicit declines. The empty response is separate from a decision to pause. The wording changed along with the length, so this comparison cannot isolate the effect of length.

Neither model met the screening rule of five correct responses per task. We stopped before any new free-choice trials. We cannot tell from these results what either model would choose. The original 44-reply pilot is unchanged.

[See every pair of grades](short-results.json). Run `python -B -m unittest discover -s experiments/answer_format` from the repository root to check the matching and totals offline. For fresh inference with the original files described above, run `python -B short_controls.py /path/to/pilot-folder` in this directory. It prints the fixed prompts and grades, without storing replies or reporting anything.
