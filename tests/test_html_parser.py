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


def test_cue_words_in_adjacent_tags_are_not_joined():
    html = "<p>Some <b>big</b> <b>cats</b> and <a href='/x'>small</a> <a href='/y'>dogs</a> sleep all day in the old town.</p>"
    parser = HtmlParser.from_string(html, None, Tokenizer("english"))

    assert parser.significant_words == ("big", "cats")
    assert parser.stigma_words == ("small", "dogs")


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
    ("See <a href='/x'>the docs</a> (section 2).", "See the docs (section 2)."),
    ("The word (<b>bold</b>) is here.", "The word (bold) is here."),
    ("He said <i>loudly</i> \"stop it\" and left.", "He said loudly \"stop it\" and left."),
    ("It costs <b>about</b> $5 there.", "It costs about $5 there."),
    ("They sell <b>cats</b> & <b>dogs</b> here.", "They sell cats & dogs here."),
    ("It is a <b>library</b> - not a framework.", "It is a library - not a framework."),
    ("The page of <b>John</b>'s dog.", "The page of John's dog."),
    ("The bag was <b>re</b>-used.", "The bag was re-used."),
    ("She likes <i>cats</i>, <i>dogs</i>; and <i>birds</i>!", "She likes cats, dogs; and birds!"),
    ("Cats sleep a lot<sup><a href='#1'>[1]</a></sup> and purr.", "Cats sleep a lot[1] and purr."),
    ("More than <b>50</b>+ people came.", "More than 50+ people came."),
    ("We write <b>C</b># and <b>C</b>++ code.", "We write C# and C++ code."),
    ("Both <i>pre</i>- and <i>post</i>-war houses.", "Both pre- and post-war houses."),
    ("Add the <b>file</b>(s) to the list.", "Add the file(s) to the list."),
    ("Use <b>and</b>/<b>or</b> here.", "Use and/or here."),
    ("He said \"<b>stop</b>\" and left.", "He said \"stop\" and left."),
    ("He said “<b>stop</b>” and left.", "He said “stop” and left."),
    ("He said <i>loudly</i> 'stop it' and left.", "He said loudly 'stop it' and left."),
    ("Water is H<sub>2</sub>O here.", "Water is H2O here."),
    ("It is <b>un</b>believable.", "It is unbelievable."),
    ("Some <b>big</b> <b>cats</b> sleep.", "Some big cats sleep."),
    ("Some<b> big </b>cats sleep.", "Some big cats sleep."),
    ("Some <b> big </b> cats sleep.", "Some big cats sleep."),
    ("Some\n<b>big</b>&nbsp;cats sleep.", "Some big cats sleep."),
    ("Some <b>big</b><br>cats sleep.", "Some big cats sleep."),
    ("Some big<br>cats sleep.", "Some big cats sleep."),
    ("<ul><li>Big</li><li><b>cats</b>, dogs sleep.", "Big cats, dogs sleep."),
    ("<dl><dt>Cats</dt><dd>sleep.</dd></dl>", "Cats sleep."),
    ("<table><tr><td>Cats</td><td>sleep.", "Cats sleep."),
])
def test_whitespace_around_tags(html, text):
    # breadability drops paragraphs that are too short
    long_sentence = "It rained all day in the old town, and nobody wanted to go outside for a walk."
    parser = HtmlParser.from_string(f"<html><body><div>{html} {long_sentence}</div></body></html>", None, Tokenizer("english"))

    assert [str(s) for s in parser.document.sentences] == [text, long_sentence]
