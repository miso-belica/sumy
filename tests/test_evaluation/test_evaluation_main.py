import pytest
from docopt import docopt

from sumy.evaluation.__main__ import __doc__ as main_doc
from sumy.evaluation.__main__ import handle_arguments, main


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


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_handle_reference_summary_in_utf8(tmp_path, encoding):
    reference = tmp_path / "reference.txt"
    reference.write_text("Čerešne sú zrelé.", encoding=encoding)
    args = docopt(main_doc, ["luhn", str(reference), "--text=Čerešne sú zrelé."])

    _, _, _, reference_summary = handle_arguments(args)

    assert reference_summary == "Čerešne sú zrelé."


def test_main_scores_reference_with_byte_order_mark_like_without(tmp_path, capsys):
    document = tmp_path / "document.txt"
    document.write_text(
        "The cat sat on the mat. Dogs bark at night. Birds sing in the morning. Fish swim in the sea.",
        encoding="utf-8",
    )
    reference_text = "The cat sat on the mat. Dogs bark at night."
    reference = tmp_path / "reference.txt"

    reference.write_text(reference_text, encoding="utf-8")
    main(["luhn", str(reference), f"--file={document}", "--length=2"])
    expected = capsys.readouterr().out

    reference.write_text(reference_text, encoding="utf-8-sig")
    main(["luhn", str(reference), f"--file={document}", "--length=2"])
    actual = capsys.readouterr().out

    assert actual == expected
    assert "Precision: 1.000000" in actual
