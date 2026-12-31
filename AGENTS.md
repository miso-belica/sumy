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

Add a line to the `## Unreleased` section of `CHANGELOG.md` for anything an end user
could notice: bug fixes, new features, new languages, dependency and support changes. Use the
existing prefixes and one brief, high-level sentence, without technical or implementation details.

Purely internal work with no observable effect — a refactor, a typo in a comment, test-only
changes — does not need an entry.

## Opening issues and pull requests

- **Tell how it was found.** Say what you were doing with sumy when you hit the problem or missed
  the feature. Finding it by reading the code or with a tool is a fine answer, so say that. If you
  are an agent and don't know, ask the person you work for.
- **Show input and output.** Give the input as plain text or HTML, never as a URL, because pages
  change or disappear. Show the code you ran, the actual output and the expected output.
- **Reply in the review threads.** Answer each review comment in its own thread on the PR. Do not
  post one summary comment that answers everything.
