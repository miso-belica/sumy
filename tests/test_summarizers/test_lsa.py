import time

import numpy
import pytest

import sumy.summarizers.lsa as lsa_module
from sumy.nlp.stemmers import Stemmer
from sumy.nlp.tokenizers import Tokenizer
from sumy.parsers.plaintext import PlaintextParser
from sumy.summarizers.lsa import LsaSummarizer
from sumy.utils import get_stop_words

from ..utils import build_document, load_resource


def test_numpy_not_installed():
    summarizer = LsaSummarizer()

    numpy = lsa_module.numpy
    lsa_module.numpy = None

    with pytest.raises(ValueError, match="LSA summarizer requires NumPy"):
        summarizer(build_document(), 10)

    lsa_module.numpy = numpy


def test_dictionary_without_stop_words():
    summarizer = LsaSummarizer()
    summarizer.stop_words = ["stop", "Halt", "SHUT", "HmMm"]

    document = build_document(
        ("stop halt shut hmmm", "Stop Halt Shut Hmmm",),
        ("StOp HaLt ShUt HmMm", "STOP HALT SHUT HMMM",),
        ("Some relevant sentence", "Some moRe releVant sentEnce",),
    )

    expected = frozenset(["some", "more", "relevant", "sentence"])
    dictionary = summarizer._create_dictionary(document)

    assert expected == frozenset(dictionary.keys())


def test_stop_words_do_not_count_as_content_words_with_the_same_stem():
    document = build_document(("Actually, it clearly changes.", "Actual change.", "Clear."))
    summarizer = LsaSummarizer(Stemmer("english"))
    summarizer.stop_words = get_stop_words("english")

    assert summarizer(document, 1) == (document.sentences[1],)


def test_empty_document():
    document = build_document()
    summarizer = LsaSummarizer()

    sentences = summarizer(document, 10)
    assert len(sentences) == 0


def test_single_sentence():
    document = build_document(("I am the sentence you like",))
    summarizer = LsaSummarizer()
    summarizer.stopwords = ("I", "am", "the",)

    sentences = summarizer(document, 10)
    assert len(sentences) == 1
    assert str(sentences[0]) == "I am the sentence you like"


def test_fewer_words_than_sentences_warns_at_the_caller():
    document = build_document(("Hello.", "Hello."))
    summarizer = LsaSummarizer()

    with pytest.warns(UserWarning, match="lower than number of sentences") as warnings:
        summarizer(document, 1)

    assert warnings[0].filename == __file__


def test_term_frequency_is_smoothed_by_the_max_frequency_of_each_sentence():
    # rows are words, columns are sentences; the last sentence has no word
    matrix = numpy.array([
        [2.0, 0.0, 0.0],
        [1.0, 4.0, 0.0],
        [0.0, 1.0, 0.0],
    ])

    frequencies = LsaSummarizer()._compute_term_frequency(matrix, smooth=0.5)

    assert frequencies.tolist() == [
        [1.0, 0.5, 0.0],
        [0.75, 1.0, 0.0],
        [0.5, 0.625, 0.0],
    ]


def test_term_frequency_divides_by_the_max_frequency_before_smoothing():
    # 1/7 is not exact in binary, so the order of the operations shows in the last bit
    matrix = numpy.array([[1.0], [7.0]])

    frequencies = LsaSummarizer()._compute_term_frequency(matrix)

    assert frequencies[0, 0] == 0.4 + 0.6*(1/7)


def test_term_frequency_of_large_matrix_is_computed_fast():
    # 2 000 words × 500 sentences, mostly zeroes like a real document
    matrix = numpy.random.default_rng(0).poisson(0.01, size=(2000, 500)).astype(float)

    start = time.perf_counter()
    LsaSummarizer()._compute_term_frequency(matrix)
    elapsed = time.perf_counter() - start

    # the old double loop over every cell took 0.7s
    assert elapsed < 0.1


def test_document():
    document = build_document(
        ("I am the sentence you like", "Do you like me too",),
        ("This sentence is better than that above", "Are you kidding me",)
    )
    summarizer = LsaSummarizer()
    summarizer.stopwords = (
        "I", "am", "the", "you", "are", "me", "is", "than", "that", "this",
    )

    sentences = summarizer(document, 2)
    assert len(sentences) == 2
    assert str(sentences[0]) == "I am the sentence you like"
    assert str(sentences[1]) == "This sentence is better than that above"


def test_real_example():
    """Source: http://www.prevko.cz/dite/skutecne-pribehy-deti"""
    parser = PlaintextParser.from_string(
        load_resource("snippets/prevko.txt"),
        Tokenizer("czech")
    )
    summarizer = LsaSummarizer(Stemmer("czech"))
    summarizer.stop_words = get_stop_words("czech")

    sentences = summarizer(parser.document, 2)
    assert len(sentences) == 2


def test_article_example():
    """Source: http://www.prevko.cz/dite/skutecne-pribehy-deti"""
    parser = PlaintextParser.from_string(
        load_resource("articles/prevko_cz_1.txt"),
        Tokenizer("czech")
    )
    summarizer = LsaSummarizer(Stemmer("czech"))
    summarizer.stop_words = get_stop_words("czech")

    sentences = summarizer(parser.document, 20)
    assert len(sentences) == 20


def test_issue_5_svd_converges():
    """Source: https://github.com/miso-belica/sumy/issues/5"""
    pytest.skip("Can't reproduce the issue.")

    parser = PlaintextParser.from_string(
        load_resource("articles/svd_converges.txt"),
        Tokenizer("english")
    )
    summarizer = LsaSummarizer(Stemmer("english"))
    summarizer.stop_words = get_stop_words("english")

    sentences = summarizer(parser.document, 20)
    assert len(sentences) == 20
