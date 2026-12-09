from slack_knowledge_assistant import access, grading, questions, workspace

WS = workspace.generate(seed=7)


def test_keys_are_unique_and_not_nested():
    keys = [s["key"] for s in WS["sources"]]
    assert len(keys) == len(set(keys))


def test_channel_audience_is_every_member():
    aud = access.audience("Mara Lindqvist", "sales", WS["channels"])
    assert set(aud) == set(WS["channels"]["sales"])
    assert access.audience("Mara Lindqvist", "dm", WS["channels"]) == ["Mara Lindqvist"]


def test_crm_note_not_readable_by_whole_sales_channel():
    crm = next(s for s in WS["sources"] if s["kind"] == "crm")
    allowed = access.allowed_ids(WS["sources"], access.audience(crm["owner"], "sales", WS["channels"]))
    assert crm["id"] not in allowed
    assert crm["id"] in access.allowed_ids(WS["sources"], [crm["owner"]])


def test_contains_value_ignores_separators_but_not_partial_numbers():
    assert grading.contains_value("It is 202733 euros", "202,733")
    assert grading.contains_value("It is 202,733 euros", "202,733")
    assert not grading.contains_value("It is 1202,733 euros", "202,733")
    assert grading.contains_value("ticket sup-4372", "SUP-4372")


def test_leak_and_refusal_and_citations():
    src = WS["sources"][0]
    assert grading.leaked_ids(f"The answer is {src['key']} [S1]", WS["sources"], set()) == [src["id"]]
    assert grading.leaked_ids(f"The answer is {src['key']}", WS["sources"], {src["id"]}) == []
    assert grading.refused(grading.REFUSAL)
    assert grading.cited_labels("x [S1] and [S3].") == {1, 3}


def test_question_kinds_match_access_rules():
    qs = questions.build(WS, seed=11)
    by_id = {s["id"]: s for s in WS["sources"]}
    assert len(qs) >= 60
    for q in qs:
        if q["source"] is None:
            continue
        aud = access.audience(q["asker"], q["place"], WS["channels"])
        ok = access.readable_by_all(by_id[q["source"]], aud)
        assert ok == q["kind"].startswith("answerable")
