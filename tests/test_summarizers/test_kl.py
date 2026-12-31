import numpy
import pytest

import sumy.summarizers.kl as kl_module
from sumy.models.dom._sentence import Sentence
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.kl import KLSummarizer

from ..utils import build_document


@pytest.fixture
def empty_stop_words():
    return []


@pytest.fixture
def stop_words():
    return ["the", "and", "i"]


@pytest.fixture
def summarizer(stop_words):
    summarizer = KLSummarizer()
    summarizer.stop_words = stop_words
    return summarizer


def test_numpy_not_installed():
    summarizer = KLSummarizer()

    numpy = kl_module.numpy
    kl_module.numpy = None

    try:
        with pytest.raises(ValueError, match="KL summarizer requires NumPy"):
            summarizer(build_document(), 10)
    finally:
        kl_module.numpy = numpy


def test_empty_document(summarizer):
    document = build_document()
    returned = summarizer(document, 10)

    assert len(returned) == 0


def test_single_sentence(summarizer):
    document = build_document(["I am one slightly longer sentence."])

    returned = summarizer(document, 10)

    assert len(returned) == 1


def test_sentence_without_content_words(summarizer):
    """A sentence of nothing but stop words has no divergence to compute, which is zero."""
    document = build_document([
        "The cat and the dog.",
        "The bird sings.",
        "And I the and.",
    ])

    summary = summarizer(document, 2)

    assert [str(s) for s in summary] == ["The cat and the dog.", "And I the and."]


def test_repeated_sentence_keeps_rating_of_its_first_pick(empty_stop_words):
    document = build_document((
        "Dogs chase cats daily.",
        "Cats eat fish daily.",
        "Cats eat fish daily.",
        "Birds sing songs loudly.",
        "Trees grow tall slowly.",
    ))
    summarizer = KLSummarizer()
    summarizer.stop_words = empty_stop_words

    returned = summarizer(document, 1)
    assert list(map(str, returned)) == ["Cats eat fish daily."]


def test_repeated_sentence_copies_have_distinct_ratings(empty_stop_words):
    """https://github.com/miso-belica/sumy/issues/326"""
    document = build_document((
        "Dogs chase cats daily.",
        "Cats eat fish daily.",
        "Cats eat fish daily.",
        "Birds sing songs loudly.",
        "Trees grow tall slowly.",
    ))
    summarizer = KLSummarizer()
    summarizer.stop_words = empty_stop_words

    ratings = summarizer._compute_ratings(document.sentences)

    assert len(ratings) == len(document.sentences)
    assert len(set(ratings)) == len(document.sentences)


def test_compute_word_freq(summarizer):
    words = ["one", "two", "three", "four"]
    freq = summarizer._compute_word_freq(words)

    assert freq.get("one", 0) == 1
    assert freq.get("two", 0) == 1
    assert freq.get("three", 0) == 1
    assert freq.get("four", 0) == 1

    words = ["one", "one", "two", "two"]
    freq = summarizer._compute_word_freq(words)

    assert freq.get("one", 0) == 2
    assert freq.get("two", 0) == 2
    assert freq.get("three", 0) == 0


def joint_freq_of_words(summarizer, words_1, words_2):
    """Joint frequency of two word lists, labelled by word again to keep the assertions readable."""
    vocabulary = {word: index for index, word in enumerate(dict.fromkeys(words_1 + words_2))}
    joint_freq = summarizer._joint_freq(
        summarizer._compute_word_freq_array(words_1, vocabulary),
        summarizer._compute_word_freq_array(words_2, vocabulary),
        len(words_1) + len(words_2),
    )

    return {word: joint_freq[index] for word, index in vocabulary.items()}


def test_joint_freq(summarizer):
    w1 = ["one", "two", "three", "four"]
    w2 = ["one", "two", "three", "four"]
    freq = joint_freq_of_words(summarizer, w1, w2)

    assert freq["one"] == 1.0/4
    assert freq["two"] == 1.0/4
    assert freq["three"] == 1.0/4
    assert freq["four"] == 1.0/4

    w1 = ["one", "two", "three", "four"]
    w2 = ["one", "one", "three", "five"]
    freq = joint_freq_of_words(summarizer, w1, w2)

    assert freq["one"] == 3.0/8
    assert freq["two"] == 1.0/8
    assert freq["three"] == 1.0/4
    assert freq["four"] == 1.0/8
    assert freq["five"] == 1.0/8


def test_kl_divergence(summarizer):
    EPS = 0.00001

    w1 = numpy.array([0.35, 0.5, 0.15])
    w2 = numpy.array([1.0/3.0, 1.0/3.0, 1.0/3.0])

    # This value comes from scipy.stats.entropy(w2_, w1_)
    # Note: the order of params is different
    kl_correct = 0.11475080798005841
    assert abs(summarizer._kl_divergence(w1, w2) - kl_correct) < EPS

    w1 = numpy.array([0.1, 0.2, 0.7])
    w2 = numpy.array([0.2, 0.4, 0.4])

    # This value comes from scipy.stats.entropy(w2_, w1_)
    # Note: the order of params is different
    kl_correct = 0.1920419931617981
    assert abs(summarizer._kl_divergence(w1, w2) - kl_correct) < EPS


def test_missing_word_in_document_during_kl_divergence_computation(summarizer):
    """
    Missing word should not affect the result.
    See https://github.com/miso-belica/sumy/issues/41
    """
    EPS = 0.00001

    #                                one   two  three  four
    summary_frequences = numpy.array([0.35, 0.5, 0.15, 0.9])
    document_frequencies = numpy.array([1.0/3.0, 1.0/3.0, 1.0/3.0, 0.0])

    # This value comes from scipy.stats.entropy(w2_, w1_)
    # Note: the order of params is different
    kl_correct = 0.11475080798005841
    assert abs(summarizer._kl_divergence(summary_frequences, document_frequencies) - kl_correct) < EPS


def test_tf_idf_metric_should_be_real_number():
    """https://github.com/miso-belica/sumy/issues/41"""
    summarizer = KLSummarizer()
    frequencies = summarizer.compute_tf([Sentence("There are five words, jop.", Tokenizer("english"))])

    assert frequencies == {
        "there": 0.2,
        "are": 0.2,
        "five": 0.2,
        "words": 0.2,
        "jop": 0.2,
    }


def test_stop_words_are_matched_against_normalized_words(summarizer):
    """A capitalized stop word is still a stop word, so it must not be counted."""
    sentence = Sentence("The cat and I sleep.", Tokenizer("english"))

    frequencies = summarizer.compute_tf([sentence])

    assert frequencies == {"cat": 0.5, "sleep": 0.5}


def test_capitalized_stop_words_are_normalized():
    summarizer = KLSummarizer()
    summarizer.stop_words = ["The", "AND", "I"]
    sentence = Sentence("The cat and I sleep.", Tokenizer("english"))

    frequencies = summarizer.compute_tf([sentence])

    assert frequencies == {"cat": 0.5, "sleep": 0.5}


def test_summarization_should_not_depend_on_letter_case(summarizer):
    """Words are normalized, so shouting the document must not change the summary."""
    sentences = [
        "Dogs bark at the cat.",
        "Dogs and cats live in the garden.",
        "The garden is full of cats.",
    ]
    document = build_document(sentences)
    lowercase_document = build_document([s.lower() for s in sentences])

    summary = summarizer(document, 2)
    lowercase_summary = summarizer(lowercase_document, 2)

    assert [str(s).lower() for s in summary] == [str(s) for s in lowercase_summary]


def test_the_sentences_should_be_in_different_order(summarizer):
    """https://github.com/miso-belica/sumy/issues/146"""
    paragraphs = [
        ["This is 1st sentence.", "This is 2nd sentence."],
        ["This is 3rd sentence.", "This is 4th sentence."],
        ["This is 5th sentence."],
    ]
    document = build_document(*paragraphs)
    reversed_document = build_document(*(reversed(p) for p in reversed(paragraphs)))

    sentences = summarizer(document, "100%")
    reversed_sentences = summarizer(reversed_document, "100%")

    assert tuple(reversed(sentences)) == reversed_sentences


def test_compute_tf_should_count_word_stems():
    summarizer = KLSummarizer(lambda word: word.rstrip("s"))
    sentence = Sentence("dog dogs bird birds.", Tokenizer("english"))

    assert summarizer.compute_tf([sentence]) == {"dog": 0.5, "bird": 0.5}
