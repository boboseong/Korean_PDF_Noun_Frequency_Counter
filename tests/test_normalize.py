from text.normalize import Normalizer, NormalizationConfig


def test_normalization_nfkc_and_lowercase():
    normalizer = Normalizer(NormalizationConfig())
    text = "ＡＢＣ 데이터"
    assert normalizer.normalize_text(text) == "abc 데이터"


def test_filter_numeric_only():
    normalizer = Normalizer(NormalizationConfig())
    tokens = ["데이터", "123", "abc123"]
    assert normalizer.filter_tokens(tokens) == ["데이터", "abc123"]
