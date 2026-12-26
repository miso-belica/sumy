import json
import re

import pytest
from docopt import docopt

from sumy.evaluation.__main__ import AVAILABLE_EVALUATIONS, handle_arguments, main
from sumy.evaluation.__main__ import __doc__ as main_doc


def test_handle_plaintext_file_in_utf8(tmp_path):
    document = tmp_path / "document.txt"
    document.write_bytes("Čerešne sú zrelé. Jahody ešte nie.".encode())
    reference = tmp_path / "reference.txt"
    reference.write_bytes("Čerešne sú zrelé.".encode())
    args = docopt(main_doc, ["luhn", str(reference), f"--file={document}", "--format=plaintext"])

    _, document, _, _ = handle_arguments(args)

    assert tuple(map(str, document.sentences)) == ("Čerešne sú zrelé.", "Jahody ešte nie.")


def test_handle_file_without_format(tmp_path):
    document = tmp_path / "document.txt"
    document.write_bytes(b"Cherries are ripe. Strawberries are not.")
    reference = tmp_path / "reference.txt"
    reference.write_bytes(b"Cherries are ripe.")
    args = docopt(main_doc, ["luhn", str(reference), f"--file={document}"])

    _, document, _, _ = handle_arguments(args)

    assert tuple(map(str, document.sentences)) == ("Cherries are ripe.", "Strawberries are not.")


def test_handle_stop_words_file(tmp_path):
    stop_words = tmp_path / "stop_words.txt"
    stop_words.write_bytes(b"are\nnot\n")
    reference = tmp_path / "reference.txt"
    reference.write_bytes(b"Cherries are ripe.")
    args = docopt(main_doc, ["luhn", str(reference), f"--stopwords={stop_words}", "--text=Cherries are ripe."])

    summarizer, _, _, _ = handle_arguments(args)

    assert summarizer.stop_words == frozenset({"are", "not"})


def test_handle_text(tmp_path):
    reference = tmp_path / "reference.txt"
    reference.write_bytes(b"Cherries are ripe.")
    args = docopt(main_doc, ["random", str(reference), "--text=Cherries are ripe. Strawberries are not."])

    _, document, _, _ = handle_arguments(args)

    assert tuple(map(str, document.sentences)) == ("Cherries are ripe.", "Strawberries are not.")


def test_handle_random_in_language_without_stop_words(tmp_path):
    reference = tmp_path / "reference.txt"
    reference.write_bytes(b"Kersen zijn rijp.")
    args = docopt(main_doc, ["random", str(reference), "--language=dutch", "--text=Kersen zijn rijp. Aardbeien niet."])

    _, document, _, _ = handle_arguments(args)

    assert tuple(map(str, document.sentences)) == ("Kersen zijn rijp.", "Aardbeien niet.")


def test_handle_plaintext_url(monkeypatch, tmp_path):
    monkeypatch.setattr("sumy.__main__.fetch_url", lambda url: b"Cherries are ripe. Strawberries are not.")
    reference = tmp_path / "reference.txt"
    reference.write_bytes(b"Cherries are ripe.")
    args = docopt(main_doc, ["luhn", str(reference), "--url=https://example.com/document.txt", "--format=plaintext"])

    _, document, _, _ = handle_arguments(args)

    assert tuple(map(str, document.sentences)) == ("Cherries are ripe.", "Strawberries are not.")


class _SentenceSplitter:
    @staticmethod
    def tokenize(text):
        return [part for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part]


class _WordSplitter:
    @staticmethod
    def tokenize(text):
        return re.findall(r"[A-Za-z]+", text)


def _stub_tokenizers(monkeypatch):
    monkeypatch.setattr("sumy.nlp.tokenizers.Tokenizer._get_sentence_tokenizer", lambda self, language: _SentenceSplitter())
    monkeypatch.setattr("sumy.nlp.tokenizers.Tokenizer._get_word_tokenizer", lambda self, language: _WordSplitter())


def _write_eval_inputs(tmp_path):
    document = tmp_path / "document.txt"
    document.write_text(
        "Alpha beta gamma delta. Alpha beta epsilon zeta. Eta theta iota kappa. Alpha gamma theta lambda.",
        encoding="utf-8",
    )
    reference = tmp_path / "reference.txt"
    reference.write_text(
        "Alpha beta gamma delta. Alpha beta epsilon zeta. Eta theta iota kappa.",
        encoding="utf-8",
    )
    return document, reference


def test_main_default_text_output(monkeypatch, tmp_path, capsys):
    _stub_tokenizers(monkeypatch)
    document, reference = _write_eval_inputs(tmp_path)

    exit_code = main(["luhn", str(reference), f"--file={document}", "--length=2"])

    assert exit_code == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == len(AVAILABLE_EVALUATIONS)
    for line, (name, _, _) in zip(lines, AVAILABLE_EVALUATIONS):
        assert line.startswith(f"{name}: ")


def test_main_json_output(monkeypatch, tmp_path, capsys):
    _stub_tokenizers(monkeypatch)
    document, reference = _write_eval_inputs(tmp_path)

    assert main(["luhn", str(reference), f"--file={document}", "--length=2"]) == 0
    text_output = capsys.readouterr().out.splitlines()

    exit_code = main(["luhn", str(reference), f"--file={document}", "--length=2", "--output-format=json"])

    assert exit_code == 0
    parsed = json.loads(capsys.readouterr().out)
    assert list(parsed.keys()) == [name for name, _, _ in AVAILABLE_EVALUATIONS]
    assert all(isinstance(value, float) for value in parsed.values())
    for line, (name, _, _) in zip(text_output, AVAILABLE_EVALUATIONS):
        assert line == f"{name}: {parsed[name]:f}"
    assert any(value != float(f"{value:f}") for value in parsed.values())


def test_main_explicit_text_output(monkeypatch, tmp_path, capsys):
    _stub_tokenizers(monkeypatch)
    document, reference = _write_eval_inputs(tmp_path)

    assert main(["luhn", str(reference), f"--file={document}", "--length=2"]) == 0
    default_output = capsys.readouterr().out

    assert main(["luhn", str(reference), f"--file={document}", "--length=2", "--output-format=text"]) == 0
    explicit_output = capsys.readouterr().out

    assert explicit_output == default_output


def test_handle_wrong_output_format(tmp_path):
    reference = tmp_path / "reference.txt"
    reference.write_text("Cherries are ripe.", encoding="utf-8")
    args = docopt(main_doc, ["luhn", str(reference), "--text=Cherries are ripe.", "--output-format=xml"])

    with pytest.raises(ValueError, match="Unsupported output format"):
        handle_arguments(args)


def test_docopt_format_and_output_format_are_independent():
    args = docopt(main_doc, ["luhn", "reference.txt", "--file=document.html", "--format=html", "--output-format=json"])

    assert args["--format"] == "html"
    assert args["--output-format"] == "json"
