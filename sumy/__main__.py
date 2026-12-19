"""
Sumy - automatic text summarizer.

Usage:
    sumy (luhn | edmundson | lsa | text-rank | lex-rank | sum-basic | kl) [--length=<length>] [--language=<lang>] [--stopwords=<file_path>] [--bonus-words=<file_path>] [--stigma-words=<file_path>] [--format=<format>]
    sumy (luhn | edmundson | lsa | text-rank | lex-rank | sum-basic | kl) [--length=<length>] [--language=<lang>] [--stopwords=<file_path>] [--bonus-words=<file_path>] [--stigma-words=<file_path>] [--format=<format>] --url=<url>
    sumy (luhn | edmundson | lsa | text-rank | lex-rank | sum-basic | kl) [--length=<length>] [--language=<lang>] [--stopwords=<file_path>] [--bonus-words=<file_path>] [--stigma-words=<file_path>] [--format=<format>] --file=<file_path>
    sumy (luhn | edmundson | lsa | text-rank | lex-rank | sum-basic | kl) [--length=<length>] [--language=<lang>] [--stopwords=<file_path>] [--bonus-words=<file_path>] [--stigma-words=<file_path>] [--format=<format>] --text=<text>
    sumy --version
    sumy --help

Options:
    --length=<length>        Length of summarized text. It may be count of sentences
                             or percentage of input text. [default: 20%]
    --language=<lang>        Natural language of summarized text. [default: english]
    --stopwords=<file_path>  Path to a file containing a list of stopwords. One word per line in UTF-8 encoding.
                             If it's not provided default list of stop-words is used according to chosen language.
    --bonus-words=<file_path>  Path to a file with bonus words for the cue method of Edmundson. Same format as
                             stop-words. If it's not provided the words are taken from headings, and from emphasis in HTML.
    --stigma-words=<file_path>  Path to a file with stigma words for the cue method of Edmundson. Same format as
                             stop-words. If it's not provided the words are taken from links or struck text in HTML.
    --format=<format>        Format of input document. Possible values: html, plaintext
    --url=<url>              URL address of the web page to summarize.
    --file=<file_path>       Path to the text file to summarize.
    --text=<text>            Raw text to summarize
    --version                Displays current application version.
    --help                   Displays this text.

"""


import sys

from . import __version__
from .nlp.stemmers import Stemmer
from .nlp.tokenizers import Tokenizer
from .parsers.html import HtmlParser
from .parsers.plaintext import PlaintextParser
from .summarizers.edmundson import EdmundsonSummarizer
from .summarizers.kl import KLSummarizer
from .summarizers.lex_rank import LexRankSummarizer
from .summarizers.lsa import LsaSummarizer
from .summarizers.luhn import LuhnSummarizer
from .summarizers.random import RandomSummarizer
from .summarizers.sum_basic import SumBasicSummarizer
from .summarizers.text_rank import TextRankSummarizer
from .utils import ItemsCount, fetch_url, get_stop_words, read_stop_words

PARSERS = {
    "html": HtmlParser,
    "plaintext": PlaintextParser,
}

AVAILABLE_METHODS = {
    "luhn": LuhnSummarizer,
    "edmundson": EdmundsonSummarizer,
    "lsa": LsaSummarizer,
    "text-rank": TextRankSummarizer,
    "lex-rank": LexRankSummarizer,
    "sum-basic": SumBasicSummarizer,
    "kl": KLSummarizer,
}


def main(args=None):
    # Imported here: the browser demo uses this module's summarizers, and a browser does not
    # install docopt-ng.
    from docopt import docopt

    args = docopt(__doc__, args, version=__version__)
    summarizer, parser, items_count = handle_arguments(args)

    for sentence in summarizer(parser.document, items_count):
        print(sentence)

    return 0


def handle_arguments(args, default_input_stream=sys.stdin, available_methods=AVAILABLE_METHODS):
    document_format = args['--format']
    if document_format is not None and document_format not in PARSERS:
        raise ValueError("Unsupported format of input document. Possible values are: {}. Given: {}.".format(
            ", ".join(PARSERS.keys()),
            document_format,
        ))

    if args["--url"] is not None:
        parser = PARSERS[document_format or "html"]
        document_content = fetch_url(args["--url"])
    elif args["--file"] is not None:
        parser = PARSERS[document_format or "plaintext"]
        with open(args["--file"], "rb") as file:
            document_content = file.read()
    elif args["--text"] is not None:
        parser = PARSERS[document_format or "plaintext"]
        document_content = args["--text"]
    else:
        parser = PARSERS[document_format or "plaintext"]
        document_content = default_input_stream.read()

    items_count = ItemsCount(args["--length"])

    language = args["--language"]
    summarizer_class = next(cls for name, cls in available_methods.items() if args[name])
    if summarizer_class is not EdmundsonSummarizer and (args["--bonus-words"] or args["--stigma-words"]):
        raise ValueError("--bonus-words and --stigma-words are only for edmundson.")
    if args["--stopwords"]:
        stop_words = read_stop_words(args["--stopwords"])
    elif summarizer_class is RandomSummarizer:
        stop_words = ()  # it ignores them, so it works for languages without a stop-word list
    else:
        stop_words = get_stop_words(language)

    parser = parser(document_content, Tokenizer(language))
    stemmer = Stemmer(language)

    summarizer =build_summarizer(summarizer_class, stop_words, stemmer, parser)
    if summarizer_class is EdmundsonSummarizer and args["--bonus-words"]:
        summarizer.bonus_words = read_stop_words(args["--bonus-words"])
    if summarizer_class is EdmundsonSummarizer and args["--stigma-words"]:
        summarizer.stigma_words = read_stop_words(args["--stigma-words"])
    if summarizer_class is EdmundsonSummarizer and not (summarizer.bonus_words or summarizer.stigma_words):
        raise ValueError("The document has no bonus or stigma words for the cue method of Edmundson. "
            "Please give them with --bonus-words or --stigma-words.")

    return summarizer, parser, items_count


def build_summarizer(summarizer_class, stop_words, stemmer, parser):
    summarizer = summarizer_class(stemmer)
    if summarizer_class is EdmundsonSummarizer:
        summarizer.null_words = stop_words
        summarizer.bonus_words = parser.significant_words
        summarizer.stigma_words = parser.stigma_words
    else:
        summarizer.stop_words = stop_words
    return summarizer


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        sys.exit(1)
    except Exception as e:  # noqa: BLE001 -- top-level CLI handler must catch everything
        print(e)
        sys.exit(1)
