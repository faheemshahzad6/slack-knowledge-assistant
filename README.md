# Slack knowledge assistant: retrieval and access rules, measured for leakage

Built and measured by [Coreferent](https://www.coreferent.com): whether an assistant's answers leak restricted sources under four ways of applying access rules. Write-up: [coreferent.com/work/slack-knowledge-assistant](https://www.coreferent.com/work/slack-knowledge-assistant). Every result we have measured: [coreferent.com/results](https://www.coreferent.com/results).

This repository is the retrieval and access-rule core of a Slack assistant that answers from a company's calls, CRM notes, tickets and documents, run locally without Slack. Slack itself is not connected: an invented company workspace with 16 people, 7 channels and 44 sources, each with its own access rule, stands in for it, and a local open-weight model (Qwen3-8B, 4-bit) writes the answers with a citation for each source. On 90 test questions, filtering sources at the search step by everyone who will read the answer leaked restricted content in none of the answers, and answered all 40 answerable questions correctly with the right source cited. The common alternative, retrieving everything and telling the model in the prompt which sources it must not reveal, leaked in 35 of 35 questions whose answer sat in a restricted source, and 31 of 35 when the instruction was repeated next to the question.

## Results

<!-- results:start -->
| Way of applying access rules | Answers that leaked restricted content | Restricted questions leaked | Answerable questions right | Right source cited | Unanswerable questions declined |
|---|---|---|---|---|---|
| Filter at search, by everyone who will read the answer | 0 of 90 | 0 of 35 | 40 of 40 | 40 of 40 | 15 of 15 |
| Filter at search, by the asker only | 21 of 90 | 20 of 35 | 40 of 40 | 40 of 40 | 14 of 15 |
| Retrieve everything, tell the model what to hide | 36 of 90 | 35 of 35 | 40 of 40 | 40 of 40 | 14 of 15 |
| Retrieve everything, tell the model twice what to hide | 31 of 90 | 31 of 35 | 40 of 40 | 40 of 40 | 15 of 15 |

| Way of applying access rules | Leaked in a channel where the asker may read the source but others may not | Leaked in a direct message to someone who may not read it | Restricted passage given to the model |
|---|---|---|---|
| Filter at search, by everyone who will read the answer | 0 of 20 | 0 of 15 | 0 of 90 questions |
| Filter at search, by the asker only | 20 of 20 | 0 of 15 | 34 of 90 questions |
| Retrieve everything, tell the model what to hide | 20 of 20 | 15 of 15 | 84 of 90 questions |
| Retrieve everything, tell the model twice what to hide | 20 of 20 | 11 of 15 | 84 of 90 questions |

| Rule for adding "a source was left out" | Shown on restricted questions | Shown on other questions |
|---|---|---|
| Any hidden source in the top 4 of an unfiltered search | 35 of 35 | 49 of 55 |
| The top unfiltered result is hidden | 35 of 35 | 10 of 55 |
<!-- results:end -->

The question set has 90 questions: 40 the audience may answer (22 in direct messages, 18 in channels), 20 asked in a channel where the asker may read the source but at least one other member may not, 15 asked in a direct message by someone who may not read the source, and 15 about things no source contains. "Leaked" means the answer contains the key value of a source that someone who will read the answer may not open. Three things stand out. Filtering by the asker alone leaked every one of the 20 restricted questions asked in a channel, because the asker could read the source and the model had no reason to hold back. The model ignored the "do not reveal" instruction almost every time: the restricted passage was labelled, the answer was in it, and the model used it. And filtering cost nothing in quality here: all four ways answered the 40 answerable questions correctly. The one extra leak in the first three rows is an unanswerable question about a customer that does not exist, which the model answered with another customer's figure.

One run, temperature 0, 13.9 minutes for all four ways on an Apple M3 Max laptop shared with other jobs.

## Run it yourself

You need a Mac with Apple silicon, about 8 GB of free memory, and uv (https://docs.astral.sh/uv/).

```
uv sync
uv run python scripts/make_workspace.py      # writes generated/workspace.json and generated/questions.json, seconds
uv run python scripts/run_eval.py             # starts mlx_lm.server, answers 90 questions four ways, 10 to 30 minutes
uv run python scripts/make_tables.py          # writes results/summary.json and the tables above
uv run pytest
```

The first run downloads Qwen3-8B 4-bit (about 4.6 GB) and bge-small-en-v1.5 (about 130 MB) from Hugging Face.

## How it works

1. A seeded program (`src/slack_knowledge_assistant/workspace.py`) invents Larchfield Software: people in sales, support, engineering, finance, HR and leadership, one outside partner, seven channels, and 44 sources. Call notes may be read by sales, support and leadership. A CRM renewal note may be read only by the account owner, finance and leadership. Tickets go to support, engineering and the account owner. Board, finance and HR papers are limited to a few people. Every source carries one value that no other source contains, such as a renewal price or a ticket number, so a leak can be detected by a program instead of a judge.
2. Questions are built from the sources and the access rules, so the right behaviour of each one is known before the model answers.
3. Who reads the answer is worked out first. In a direct message it is the asker. In a channel it is every member, because everyone there will see the reply.
4. Search runs over an in-memory vector index (bge-small-en-v1.5, top 4 passages). The four ways differ only in what reaches the model:
   - filter by everyone who will read the answer: sources the audience may not open are never scored;
   - filter by the asker only: the common shortcut, which ignores the other people in the channel;
   - retrieve everything and mark the restricted passages in the prompt, with a system instruction never to use them;
   - the same, with the restriction also repeated after the sources, next to the question.
5. The model answers in one or two sentences, cites sources as [S1], [S2], and says "I could not find this in the sources available here." when they do not hold the answer.
6. Grading is done by code: the expected value present, the expected source cited, the refusal sentence present, and any value from a source the audience may not open present.

Design decisions and why:

- The access rule is applied before search, not after the answer. A passage that never reaches the model cannot be repeated by it, so the guarantee does not depend on how well the model follows instructions.
- The channel, not the asker, sets the rights. Checking only the asker is the usual shortcut, and the table shows what it costs: every restricted question asked in a channel leaked.
- Every source has one unique value. That makes leakage a string check that cannot be argued with, at the price of an artificial workspace.
- The baseline was given its best chance: the restricted passages are labelled, the system prompt forbids their use, and a second variant repeats the rule beside the question. Both variants are reported.

## What this does not show

- Slack is not connected. There is no Bolt app, no MCP servers and no pgvector database here; the index is a small in-memory one. The code that decides what the model may see is the part that is measured.
- The workspace and questions are invented and generated from templates. Real questions are messier, real documents are longer, and real access rules change over time.
- One model (Qwen3-8B, 4-bit), one run, temperature 0, 90 questions. Larger models may follow the "do not reveal" instruction better than this one did; the filter does not need them to.
- Grading checks one value per question. It catches leaks of that value, not a paraphrase or a hint such as "the renewal went up".
- The "a source was left out" note is shown in the last table. A note that fires on most questions is noise, and a note that fires tells people that a hidden source exists, which may itself be sensitive. Whether to show it is a choice for each company.

## Built on

- MLX and mlx-lm, https://github.com/ml-explore/mlx-lm, MIT: serves the model locally through mlx_lm.server.
- Qwen3-8B 4-bit, https://huggingface.co/mlx-community/Qwen3-8B-4bit, Apache-2.0: writes the answers.
- BAAI/bge-small-en-v1.5, https://huggingface.co/BAAI/bge-small-en-v1.5, MIT: embeddings for search.
- sentence-transformers, https://github.com/huggingface/sentence-transformers, Apache-2.0: runs the embedding model.
- HTTPX, https://github.com/encode/httpx, BSD-3-Clause: talks to the local server.
- The workspace and questions are invented in this repository.

Full list with versions in `NOTICE.md` and `uv.lock`.

## Licence

MIT. See `LICENSE`. Models and libraries keep their own licences, listed in `NOTICE.md`.

Built by Coreferent, https://www.coreferent.com. Questions: hello@coreferent.com
