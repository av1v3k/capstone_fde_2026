from src.generate import Draft
from src.guardrails import check_grounding, numbers_in
from src.retrieve import Passage


def test_number_words_match_digits():
    assert {"50", "80"} <= numbers_in("alerts at fifty, eighty and ninety-five per cent")
    assert {"30", "200", "95", "5", "21"} <= numbers_in("twenty-one, wait thirty seconds, up to two hundred calls, ninety-five per cent, after five attempts")


def test_number_in_answer_must_be_in_article():
    p = [Passage("D1", "D1#all", "t", "all", "Traffic moves within roughly thirty seconds.", 0.6)]
    ok = Draft("Traffic moves within 30 seconds.", [{"claim": "Traffic moves within roughly thirty seconds", "doc_id": "D1"}])
    bad = Draft("Traffic moves within 45 seconds.", [{"claim": "Traffic moves within roughly thirty seconds", "doc_id": "D1"}])
    assert check_grounding(ok, p) == []
    assert any("45" in x for x in check_grounding(bad, p))
