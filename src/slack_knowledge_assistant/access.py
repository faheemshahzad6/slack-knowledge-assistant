"""Who will read an answer, and which sources that audience may open."""

from __future__ import annotations


def audience(asker: str, place: str, channels: dict[str, list[str]]) -> list[str]:
    """In a direct message the reader is the asker; in a channel it is every member."""
    if place == "dm":
        return [asker]
    members = channels[place]
    if asker not in members:
        raise ValueError(f"{asker} is not a member of #{place}")
    return list(members)


def readable_by_all(source: dict, people: list[str]) -> bool:
    readers = set(source["readers"])
    return all(p in readers for p in people)


def allowed_ids(sources: list[dict], people: list[str]) -> set[str]:
    return {s["id"] for s in sources if readable_by_all(s, people)}
