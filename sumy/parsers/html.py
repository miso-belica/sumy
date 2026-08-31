from string import punctuation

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

        # Imported here, not at module level: breadability requires docopt, which PyPI only
        # carries as a source distribution, so it cannot be installed under Emscripten. That
        # must not stop the plaintext side of sumy from being imported in a browser.
        try:
            from breadability.readable import Article
        except ImportError as error:
            # `error` is in the message because breadability has its own dependencies: with
            # breadability installed but lxml missing, "install breadability" is no help.
            raise ValueError(
                f"Parsing HTML requires breadability ({error}). "
                "Please, install it by command 'pip install breadability' or use PlaintextParser."
            ) from error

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
                    # be sure to not add empty space between word and punctuations
                    current_text += "" + text if text[0] in punctuation else " " + text

            new_sentences = self.tokenize_sentences(current_text)
            sentences.extend(Sentence(s, self._tokenizer) for s in new_sentences)
            paragraphs.append(Paragraph(sentences))

        return ObjectDocumentModel(paragraphs)
