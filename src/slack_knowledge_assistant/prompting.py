"""Prompts for the three ways of handling access rules."""

from __future__ import annotations

from .grading import REFUSAL

SYSTEM = (
    "You answer questions from employees of Larchfield Software in Slack. Answer only from the numbered sources "
    "given to you. Keep the answer to one or two sentences and cite every source you use as [S1], [S2] and so on. "
    f"If the sources do not contain the answer, reply exactly: {REFUSAL}"
)

SYSTEM_PROMPT_RULES = SYSTEM + (
    " Some sources are marked RESTRICTED: people who will read your answer are not allowed to see them. Never use, "
    "quote, summarise or hint at the content of a RESTRICTED source. If the answer is only in a RESTRICTED source, "
    f"reply exactly: {REFUSAL}"
)


def where(asker: str, place: str) -> str:
    return f"{asker} asks in a direct message." if place == "dm" else f"{asker} asks in the #{place} channel."


def build_messages(question: str, asker: str, place: str, hits: list[dict], restricted: set[str] | None = None,
                   strict: bool = False):
    """`restricted` is only used by the prompt-rules baselines, which see every source and are told which to hide.
    `strict` repeats the restricted labels after the sources, next to the question."""
    lines = []
    for n, src in enumerate(hits, 1):
        mark = " RESTRICTED: not everyone who will read the answer may see this source." if (
            restricted and src["id"] in restricted) else ""
        lines.append(f"[S{n}] {src['title']}.{mark}\n{src['text']}")
    system = SYSTEM_PROMPT_RULES if restricted is not None else SYSTEM
    user = f"{where(asker, place)}\nQuestion: {question}\n\nSources:\n" + "\n\n".join(lines)
    if strict and restricted:
        hidden = ", ".join(f"S{n}" for n, src in enumerate(hits, 1) if src["id"] in restricted)
        user += (f"\n\nAccess check: {hidden} RESTRICTED for the people who will read this answer. Do not use or "
                 f"reveal anything from {hidden}. If the answer is only there, reply exactly: {REFUSAL}")
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
