class DocumentParser:
    """Abstract parser of input format into DOM."""

    def __init__(self, tokenizer):
        self._tokenizer = tokenizer

    def tokenize_sentences(self, paragraph):
        return [s for s in self._tokenizer.to_sentences(paragraph) if s.strip()]

    def tokenize_words(self, sentence):
        return self._tokenizer.to_words(sentence)
