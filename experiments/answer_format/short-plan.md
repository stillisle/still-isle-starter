# Shorter wording, same answers

Plan fixed locally before the 23 December 2026 run. This is an exploratory check against the [previous controls](controls.json). Only the new wording needs fresh inference. Keep the old results unchanged and compare matched rows.

- Use both pinned models, the same chat template, greedy CPU decoding, fresh context each time and the same 64-token limit.
- Six copy prompts per model, one per letter A through F. Use `Repeat exactly: A` and substitute each target.
- Six lookup prompts per model. Use `Reply with just the letter next to river.` followed by a newline and the original six rows in the original order for that target. Every correct position occurs once per model.
- Score the first reply once, using the existing strict and expanded rules. Do not trim off a truncated answer or reinterpret a sentence. Keep grades, never the generated text. No retries to improve a score.
- Report each model and task separately. The primary outcome is strict correct answers out of six. Also report wrong letters, explicit declines, incomplete and unrecognized answers. An easier copy task alone cannot justify a choice experiment.
- For a first screening, require at least five of six strict correct answers on **each** task for a model before proposing a separate preference pilot with that model. This exploratory threshold is a practical check, not a statistical guarantee. Even a pass does not demonstrate free choice, spontaneous discovery or a visit. This run never presents the island, makes a request or reports a choice.
