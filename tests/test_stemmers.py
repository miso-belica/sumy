"""Simple tests to make sure all stemmers share the same API."""


import sys

import pytest

from sumy.nlp.stemmers import Stemmer, null_stemmer


def test_missing_stemmer_language():
    with pytest.raises(LookupError) as e:
        Stemmer("klingon")

    assert isinstance(e.value.__cause__, AttributeError)


def test_null_stemmer():
    assert "ľščťžýáíé" == null_stemmer("ľŠčŤžÝáÍé")


def test_english_stemmer():
    english_stemmer = Stemmer('english')
    assert "beauti" == english_stemmer("beautiful")


def test_german_stemmer():
    german_stemmer = Stemmer('german')
    assert "sterb" == german_stemmer("sterben")


def test_czech_stemmer():
    czech_stemmer = Stemmer('czech')
    assert "pěkn" == czech_stemmer("pěkný")


def test_czech_stemmer_warns_at_the_caller_on_mixed_case():
    czech_stemmer = Stemmer('czech')

    with pytest.warns(UserWarning, match="mixed case") as warnings:
        assert czech_stemmer("PěKný") == "PěKný"

    assert warnings[0].filename == __file__


def test_french_stemmer():
    french_stemmer = Stemmer('czech')
    assert "jol" == french_stemmer("jolies")


def test_slovak_stemmer():
    expected = Stemmer("czech")
    actual = Stemmer("slovak")

    assert type(actual) is type(expected)
    assert expected.__dict__ == actual.__dict__


def test_greek_stemmer():
    greek_stemmer = Stemmer("greek")
    # The first assert covers the empty stem case.
    assert "οτ" == greek_stemmer("όταν")
    assert "εργαζ" == greek_stemmer("εργαζόμενος")


def test_swedish_stemmer():
    swedish_stemmer = Stemmer("swedish")
    assert "sov" == swedish_stemmer("sover")


@pytest.mark.skipif(
    sys.version_info >= (3, 13),
    reason="pystempel has compatibility issues with Python 3.13+ (importlib.resources.Resource was removed)"
)
def test_polish_stemmer():
    polish_stemmer = Stemmer("polish")
    assert "praca" == polish_stemmer("pracy")
