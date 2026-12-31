import math
from collections import Counter, defaultdict

try:
    import numpy
except ImportError:
    numpy = None

from ._summarizer import AbstractSummarizer


class TextRankSummarizer(AbstractSummarizer):
    """An implementation of TextRank algorithm for summarization.

    Source: https://web.eecs.umich.edu/~mihalcea/papers/mihalcea.emnlp04.pdf
    """
    epsilon = 1e-4
    damping = 0.85
    # small number to prevent zero-division error, see https://github.com/miso-belica/sumy/issues/112
    _ZERO_DIVISION_PREVENTION = 1e-7
    def __call__(self, document, sentences_count):
        self._ensure_dependencies_installed()
        if not document.sentences:
            return ()

        ratings = self._rate_sentences(document)
        return self._get_best_sentences(document.sentences, sentences_count, ratings)

    @staticmethod
    def _ensure_dependencies_installed():
        if numpy is None:
            raise ValueError("TextRank summarizer requires NumPy. Please, install it by command 'pip install numpy'.")

    def rate_sentences(self, document):
        return dict(zip(document.sentences, self._rate_sentences(document)))

    def _rate_sentences(self, document):
        matrix = self._create_matrix(document)
        return self._power_method(matrix, self.epsilon)

    def _create_matrix(self, document):
        """Create a stochastic matrix for TextRank.

        Element at row i and column j of the matrix corresponds to the similarity of sentence i
        and j, where the similarity is computed as the number of common words between them, divided
        by their sum of logarithm of their lengths. After such matrix is created, it is turned into
        a stochastic matrix by normalizing over columns i.e. making the columns sum to one. TextRank
        uses PageRank algorithm with damping, so a damping factor is incorporated as explained in
        TextRank's paper. The resulting matrix is a stochastic matrix ready for power method.
        """
        sentences_as_words = [self._to_words_set(sent) for sent in document.sentences]
        sentences_count = len(sentences_as_words)

        weights = self._count_common_words(sentences_as_words)
        self._divide_by_log_lengths(weights, sentences_as_words)
        weights /= (weights.sum(axis=1)[:, numpy.newaxis] + self._ZERO_DIVISION_PREVENTION)

        # In the original paper, the probability of randomly moving to any of the vertices
        # is NOT divided by the number of vertices. Here we do divide it so that the power
        # method works; without this division, the stationary probability blows up. This
        # should not affect the ranking of the vertices so we can use the resulting stationary
        # probability as is without any postprocessing.
        # in place, so no other |sentences|×|sentences| matrix is allocated
        weights *= self.damping
        weights += (1.-self.damping) / sentences_count
        return weights

    @staticmethod
    def _count_common_words(sentences_as_words):
        """Count the words every two sentences share, every repeat included, into a
        |sentences|×|sentences| matrix."""
        # the common words of two sentences are the dot product of their word counts,
        # so every word adds to the pairs of its own sentences only
        sentences_of_word = defaultdict(Counter)
        for row, words in enumerate(sentences_as_words):
            for word in words:
                sentences_of_word[word][row] += 1

        # in blocks of rows no bigger than one matrix row, so a word in almost every sentence
        # does not need a second matrix
        sentences_count = len(sentences_as_words)
        common_words = numpy.zeros((sentences_count, sentences_count))
        for word_counts in sentences_of_word.values():
            rows, counts = numpy.array(list(word_counts.keys())), numpy.array(list(word_counts.values()), dtype=float)
            block_size = max(1, sentences_count // len(rows))
            for start in range(0, len(rows), block_size):
                block = slice(start, start + block_size)
                common_words[numpy.ix_(rows[block], rows)] += numpy.outer(counts[block], counts)

        return common_words

    @staticmethod
    def _divide_by_log_lengths(weights, sentences_as_words):
        """Divide the weight of every two sentences by the sum of the logarithms of their lengths, in place."""
        # Python's math.log, so the ratings stay bit for bit those of earlier sumy versions
        log_lengths = numpy.array([math.log(len(words)) if words else 0.0 for words in sentences_as_words])
        # row by row, so the norms never take a second |sentences|×|sentences| matrix
        for row, log_length in zip(weights, log_lengths):
            norms = log_length + log_lengths
            # two one-word sentences have norm 0 and keep their 1 common word as the rating
            numpy.divide(row, norms, out=row, where=norms != 0)

    def _to_words_set(self, sentence):
        words = map(self.normalize_word, sentence.words)
        return [self.stem_word(w) for w in words if w not in self._stop_words]

    @staticmethod
    def _power_method(matrix, epsilon):
        transposed_matrix = matrix.T
        sentences_count = len(matrix)
        p_vector = numpy.array([1.0 / sentences_count] * sentences_count)
        lambda_val = 1.0

        while lambda_val > epsilon:
            next_p = numpy.dot(transposed_matrix, p_vector)
            lambda_val = numpy.linalg.norm(numpy.subtract(next_p, p_vector))
            p_vector = next_p

        return p_vector
