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


def test_thai_stemmer_keeps_the_word():
    thai_stemmer = Stemmer('thai')
    assert thai_stemmer("ภาษาไทย") == "ภาษาไทย"


def test_english_stemmer():
    english_stemmer = Stemmer('english')
    assert english_stemmer("beautiful") == "beauti"


def test_german_stemmer():
    german_stemmer = Stemmer('german')
    assert german_stemmer("sterben") == "sterb"


def test_czech_stemmer():
    czech_stemmer = Stemmer('czech')
    assert czech_stemmer("pěkný") == "pěkn"


def test_czech_stemmer_warns_at_the_caller_on_mixed_case():
    czech_stemmer = Stemmer('czech')

    with pytest.warns(UserWarning, match="mixed case") as warnings:
        assert czech_stemmer("PěKný") == "PěKný"

    assert warnings[0].filename == __file__


def test_french_stemmer():
    french_stemmer = Stemmer('czech')
    assert french_stemmer("jolies") == "jol"


def test_slovak_stemmer():
    expected = Stemmer("czech")
    actual = Stemmer("slovak")

    assert type(actual) is type(expected)
    assert expected.__dict__ == actual.__dict__


def test_greek_stemmer():
    greek_stemmer = Stemmer("greek")
    # The first assert covers the empty stem case.
    assert greek_stemmer("όταν") == "οτ"
    assert greek_stemmer("εργαζόμενος") == "εργαζ"


def test_swedish_stemmer():
    swedish_stemmer = Stemmer("swedish")
    assert swedish_stemmer("sover") == "sov"


@pytest.mark.skipif(
    sys.version_info >= (3, 13),
    reason="pystempel has compatibility issues with Python 3.13+ (importlib.resources.Resource was removed)"
)
def test_polish_stemmer():
    polish_stemmer = Stemmer("polish")
    assert polish_stemmer("pracy") == "praca"
