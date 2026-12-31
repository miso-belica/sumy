import math
from itertools import combinations

from ._summarizer import AbstractSummarizer


class ReductionSummarizer(AbstractSummarizer):
    """Source: https://github.com/adamfabish/Reduction"""

    def __call__(self, document, sentences_count):
        ratings = self._rate_sentences(document)
        return self._get_best_sentences(document.sentences, sentences_count, ratings)

    def rate_sentences(self, document):
        return dict(zip(document.sentences, self._rate_sentences(document)))

    def _rate_sentences(self, document):
        sentences = document.sentences
        sentences_words = [self._to_words_set(s) for s in sentences]
        # by position, because equal sentences share one key of a dictionary
        ratings = [0.0] * len(sentences)

        for (i, words1), (j, words2) in combinations(enumerate(sentences_words), 2):
            rank = self._rate_sentences_edge(words1, words2)
            ratings[i] += rank
            ratings[j] += rank

        return ratings

    def _to_words_set(self, sentence):
        words = map(self.normalize_word, sentence.words)
        return [self.stem_word(w) for w in words if w not in self._stop_words]

    def _rate_sentences_edge(self, words1, words2):
        rank = 0
        for w1 in words1:
            for w2 in words2:
                rank += int(w1 == w2)

        if rank == 0:
            return 0.0

        assert len(words1) > 0
        assert len(words2) > 0
        norm = math.log(len(words1)) + math.log(len(words2))
        return 0.0 if norm == 0.0 else rank / norm
