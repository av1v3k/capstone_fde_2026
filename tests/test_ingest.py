from src.ingest import normalise


def test_all_four_channels_normalise(raw_tickets):
    tickets = [normalise(r, i) for i, r in enumerate(raw_tickets[:4])]
    assert {t.channel for t in tickets} == {"email", "chat", "docs_comment", "forum"}
    assert all(t.valid and t.text for t in tickets)


def test_chat_without_subject_uses_body():
    t = normalise({"ticket_id": "X", "channel": "chat", "subject": "", "body": "hello"})
    assert t.text == "hello"


def test_control_characters_removed_and_unicode_kept(raw_tickets):
    t = normalise(raw_tickets[3])
    assert "\x07" not in t.body and "é" in t.body


def test_empty_and_malformed_do_not_raise(raw_tickets):
    empty, bad = normalise(raw_tickets[4], 4), normalise(raw_tickets[5], 5)
    assert not empty.valid and "empty subject and body" in empty.problems
    assert not bad.valid and bad.ticket_id == "MALFORMED-0005"


def test_missing_fields_get_defaults():
    t = normalise({"channel": "fax", "body": "hi"}, 7)
    assert t.ticket_id == "NOID-0007" and t.customer_tier == "unknown"
    assert any("unknown channel" in p for p in t.problems)
