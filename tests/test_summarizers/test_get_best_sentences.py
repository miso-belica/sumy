import pytest

from sumy.summarizers._summarizer import AbstractSummarizer

from ..utils import build_document


def test_get_best_sentences_rates_repeated_sentences_by_position():
    document = build_document(("Same.", "Other.", "Same."))

    best = AbstractSummarizer._get_best_sentences(document.sentences, 1, [0, 1, 2])

    assert len(best) == 1
    assert best[0] is document.sentences[2]


def test_get_best_sentences_rejects_dict_ratings():
    document = build_document(("Same.", "Other."))

    with pytest.raises(TypeError, match="dict"):
        AbstractSummarizer._get_best_sentences(
            document.sentences, 1, {document.sentences[0]: 1, document.sentences[1]: 0}
        )


def test_get_best_sentences_accepts_callable_rating():
    document = build_document(("One.", "Two three."))

    best = AbstractSummarizer._get_best_sentences(
        document.sentences, 1, lambda sentence, bonus: len(sentence.words) + bonus, 10
    )

    assert best == (document.sentences[1],)


def test_get_best_sentences_empty():
    assert AbstractSummarizer._get_best_sentences((), 3, []) == ()
