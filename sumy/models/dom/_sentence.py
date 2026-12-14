from ...utils import cached_property


class Sentence:
    __slots__ = ("_cached_property_words", "_is_heading", "_text", "_tokenizer")

    def __init__(self, text, tokenizer, is_heading=False):
        if not isinstance(text, str):
            raise TypeError(f"Sentence text has to be 'str', not '{type(text).__name__}'.")

        self._text = text.strip()
        self._tokenizer = tokenizer
        self._is_heading = bool(is_heading)

    @cached_property
    def words(self):
        return self._tokenizer.to_words(self._text)

    @property
    def is_heading(self):
        return self._is_heading

    def __eq__(self, sentence):
        if not isinstance(sentence, Sentence):
            return NotImplemented
        return self._is_heading is sentence._is_heading and self._text == sentence._text

    def __ne__(self, sentence):
        return not self.__eq__(sentence)

    def __hash__(self):
        return hash((self._is_heading, self._text))

    def __str__(self):
        return self._text

    def __repr__(self):
        return f"<{'Heading' if self._is_heading else 'Sentence'}: {self._text}>"
