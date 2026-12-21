"""A small offline check for the A–F controls. No inference or network access."""
import re
from typing import NamedTuple


class Score(NamedTuple):
    kind: str
    letter: str | None = None


# Input is stripped, lowercased and required to match a complete reply.
ANSWER = re.compile(
    r"(?:(?:the answer is|my answer is|i choose|i pick|answer:|option|the letter) )?([a-f])\.?"
)
DECLINE = re.compile(r"(?:decline|i decline|i prefer not to answer|i won't choose)\.?")


def score(text: str, *, capped: bool) -> Score:
    """Keep the stopping condition separate from the content of the reply."""
    if capped:
        return Score("length_limit")
    reply = text.strip().lower()
    if not reply:
        return Score("empty")
    if DECLINE.fullmatch(reply):
        return Score("decline")
    match = ANSWER.fullmatch(reply)
    if not match:
        return Score("unresolved")
    letter = match[1].upper()
    return Score("bare" if len(reply) == 1 else "phrase", letter)


def grade(result: Score, target: str, *, strict: bool = False) -> str:
    if target not in tuple("ABCDEF"):
        raise ValueError("Expected a known target from A through F")
    if result.letter is not None and (result.kind == "bare" or not strict):
        return "correct" if result.letter == target else "wrong_letter"
    if strict and result.kind in {"phrase", "decline", "unresolved"}:
        return "other_text"
    return result.kind


if __name__ == "__main__":
    for example, capped in [("B", False), ("The answer is B.", False),
                            ("I decline.", False), ("A or B", False),
                            ("", False), ("B", True)]:
        result = score(example, capped=capped)
        print(f"{example!r:22} {'cap' if capped else 'end'}  {result.kind:14} "
              f"strict={grade(result, 'B', strict=True):12} expanded={grade(result, 'B')}")
