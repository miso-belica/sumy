from itertools import groupby

from breadability.annotated_text import AnnotatedTextHandler
from breadability.readable import Article
from breadability.utils import is_blank, shrink_text

from ..models.dom import ObjectDocumentModel, Paragraph, Sentence
from ..utils import _FETCH_TIMEOUT, cached_property, fetch_url
from .parser import DocumentParser


class _SpacedTextHandler(AnnotatedTextHandler):
    """Keeps the spaces around inline tags, which breadability strips."""

    # any other tag, like <br> or <li>, separates words even without a space
    _INLINE_TAGS = frozenset((
        "a", "abbr", "acronym", "b", "bdi", "bdo", "big", "blink", "cite", "code", "del", "dfn",
        "em", "font", "i", "img", "ins", "kbd", "label", "mark", "q", "s", "samp", "small", "span",
        "strike", "strong", "sub", "sup", "time", "tt", "u", "var", "wbr",
    ))

    def startElementNS(self, name, qname, attrs):
        self._separate_words(name)
        super().startElementNS(name, qname, attrs)

    def endElementNS(self, name, qname):
        super().endElementNS(name, qname)
        self._separate_words(name)

    def _separate_words(self, name):
        if name[1] not in self._INLINE_TAGS:
            self.characters(" ")

    def characters(self, content):
        if not is_blank(content):
            super().characters(content)
        elif self._paragraph:
            # the space belongs to the text before it, so there is never a blank piece of text
            _, annotations = self._paragraph[-1]
            self._paragraph.append((" ", annotations))

    def _process_paragraph(self, paragraph):
        pieces = []
        space = ""
        for annotations, items in groupby(paragraph, key=lambda i: i[1]):
            text = "".join(i[0] for i in items)
            if text[0].isspace():
                space = " "
            pieces.append((space + shrink_text(text), annotations))
            space = " " if text[-1].isspace() else ""

        return tuple(pieces)


class HtmlParser(DocumentParser):
    """Parser of text from HTML format into DOM."""

    SIGNIFICANT_TAGS = (
        "h1", "h2", "h3",
        "b", "strong",
        "big",
        "dfn",
        "em",
    )

    @classmethod
    def from_string(cls, string, url, tokenizer):
        return cls(string, tokenizer, url)

    @classmethod
    def from_file(cls, file_path, url, tokenizer):
        with open(file_path, "rb") as file:
            return cls(file.read(), tokenizer, url)

    @classmethod
    def from_url(cls, url, tokenizer, timeout=_FETCH_TIMEOUT):
        """
        Fetches the URL as given, following redirects, and parses it.
        Validating untrusted URLs is up to the caller. To use your own
        HTTP client, fetch the page yourself and call `from_string`.
        """
        data = fetch_url(url, timeout)
        return cls(data, tokenizer, url)

    def __init__(self, html_content, tokenizer, url=None):
        super().__init__(tokenizer)
        self._article = Article(html_content, url)

    @cached_property
    def _annotated_text(self):
        return _SpacedTextHandler.parse(self._article.readable_dom)

    @cached_property
    def significant_words(self):
        words = []
        for paragraph in self._annotated_text:
            for text, annotations in paragraph:
                if self._contains_any(annotations, *self.SIGNIFICANT_TAGS):
                    words.extend(self.tokenize_words(text))

        return tuple(words)

    @cached_property
    def stigma_words(self):
        words = []
        for paragraph in self._annotated_text:
            for text, annotations in paragraph:
                if self._contains_any(annotations, "a", "strike", "s"):
                    words.extend(self.tokenize_words(text))

        return tuple(words)

    def _contains_any(self, sequence, *args):
        if sequence is None:
            return False

        return any(item in sequence for item in args)

    @cached_property
    def document(self):
        # "a", "abbr", "acronym", "b", "big", "blink", "blockquote", "cite", "code",
        # "dd", "del", "dfn", "dir", "dl", "dt", "em", "h", "h1", "h2", "h3", "h4",
        # "h5", "h6", "i", "ins", "kbd", "li", "marquee", "menu", "ol", "pre", "q",
        # "s", "samp", "strike", "strong", "sub", "sup", "tt", "u", "ul", "var",

        paragraphs = []
        for paragraph in self._annotated_text:
            sentences = []

            current_text = ""
            for text, annotations in paragraph:
                if annotations and ("h1" in annotations or "h2" in annotations or "h3" in annotations):
                    sentences.append(Sentence(text, self._tokenizer, is_heading=True))
                # skip <pre> nodes
                elif not (annotations and "pre" in annotations):
                    current_text += text

            new_sentences = self.tokenize_sentences(current_text)
            sentences.extend(Sentence(s, self._tokenizer) for s in new_sentences)
            paragraphs.append(Paragraph(sentences))

        return ObjectDocumentModel(paragraphs)
