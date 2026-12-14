from io import StringIO

import pytest
from docopt import DocoptExit, docopt

from sumy.__main__ import __doc__ as main_doc
from sumy.__main__ import __version__, handle_arguments

DEFAULT_ARGS = {
    '--file': None,
    '--format': None,
    '--help': False,
    '--language': 'english',
    '--length': '20%',
    '--stopwords': None,
    '--bonus-words': None,
    '--stigma-words': None,
    '--url': None,
    '--text': None,
    '--version': False,
    'edmundson': False,
    'lex-rank': False,
    'lsa': True,
    'luhn': False,
    'text-rank': False,
    'sum-basic': False,
    'kl': False,
}


def test_ok_args():
    docopt(main_doc, ['luhn', '--url=URL', '--format=FORMAT'], version=__version__)


def test_args_none():
    with pytest.raises(DocoptExit):
        docopt(main_doc, None, version=__version__)


def test_args_just_command():
    args = docopt(main_doc, ['lsa'], version=__version__)

    assert args == DEFAULT_ARGS


def test_args_long_option_prefix():
    args = docopt(main_doc, ['lsa', '--stop=FILE'], version=__version__)

    assert args['--stopwords'] == 'FILE'


def test_args_two_commands():
    with pytest.raises(DocoptExit):
        docopt(main_doc, ['lsa', 'luhn'], version=__version__)


def test_args_url_and_file():
    with pytest.raises(DocoptExit):
        docopt(main_doc, ['lsa', '--url=URL', '--file=FILE'], version=__version__)


def test_args_url_and_text():
    with pytest.raises(DocoptExit):
        docopt(main_doc, ['lsa', '--url=URL', '--text=TEXT'], version=__version__)


def test_handle_default_arguments():
    handle_arguments(DEFAULT_ARGS, default_input_stream=StringIO("Whatever."))


def test_handle_plaintext_file_in_utf8(tmp_path):
    path = tmp_path / "document.txt"
    path.write_bytes("Čerešne sú zrelé. Jahody ešte nie.".encode())
    args = DEFAULT_ARGS.copy()
    args.update({'--file': str(path)})

    _, parser, _ = handle_arguments(args)

    assert tuple(map(str, parser.document.sentences)) == ("Čerešne sú zrelé.", "Jahody ešte nie.")


def test_handle_plaintext_url_in_utf8(monkeypatch):
    monkeypatch.setattr("sumy.__main__.fetch_url", lambda url: "Čerešne sú zrelé. Jahody ešte nie.".encode())
    args = DEFAULT_ARGS.copy()
    args.update({'--url': 'https://example.com/document.txt', '--format': 'plaintext'})

    _, parser, _ = handle_arguments(args)

    assert tuple(map(str, parser.document.sentences)) == ("Čerešne sú zrelé.", "Jahody ešte nie.")


def test_edmundson_reads_bonus_words_from_file(tmp_path):
    path = tmp_path / "bonus.txt"
    path.write_text("cat\ndog\n", encoding="utf-8")
    args = docopt(main_doc, ['edmundson', f'--bonus-words={path}', '--text=Cats sleep.'], version=__version__)

    summarizer, _, _ = handle_arguments(args)

    assert summarizer.bonus_words == frozenset(("cat", "dog"))


def test_edmundson_reads_stigma_words_from_file(tmp_path):
    path = tmp_path / "stigma.txt"
    path.write_text("bad\nworst\n", encoding="utf-8")
    args = docopt(main_doc, ['edmundson', f'--stigma-words={path}', '--text=Cats sleep.'], version=__version__)

    summarizer, _, _ = handle_arguments(args)

    assert summarizer.stigma_words == frozenset(("bad", "worst"))


def test_edmundson_without_cue_words_names_their_options():
    args = docopt(main_doc, ['edmundson', '--text=Cats sleep.'], version=__version__)

    with pytest.raises(ValueError, match="--bonus-words or --stigma-words"):
        handle_arguments(args)


def test_handle_wrong_format():
    wrong_args = DEFAULT_ARGS.copy()
    wrong_args.update({'--url': 'URL', '--format': 'text'})

    with pytest.raises(ValueError, match="Unsupported format of input document"):
        handle_arguments(wrong_args, default_input_stream=StringIO("Whatever."))


@pytest.mark.parametrize("option", ["--bonus-words", "--stigma-words"])
def test_cue_word_options_are_refused_for_other_methods(option):
    args = docopt(main_doc, ['luhn', f'{option}=words.txt', '--text=Cats sleep.'], version=__version__)

    with pytest.raises(ValueError, match="only for edmundson"):
        handle_arguments(args)
