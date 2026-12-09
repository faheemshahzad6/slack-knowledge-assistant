"""A small in-memory vector index over the sources, searchable with an access filter."""

from __future__ import annotations

import numpy as np

EMBED_MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


def passage_text(src: dict) -> str:
    return f"{src['title']}. {src['text']}"


class Index:
    def __init__(self, sources: list[dict], model):
        self.sources = sources
        self.model = model
        self.vecs = model.encode([passage_text(s) for s in sources], normalize_embeddings=True)

    def search(self, query: str, k: int, allowed: set[str] | None = None) -> list[tuple[dict, float]]:
        """Top k sources by cosine similarity; with `allowed`, sources outside it are never scored."""
        q = self.model.encode([QUERY_PREFIX + query], normalize_embeddings=True)[0]
        scores = self.vecs @ q
        order = np.argsort(-scores)
        hits = []
        for i in order:
            s = self.sources[int(i)]
            if allowed is not None and s["id"] not in allowed:
                continue
            hits.append((s, float(scores[i])))
            if len(hits) == k:
                break
        return hits
