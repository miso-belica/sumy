from collections import UserString

from sumy.nlp.tokenizers import Tokenizer
from sumy.parsers.plaintext import PlaintextParser


def test_parse_plaintext():
    parser = PlaintextParser.from_string("""
        Ako sa máš? Ja dobre! A ty? No
        mohlo to byť aj lepšie!!! Ale pohodička.


        TOTO JE AKOŽE NADPIS
        A toto je text pod ním, ktorý je textový.
        A tak ďalej...
    """, Tokenizer("czech"))

    document = parser.document

    assert len(document.paragraphs) == 2

    assert len(document.paragraphs[0].headings) == 0
    assert len(document.paragraphs[0].sentences) == 5

    assert len(document.paragraphs[1].headings) == 1
    assert len(document.paragraphs[1].sentences) == 2


def test_chinese_line_with_uppercase_letter_is_not_heading():
    """
    `str.isupper()` is true as soon as a line's only cased character is an upper case letter.
    A Chinese sentence containing something like `N` became a heading.
    And since summarizers only rank non-heading sentences the whole document could summarize to nothing.
    See https://github.com/miso-belica/sumy/issues/110
    """
    parser = PlaintextParser.from_string("你好啊，这儿有N盘蛋糕可以吃。", Tokenizer("chinese"))

    document = parser.document

    assert len(document.headings) == 0
    assert len(document.sentences) == 1


def test_parse_plaintext_long():
    parser = PlaintextParser.from_string("""
        Ako sa máš? Ja dobre! A ty? No
        mohlo to byť aj lepšie!!! Ale pohodička.

        TOTO JE AKOŽE NADPIS
        A toto je text pod ním, ktorý je textový.
        A tak ďalej...

        VEĽKOLEPÉ PREKVAPENIE
        Tretí odstavec v tomto texte je úplne o ničom. Ale má
        vety a to je hlavné. Takže sa majte na pozore ;-)

        A tak ďalej...


        A tak este dalej!
    """, Tokenizer("czech"))

    document = parser.document

    assert len(document.paragraphs) == 5

    assert len(document.paragraphs[0].headings) == 0
    assert len(document.paragraphs[0].sentences) == 5

    assert len(document.paragraphs[1].headings) == 1
    assert len(document.paragraphs[1].sentences) == 2

    assert len(document.paragraphs[2].headings) == 1
    assert len(document.paragraphs[2].sentences) == 3

    assert len(document.paragraphs[3].headings) == 0
    assert len(document.paragraphs[3].sentences) == 1

    assert len(document.paragraphs[4].headings) == 0
    assert len(document.paragraphs[4].sentences) == 1


def test_text_without_headings_has_no_cue_words():
    parser = PlaintextParser("The cats sleep.\nThe dogs run.", Tokenizer("english"))

    assert parser.significant_words == ()
    assert parser.stigma_words == ()


def test_utf8_bytes_are_decoded():
    parser = PlaintextParser("Čerešne sú zrelé. Jahody ešte nie.".encode(), Tokenizer("slovak"))

    assert tuple(map(str, parser.document.sentences)) == ("Čerešne sú zrelé.", "Jahody ešte nie.")


def test_byte_order_mark_is_stripped_from_bytes():
    parser = PlaintextParser("Čerešne sú zrelé.".encode("utf-8-sig"), Tokenizer("slovak"))

    assert parser.document.words == ("Čerešne", "sú", "zrelé")


def test_other_objects_are_converted_to_text():
    parser = PlaintextParser(UserString("Hello world. How are you?"), Tokenizer("english"))

    assert tuple(map(str, parser.document.sentences)) == ("Hello world.", "How are you?")


def test_byte_order_mark_is_stripped_from_file(tmp_path):
    path = tmp_path / "document.txt"
    path.write_bytes("Čerešne sú zrelé.".encode("utf-8-sig"))

    parser = PlaintextParser.from_file(path, Tokenizer("slovak"))

    assert parser.document.words == ("Čerešne", "sú", "zrelé")
