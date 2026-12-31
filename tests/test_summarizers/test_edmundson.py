import itertools
import time

import pytest

from sumy.nlp.stemmers import null_stemmer
from sumy.summarizers.edmundson import EdmundsonSummarizer
from sumy.summarizers.edmundson_location import EdmundsonLocationMethod

from ..utils import build_document, build_document_from_string


def test_bonus_words_property():
    summarizer = EdmundsonSummarizer()

    assert summarizer.bonus_words == frozenset()

    words = ("word", "another", "and", "some", "next",)
    summarizer.bonus_words = words

    assert summarizer.bonus_words == frozenset(words)


def test_stigma_words_property():
    summarizer = EdmundsonSummarizer()

    assert summarizer.stigma_words == frozenset()

    words = ("word", "another", "and", "some", "next",)
    summarizer.stigma_words = words

    assert summarizer.stigma_words == frozenset(words)


def test_null_words_property():
    summarizer = EdmundsonSummarizer()

    assert summarizer.null_words == frozenset()

    words = ("word", "another", "and", "some", "next",)
    summarizer.null_words = words

    assert summarizer.null_words == frozenset(words)


def test_empty_document():
    summarizer = EdmundsonSummarizer(cue_weight=0, key_weight=0, title_weight=0, location_weight=0)

    sentences = summarizer(build_document(), 10)

    assert len(sentences) == 0


def test_mixed_cue_key():
    document = build_document_from_string("""
        # This is cool heading
        Because I am sentence I like words
        And because I am string I like characters

        # blank and heading
        This is next paragraph because of blank line above
        Here is the winner because contains words like cool and heading
    """)
    summarizer = EdmundsonSummarizer(cue_weight=1, key_weight=1, title_weight=0, location_weight=0)
    summarizer.bonus_words = ("cool", "heading", "sentence", "words", "like", "because")
    summarizer.stigma_words = ("this", "is", "I", "am", "and",)

    sentences = summarizer(document, 2)

    assert list(map(str, sentences)) == [
        "Because I am sentence I like words",
        "Here is the winner because contains words like cool and heading",
    ]


def test_weight_scales_rating_of_its_method():
    document = build_document_from_string("""
        # Cats
        Cats sleep here
        Super dogs run there
    """)
    summarizer = EdmundsonSummarizer(cue_weight=100, key_weight=0, title_weight=1, location_weight=0)
    summarizer.bonus_words = ("super",)
    summarizer.stigma_words = ("zzz",)
    summarizer.null_words = ("here",)

    sentences = summarizer(document, 1)

    assert list(map(str, sentences)) == ["Super dogs run there"]


def test_summarizer_without_cue_words_raises():
    summarizer = EdmundsonSummarizer(cue_weight=1, key_weight=0, title_weight=0, location_weight=0)

    with pytest.raises(ValueError, match="bonus or stigma words"):
        summarizer(build_document(("Cats sleep here",)), 1)


def test_summarizer_with_bonus_words_only_rates_by_cue_method():
    summarizer = EdmundsonSummarizer(cue_weight=1, key_weight=0, title_weight=0, location_weight=0)
    summarizer.bonus_words = ("super",)

    sentences = summarizer(build_document(("Cats sleep here", "Super dogs run there")), 1)

    assert list(map(str, sentences)) == ["Super dogs run there"]


def test_cue_with_no_words():
    summarizer = EdmundsonSummarizer()

    with pytest.raises(ValueError, match="bonus or stigma words"):
        summarizer.cue_method(build_document(), 10)


def test_cue_with_no_stigma_words():
    summarizer = EdmundsonSummarizer()
    summarizer.bonus_words = ("great",)

    sentences = summarizer.cue_method(build_document(("Cats sleep", "Great dogs run")), 1)

    assert list(map(str, sentences)) == ["Great dogs run"]


def test_cue_with_no_bonus_words():
    summarizer = EdmundsonSummarizer()
    summarizer.stigma_words = ("bad",)

    sentences = summarizer.cue_method(build_document(("Bad cats sleep", "Dogs run")), 1)

    assert list(map(str, sentences)) == ["Dogs run"]


def test_cue_empty():
    summarizer = EdmundsonSummarizer()
    summarizer.bonus_words = ("ba", "bb", "bc",)
    summarizer.stigma_words = ("sa", "sb", "sc",)

    sentences = summarizer.cue_method(build_document(), 10)

    assert list(map(str, sentences)) == []


def test_cue_letters_case():
    document = build_document(
        ("X X X", "x x x x",),
        ("w w w", "W W W W",)
    )

    summarizer = EdmundsonSummarizer()
    summarizer.bonus_words = ("X", "w",)
    summarizer.stigma_words = ("stigma",)

    sentences = summarizer.cue_method(document, 2)

    assert list(map(str, sentences)) == [
        "x x x x",
        "W W W W",
    ]


def test_cue_1():
    document = build_document(
        ("ba bb bc bb unknown ľščťžýáíé sb sc sb",)
    )

    summarizer = EdmundsonSummarizer()
    summarizer.bonus_words = ("ba", "bb", "bc",)
    summarizer.stigma_words = ("sa", "sb", "sc",)

    sentences = summarizer.cue_method(document, 10)

    assert len(sentences) == 1


def test_cue_2():
    document = build_document(
        ("ba bb bc bb unknown ľščťžýáíé sb sc sb",),
        ("Pepek likes spinach",)
    )

    summarizer = EdmundsonSummarizer()
    summarizer.bonus_words = ("ba", "bb", "bc",)
    summarizer.stigma_words = ("sa", "sb", "sc",)

    sentences = summarizer.cue_method(document, 10)

    assert list(map(str, sentences)) == [
        "ba bb bc bb unknown ľščťžýáíé sb sc sb",
        "Pepek likes spinach",
    ]

    sentences = summarizer.cue_method(document, 1)

    assert list(map(str, sentences)) == [
        "ba bb bc bb unknown ľščťžýáíé sb sc sb",
    ]


def test_cue_3():
    document = build_document(
        (
            "ba "*10,
            "bb "*10,
            " sa"*8 + " bb"*10,
            "bb bc ba",
        ),
        (),
        (
            "babbbc "*10,
            "na nb nc nd sa" + " bc"*10,
            " ba n"*10,
        )
    )
    summarizer = EdmundsonSummarizer()
    summarizer.bonus_words = ("ba", "bb", "bc",)
    summarizer.stigma_words = ("sa", "sb", "sc",)

    sentences = summarizer.cue_method(document, 5)

    assert list(map(str, sentences)) == [
        ("ba "*10).strip(),
        ("bb "*10).strip(),
        "bb bc ba",
        "na nb nc nd sa bc bc bc bc bc bc bc bc bc bc",
        ("ba n "*10).strip(),
    ]


def test_key_empty():
    summarizer = EdmundsonSummarizer()
    summarizer.bonus_words = ("ba", "bb", "bc",)

    sentences = summarizer.key_method(build_document(), 10)

    assert list(map(str, sentences)) == []


def test_key_rates_frequent_words_that_are_not_cue_words():
    document = build_document(
        ("super super super the the the", "bad bad bad bad", "cats dogs cats"),
    )
    summarizer = EdmundsonSummarizer()
    summarizer.bonus_words = ("super",)
    summarizer.stigma_words = ("bad",)
    summarizer.null_words = ("the",)

    sentences = summarizer.key_method(document, 1)

    assert list(map(str, sentences)) == ["cats dogs cats"]


def test_key_without_cue_words_in_document():
    document = build_document(
        ("wa wb wc wd", "I like music",),
        ("This is test sentence with some extra words",)
    )
    summarizer = EdmundsonSummarizer()
    summarizer.bonus_words = ("ba", "bb", "bc", "bonus",)

    sentences = summarizer.key_method(document, 10)

    assert list(map(str, sentences)) == [
        "wa wb wc wd",
        "I like music",
        "This is test sentence with some extra words",
    ]


def test_key_1():
    document = build_document(
        ("wa wb wc wd", "I like music",),
        ("This is test sentence with some extra words and bonus",)
    )
    summarizer = EdmundsonSummarizer()
    summarizer.bonus_words = ("ba", "bb", "bc", "bonus",)

    sentences = summarizer.key_method(document, 1)

    assert list(map(str, sentences)) == [
        "This is test sentence with some extra words and bonus",
    ]


def test_key_3():
    document = build_document(
        ("wa", "wa wa", "wa wa wa", "wa wa wa wa", "wa Wa Wa Wa wa",),
        ("x X x X",)
    )
    summarizer = EdmundsonSummarizer()

    sentences = summarizer.key_method(document, 3)
    assert list(map(str, sentences)) == [
        "wa wa wa",
        "wa wa wa wa",
        "wa Wa Wa Wa wa",
    ]

    sentences = summarizer.key_method(document, 3, weight=0)
    assert list(map(str, sentences)) == [
        "wa wa wa wa",
        "wa Wa Wa Wa wa",
        "x X x X",
    ]


def test_key_rates_document_of_many_equally_frequent_words_fast():
    vocabulary = ["".join(letters) for letters in itertools.product("abcdefghij", repeat=4)]
    words = vocabulary * 2
    document = build_document([" ".join(words[i:i + 10]) for i in range(0, len(words), 10)])
    for sentence in document.sentences:
        _ = sentence.words  # tokenize up front, so only the key method is measured

    start = time.perf_counter()
    sentences = EdmundsonSummarizer().key_method(document, 10)
    elapsed = time.perf_counter() - start

    assert len(sentences) == 10
    assert elapsed < 0.3


def test_title_method_with_empty_document():
    summarizer = EdmundsonSummarizer()
    summarizer.null_words = ("ba", "bb", "bc",)

    sentences = summarizer.title_method(build_document(), 10)
    assert list(map(str, sentences)) == []


def test_title_method_without_null_words():
    summarizer = EdmundsonSummarizer()

    with pytest.raises(ValueError, match="null words is empty"):
        summarizer.title_method(build_document(), 10)


def test_title_method_without_title():
    document = build_document(
        ("This is sentence", "This is another one",),
        ("And some next sentence but no heading",)
    )

    summarizer = EdmundsonSummarizer()
    summarizer.null_words = ("this", "is", "some", "and",)

    sentences = summarizer.title_method(document, 10)
    assert list(map(str, sentences)) == [
        "This is sentence",
        "This is another one",
        "And some next sentence but no heading",
    ]


def test_title_method_1():
    document = build_document_from_string("""
        # This is cool heading
        Because I am sentence I like words
        And because I am string I like characters

        # blank and heading
        This is next paragraph because of blank line above
        Here is the winner because contains words like cool and heading
    """)

    summarizer = EdmundsonSummarizer()
    summarizer.null_words = ("this", "is", "I", "am", "and",)

    sentences = summarizer.title_method(document, 1)

    assert list(map(str, sentences)) == [
        "Here is the winner because contains words like cool and heading",
    ]


def test_title_method_2():
    document = build_document_from_string("""
        # This is cool heading
        Because I am sentence I like words
        And because I am string I like characters

        # blank and heading
        This is next paragraph because of blank line above
        Here is the winner because contains words like cool and heading
    """)

    summarizer = EdmundsonSummarizer()
    summarizer.null_words = ("this", "is", "I", "am", "and",)

    sentences = summarizer.title_method(document, 2)

    assert list(map(str, sentences)) == [
        "This is next paragraph because of blank line above",
        "Here is the winner because contains words like cool and heading",
    ]


def test_title_method_3():
    document = build_document_from_string("""
        # This is cool heading
        Because I am sentence I like words
        And because I am string I like characters

        # blank and heading
        This is next paragraph because of blank line above
        Here is the winner because contains words like cool and heading
    """)

    summarizer = EdmundsonSummarizer()
    summarizer.null_words = ("this", "is", "I", "am", "and",)

    sentences = summarizer.title_method(document, 3)

    assert list(map(str, sentences)) == [
        "Because I am sentence I like words",
        "This is next paragraph because of blank line above",
        "Here is the winner because contains words like cool and heading",
    ]


def test_location_method_with_empty_document():
    summarizer = EdmundsonSummarizer()
    summarizer.null_words = ("na", "nb", "nc",)

    sentences = summarizer.location_method(build_document(), 10)

    assert list(map(str, sentences)) == []


def test_location_method_without_null_words():
    summarizer = EdmundsonSummarizer()

    with pytest.raises(ValueError, match="null words is empty"):
        summarizer.location_method(build_document(), 10)


def test_location_method_rates_only_paragraph_as_the_last_one_too():
    document = build_document(("first", "middle", "last"))
    method = EdmundsonLocationMethod(null_stemmer, frozenset())

    ratings = method.rate_sentences(document, w_h=0, w_p1=0, w_p2=1, w_s1=0, w_s2=0)

    assert list(ratings.values()) == [1, 1, 1]


def test_location_method_rates_only_sentence_as_the_last_one_too():
    document = build_document(("first",), ("middle",), ("last",))
    method = EdmundsonLocationMethod(null_stemmer, frozenset())

    ratings = method.rate_sentences(document, w_h=0, w_p1=0, w_p2=0, w_s1=0, w_s2=1)

    assert list(ratings.values()) == [1, 1, 1]


def test_location_method_rates_repeated_sentence_by_its_position():
    # the ratings are 2, 2, 2, 3
    document = build_document(("one two", "alpha beta"), ("three four",), ("alpha beta",))
    summarizer = EdmundsonSummarizer()
    summarizer.null_words = ("na",)

    sentences = summarizer.location_method(document, 2)

    assert list(map(str, sentences)) == ["one two", "alpha beta"]
    assert sentences[1] is document.sentences[3]


def test_mixed_methods_rate_repeated_sentence_by_its_position():
    # the location ratings are 2, 2, 2, 3
    document = build_document(("one two", "alpha beta"), ("three four",), ("alpha beta",))
    summarizer = EdmundsonSummarizer(cue_weight=0)
    summarizer.null_words = ("na",)

    sentences = summarizer(document, 2)

    assert list(map(str, sentences)) == ["one two", "alpha beta"]
    assert sentences[1] is document.sentences[3]


def test_location_method_1():
    document = build_document_from_string("""
        # na nb nc ha hb
        ha = 1 + 1 + 1 = 3
        ha hb = 2 + 1 + 1 = 4

        first = 1
        ha hb ha = 3
        last = 1

        # hc hd
        hb hc hd = 3 + 1 + 1 = 5
        ha hb = 2 + 1 + 1 = 4
    """)

    summarizer = EdmundsonSummarizer()
    summarizer.null_words = ("na", "nb", "nc", "nd", "ne",)

    sentences = summarizer.location_method(document, 4)

    assert list(map(str, sentences)) == [
        "ha = 1 + 1 + 1 = 3",
        "ha hb = 2 + 1 + 1 = 4",
        "hb hc hd = 3 + 1 + 1 = 5",
        "ha hb = 2 + 1 + 1 = 4",
    ]


def test_location_method_2():
    document = build_document_from_string("""
        # na nb nc ha hb
        ha = 1 + 1 + 0 = 2
        middle = 0
        ha hb = 2 + 1 + 0 = 3

        first = 1
        ha hb ha = 3
        last = 1

        # hc hd
        hb hc hd = 3 + 1 + 0 = 4
        ha hb = 2 + 1 + 0 = 3
    """)

    summarizer = EdmundsonSummarizer()
    summarizer.null_words = ("na", "nb", "nc", "nd", "ne",)

    sentences = summarizer.location_method(document, 4, w_p1=0, w_p2=0)

    assert list(map(str, sentences)) == [
        "ha hb = 2 + 1 + 0 = 3",
        "ha hb ha = 3",
        "hb hc hd = 3 + 1 + 0 = 4",
        "ha hb = 2 + 1 + 0 = 3",
    ]
