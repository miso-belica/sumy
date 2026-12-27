import re
import string
import unicodedata
import zipfile
from functools import partial
from typing import ClassVar

import nltk

from ..utils import normalize_language


class DefaultWordTokenizer:
    """NLTK tokenizer"""
    @staticmethod
    def tokenize(text):
        return nltk.word_tokenize(text)


class HebrewWordTokenizer:
    """https://github.com/iddoberger/awesome-hebrew-nlp"""
    _TRANSLATOR = str.maketrans("", "", string.punctuation)

    @classmethod
    def tokenize(cls, text):
        try:
            from hebrew_tokenizer import tokenize
            from hebrew_tokenizer.groups import Groups
        except ImportError as e:
            raise ValueError(
                "Hebrew tokenizer requires hebrew_tokenizer. "
                "Please, install it by command 'pip install hebrew_tokenizer'."
            ) from e

        text = text.translate(cls._TRANSLATOR)
        return [
            word for token, word, _, _ in tokenize(text)
            if token in (Groups.HEBREW, Groups.HEBREW_1, Groups.HEBREW_2)
        ]


class JapaneseWordTokenizer:
    @staticmethod
    def tokenize(text):
        try:
            import tinysegmenter
        except ImportError as e:
            raise ValueError(
                "Japanese tokenizer requires tinysegmenter. Please, install it by command 'pip install tinysegmenter'."
            ) from e
        return tinysegmenter.TinySegmenter().tokenize(text)


class ChineseWordTokenizer:
    @staticmethod
    def tokenize(text):
        try:
            import jieba
        except ImportError as e:
            raise ValueError("Chinese tokenizer requires jieba. Please, install it by command 'pip install jieba'.") from e
        return jieba.cut(text)


class KoreanSentencesTokenizer:
    @staticmethod
    def tokenize(text):
        try:
            from konlpy.tag import Kkma
        except ImportError as e:
            raise ValueError("Korean tokenizer requires konlpy. Please, install it by command 'pip install konlpy'.") from e
        return Kkma().sentences(text)


class KoreanWordTokenizer:
    @staticmethod
    def tokenize(text):
        try:
            from konlpy.tag import Kkma
        except ImportError as e:
            raise ValueError("Korean tokenizer requires konlpy. Please, install it by command 'pip install konlpy'.") from e
        return Kkma().nouns(text)


class GreekSentencesTokenizer(nltk.tokenize.PunktTokenizer):
    """Punkt tokenizer for greek text, which doesn't split sentences
    on the english semicolon ';' (U+003B - https://unicode-table.com/en/003B/)
    or the greek question mark ';' (U+037E - https://unicode-table.com/en/037E/).
    The regex below splits on both characters while retaining them in the sentence.
    This follows the logic of sent_tokenize().
    Regexpr Explanation:
        (?<= -> look behind to see if there is,
        [;;] -> any of these characters in the set,
        ) end of look-behind
        {escape}s+ -> match and remove a single whitespace character one or more times.
    """
    def __init__(self):
        super().__init__("greek")

    def tokenize(self, text):
        sentences = super().tokenize(text)
        sentences = (filter(None, re.split(r'(?<=[;;])\s+', sentence)) for sentence in sentences)
        return [sentence.strip() for sent_gen in sentences for sentence in sent_gen]


class ArabicWordTokenizer:
    @staticmethod
    def tokenize(text):
        try:
            from pyarabic.araby import tokenize
        except ImportError as e:
            raise ValueError("Arabic tokenizer requires pyarabic. Please, install it with 'pip install pyarabic'.") from e
        return tokenize(text)


class ArabicSentencesTokenizer:
    @staticmethod
    def tokenize(text):
        try:
            from pyarabic.araby import sentence_tokenize
        except ImportError as e:
            raise ValueError("Arabic tokenizer requires pyarabic. Please, install it with 'pip install pyarabic'.") from e
        return sentence_tokenize(text)


class ThaiWordTokenizer:
    @staticmethod
    def tokenize(text):
        try:
            from pythainlp.tokenize import word_tokenize
        except ImportError as e:
            raise ValueError("Thai tokenizer requires pythainlp. Please, install it with 'pip install pythainlp'.") from e
        return word_tokenize(text)


class ThaiSentencesTokenizer:
    @staticmethod
    def tokenize(text):
        try:
            from pythainlp.tokenize import sent_tokenize
        except ImportError as e:
            raise ValueError("Thai tokenizer requires pythainlp. Please, install it with 'pip install pythainlp'.") from e
        return sent_tokenize(text)


class UkrainianLanguageVars(nltk.tokenize.punkt.PunktLanguageVars):
    sent_end_chars = (".", "?", "!", "…")


class Tokenizer:
    """Language dependent tokenizer of text document."""

    _WORD_PATTERN = re.compile(r"^[^\W\d_](?:[^\W\d_]|['-])*$", re.UNICODE)
    # feel free to contribute if you have better tokenizer for any of these languages :)
    LANGUAGE_ALIASES: ClassVar[dict] = {
        "slovak": "czech",
    }

    # improve tokenizer by adding specific abbreviations it has issues with
    # note the final point in these items must not be included
    LANGUAGE_EXTRA_ABREVS: ClassVar[dict] = {
        "english": ["e.g", "al", "i.e"],
        "german": ["al", "z.B", "Inc", "engl", "z. B", "vgl", "lat", "bzw", "S"],
        "ukrainian": ["ім", "о", "вул", "просп", "бул", "пров", "пл", "г", "р", "див", "п", "с", "м"],
        "greek": ["π.χ", "κ.α", "Α.Ε", "Ο.Ε", "κ.λπ", "κ.τ.λ", "λ.χ", "χμ", "χλμ", "Υ.Γ", "τηλ", "π.Χ",
                  "μ.Χ", "π.μ", "μ.μ", "δηλ", "βλ", "κ.ο.κ", "σελ", "κεφ", "χιλ", "αρ"],
    }

    _DEFAULT_TOKENIZER = nltk.tokenize.PunktTokenizer

    # factories, so NLTK data is loaded only for the language in use
    SPECIAL_SENTENCE_TOKENIZERS: ClassVar[dict] = {
        # untrained Punkt, so LANGUAGE_EXTRA_ABREVS apply to it
        'ukrainian': partial(nltk.tokenize.punkt.PunktSentenceTokenizer, lang_vars=UkrainianLanguageVars()),
        'hebrew': partial(nltk.RegexpTokenizer, r'\.\s+', gaps=True),
        # optional terminator: a required one backtracks quadratically on text without it
        'japanese': partial(nltk.RegexpTokenizer, '[^　！？。]+[！？。]?'),
        'chinese': partial(nltk.RegexpTokenizer, '[^　！？。]+[！？。]?'),
        'korean': KoreanSentencesTokenizer,
        'greek': GreekSentencesTokenizer,
        'arabic': ArabicSentencesTokenizer,
        'thai': ThaiSentencesTokenizer,
    }

    SPECIAL_WORD_TOKENIZERS: ClassVar[dict] = {
        'hebrew': HebrewWordTokenizer(),
        'japanese': JapaneseWordTokenizer(),
        'chinese': ChineseWordTokenizer(),
        'korean': KoreanWordTokenizer(),
        # any punctuation but the apostrophe, which is a part of words like "απ'"
        'greek': nltk.RegexpTokenizer(r"[\s!-&(-/:-@\[-`{-~\u00a7\u00ab\u00b7\u00bb\u037e\u0387\u2010-\u205e]+", gaps=True),
        'arabic': ArabicWordTokenizer(),
        'thai': ThaiWordTokenizer(),
    }

    def __init__(self, language):
        language = normalize_language(language)
        self._language = language

        tokenizer_language = self.LANGUAGE_ALIASES.get(language, language)
        self._sentence_tokenizer = self._get_sentence_tokenizer(tokenizer_language)
        if hasattr(self._sentence_tokenizer, '_params'):
            extra_abbreviations = self.LANGUAGE_EXTRA_ABREVS.get(language, [])
            self._sentence_tokenizer._params.abbrev_types.update(a.lower() for a in extra_abbreviations)
        self._word_tokenizer = self._get_word_tokenizer(tokenizer_language)

    @property
    def language(self):
        return self._language

    def _get_sentence_tokenizer(self, language):
        factory = self.SPECIAL_SENTENCE_TOKENIZERS.get(language, partial(self._DEFAULT_TOKENIZER, language))
        try:
            return factory()
        except (LookupError, zipfile.BadZipfile) as e:
            raise LookupError(
                "NLTK tokenizers are missing or the language is not supported.\n"
                """Download them by following command: python -c "import nltk; nltk.download('punkt_tab')"\n"""
                "Original error was:\n" + str(e)
            ) from e

    def _get_word_tokenizer(self, language):
        if language in self.SPECIAL_WORD_TOKENIZERS:
            return self.SPECIAL_WORD_TOKENIZERS[language]
        else:
            return DefaultWordTokenizer()

    def to_sentences(self, paragraph):
        sentences = self._sentence_tokenizer.tokenize(paragraph)
        return tuple(map(str.strip, sentences))

    def to_words(self, sentence):
        words = self._word_tokenizer.tokenize(sentence)
        return tuple(filter(self._is_word, words))

    @staticmethod
    def _is_word(word):
        if Tokenizer._WORD_PATTERN.match(word):
            return True
        else:
            # `\w` does not match combining marks (Arabic harakat, Thai vowel signs, Hebrew niqqud,
            # decomposed Latin accents...), so check the word without them
            stripped = "".join(c for c in word if not unicodedata.category(c).startswith("M"))
            return bool(Tokenizer._WORD_PATTERN.match(stripped))
