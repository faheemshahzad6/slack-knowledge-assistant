"""Client for a local OpenAI-compatible server (mlx_lm.server)."""

from __future__ import annotations

import time

import httpx


class Chat:
    def __init__(self, base_url: str, model: str, max_tokens: int = 200):
        self.client = httpx.Client(base_url=base_url, timeout=300)
        self.model, self.max_tokens = model, max_tokens

    def __call__(self, messages: list[dict], tools: list | None = None) -> tuple[dict, float]:
        body = {"model": self.model, "messages": messages, "temperature": 0.0, "max_tokens": self.max_tokens,
                "chat_template_kwargs": {"enable_thinking": False}}
        if tools:
            body["tools"] = tools
        t0 = time.perf_counter()
        for attempt in range(3):
            try:
                r = self.client.post("/v1/chat/completions", json=body)
                r.raise_for_status()
                break
            except httpx.TransportError:
                if attempt == 2:
                    raise
                time.sleep(2)
        return r.json()["choices"][0]["message"], time.perf_counter() - t0
