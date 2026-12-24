import pytest

from sumy.nlp.tokenizers import Tokenizer
from sumy.parsers.html import HtmlParser

from .utils import expand_resource_path


def test_annotated_text():
    path = expand_resource_path("snippets/paragraphs.html")
    url = "http://www.snippet.org/paragraphs.html"
    parser = HtmlParser.from_file(path, url, Tokenizer("czech"))

    document = parser.document

    assert len(document.paragraphs) == 2

    assert len(document.paragraphs[0].headings) == 1
    assert len(document.paragraphs[0].sentences) == 1

    assert str(document.paragraphs[0].headings[0]) == "Toto je nadpis prvej úrovne"
    assert str(document.paragraphs[0].sentences[0]) == "Toto je prvý odstavec a to je fajn."

    assert len(document.paragraphs[1].headings) == 0
    assert len(document.paragraphs[1].sentences) == 2

    assert str(document.paragraphs[1].sentences[0]) == "Tento text je tu aby vyplnil prázdne miesto v srdci súboru."
    assert str(document.paragraphs[1].sentences[1]) == "Aj súbory majú predsa city."


def test_page_without_emphasis_or_links_has_no_cue_words():
    html = "<html><body><p>The cats sleep here. The dogs run there.</p></body></html>"
    parser = HtmlParser.from_string(html, None, Tokenizer("english"))

    assert parser.significant_words == ()
    assert parser.stigma_words == ()


def test_no_whitespace_before_punctuation_characters():
    text = """
    <p>In <a href="/wiki/Informatica" title="Informatica">informatica</a>, il <b>parsing</b>,
    <b>analisi sintattica</b> o <b>parsificazione</b> è un processo che analizza un flusso
    continuo di dati in ingresso ..."""
    parser = HtmlParser.from_string(text, "https://it.wikipedia.org/wiki/Parsing", Tokenizer("italian"))

    assert str(parser.document.paragraphs[0].sentences[0]) == (
        "In informatica, il parsing, analisi sintattica o parsificazione è un processo che analizza un flusso\n"
        "continuo di dati in ingresso ..."
    )



@pytest.mark.parametrize(("html", "text"), [
    ("This is described in <a href='/x'>the docs</a> (section 2).", "This is described in the docs (section 2)."),
    ("He said <i>loudly</i> \"stop it\" and left.", "He said loudly \"stop it\" and left."),
    ("The new one costs <b>about</b> $5 there.", "The new one costs about $5 there."),
    ("They sell <b>cats</b> & <b>dogs</b> here.", "They sell cats & dogs here."),
    ("It is a <b>library</b> - not a framework.", "It is a library - not a framework."),
    ("The word (<b>bold</b>) is in brackets.", "The word (bold) is in brackets."),
])
def test_whitespace_before_opening_punctuation(html, text):
    parser = HtmlParser.from_string(f"<html><body><p>{html}</p></body></html>", None, Tokenizer("english"))

    assert [str(s) for s in parser.document.sentences] == [text]


@pytest.mark.parametrize(("html", "text"), [
    ("The page of <b>John</b>'s dog is <b>here</b>.", "The page of John's dog is here."),
    ("The bag was <b>re</b>-used by them \"many <i>times</i>\".", "The bag was re-used by them \"many times\"."),
    ("She likes <i>cats</i>, <i>dogs</i>; and <i>birds</i>!", "She likes cats, dogs; and birds!"),
])
def test_no_whitespace_before_closing_punctuation(html, text):
    parser = HtmlParser.from_string(f"<html><body><p>{html}</p></body></html>", None, Tokenizer("english"))

    assert [str(s) for s in parser.document.sentences] == [text]
