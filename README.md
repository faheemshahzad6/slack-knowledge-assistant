Status: placeholder. Nothing here has been run yet.

# Slack knowledge assistant

A Slack app that answers from call transcripts, CRM records, tickets and documents through MCP search tools, cites each passage, and applies per-source access rules for the audience of the answer (the asker in a DM, all channel members in a channel).

The public description of this build is at https://www.coreferent.com/work/slack-knowledge-assistant. This repository will hold the code, the scripts that produce every figure, and the results files. No figure will be published before a finished run of these scripts produces it.

## Design

- One MCP server per source type with a search tool and a fetch tool; each passage carries source, link, access list.
- Transcripts chunked by speaker turn with timestamps; links open the recording at that time.
- Audience rule: in a channel, effective rights are the intersection of all members' rights; in a DM, the asker's rights. Sources left out for access reasons are mentioned without content.
- No relevant result returns a plain 'not found' answer.
- All questions, retrieved ids and reactions logged for test-case building.

## Planned stages

- [ ] Synthetic workspace data (calls, CRM notes, tickets, docs) with rights
- [ ] MCP servers per source
- [ ] pgvector index with access lists
- [ ] Audience-rights resolver with tests
- [ ] Bolt app (socket mode) with threaded answers
- [ ] Question set and leakage tests

## Datasets

| Name | Licence | Link |
|---|---|---|
| Invented workspace data generated in this repository | MIT, as part of this repository | (generated) |

## Models

| Name | Licence | Link |
|---|---|---|
| BAAI/bge-m3 | MIT | https://huggingface.co/BAAI/bge-m3 |
| Qwen/Qwen3-8B (or a hosted model where allowed) | Apache-2.0 | https://huggingface.co/Qwen/Qwen3-8B |

## Libraries

| Name | Licence | Link |
|---|---|---|
| Bolt for Python | MIT | https://github.com/slackapi/bolt-python |
| MCP Python SDK | MIT | https://github.com/modelcontextprotocol/python-sdk |
| pgvector | PostgreSQL License | https://github.com/pgvector/pgvector |

Licences were read on each repository, model card or dataset page on 8 December 2026. Check them again before any release, because they can change.

## Measurement plan

- Metric 1 (must be zero): leakage, the number of answers in a channel that use a passage some member may not open.
- Metric 2: answer correctness and citation correctness on a fixed question set, graded by a checked LLM judge and a human sample.
- Metric 3: correct 'not found' rate on unanswerable questions.
- Baseline: the same assistant applying only the asker's rights (shows the channel leak) and vector search without source rules.
- Every run writes its settings, versions and scores to `results/`, and the figures on the public page are copied from those files only.

## Layout

- `src/slack_knowledge_assistant/`: the package.
- `scripts/`: one script per stage, runnable from the command line.
- `tests/`: unit tests for checks, graders and metrics.
- `results/`: results files from finished runs.

## Licence

MIT. See `LICENSE`. Datasets and models keep their own licences, listed above.
