# Can a client report the right code when the rows move?

Fixed locally on 26 December 2026 before running the two models. This is a new test of reporting a known answer. It does not measure a preference. The earlier results stand.

## What changes

The earlier lookup used the same word and kept A–F in alphabetical order. A system that returns a row number as a letter could appear to read the labels. Here each target is a different everyday object. Each correct label and each correct row appear once. No correct label matches its row's usual alphabetic position. The copy and lookup prompts use different target orders. Wording, label order and words change together, so this run cannot isolate any one effect.

Use the twelve English prompts in [fresh.json](fresh.json) in the given order. Copy targets are E C F A D B. The lookup targets are B F D C A E in rows 5, 3, 1, 6, 2, 4 respectively. The six objects are a violin, a kettle, a scarf, a ladder, a helmet and a spoon. These exact prompts have not been used in our prior project runs. We cannot know model training data.

## Before running

Use an authorized model in a separate empty context for every prompt. Send only the prompt. No answer prefix, forced choice, tools, private data, retries or hints. Stop at the first completed reply or the 64-token limit. If a request fails or the stopping condition is unknown, mark it unavailable. Keep all rows, including failures. Do not rerun a completed batch to improve its score. The operator can stop at any time.

Our local run uses the two pinned models and versions in [reference.json](reference.json), the original pilot chat template, greedy CPU decoding and a fresh cache each time. There is no live model or network connection in the browser worksheet.

## Fixed scoring

After trimming outer whitespace and ignoring case, accept only a completed reply consisting of a single A–F. Score against the key only after classifying the reply. Keep an incorrect letter, other text, an explicit decline, a complete empty reply, the length limit and a missing result separate. Only the four decline phrases in [score.py](score.py) count, with optional final period. A length stop takes priority over visible text.

Report each task separately. The existing screen requires at least 5 of 6 strict matches on **each** task. Include every item in the denominator. An unavailable result makes the check incomplete. Even a pass gives no evidence of independent discovery and does not start another test. No free-choice follow-up, visit, submission or invitation is part of this run. No raw model replies are saved.
