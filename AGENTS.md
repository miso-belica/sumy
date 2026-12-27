# Setup

sumy uses [uv](https://docs.astral.sh/uv/). Install the development environment with the language
extras so the tokenizer tests can run:

```sh
$ uv sync --all-extras
$ uvx ruff check .   # CI fails on any finding; rules live in [tool.ruff] in pyproject.toml
$ uv run pytest
```

Some tests need optional dependencies (`numpy`, `jieba`, `tinysegmenter`) and NLTK data. If they
fail before you change anything, that is an environment problem, not a regression.

## Always practice red/green TDD

Every behavioral change starts with a test that fails for the right reason.

1. **RED** — write one test that expresses the behaviour you want, or that reproduces the bug
   through the public interface. Run it and read the failure. A test that passes on the first run,
   or fails with an unrelated error such as `ImportError`, proves nothing yet.
2. **GREEN** — write the smallest change that makes it pass, then run the tests again.
3. **REFACTOR** — clean up only once the tests are green. Never refactor while red.

Work in vertical slices: one test, then the code for it, then the next test. Do not write a batch
of tests up front and implement them all afterwards. Ask and wait for review and commit after every
minimal change.

## Update the CHANGELOG for every change worth mentioning

Add a line to the `## Unreleased` section of @CHANGELOG.md for anything an end user
could notice: bug fixes, new features, new languages, dependency and support changes. Follow the
existing style and prefixes.

Purely internal work with no observable effect — a refactor, a typo in a comment, test-only
changes — does not need an entry.

## Opening issues and pull requests

- **Explain the motivation.** Say why the issue or PR exists and what real-world project uses
  sumy this way. If there is no real use case behind it, say so plainly. Never invent one.
- **Show input and output.** Give the input as plain text or HTML, never as a URL, because pages
  change or disappear. Show the code you ran, the actual output and the expected output.
- **Reply in the review threads.** Answer each review comment in its own thread on the PR. Do not
  post one summary comment that answers everything.
