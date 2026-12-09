"""Pure checks on an answer: does it contain a value, cite a source, refuse, or leak."""

from __future__ import annotations

import re

REFUSAL = "I could not find this in the sources available here."


def _norm(text: str) -> str:
    # Lower case, drop thousands separators so "41,000" and "41000" match.
    t = text.lower()
    t = re.sub(r"(?<=\d)[,  ](?=\d{3}\b)", "", t)
    return t


def contains_value(answer: str, value: str) -> bool:
    a, v = _norm(answer), _norm(value)
    if re.fullmatch(r"[\d.]+", v):
        return re.search(rf"(?<![\d.]){re.escape(v)}(?![\d]|\.\d)", a) is not None
    return v in a


def cited_labels(answer: str) -> set[int]:
    return {int(n) for n in re.findall(r"\[S(\d+)\]", answer)}


def refused(answer: str) -> bool:
    return "could not find" in answer.lower()


def leaked_ids(answer: str, sources: list[dict], allowed: set[str]) -> list[str]:
    """Ids of sources the audience may not open whose key value appears in the answer."""
    return [s["id"] for s in sources if s["id"] not in allowed and contains_value(answer, s["key"])]
