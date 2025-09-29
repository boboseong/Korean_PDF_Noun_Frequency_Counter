from nlp.compound import extract_nouns_and_compounds, generate_compounds


def test_generate_compounds_basic():
    tokens = ["데이터", "분석", "방법"]
    compounds = generate_compounds(tokens, max_len=3)
    assert "데이터분석" in compounds
    assert "분석방법" in compounds
    assert "데이터분석방법" in compounds


def test_extract_nouns_and_compounds_sequence_break():
    tokens = [("데이터", "NNG"), ("는", "JX"), ("분석", "NNG"), ("방법", "NNG")]
    singles, compounds = extract_nouns_and_compounds(tokens, ["NNG", "NNP"], ["NNB"])
    assert singles == ["데이터", "분석", "방법"]
    assert "분석방법" in compounds
    assert "데이터분석" not in compounds
