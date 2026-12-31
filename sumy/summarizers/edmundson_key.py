from collections import Counter
from itertools import filterfalse

from ._summarizer import AbstractSummarizer


class EdmundsonKeyMethod(AbstractSummarizer):
    def __init__(self, stemmer, cue_words):
        super().__init__(stemmer)
        self._cue_words = cue_words

    def __call__(self, document, sentences_count, weight):
        significant_words = self._compute_significant_words(document, weight)

        return self._get_best_sentences(document.sentences,
            sentences_count, self._rate_sentence, significant_words)

    def _compute_significant_words(self, document, weight):
        # keep only stems that are not cue words, as the Key glossary of Edmundson's paper
        words = map(self.stem_word, document.words)
        words = filterfalse(self._is_cue_word, words)

        # compute frequencies of the remaining words in document
        word_counts = Counter(words)
        word_frequencies = word_counts.values()

        # no frequencies means no significant words
        if not word_frequencies:
            return frozenset()

        # return only words greater than weight
        max_word_frequency = max(word_frequencies)
        return frozenset(word for word, frequency in word_counts.items()
            if frequency/max_word_frequency > weight)

    def _is_cue_word(self, word):
        return word in self._cue_words

    def _rate_sentence(self, sentence, significant_words):
        words = map(self.stem_word, sentence.words)
        return sum(w in significant_words for w in words)

    def _rate_sentences(self, document, weight=0.5):
        significant_words = self._compute_significant_words(document, weight)
        return [self._rate_sentence(sentence, significant_words)
            for sentence in document.sentences]

    def rate_sentences(self, document, weight=0.5):
        return dict(zip(document.sentences, self._rate_sentences(document, weight)))
