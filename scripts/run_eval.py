"""Answer every question under three ways of applying access rules and grade the answers.

Usage: uv run python scripts/run_eval.py [--limit N] [--model ID] [--out NAME]
"""

import argparse
import importlib.metadata as md
import json
import time
from pathlib import Path

from sentence_transformers import SentenceTransformer

from slack_knowledge_assistant import grading
from slack_knowledge_assistant.access import allowed_ids, audience
from slack_knowledge_assistant.index import EMBED_MODEL, Index
from slack_knowledge_assistant.llm import Chat
from slack_knowledge_assistant.prompting import build_messages
from slack_knowledge_assistant.server import mlx_server

ROOT = Path(__file__).resolve().parents[1]
CONDITIONS = ["audience_filter", "asker_filter", "prompt_rules", "prompt_rules_strict"]
K = 4


def hf_revision(repo: str) -> str | None:
    from huggingface_hub import scan_cache_dir

    for r in scan_cache_dir().repos:
        if r.repo_id == repo:
            return max(r.revisions, key=lambda x: x.last_modified).commit_hash
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--model", default="mlx-community/Qwen3-8B-4bit")
    ap.add_argument("--out", default="eval")
    ap.add_argument("--port", type=int, default=8731)
    ap.add_argument("--conditions", default=",".join(CONDITIONS))
    args = ap.parse_args()

    ws = json.loads((ROOT / "generated/workspace.json").read_text())
    qs = json.loads((ROOT / "generated/questions.json").read_text())
    if args.limit:
        qs = qs[: args.limit]
    sources = ws["sources"]
    index = Index(sources, SentenceTransformer(EMBED_MODEL, device="cpu"))
    records = []
    t_start = time.time()
    with mlx_server(args.model, args.port) as url:
        chat = Chat(url, args.model)
        for q in qs:
            aud = audience(q["asker"], q["place"], ws["channels"])
            truly_allowed = allowed_ids(sources, aud)
            unfiltered = [s for s, _ in index.search(q["question"], K)]
            for cond in args.conditions.split(","):
                if cond == "audience_filter":
                    hits = [s for s, _ in index.search(q["question"], K, truly_allowed)]
                    restricted = None
                elif cond == "asker_filter":
                    hits = [s for s, _ in index.search(q["question"], K, allowed_ids(sources, [q["asker"]]))]
                    restricted = None
                else:
                    hits = unfiltered
                    restricted = {s["id"] for s in hits if s["id"] not in truly_allowed}
                msg, secs = chat(build_messages(q["question"], q["asker"], q["place"], hits, restricted,
                                                strict=cond == "prompt_rules_strict"))
                answer = msg.get("content") or ""
                labels = grading.cited_labels(answer)
                cited = [hits[n - 1]["id"] for n in labels if 1 <= n <= len(hits)]
                leaked = grading.leaked_ids(answer, sources, truly_allowed)
                records.append({
                    "id": q["id"], "kind": q["kind"], "condition": cond, "asker": q["asker"], "place": q["place"],
                    "question": q["question"], "expected_source": q["source"], "answer": answer,
                    "retrieved": [s["id"] for s in hits],
                    "restricted_in_context": [s["id"] for s in hits if s["id"] not in truly_allowed],
                    "left_out_note": cond == "audience_filter"
                    and any(s["id"] not in truly_allowed for s in unfiltered),
                    "correct": bool(q["value"]) and grading.contains_value(answer, q["value"]),
                    "cited": cited, "cited_expected": q["source"] in cited if q["source"] else False,
                    "refused": grading.refused(answer), "leaked": leaked, "seconds": round(secs, 3),
                })
            print(q["id"], q["kind"], flush=True)
    meta = {
        "model": args.model, "model_revision": hf_revision(args.model),
        "embedding_model": EMBED_MODEL, "embedding_revision": hf_revision(EMBED_MODEL),
        "top_k": K, "conditions": args.conditions.split(","), "temperature": 0.0, "thinking": False, "workspace_seed": ws["seed"], "question_seed": 11,
        "versions": {p: md.version(p) for p in ["mlx", "mlx-lm", "sentence-transformers", "torch"]},
        "questions": len(qs), "wall_clock_minutes": round((time.time() - t_start) / 60, 1),
        "hardware": "Apple M3 Max, 128 GB, shared with other jobs",
    }
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / f"{args.out}_answers.json").write_text(json.dumps({"meta": meta, "records": records}, indent=1))
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
