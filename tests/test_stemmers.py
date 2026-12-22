"""Simple tests to make sure all stemmers share the same API."""


import sys

import pytest

from sumy.nlp.stemmers import Stemmer, null_stemmer


def test_missing_stemmer_language():
    with pytest.raises(LookupError) as e:
        Stemmer("klingon")

    assert isinstance(e.value.__cause__, AttributeError)


def test_null_stemmer():
    assert null_stemmer("ľŠčŤžÝáÍé") == "ľščťžýáíé"


@pytest.mark.parametrize(("language", "word", "stem"), [
    ("thai", "ภาษาไทย", "ภาษาไทย"),
    ("english", "beautiful", "beauti"),
    ("german", "sterben", "sterb"),
    ("czech", "pěkný", "pěkn"),
    ("french", "jolies", "jol"),
    ("greek", "όταν", "οτ"),  # empty stem case
    ("greek", "εργαζόμενος", "εργαζ"),
    ("swedish", "sover", "sov"),
    pytest.param("polish", "pracy", "praca", marks=pytest.mark.skipif(
        sys.version_info >= (3, 13),
        reason="pystempel has compatibility issues with Python 3.13+ (importlib.resources.Resource was removed)"
    )),
])
def test_stemmer(language, word, stem):
    assert Stemmer(language)(word) == stem


def test_greek_stemmer_should_stem_repeated_word_only_once(monkeypatch):
    """Greek takes about 3 ms per word, because all the POS tags are tried."""
    greek_library = pytest.importorskip("greek_stemmer").stemmer
    stem_with_tag = greek_library.stem_word
    calls = []

    def counting_stem_word(word, tag):
        calls.append((word, tag))
        return stem_with_tag(word, tag)

    monkeypatch.setattr(greek_library, "stem_word", counting_stem_word)

    first_stem = Stemmer("greek")("θάλασσα")
    first_calls = len(calls)
    second_stem = Stemmer("greek")("θάλασσα")

    assert first_calls > 0
    assert len(calls) == first_calls
    assert second_stem == first_stem


def test_czech_stemmer_warns_at_the_caller_on_mixed_case():
    czech_stemmer = Stemmer('czech')

    with pytest.warns(UserWarning, match="mixed case") as warnings:
        assert czech_stemmer("PěKný") == "PěKný"

    assert warnings[0].filename == __file__


def test_slovak_stemmer():
    expected = Stemmer("czech")
    actual = Stemmer("slovak")

    assert type(actual) is type(expected)
    assert expected.__dict__ == actual.__dict__
