import unicodedata
from collections import namedtuple
from operator import attrgetter

from ..nlp.stemmers import null_stemmer
from ..utils import ItemsCount

SentenceInfo = namedtuple("SentenceInfo", ("sentence", "order", "rating",))


class AbstractSummarizer:
    _stop_words = frozenset()

    def __init__(self, stemmer=null_stemmer):
        if not callable(stemmer):
            raise TypeError("Stemmer has to be a callable object")

        self._stemmer = stemmer

    def __call__(self, document, sentences_count):
        raise NotImplementedError("This method should be overriden in subclass")

    @property
    def stop_words(self):
        return self._stop_words

    @stop_words.setter
    def stop_words(self, words):
        self._stop_words = frozenset(map(self.normalize_word, words))

    def stem_word(self, word):
        return self._stemmer(self.normalize_word(word))

    @staticmethod
    def normalize_word(word):
        # Stop words are compared with the raw word before stemming, so optional marks
        # (Arabic harakat and tanwin, Hebrew niqqud, decomposed accents) must not make a
        # word miss its entry. NFC first so precomposed letters like "é" stay intact.
        if word.isascii():
            return word.lower()  # no marks to strip, and 10x faster for English
        else:
            word = unicodedata.normalize("NFC", word.lower())
            return "".join(c for c in word if not AbstractSummarizer._is_optional_mark(c))

    @staticmethod
    def _is_optional_mark(char):
        # Only the combining accents left after NFC and the Hebrew and Arabic marks are
        # optional. In scripts like Thai or Devanagari the marks are vowels and tones,
        # so dropping them would turn different words into the same one.
        return unicodedata.category(char) == "Mn" and (char <= "\u036f" or "\u0591" <= char <= "\u06ff")

    @staticmethod
    def _get_best_sentences(sentences, count, rating, *args, **kwargs):
        if isinstance(rating, dict):
            raise TypeError(
                "Passing ratings as a dict is not supported; pass ratings in the order of sentences."
            )

        if callable(rating):
            ratings = (rating(s, *args, **kwargs) for s in sentences)
        else:
            assert not args
            assert not kwargs
            ratings = rating

        infos = (SentenceInfo(s, o, r)
            for o, (s, r) in enumerate(zip(sentences, ratings)))

        # sort sentences by rating in descending order
        infos = sorted(infos, key=attrgetter("rating"), reverse=True)
        # get `count` first best rated sentences
        if not callable(count):
            count = ItemsCount(count)
        infos = count(infos)
        # sort sentences by their order in document
        infos = sorted(infos, key=attrgetter("order"))

        return tuple(i.sentence for i in infos)
