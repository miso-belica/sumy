import re
from string import punctuation

from breadability.readable import Article

from ..models.dom import ObjectDocumentModel, Paragraph, Sentence
from ..utils import _FETCH_TIMEOUT, cached_property, fetch_url
from .parser import DocumentParser


class HtmlParser(DocumentParser):
    """Parser of text from HTML format into DOM."""

    SIGNIFICANT_TAGS = (
        "h1", "h2", "h3",
        "b", "strong",
        "big",
        "dfn",
        "em",
    )

    # punctuation that starts a new word: an opening bracket or quote, and a sign with a space after it
    _WORD_START_PATTERN = re.compile(r'[(\[{#$]|"\w|[&+/<=>|~-](?:\s|$)')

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
    def significant_words(self):
        words = []
        for paragraph in self._article.main_text:
            for text, annotations in paragraph:
                if self._contains_any(annotations, *self.SIGNIFICANT_TAGS):
                    words.extend(self.tokenize_words(text))

        return tuple(words)

    @cached_property
    def stigma_words(self):
        words = []
        for paragraph in self._article.main_text:
            for text, annotations in paragraph:
                if self._contains_any(annotations, "a", "strike", "s"):
                    words.extend(self.tokenize_words(text))

        return tuple(words)

    def _contains_any(self, sequence, *args):
        if sequence is None:
            return False

        return any(item in sequence for item in args)

    def _is_attached(self, previous_text, text):
        """Tells whether the text follows the previous one without a space, like the comma after a link."""
        if previous_text.endswith(("(", "[", "{")):
            return True

        return text[0] in punctuation and not self._WORD_START_PATTERN.match(text)

    @cached_property
    def document(self):
        # "a", "abbr", "acronym", "b", "big", "blink", "blockquote", "cite", "code",
        # "dd", "del", "dfn", "dir", "dl", "dt", "em", "h", "h1", "h2", "h3", "h4",
        # "h5", "h6", "i", "ins", "kbd", "li", "marquee", "menu", "ol", "pre", "q",
        # "s", "samp", "strike", "strong", "sub", "sup", "tt", "u", "ul", "var",

        annotated_text = self._article.main_text

        paragraphs = []
        for paragraph in annotated_text:
            sentences = []

            current_text = ""
            for text, annotations in paragraph:
                if annotations and ("h1" in annotations or "h2" in annotations or "h3" in annotations):
                    sentences.append(Sentence(text, self._tokenizer, is_heading=True))
                # skip <pre> nodes
                elif not (annotations and "pre" in annotations):
                    current_text += text if self._is_attached(current_text, text) else " " + text

            new_sentences = self.tokenize_sentences(current_text)
            sentences.extend(Sentence(s, self._tokenizer) for s in new_sentences)
            paragraphs.append(Paragraph(sentences))

        return ObjectDocumentModel(paragraphs)
