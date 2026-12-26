"""
Sumy - evaluation of automatic text summary.

Usage:
    sumy_eval (random | luhn | edmundson | lsa | text-rank | lex-rank | sum-basic | kl) <reference_summary> [--length=<length>] [--language=<lang>] [--stopwords=<file_path>] [--bonus-words=<file_path>] [--stigma-words=<file_path>] [--format=<format>] [--output-format=<format>]
    sumy_eval (random | luhn | edmundson | lsa | text-rank | lex-rank | sum-basic | kl) <reference_summary> [--length=<length>] [--language=<lang>] [--stopwords=<file_path>] [--bonus-words=<file_path>] [--stigma-words=<file_path>] [--format=<format>] [--output-format=<format>] --url=<url>
    sumy_eval (random | luhn | edmundson | lsa | text-rank | lex-rank | sum-basic | kl) <reference_summary> [--length=<length>] [--language=<lang>] [--stopwords=<file_path>] [--bonus-words=<file_path>] [--stigma-words=<file_path>] [--format=<format>] [--output-format=<format>] --file=<file_path>
    sumy_eval (random | luhn | edmundson | lsa | text-rank | lex-rank | sum-basic | kl) <reference_summary> [--length=<length>] [--language=<lang>] [--stopwords=<file_path>] [--bonus-words=<file_path>] [--stigma-words=<file_path>] [--format=<format>] [--output-format=<format>] --text=<text>
    sumy_eval --version
    sumy_eval --help

Options:
    <reference_summary>      Path to the file with reference summary.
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
    --output-format=<format>  Format of output. Possible values: text, json [default: text]
    --url=<url>              URL address of the web page to summarize.
    --file=<file_path>       Path to the text file to summarize.
    --text=<text>            Raw text to summarize
    --version                Displays version of application.
    --help                   Displays this text.

"""


import json
import sys
from itertools import chain

from docopt import docopt

from .. import __main__ as sumy_main
from .. import __version__
from ..models import TfDocumentModel
from ..nlp.tokenizers import Tokenizer
from ..parsers.plaintext import PlaintextParser
from ..summarizers.random import RandomSummarizer
from . import (
    cosine_similarity,
    f_score,
    precision,
    recall,
    rouge_1,
    rouge_2,
    rouge_l_sentence_level,
    rouge_l_summary_level,
    unit_overlap,
)

AVAILABLE_METHODS = {
    "random": RandomSummarizer,
    **sumy_main.AVAILABLE_METHODS,
}


def evaluate_cosine_similarity(evaluated_sentences, reference_sentences):
    evaluated_words = tuple(chain(*(s.words for s in evaluated_sentences)))
    reference_words = tuple(chain(*(s.words for s in reference_sentences)))
    evaluated_model = TfDocumentModel(evaluated_words)
    reference_model = TfDocumentModel(reference_words)

    return cosine_similarity(evaluated_model, reference_model)


def evaluate_unit_overlap(evaluated_sentences, reference_sentences):
    evaluated_words = tuple(chain(*(s.words for s in evaluated_sentences)))
    reference_words = tuple(chain(*(s.words for s in reference_sentences)))
    evaluated_model = TfDocumentModel(evaluated_words)
    reference_model = TfDocumentModel(reference_words)

    return unit_overlap(evaluated_model, reference_model)


AVAILABLE_EVALUATIONS = (
    ("Precision", False, precision),
    ("Recall", False, recall),
    ("F-score", False, f_score),
    ("Cosine similarity", False, evaluate_cosine_similarity),
    ("Cosine similarity (document)", True, evaluate_cosine_similarity),
    ("Unit overlap", False, evaluate_unit_overlap),
    ("Unit overlap (document)", True, evaluate_unit_overlap),
    ("Rouge-1", False, rouge_1),
    ("Rouge-2", False, rouge_2),
    ("Rouge-L (Sentence Level)", False, rouge_l_sentence_level),
    ("Rouge-L (Summary Level)", False, rouge_l_summary_level)
)


def format_text(results):
    return "\n".join(f"{name}: {result:f}" for name, result in results.items())


def format_json(results):
    return json.dumps(results, indent=2)


OUTPUT_FORMATS = {
    "text": format_text,
    "json": format_json,
}


def main(args=None):
    args = docopt(__doc__, args, version=__version__)
    summarizer, document, items_count, reference_summary = handle_arguments(args)

    evaluated_sentences = summarizer(document, items_count)
    reference_document = PlaintextParser.from_string(reference_summary,
        Tokenizer(args["--language"]))
    reference_sentences = reference_document.document.sentences

    results = {}
    for name, evaluate_document, evaluate in AVAILABLE_EVALUATIONS:
        target_sentences = document.sentences if evaluate_document else reference_sentences
        results[name] = evaluate(evaluated_sentences, target_sentences)

    output_format = args.get("--output-format", "text")
    if output_format is None:
        output_format = "text"
    print(OUTPUT_FORMATS[output_format](results))

    return 0


def handle_arguments(args, default_input_stream=sys.stdin):
    output_format = args.get("--output-format", "text")
    if output_format is not None and output_format not in OUTPUT_FORMATS:
        raise ValueError(
            f"Unsupported output format. Possible values are: {', '.join(OUTPUT_FORMATS)}. Given: {output_format}."
        )

    summarizer, parser, items_count = sumy_main.handle_arguments(args, default_input_stream, AVAILABLE_METHODS)

    with open(args["<reference_summary>"], "rb") as file:
        reference_summary = file.read().decode("utf-8")

    return summarizer, parser.document, items_count, reference_summary


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        sys.exit(1)
    except Exception as e:  # noqa: BLE001 -- top-level CLI handler must catch everything
        print(e)
        sys.exit(1)
