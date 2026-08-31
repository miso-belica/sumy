import pkgutil
import sys
from contextlib import closing
from functools import wraps

from pycountry import languages

_HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/109.0",
    # "User-Agent": "Sumy (Automatic text summarizer) Version/%s" % __version__,
}


# ISO 639 names that differ from the language names sumy and NLTK use
_LANGUAGE_ALIASES = {
    "modern greek (1453-)": "greek",
    "norwegian bokmål": "norwegian",
    "norwegian nynorsk": "norwegian",
}


def normalize_language(language):
    for lookup_key in ("alpha_2", "alpha_3"):
        try:
            lang = languages.get(**{lookup_key: language})
            if lang:
                language = lang.name.lower()
        except KeyError:
            pass

    language = language.lower()
    return _LANGUAGE_ALIASES.get(language, language)


_FETCH_TIMEOUT = (3, 60)


def fetch_url(url, timeout=_FETCH_TIMEOUT):
    if sys.platform == "emscripten":
        return _fetch_url_in_browser(url)

    # Imported here, not at module level: requests cannot open a socket under Emscripten, so
    # sumy does not declare it there. Everything else in this module has to keep working.
    try:
        import requests
    except ImportError as e:
        raise ValueError(
            "Downloading a document requires requests. "
            "Please, install it by command 'pip install requests' or pass the text to sumy yourself."
        ) from e

    with closing(requests.get(url, headers=_HTTP_HEADERS, timeout=timeout)) as response:
        response.raise_for_status()
        return response.content


def _fetch_url_in_browser(url):
    """
    Download a document with the browser's own HTTP client.

    There are no sockets in a browser, so requests cannot work there; Pyodide offers a
    synchronous XMLHttpRequest client instead. Two consequences of it being the browser's
    client and not ours: the download is subject to the same-origin policy, so it only
    succeeds for this page's own origin or a server sending CORS headers, and `timeout` does
    not apply -- a synchronous request cannot carry one. `_HTTP_HEADERS` is not sent either;
    a browser sets User-Agent itself and forbids overriding it.
    """
    from pyodide.http import pyxhr

    response = pyxhr.get(url)
    response.raise_for_status()

    return response.content


def cached_property(getter):
    """
    Decorator that converts a method into memoized property.
    The decorator works as expected only for classes with
    attribute '__dict__' and immutable properties.
    """
    @wraps(getter)
    def decorator(self):
        key = "_cached_property_" + getter.__name__

        if not hasattr(self, key):
            setattr(self, key, getter(self))

        return getattr(self, key)

    return property(decorator)


def get_stop_words(language):
    language = normalize_language(language)
    try:
        stopwords_data = pkgutil.get_data("sumy", f"data/stopwords/{language}.txt")
    except OSError as e:
        raise LookupError(f"Stop-words are not available for language {language}.") from e
    return parse_stop_words(stopwords_data.decode("utf-8"))


def read_stop_words(filename):
    with open(filename, encoding="utf-8") as open_file:
        return parse_stop_words(open_file.read())


def parse_stop_words(data):
    return frozenset(w.rstrip() for w in data.splitlines() if w)


class ItemsCount:
    def __init__(self, value):
        self._value = value

    def __call__(self, sequence):
        if isinstance(self._value, str):
            if self._value.endswith("%"):
                total_count = len(sequence)
                percentage = int(self._value[:-1])
                # at least one sentence should be chosen
                count = max(1, total_count*percentage // 100)
                return sequence[:count]
            else:
                return sequence[:int(self._value)]
        elif isinstance(self._value, (int, float)):
            return sequence[:int(self._value)]
        else:
            raise TypeError(f"Unsuported value of items count '{self._value}'.")

    def __repr__(self):
        return f"<ItemsCount: {self._value!r}>"
