import pytest

from sumy.models.dom import ObjectDocumentModel, Paragraph, Sentence
from sumy.nlp.stemmers import Stemmer
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.sum_basic import SumBasicSummarizer

from ..utils import build_document

EMPTY_STOP_WORDS = []
COMMON_STOP_WORDS = ["the", "and", "i"]


def _build_summarizer(stop_words, stemmer=None):
    summarizer = SumBasicSummarizer() if stemmer is None else SumBasicSummarizer(stemmer)
    summarizer.stop_words = stop_words
    return summarizer


def test_empty_document():
    document = build_document()
    summarizer = _build_summarizer(EMPTY_STOP_WORDS)

    returned = summarizer(document, 10)
    assert len(returned) == 0


def test_single_sentence():
    s = Sentence("I am one slightly longer sentence.", Tokenizer("english"))
    document = ObjectDocumentModel([Paragraph([s])])
    summarizer = _build_summarizer(EMPTY_STOP_WORDS)

    returned = summarizer(document, 10)
    assert len(returned) == 1


def test_repeated_sentence_keeps_rating_of_its_first_pick():
    document = build_document((
        "Cats eat fish daily.",
        "Dogs chase cats daily.",
        "Cats eat fish daily.",
        "Birds sing songs loudly.",
        "Trees grow tall slowly.",
    ))
    summarizer = _build_summarizer(EMPTY_STOP_WORDS)

    returned = summarizer(document, 1)
    assert list(map(str, returned)) == ["Cats eat fish daily."]


def test_stemmer_does_not_cause_crash():
    """https://github.com/miso-belica/sumy/issues/165"""
    document = ObjectDocumentModel([Paragraph([Sentence("Was ist das längste deutsche Wort?", Tokenizer("german"))])])
    summarizer = _build_summarizer(EMPTY_STOP_WORDS, Stemmer("german"))

    returned = summarizer(document, 10)
    assert len(returned) == 1


@pytest.mark.parametrize(("stop_word", "sentence_with_colliding_word"), [
    ("own", "He is owning a car."),
    ("look", "She looked at the map."),
])
def test_key_error_when_stemmed_word_matches_stop_word(stop_word, sentence_with_colliding_word):
    """https://github.com/miso-belica/sumy/issues/176

    `_get_all_content_words_in_doc` stemmed words before filtering out stop
    words, while `_get_content_words_in_sentence` filters before stemming.
    A word whose stem collides with a stop word (e.g. "owning" -> "own",
    "looked" -> "look") was therefore dropped from the document frequency
    table but kept in a sentence's word list, causing a KeyError lookup.
    """
    summarizer = _build_summarizer([stop_word], Stemmer("english"))
    document = ObjectDocumentModel([Paragraph([
        Sentence(sentence_with_colliding_word, Tokenizer("english")),
        Sentence("He drives to the store.", Tokenizer("english")),
    ])])

    returned = summarizer(document, 2)
    assert len(returned) == 2


def test_normalize_words():
    summarizer = _build_summarizer(EMPTY_STOP_WORDS)
    sentence = "This iS A test 2 CHECk normalization."
    words_original = sentence.split()
    words_normalized = summarizer._normalize_words(words_original)

    words_correctly_normalized = ["this", "is", "a", "test", "2", "check", "normalization."]
    assert words_normalized == words_correctly_normalized


def test_stemmer():
    summarizer_w_stemmer = _build_summarizer(EMPTY_STOP_WORDS, Stemmer('english'))
    summarizer_wo_stemmer = _build_summarizer(EMPTY_STOP_WORDS)
    word = Sentence('testing', Tokenizer('english'))
    assert summarizer_w_stemmer._get_content_words_in_sentence(word) == ['test']
    assert summarizer_wo_stemmer._get_content_words_in_sentence(word) == ['testing']


def test_filter_out_stop_words():
    summarizer = _build_summarizer(COMMON_STOP_WORDS)
    sentence = "the dog and i went on a walk"
    words = sentence.split()
    words_filtered = summarizer._filter_out_stop_words(words)
    words_correctly_filtered = ["dog", "went", "on", "a", "walk"]
    assert words_filtered == words_correctly_filtered


def test_compute_word_freq():
    summarizer = _build_summarizer(EMPTY_STOP_WORDS)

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


def test_get_all_content_words_in_doc():
    summarizer = _build_summarizer(EMPTY_STOP_WORDS)
    s0 = Sentence("One two three.", Tokenizer("english"))
    s1 = Sentence("One two three.", Tokenizer("english"))
    document = ObjectDocumentModel([Paragraph([s0, s1])])

    content_words = summarizer._get_all_content_words_in_doc(document.sentences)
    content_words_freq = {}
    for w in content_words:
        content_words_freq[w] = content_words_freq.get(w, 0) + 1
    content_words_correct = {"one": 2, "two": 2, "three": 2}
    assert content_words_freq == content_words_correct


def test_compute_tf():
    summarizer = _build_summarizer(EMPTY_STOP_WORDS)
    s0 = Sentence("kicking soccer balls.", Tokenizer("english"))
    s1 = Sentence("eating chicken dumplings.", Tokenizer("english"))
    document = ObjectDocumentModel([Paragraph([s0, s1])])
    freq = summarizer._compute_tf(document.sentences)
    assert freq["kicking"] == 1/6
    assert freq["soccer"] == 1/6
    assert freq["balls"] == 1/6
    assert freq["eating"] == 1/6
    assert freq["chicken"] == 1/6
    assert freq["dumplings"] == 1/6

    document = ObjectDocumentModel([Paragraph([s0, s0, s1])])
    freq = summarizer._compute_tf(document.sentences)
    assert freq["kicking"] == 2/9
    assert freq["soccer"] == 2/9
    assert freq["balls"] == 2/9
    assert freq["eating"] == 1/9
    assert freq["chicken"] == 1/9
    assert freq["dumplings"] == 1/9


def test_compute_average_probability_of_words():
    summarizer = _build_summarizer(EMPTY_STOP_WORDS)
    word_freq = {"one": 1/6, "two": 2/6, "three": 3/6}
    s0 = []
    s1 = ["one"]
    s2 = ["two", "three"]
    s3 = ["two", "three", "three"]
    EPS = 0.0001

    assert summarizer._compute_average_probability_of_words(word_freq, s0) == pytest.approx(0, EPS)
    assert summarizer._compute_average_probability_of_words(word_freq, s1) == pytest.approx(1/6, EPS)
    assert summarizer._compute_average_probability_of_words(word_freq, s2) == pytest.approx(5/12, EPS)
    assert summarizer._compute_average_probability_of_words(word_freq, s3) == pytest.approx(8/18, EPS)


def test_compute_ratings():
    summarizer = _build_summarizer(EMPTY_STOP_WORDS)

    s0 = Sentence("Dog cat fish.", Tokenizer("english"))
    s1 = Sentence("Dog cat camel.", Tokenizer("english"))
    s2 = Sentence("Fish frog horse.", Tokenizer("english"))
    document = ObjectDocumentModel([Paragraph([s0, s1, s2])])

    ratings = summarizer._compute_ratings(document.sentences)
    assert ratings == [0, -2, -1]

    # Due to the frequency discounting, after finding sentence s0,
    # s2 should come before s1 since only two of its words get discounted
    # rather than all 3 of s1's
    s0 = Sentence("one two three", Tokenizer("english"))
    s1 = Sentence("one two four", Tokenizer("english"))
    s2 = Sentence("three five six", Tokenizer("english"))
    document = ObjectDocumentModel([Paragraph([s0, s1, s2])])

    ratings = summarizer._compute_ratings(document.sentences)
    assert ratings == [0, -2, -1]


def test_repeated_sentence_copies_are_rated_separately():
    """https://github.com/miso-belica/sumy/issues/326"""
    document = build_document(
        ("The river flooded the town on Monday.", "Subscribe to our newsletter."),
        ("Trams in the town stopped at noon.", "Subscribe to our newsletter."),
        ("Crews pumped the river water out of the town.",),
    )
    summarizer = _build_summarizer(EMPTY_STOP_WORDS)

    returned = summarizer(document, 3)

    assert list(map(str, returned)) == [
        "The river flooded the town on Monday.",
        "Subscribe to our newsletter.",
        "Trams in the town stopped at noon.",
    ]


def test_update_tf_squares_each_word_once():
    summarizer = _build_summarizer(EMPTY_STOP_WORDS)
    word_freq = {"cat": 0.5, "dog": 0.25}

    updated = summarizer._update_tf(word_freq, ["cat", "cat", "cat"])

    assert updated == {"cat": 0.25, "dog": 0.25}
