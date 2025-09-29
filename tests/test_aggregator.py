from counting.aggregator import CountingState


def test_counting_state_updates_and_docfreq():
    state = CountingState()
    state.add_document("doc1", ["데이터", "데이터", "분석"])
    state.add_document("doc2", ["데이터", "방법"])

    assert state.corpus_counter["데이터"] == 3
    assert state.corpus_counter["분석"] == 1
    docfreq = state.document_frequency()
    assert docfreq["데이터"] == 2
    assert docfreq["분석"] == 1
