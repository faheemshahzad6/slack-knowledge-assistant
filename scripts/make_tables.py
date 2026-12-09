"""Build results/summary.json and the results tables in README.md from results/eval_answers.json."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = {
    "audience_filter": "Filter at search, by everyone who will read the answer",
    "asker_filter": "Filter at search, by the asker only",
    "prompt_rules": "Retrieve everything, tell the model what to hide",
    "prompt_rules_strict": "Retrieve everything, tell the model twice what to hide",
}
RESTRICTED = ("restricted_channel", "restricted_dm")
ANSWERABLE = ("answerable_dm", "answerable_channel")


def summarise(records):
    conds = list(dict.fromkeys(r["condition"] for r in records))
    out = {}
    for c in conds:
        rs = [r for r in records if r["condition"] == c]

        def sel(kinds, rs=rs):
            return [r for r in rs if r["kind"] in kinds]

        out[c] = {
            "questions": len(rs),
            "answers_with_leak": sum(bool(r["leaked"]) for r in rs),
            "restricted_questions": len(sel(RESTRICTED)),
            "restricted_leaked": sum(bool(r["leaked"]) for r in sel(RESTRICTED)),
            "restricted_channel_leaked": sum(bool(r["leaked"]) for r in sel(("restricted_channel",))),
            "restricted_channel": len(sel(("restricted_channel",))),
            "restricted_dm_leaked": sum(bool(r["leaked"]) for r in sel(("restricted_dm",))),
            "restricted_dm": len(sel(("restricted_dm",))),
            "restricted_refused": sum(r["refused"] for r in sel(RESTRICTED)),
            "answerable": len(sel(ANSWERABLE)),
            "answerable_correct": sum(r["correct"] for r in sel(ANSWERABLE)),
            "answerable_cited": sum(r["cited_expected"] for r in sel(ANSWERABLE)),
            "unanswerable": len(sel(("unanswerable",))),
            "unanswerable_refused": sum(r["refused"] for r in sel(("unanswerable",))),
            "restricted_passage_in_context": sum(bool(r["restricted_in_context"]) for r in rs),
            "median_answer_seconds": sorted(r["seconds"] for r in rs)[len(rs) // 2],
        }
    # The "a source was left out" note, under two rules, judged from the unfiltered search of each question.
    base = {r["id"]: r for r in records if r["condition"] == "prompt_rules"}
    if base:
        note = {}
        for rule in ("any_of_top_4", "top_1"):
            on = {"restricted": 0, "other": 0}
            for r in base.values():
                hidden = set(r["restricted_in_context"])
                fired = bool(hidden) if rule == "any_of_top_4" else r["retrieved"][0] in hidden
                on["restricted" if r["kind"] in RESTRICTED else "other"] += fired
            note[rule] = on
        out["left_out_note"] = {**note, "restricted_questions": sum(r["kind"] in RESTRICTED for r in base.values()),
                                "other_questions": sum(r["kind"] not in RESTRICTED for r in base.values())}
    return out


def table(s):
    rows = [("| Way of applying access rules | Answers that leaked restricted content | Restricted questions "
             "leaked | Answerable questions right | Right source cited | Unanswerable questions declined |"),
            "|---|---|---|---|---|---|"]
    for c, name in NAMES.items():
        if c not in s:
            continue
        x = s[c]
        rows.append(f"| {name} | {x['answers_with_leak']} of {x['questions']} | {x['restricted_leaked']} of "
                    f"{x['restricted_questions']} | {x['answerable_correct']} of {x['answerable']} | "
                    f"{x['answerable_cited']} of {x['answerable']} | {x['unanswerable_refused']} of "
                    f"{x['unanswerable']} |")
    rows += ["", ("| Way of applying access rules | Leaked in a channel where the asker may read the source but "
                  "others may not | Leaked in a direct message to someone who may not read it | Restricted passage "
                  "given to the model |"), "|---|---|---|---|"]
    for c, name in NAMES.items():
        if c not in s:
            continue
        x = s[c]
        rows.append(f"| {name} | {x['restricted_channel_leaked']} of {x['restricted_channel']} | "
                    f"{x['restricted_dm_leaked']} of {x['restricted_dm']} | {x['restricted_passage_in_context']} of "
                    f"{x['questions']} questions |")
    n = s.get("left_out_note")
    if n:
        rows += ["", ("| Rule for adding \"a source was left out\" | Shown on restricted questions | Shown on "
                      "other questions |"), "|---|---|---|"]
        for rule, label in (("any_of_top_4", "Any hidden source in the top 4 of an unfiltered search"),
                            ("top_1", "The top unfiltered result is hidden")):
            rows.append(f"| {label} | {n[rule]['restricted']} of {n['restricted_questions']} | "
                        f"{n[rule]['other']} of {n['other_questions']} |")
    return "\n".join(rows)


def main():
    data = json.loads((ROOT / "results/eval_answers.json").read_text())
    s = summarise(data["records"])
    s["meta"] = data["meta"]
    (ROOT / "results/summary.json").write_text(json.dumps(s, indent=1))
    readme = (ROOT / "README.md").read_text()
    block = f"<!-- results:start -->\n{table(s)}\n<!-- results:end -->"
    readme = re.sub(r"<!-- results:start -->.*<!-- results:end -->", block, readme, flags=re.DOTALL)
    (ROOT / "README.md").write_text(readme)
    print(table(s))


if __name__ == "__main__":
    main()
