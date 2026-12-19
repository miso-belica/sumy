import importlib
import sys

import pytest

from sumy.nlp.tokenizers import Tokenizer


def _needs_module(name):
    try:
        importlib.import_module(name)
    except Exception:  # noqa: BLE001 - some builds raise TypeError or ValueError, not ImportError
        return [pytest.mark.skip(reason=f"{name} is not usable on this Python")]
    return []


def test_missing_language():
    with pytest.raises(LookupError):
        Tokenizer("klingon")


def test_missing_language_recommends_downloading_punkt_tab():
    """
    NLTK 3.8.2 stopped shipping the `punkt` pickle over CVE-2024-39705 and replaced it
    with `punkt_tab`, so downloading `punkt` no longer makes the tokenizer work.
    See https://github.com/miso-belica/sumy/issues/216
    """
    with pytest.raises(LookupError) as exc_info:
        Tokenizer("klingon")

    advice = str(exc_info.value).split("Original error was:")[0]
    assert "nltk.download('punkt_tab')" in advice


def test_language_getter():
    tokenizer = Tokenizer("english")
    assert tokenizer.language == "english"


@pytest.mark.parametrize(("language", "sentence", "expected_words"), [
    (
        "english",
        "I am a very nice sentence with comma, but..",
        ("I", "am", "a", "very", "nice", "sentence", "with", "comma", "but"),
    ),
    (
        "english",
        "I am doing sugar-free data-mining for Peter's study - vega punk.",
        ("I", "am", "doing", "sugar-free", "data-mining", "for", "Peter", "study", "vega", "punk"),
    ),
    (
        "japanese",
        "この文章を、正しくトークン化したい。",
        ("この", "文章", "を", "正しく", "トークン", "化", "し", "たい"),
    ),
    (
        "chinese",
        "好用的文档自动化摘要程序",
        ("好用", "的", "文档", "自动化", "摘要", "程序"),
    ),
    (
        "korean",
        "대학에서 DB, 통계학, 이산수학 등을 배웠지만...",
        ("대학", "통계학", "이산", "이산수학", "수학", "등"),
    ),
    (
     "greek",
     "Ποιό είναι το κείμενο; Αυτό εδώ - και είναι έτοιμο! Τέλεια. Το στέλνω...",
     ('Ποιό', 'είναι', 'το', 'κείμενο', 'Αυτό', 'εδώ', 'και', 'είναι', 'έτοιμο', 'Τέλεια', 'Το', 'στέλνω'),
    ),
    (
        "arabic",
        "قال محمد إن العلم نور، وهذا مهم جداً.",
        ("قال", "محمد", "إن", "العلم", "نور", "وهذا", "مهم", "جداً"),
    ),
    (
        # words with harakat (combining marks) are words too
        "arabic",
        "قَالَ مُحَمَّدٌ إِنَّ الْعِلْمَ نُورٌ.",
        ("قَالَ", "مُحَمَّدٌ", "إِنَّ", "الْعِلْمَ", "نُورٌ"),
    ),
    (
        # decomposed (NFD) accents are combining marks
        "english",
        "The nai\u0308ve cafe\u0301 owner.",
        ("The", "nai\u0308ve", "cafe\u0301", "owner"),
    ),
    # Thai and Hebrew need optional packages that do not install or import
    # on every supported Python, so they are skipped where unavailable
    pytest.param(
        "thai",
        "ฉันรักแมว",
        ("ฉัน", "รัก", "แมว"),
        marks=pytest.mark.skipif(
            sys.version_info < (3, 9),
            reason="pythainlp does not run on Python 3.8: 5.0.0 needs python-crfsuite, 5.2.0 uses dict[str, list]",
        ),
        id="thai-vowel-signs",
    ),
    pytest.param(
        "hebrew",
        "שָׁלוֹם עוֹלָם.",
        ("שָׁלוֹם", "עוֹלָם"),
        marks=pytest.mark.skipif(
            sys.version_info >= (3, 15),
            reason="hebrew_tokenizer imports sre_constants, which Python 3.15 removed",
        ),
        id="hebrew-niqqud",
    ),
])
def test_tokenize_sentence_to_words(language, sentence, expected_words):
    tokenizer = Tokenizer(language)

    words = tokenizer.to_words(sentence)

    assert words == expected_words
    assert tokenizer.language == language


@pytest.mark.parametrize(("language", "paragraph", "expected_sentences"), [
    pytest.param(
        "czech",
        """
        Měl jsem sen, že toto je sen. Bylo to také zvláštní.
        Jakoby jsem plaval v moři rekurze.
        """,
        ("Měl jsem sen, že toto je sen.", "Bylo to také zvláštní.", "Jakoby jsem plaval v moři rekurze."),
        id="czech",
    ),
    pytest.param(
        "slovak",
        """
        Je to veľmi fajn. Bodaj by nie.
        Ale na druhej strane čo je to oproti inému?
        To nechám na čitateľa.
        """,
        ("Je to veľmi fajn.", "Bodaj by nie.", "Ale na druhej strane čo je to oproti inému?", "To nechám na čitateľa."),
        id="slovak-alias-into-czech",
    ),
    pytest.param(
        "english",
        """
        I am a very nice sentence with comma, but..
        This is next sentence. "I'm bored", said Pepek.
        Ou jee, duffman is here.
        """,
        (
            "I am a very nice sentence with comma, but..",
            "This is next sentence.",
            '"I\'m bored", said Pepek.',
            "Ou jee, duffman is here.",
        ),
        id="english",
    ),
    pytest.param(
        "english",
        "There are people who are weird, e.g. normal people. These people know you.",
        ("There are people who are weird, e.g. normal people.", "These people know you."),
        id="english-extra-abbreviation",
    ),
    pytest.param(
        "german",
        "Die Firma Apple Inc. hat viel Geld.",
        ("Die Firma Apple Inc. hat viel Geld.",),
        id="german-capitalized-extra-abbreviation",
    ),
    pytest.param(
        "ukrainian",
        "Ціна 3.5 грн. Це дешево! Чи ні?",
        ("Ціна 3.5 грн.", "Це дешево!", "Чи ні?"),
        id="ukrainian-numbers-and-punctuation",
    ),
    pytest.param(
        "ukrainian",
        "Вул. Шевченка, ім. Франка. Це центр.",
        ("Вул. Шевченка, ім. Франка.", "Це центр."),
        id="ukrainian-extra-abbreviations",
    ),
    pytest.param(
        "greek",
        "Ποιό είναι το κείμενο; Αυτό εδώ - και είναι έτοιμο! Τέλεια. Το στέλνω...",
        ("Ποιό είναι το κείμενο;", "Αυτό εδώ - και είναι έτοιμο!", "Τέλεια.", "Το στέλνω..."),
        id="greek",
    ),
    pytest.param(
        "greek",
        "Καλέστε στο τηλ. 2101234567 τώρα.",
        ("Καλέστε στο τηλ. 2101234567 τώρα.",),
        id="greek-extra-abbreviation",
    ),
    pytest.param(
        "japanese",
        "１つ目の文章です。その次は何が来ますか？　「２つ目の文章」です。",
        ("１つ目の文章です。", "その次は何が来ますか？", "「２つ目の文章」です。"),
        id="japanese",
    ),
    pytest.param(
        "chinese",
        "我正在为这个软件添加中文支持。这个软件是用于文档摘要！这个软件支持网页和文本两种输入格式？",
        ("我正在为这个软件添加中文支持。", "这个软件是用于文档摘要！", "这个软件支持网页和文本两种输入格式？"),
        id="chinese",
    ),
    pytest.param(
        "japanese",
        "一文目。見出し　二文目",
        ("一文目。", "見出し", "二文目"),
        id="japanese-sentence-without-terminator",
    ),
    pytest.param(
        "chinese",
        "一文目。見出し　二文目",
        ("一文目。", "見出し", "二文目"),
        id="chinese-sentence-without-terminator",
    ),
    pytest.param(
        "korean",
        "회사 동료 분들과 다녀왔는데 분위기도 좋고 음식도 맛있었어요 다만, 강남 토끼정이 강남 쉑쉑버거 골목길로 쭉 "
        "올라가야 하는데 다들 쉑쉑버거의 유혹에 넘어갈 뻔 했답니다 강남역 맛집 토끼정의 외부 모습.",
        (
            "회사 동료 분들과 다녀왔는데 분위기도 좋고 음식도 맛있었어요",
            "다만, 강남 토끼 정이 강남 쉑쉑 버거 골목길로 쭉 올라가야 하는데 다들 쉑쉑버거의 유혹에 넘어갈 뻔 했답니다",
            "강남 역 맛 집 토끼정의 외부 모습.",
        ),
        id="korean",
    ),
])
def test_tokenize_paragraph_to_sentences(language, paragraph, expected_sentences):
    tokenizer = Tokenizer(language)

    sentences = tokenizer.to_sentences(paragraph)

    assert sentences == expected_sentences
    assert tokenizer.language == language


@pytest.mark.parametrize("language", ["japanese", "chinese"])
def test_tokenize_long_cjk_paragraph_without_terminator_in_linear_time(language):
    """https://github.com/miso-belica/sumy/security/advisories/GHSA-3hvc-5j3w-jxvf"""
    paragraph = "a" * 200_000

    assert Tokenizer(language).to_sentences(paragraph) == (paragraph,)
