# Changelog

## Unreleased
- **FIX:** Fixed `LsaSummarizer` counting stop words that share a stem with a content word, like "actually" and "actual".
- **INCOMPATIBILITY:** `LexRankSummarizer` can pick different sentences, because it now uses the damping factor from the paper.
- **INCOMPATIBILITY:** Made `power_method` of `LexRankSummarizer` and `TextRankSummarizer` private.
- **FIX:** Fixed `f_score` raising `ValueError` when given sentence iterators.
- **FIX:** Fixed `read_stop_words` ignoring the first word of a file starting with a UTF-8 byte order mark.
- **FIX:** Fixed `ReductionSummarizer` overrating a repeated sentence by summing the ratings of its copies.
- **FIX:** Fixed `SumBasicSummarizer` over-discounting words repeated in a chosen sentence.
- **FIX:** Fixed `EdmundsonSummarizer` rating all copies of a repeated sentence by the position of the last one.

## 0.15.2 (2026-12-22)
- **FIX:** Fixed `KLSummarizer` ignoring the given `stemmer`.
- **FEATURE:** Made summarizing Greek about 4x faster (1 500 words in 0.9s instead of 3.6s by LexRank) by caching the stems.
- **FIX:** Fixed `rouge_l_summary_level` raising `RecursionError` for sentences of several hundred words, like a transcript without punctuation.
- **FIX:** Fixed the `Thai` extra installing a `pythainlp` that fails to import, like 5.0.0 or any 5.0.5+ on Python 3.8.

## 0.15.1 (2026-12-19)
- **FIX:** Fixed `Tokenizer` dropping words and summarizers missing stop words with diacritics, like vowelled Arabic or Hebrew.

## 0.15.0 (2026-12-14)
- **INCOMPATIBILITY:** Removed Python 2 compatibility layer.
- **FIX:** Fixed the IDF of `LexRankSummarizer` to `log(N / n_w)` as defined in the paper http://tangra.si.umich.edu/~radev/lexrank/lexrank.pdf, so words in all sentences but one are no longer ignored.
- **FEATURE:** Made `LexRankSummarizer` about 250x faster (2 000 sentences in 0.27s instead of 70s) by NumPy. See https://github.com/miso-belica/sumy/issues/109
- **FIX:** Fixed the warnings of `LsaSummarizer` and the Czech `Stemmer` pointing at a line inside sumy instead of the code that called them.
- **FIX:** Fixed errors for a missing optional dependency, an unknown language or missing NLTK data showing the original error as raised during their handling instead of as their `__cause__`.
- **FIX:** Fixed `TextRankSummarizer` naming `LexRankSummarizer` in its error about missing NumPy.
- **FIX:** Fixed `Sentence` raising `AssertionError` when compared with an object that is not a `Sentence`, so `x in sentences` works for any `x`.
- **FIX:** Fixed `HtmlParser.from_url` waiting forever. It now waits 3s to connect and 1 min to read.
- **FIX:** Fixed `KLSummarizer` not lowercasing its `stop_words`, so a capitalized stop word was counted as a content word, unlike in the other summarizers.
- **FIX:** Fixed `Stemmer("thai")` raising `LookupError`, so the CLI failed for Thai. Thai words are now kept as they are, like Chinese and Japanese ones.
- **FIX:** Fixed `EdmundsonSummarizer` ignoring the values of its `cue_weight`, `key_weight`, `title_weight` and `location_weight`, which only turned the methods on or off.
- **FIX:** Fixed `Tokenizer` splitting sentences after capitalized abbreviations like German `Inc.`
- **FIX:** Fixed the Ukrainian `Tokenizer` splitting sentences inside numbers and after abbreviations like `вул.`, and dropping their punctuation.
- **FIX:** Fixed the Greek `Tokenizer` splitting sentences after its extra abbreviations like `τηλ.`
- **FIX:** Fixed `KLSummarizer` and `SumBasicSummarizer` rating a repeated sentence by its last pick instead of its first.
- **FEATURE:** Made `LsaSummarizer` about 2x faster on long documents (2 000 sentences in 11s instead of 21s) by NumPy.
- **FEATURE:** Made `TextRankSummarizer` about 75x faster (2 000 sentences in 0.36s instead of 27s) by NumPy, using 3x less memory.
- **FIX:** Fixed `sumy_eval` refusing `--format` with `--url` and always parsing the page as HTML.
- **FEATURE:** Added the input options of `sumy` to `sumy_eval`: `--text`, `--stopwords`, and `--file` without `--format`.
- **INCOMPATIBILITY:** Removed the unused `sumy.utils.expand_resource_path`.
- **INCOMPATIBILITY:** Removed `LexRankSummarizer.cosine_similarity`, unused since LexRank builds its matrix with NumPy.
- **CHORE:** Dropped the direct `lxml-html-clean` dependency, which `breadability>=0.1.21` already requires.
- **FIX:** Fixed `EdmundsonSummarizer` raising `ValueError` when only bonus or only stigma words are set.
- **FIX:** Fixed `PlaintextParser` and `HtmlParser` giving Czech bonus and stigma words to `EdmundsonSummarizer` for a text in any language.
- **INCOMPATIBILITY:** Removed the Czech `DocumentParser.SIGNIFICANT_WORDS` and `DocumentParser.STIGMA_WORDS`.
- **FEATURE:** Added `--bonus-words` and `--stigma-words` to `sumy` and `sumy_eval` to give the cue method of Edmundson its words.
- **INCOMPATIBILITY:** `sumy edmundson` and `sumy_eval edmundson` now need `--bonus-words` or `--stigma-words` for plain text without headings.
- **FIX:** Fixed the location method of `EdmundsonSummarizer` not giving the only paragraph of a text, or the only sentence of a paragraph, the bonus of the last one.
- **FIX:** Fixed the key method of `EdmundsonSummarizer` counting only bonus words. It counts the frequent words that are not cue words, as in the paper, and needs no bonus words.
- **FIX:** Fixed `rouge_n` counting a repeated n-gram only once. See https://github.com/miso-belica/sumy/issues/278
- **FIX:** Fixed `PlaintextParser` dropping the first word of text starting with a UTF-8 byte order mark, as Notepad saves it.

## 0.14.0 (2026-11-22)
- **SECURITY:** Fixed quadratic time of the Japanese and Chinese sentence tokenizer on text without `！？。`, where 80 000 characters took 95s. With NLTK 3.10.3+ it raised `TimeoutError` after 5s instead. See https://github.com/miso-belica/sumy/security/advisories/GHSA-3hvc-5j3w-jxvf
- **FIX:** Fixed the Japanese and Chinese sentence tokenizer dropping sentences without a trailing `！？。`.
- **FIX:** Resolve the language codes of Greek (`el`, `ell`) and Norwegian (`nb`, `nn`) to the language names sumy uses. See https://github.com/miso-belica/sumy/issues/261
- **INCOMPATIBILITY:** `KLSummarizer` now requires `numpy`, like `LsaSummarizer` and `LexRankSummarizer` do, and raises `ValueError` without it. Install it with the new `sumy[KL]` extra.
- **FIX:** Fixed `KLSummarizer` counting capitalized stop words as content words, because the document's words were filtered before they were normalized. Same class of bug as https://github.com/miso-belica/sumy/pull/240
- **FIX:** Fixed `KLSummarizer` comparing the already summarized sentences by their raw words, so stop words and letter case of the summary skewed the divergence of every remaining candidate.
- **FEATURE:** Made `KLSummarizer` about 30x faster (400 sentences in 0.5s instead of 16s) by counting the words of each sentence and of the summary only once and comparing all candidates of a pass in one NumPy operation. Ideas taken from https://github.com/miso-belica/sumy/pull/200. Divergences can now differ in the last bits, so two candidate sentences with an equal divergence may be picked in a different order than before.
- **CHORE:** Rebuilt the Docker image with all language extras, a multi-stage `uv sync` build, and a non-root user.
- **FEATURE:** Added Python 3.15 support.
- **FIX:** Required `breadability>=0.1.21`, which no longer imports `pkg_resources`, and dropped the `setuptools` dependency and its `<82` cap. See https://github.com/miso-belica/sumy/issues/235

## 0.13.0 (2026-08-12)
- **INCOMPATIBILITY:** `cosine_similarity`, `unit_overlap`, `AbstractSummarizer.__init__`, `ItemsCount` and the ROUGE evaluation functions raise `TypeError` instead of `ValueError` for invalid argument types.
- **INCOMPATIBILITY:** `Rouge-L (Summary Level)` scores change to match the official `ROUGE-1.5.5.pl`.
- **INCOMPATIBILITY:** ROUGE-L functions raise `ValueError`, not `ZeroDivisionError`, when either input has no words.
- **INCOMPATIBILITY:** `nltk>=3.9` is now required, since 3.8.2 withdrew the `punkt` pickle over CVE-2024-39705. See https://github.com/miso-belica/sumy/issues/216
- **INCOMPATIBILITY:** Gave every dependency a lower bound, so installing sumy alongside an old release no longer silently produces a broken environment.
- **FIX:** Excluded `nltk==3.10.1`, which fails to import when the venv sits inside the working directory. See https://github.com/nltk/nltk/issues/3730
- **FIX:** Raised the `setuptools` floor to 70.0.0 (78.1.1 on Python 3.9+) to fix two advisories, GHSA-cx63-2mw6-8hw5 and GHSA-5rjg-fvgr-3xxf. Python 3.8 stays on 70.0.0 and remains exposed to the second, as 75.3.4 is its last installable setuptools.
- **FIX:** Capped `setuptools<82`, since breadability imports `pkg_resources`, which v82 removed. See https://github.com/miso-belica/sumy/issues/235
- **FIX:** Fixed `ZeroDivisionError` in `rouge_l_sentence_level` and `rouge_l_summary_level` when the summary and reference share no words. See https://github.com/miso-belica/sumy/issues/128
- **FIX:** Fixed `ZeroDivisionError` in `rouge_n` for a reference shorter than the n-gram size; it now raises `ValueError`.
- **FIX:** Fixed `Rouge-L` losing repeated reference words, which capped even a perfect summary below 1.0.
- **FIX:** Fixed `Rouge-L (Summary Level)` scoring above 1.0 for a repetitive reference; hits are now clipped to the candidate's word counts, as `ROUGE-1.5.5.pl` does.
- **FIX:** Fixed `PlaintextParser` treating an ordinary sentence in a caseless script as a heading. See https://github.com/miso-belica/sumy/issues/110 and https://github.com/miso-belica/sumy/issues/215
- **FIX:** Fixed `KeyError` in `SumBasicSummarizer` from inconsistent word processing order. See https://github.com/miso-belica/sumy/pull/240
- **CHORE:** Removed leftover Python 2 compatibility code.

## 0.12.0 (2026-02-14)
- **FEATURE:** Replace docopt with docopt-ng in https://github.com/miso-belica/sumy/pull/191
- **FEATURE:** Add Swedish stopwords in https://github.com/miso-belica/sumy/pull/195
- **FEATURE:** Add Thai language support in https://github.com/miso-belica/sumy/pull/192
- **FEATURE:** Add new Python versions in https://github.com/miso-belica/sumy/pull/212
- **FEATURE:** Migrate package metadata to pyproject.toml in https://github.com/miso-belica/sumy/pull/227
- **FEATURE:** Add Polish language support in https://github.com/miso-belica/sumy/pull/226
- **FIX** Fixed `ItemsCount` to raise `ValueError` in https://github.com/miso-belica/sumy/pull/203
- **FIX** Allow to pass language with any-case letters in https://github.com/miso-belica/sumy/pull/207
- **FIX** Add timeout to 'from_url' in https://github.com/miso-belica/sumy/pull/186
- **FIX** Fixed bug with LexRank's power iteration in https://github.com/miso-belica/sumy/pull/194

## 0.11.0 (2022-10-23)
- **FIX:** Greek stemmer bug fix in https://github.com/miso-belica/sumy/pull/175
* **FIX:** Avoid to add empty space between words and punctations. in https://github.com/miso-belica/sumy/pull/178
* **DOC:** Fix a few typos in https://github.com/miso-belica/sumy/pull/182
* **FEATURE:** Add Arabic language support in https://github.com/miso-belica/sumy/pull/181

## 0.10.0 (2022-04-21)
- **FEATURE:** Add support for Ukrainian language in https://github.com/miso-belica/sumy/pull/168
- **FEATURE:** Add support for the Greek Language in https://github.com/miso-belica/sumy/pull/169
- **FEATURE:** Return the summary size by custom callable object in https://github.com/miso-belica/sumy/pull/161
- **FIX:** Compatibility for `from collections import Sequence` for Python 3.10
- **FIX:** Fix SumBasicSummarizer with stemmer in https://github.com/miso-belica/sumy/pull/166

## 0.9.0 (2021-10-21)
- **INCOMPATIBILITY** Dropped official support for Python 2.7. It should still work if you install Python 2 compatible dependencies.
- **FEATURE:** Add basic Korean support in https://github.com/miso-belica/sumy/pull/129
- **FEATURE:** Add support for the Hebrew language in https://github.com/miso-belica/sumy/pull/151
- **FIX:** Allow words with dashes/apostrophe returned from tokenizer in https://github.com/miso-belica/sumy/pull/144
- **FIX:** Ignore empty sentences from tokenizer in https://github.com/miso-belica/sumy/pull/153
- Basic documentation in https://github.com/miso-belica/sumy/pull/133
- Speedup of the TextRank algorithm in https://github.com/miso-belica/sumy/pull/140
- Fix missing license in sdist in https://github.com/miso-belica/sumy/pull/157
- added test and call for stemmer in https://github.com/miso-belica/sumy/pull/131
- Fix simple typo: referene -> reference in https://github.com/miso-belica/sumy/pull/143
- Add codecov service to tests in https://github.com/miso-belica/sumy/pull/136
- Add gitpod config in https://github.com/miso-belica/sumy/pull/138
- Try to run Python 3.7 and 3.8 on TravisCI in https://github.com/miso-belica/sumy/pull/130
- Fix TravisCI for Python 3.4 in https://github.com/miso-belica/sumy/pull/134

## 0.8.1 (2019-05-19)
- Open files for `PlaintextParser` in UTF-8 encoding [#123](https://github.com/miso-belica/sumy/pull/123)

## 0.8.0 (2019-05-18)
- Added support for Italian language [#114](https://github.com/miso-belica/sumy/pull/114)
- Added support for ISO-639 language codes (`en`, `de`, `sk`, ...). [#106](https://github.com/miso-belica/sumy/pull/106)
- `TextRankSummarizer` uses iterative algorithm. Previous algorithm is called `ReductionSummarizer`. [#100](https://github.com/miso-belica/sumy/pull/100)

## 0.7.0 (2017-07-22)
- Added support for Chinese. [#93](https://github.com/miso-belica/sumy/pull/93)

## 0.6.0 (2017-03-05)
- Dropped support for distutils when installing sumy.
- Added support for Japanese. [#79](https://github.com/miso-belica/sumy/pull/79)
- Fixed incorrect n-grams computation for more sentences. [#84](https://github.com/miso-belica/sumy/pull/84)
- Fixed NLTK dependency for Python 3.3. NLTK 3.2 dropped support for Python 3.3 so sumy needs 3.1.

## 0.5.1 (2016-11-17)
- Fixed missing stopwords in SumBasic summarizer. [#74](https://github.com/miso-belica/sumy/pull/74)

## 0.5.0 (2016-11-12)
- Added "--text" CLI parameter to summarize text in Emacs and other tools. [#67](https://github.com/miso-belica/sumy/pull/67)
- Fixed computation of cosine similarity in LexRank summarizator. [#63](https://github.com/miso-belica/sumy/pull/63)
- Fixed resource searching in .egg packages. [#53](https://github.com/miso-belica/sumy/pull/53)

## 0.4.1 (2016-03-06)
- Added support for Portuguese and Spanish. [#49](https://github.com/miso-belica/sumy/pull/49) [#51](https://github.com/miso-belica/sumy/pull/51)
- Better error message when NLTK tokenizers are missing.

## 0.4.0 (2015-12-04)
-   Dropped support for Python 2.6 and 3.2. Only 2.7/3.3+ are officially supported now. Time to move :)
-   CLI: Better message for unknown format.
-   LexRank: fixed power method computation.
-   Added some extra abbreviations (english, german) into tokenizer for better output.
-   SumBasic: Added new summarization method - SumBasic. Thanks to [Julian Griggs](https://github.com/JulianGriggs).
-   KL: Added new summarization method - KL. Thanks to [Julian Griggs](https://github.com/JulianGriggs).
-   Added dependency [requests](http://docs.python-requests.org/en/latest/) to fix issues with downloading pages.
-   Better documentation of expected Plaintext document format.

## 0.3.0 (2014-06-07)
-   Added possibility to specify format of input document for URL & stdin. Thanks to [@Lucas-C](https://github.com/Lucas-C).
-   Added possibility to specify custom file with stop-words in CLI. Thanks to [@Lucas-C](https://github.com/Lucas-C).
-   Added support for French language (added stopwords & stemmer). Thanks to [@Lucas-C](https://github.com/Lucas-C).
-   Function `sumy.utils.get_stop_words` raises `LookupError` instead of `ValueError` for unknown language.
-   Exception `LookupError` is raised for unknown language of stemmer instead of falling silently to `null_stemmer`.

## 0.2.1 (2014-01-23)
-   Fixed installation of my own readability fork. Added `breadability` to the dependencies instead of it [#8](https://github.com/miso-belica/sumy/issues/8).
    Thanks to [@pratikpoddar](https://github.com/pratikpoddar).

## 0.2.0 (2014-01-18)
-   Removed dependency on SciPy [#7](https://github.com/miso-belica/sumy/pull/7). Use `numpy.linalg.svd` implementation.
    Thanks to [Shantanu](https://github.com/baali).

## 0.1.0 (2013-10-20)
-   First public release.
