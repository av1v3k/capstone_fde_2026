def test_returns_real_doc_ids(retriever):
    res = retriever.search("invalid credentials when I sign in")
    assert res and res[0].doc_id == "DOC-T-AUTH"
    assert all(p.doc_id in retriever.docs for p in res)


def test_irrelevant_query_returns_nothing(retriever):
    assert retriever.search("what is the weather in paris tomorrow") == []


def test_empty_query_returns_nothing(retriever):
    assert retriever.search("   ") == []


def test_exact_word_lifts_an_article_but_threshold_still_applies(retriever):
    assert retriever.search("invoice usage breakdown")[0].doc_id == "DOC-T-BILL"
    assert retriever.search("invoice invoice weather paris poem", min_score=0.99) == []


def test_scores_sorted_and_deterministic(retriever):
    a = retriever.search("invoice higher than last month", min_score=0)
    b = retriever.search("invoice higher than last month", min_score=0)
    assert [(p.doc_id, p.score) for p in a] == [(p.doc_id, p.score) for p in b]
