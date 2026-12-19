import pytest

from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.kl import KLSummarizer
from sumy.summarizers.lex_rank import LexRankSummarizer
from sumy.summarizers.lsa import LsaSummarizer
from sumy.summarizers.luhn import LuhnSummarizer
from sumy.summarizers.reduction import ReductionSummarizer
from sumy.summarizers.sum_basic import SumBasicSummarizer
from sumy.summarizers.text_rank import TextRankSummarizer
from sumy.utils import get_stop_words


@pytest.mark.parametrize(("language", "text", "content_words"), [
    # tanwin on stop words (جدا, أيضا) from plain news text, reported in the review of PR 300
    ("arabic", "هذا مهم جداً أيضاً.", ["مهم"]),
    # fully vowelled stop words مِنْ and إِلَى
    ("arabic", "ذهب مُحَمَّدٌ مِنْ البيت إِلَى المدرسة", ["محمد", "البيت", "المدرسة"]),
    # decomposed (NFD) French stop word "été" (the list has no "à" entry)
    ("french", "Paris lundi e\u0301te\u0301 chaud e\u0301te\u0301.", ["paris", "lundi", "chaud"]),
])
@pytest.mark.parametrize("summarizer_class", [
    KLSummarizer,
    LexRankSummarizer,
    LsaSummarizer,
    LuhnSummarizer,
    ReductionSummarizer,
    SumBasicSummarizer,
    TextRankSummarizer,
])
def test_stop_words_match_words_with_combining_marks(summarizer_class, language, text, content_words):
    summarizer = summarizer_class()
    summarizer.stop_words = get_stop_words(language)
    words = Tokenizer(language).to_words(text)

    kept = [summarizer.normalize_word(w) for w in words if summarizer.normalize_word(w) not in summarizer.stop_words]

    assert kept == content_words


def test_tokenizer_words_all_match_arabic_stop_words():
    summarizer = LuhnSummarizer()
    summarizer.stop_words = get_stop_words("arabic")
    words = Tokenizer("arabic").to_words("هذا مهم جداً أيضاً.")

    flags = [summarizer.normalize_word(w) in summarizer.stop_words for w in words]

    # "مهم" is a content word, the rest are stop words
    assert flags == [True, False, True, True]


@pytest.mark.parametrize(("word", "expected"), [
    ("جداً", "جدا"),
    ("مِنْ", "من"),
    ("إِلَى", "إلى"),
    ("Cafe\u0301", "café"),
    ("\u00c9T\u00c9", "été"),
    ("a\u0300", "à"),
    ("příliš", "příliš"),
    # Thai vowel signs and tone marks are part of the word
    ("รัก", "รัก"),
    ("ขึ้น", "ขึ้น"),
    # so are Devanagari vowel signs
    ("किताब", "किताब"),
])
def test_normalize_word(word, expected):
    assert LuhnSummarizer.normalize_word(word) == expected


def test_thai_content_words_do_not_collide_with_stop_words():
    summarizer = LuhnSummarizer()
    summarizer.stop_words = get_stop_words("thai")

    # "ขึ้น" and "คือ" are stop words, "ขน" (fur) and "คอ" (neck) differ only by their marks
    words = ["ขน", "ขึ้น", "คอ", "คือ"]
    kept = [w for w in words if summarizer.normalize_word(w) not in summarizer.stop_words]

    assert kept == ["ขน", "คอ"]
