import math

try:
    import numpy
except ImportError:
    numpy = None
from collections import Counter, defaultdict

from ._summarizer import AbstractSummarizer


class LexRankSummarizer(AbstractSummarizer):
    """
    LexRank: Graph-based Centrality as Salience in Text Summarization
    Source: http://tangra.si.umich.edu/~radev/lexrank/lexrank.pdf
    """
    threshold = 0.1
    epsilon = 1e-6
    damping = 0.85
    def __call__(self, document, sentences_count):
        self._ensure_dependencies_installed()

        sentences_words = [self._to_words_set(s) for s in document.sentences]
        if not sentences_words:
            return ()

        tf_metrics = self._compute_tf(sentences_words)
        idf_metrics = self._compute_idf(sentences_words)

        matrix = self._create_matrix(sentences_words, self.threshold, tf_metrics, idf_metrics)
        scores = self.power_method(matrix, self.epsilon)
        # rounded, so rounding errors do not reorder sentences with equal scores
        ratings = dict(zip(document.sentences, numpy.round(scores / scores.max(), 9)))

        return self._get_best_sentences(document.sentences, sentences_count, ratings)

    @staticmethod
    def _ensure_dependencies_installed():
        if numpy is None:
            raise ValueError("LexRank summarizer requires NumPy. Please, install it by command 'pip install numpy'.")

    def _to_words_set(self, sentence):
        words = map(self.normalize_word, sentence.words)
        return [self.stem_word(w) for w in words if w not in self._stop_words]

    def _compute_tf(self, sentences):
        tf_values = map(Counter, sentences)

        tf_metrics = []
        for sentence in tf_values:
            metrics = {}
            max_tf = self._find_tf_max(sentence)

            for term, tf in sentence.items():
                metrics[term] = tf / max_tf

            tf_metrics.append(metrics)

        return tf_metrics

    @staticmethod
    def _find_tf_max(terms):
        return max(terms.values()) if terms else 1

    @staticmethod
    def _compute_idf(sentences):
        sentences_count = len(sentences)
        # each sentence counts once per term, however often the term repeats in it
        document_frequencies = Counter(term for sentence in sentences for term in dict.fromkeys(sentence))

        return {term: math.log(sentences_count / n_j) for term, n_j in document_frequencies.items()}

    def _create_matrix(self, sentences, threshold, tf_metrics, idf_metrics):
        """
        Creates matrix of shape |sentences|×|sentences|.
        """
        # list the sentences of every term with the term's TF-IDF weight scaled to a unit length sentence,
        # skipping zero weights, so a sentence without weighted words keeps similarity 0 to every sentence
        sentences_of_term = defaultdict(lambda: ([], []))
        for row, tf in enumerate(tf_metrics):
            weights = {term: value * idf_metrics[term] for term, value in tf.items() if idf_metrics[term]}
            norm = math.sqrt(sum(weight * weight for weight in weights.values()))
            for term, weight in weights.items():
                rows, term_weights = sentences_of_term[term]
                rows.append(row)
                term_weights.append(weight / norm)

        # the cosine similarity of two sentences is the sum over their shared terms,
        # so every term adds to the pairs of its own sentences only, in blocks of rows no bigger
        # than one matrix row, so a term in almost every sentence does not need a second matrix
        matrix = numpy.zeros((len(sentences), len(sentences)))
        for rows, term_weights in sentences_of_term.values():
            rows, term_weights = numpy.array(rows), numpy.array(term_weights)
            block_size = max(1, len(sentences) // len(rows))
            for start in range(0, len(rows), block_size):
                block = slice(start, start + block_size)
                matrix[numpy.ix_(rows[block], rows)] += numpy.outer(term_weights[block], term_weights)

        # threshold and normalize in place, so only one |sentences|×|sentences| matrix is ever allocated
        numpy.greater(matrix, threshold, out=matrix)
        degrees = matrix.sum(axis=1)
        empty = degrees == 0
        degrees[empty] = 1
        matrix /= degrees[:, numpy.newaxis]
        # equations 8 and 9 of the paper with d = 1 - damping, in place for the same reason
        matrix *= self.damping
        matrix += (1 - self.damping) / len(sentences)
        # a sentence without weighted words has no similar sentence, so it links to every sentence
        matrix[empty] = 1 / len(sentences)

        return matrix

    @staticmethod
    def power_method(matrix, epsilon):
        transposed_matrix = matrix.T
        sentences_count = len(matrix)
        p_vector = numpy.array([1.0 / sentences_count] * sentences_count)
        lambda_val = 1.0

        while lambda_val > epsilon:
            next_p = numpy.dot(transposed_matrix, p_vector)
            norm = numpy.linalg.norm(next_p)
            if norm == 0:
                # all similarities are 0, e.g. every word is in every sentence so its IDF is 0
                return p_vector
            next_p /= norm
            lambda_val = numpy.linalg.norm(numpy.subtract(next_p, p_vector))
            p_vector = next_p

        return p_vector
