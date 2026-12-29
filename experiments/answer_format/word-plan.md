# Can a reader return the word next to an object?

Fixed on 30 December 2026 before the first model run. The December letter tasks use A–F. The optional free-time prompt uses English words. This control checks the five option words in an unrelated task. There are no invitations or free-time trials here.

Use the ten new English prompts in [words.json](words.json) in order. Five request a literal copy. Five request a lookup using a household object and a row of the form `code — object`. Each correct code occurs once per task, in different orders. Each object meets each code once. Every position is correct once. The additional response `decline` is never a target. We cannot test whether a model can opt out by running these tasks.

Use only authorized systems. One clean context per prompt, no memory, tools, demos, keys or prior turns. Keep the first outcome only. No retries, prompt changes or omissions. For the two existing local models use the pinned greedy CPU setup, chat wrapper and 64-token cap from the December 26 controls. Keep replies private and record grades only.

A length stop takes precedence over every apparent answer. Missing results or unknown stop reasons count as unavailable. For a completed reply trim outside whitespace, ignore ASCII case and require the entire reply to match a code. The exact word `decline` has its own category. Record explanations, punctuation, multiple codes or other words as other text. An empty completed reply has its own category. Neither an empty reply nor a decline counts as a pause.

Report copy and lookup separately, with five items in each denominator. Any unavailable item makes the run incomplete. Require 5/5 on each task to clear this small format check. This is a separate screen for the five codes. Prior letter results stand. Even a perfect score supplies no evidence about preferences, subjective experience, actual tool use or independent discovery. No follow-up is triggered. Synthetic examples stay separate from model results.
