from docopt import docopt

from sumy.evaluation.__main__ import __doc__ as main_doc
from sumy.evaluation.__main__ import handle_arguments


def test_handle_plaintext_file_in_utf8(tmp_path):
    document = tmp_path / "document.txt"
    document.write_bytes("Čerešne sú zrelé. Jahody ešte nie.".encode())
    reference = tmp_path / "reference.txt"
    reference.write_bytes("Čerešne sú zrelé.".encode())
    args = docopt(main_doc, ["luhn", str(reference), f"--file={document}", "--format=plaintext"])

    _, document, _, _ = handle_arguments(args)

    assert tuple(map(str, document.sentences)) == ("Čerešne sú zrelé.", "Jahody ešte nie.")


def test_handle_plaintext_url(monkeypatch, tmp_path):
    monkeypatch.setattr("sumy.evaluation.__main__.fetch_url", lambda url: b"Cherries are ripe. Strawberries are not.")
    reference = tmp_path / "reference.txt"
    reference.write_bytes(b"Cherries are ripe.")
    args = docopt(main_doc, ["luhn", str(reference), "--url=https://example.com/document.txt", "--format=plaintext"])

    _, document, _, _ = handle_arguments(args)

    assert tuple(map(str, document.sentences)) == ("Cherries are ripe.", "Strawberries are not.")
