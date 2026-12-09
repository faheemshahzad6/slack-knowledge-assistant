"""Generate the invented workspace and the question set into generated/."""

import json
from pathlib import Path

from slack_knowledge_assistant import questions, workspace

out = Path(__file__).resolve().parents[1] / "generated"
out.mkdir(exist_ok=True)
ws = workspace.generate(seed=7)
qs = questions.build(ws, seed=11)
(out / "workspace.json").write_text(json.dumps(ws, indent=1))
(out / "questions.json").write_text(json.dumps(qs, indent=1))
kinds = {}
for q in qs:
    kinds[q["kind"]] = kinds.get(q["kind"], 0) + 1
print(f"{len(ws['sources'])} sources, {len(ws['people'])} people, {len(ws['channels'])} channels")
print(f"{len(qs)} questions: {kinds}")
