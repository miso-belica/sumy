"""
Tests for running sumy where some of its dependencies are unavailable.

Pyodide/PyEmscripten cannot install every dependency sumy declares -- ``breadability`` pulls
in ``docopt``, which has no wheel on PyPI at all -- and ``requests`` is left out there because
summarizing text does not need it. So the imports below have to survive those modules being
missing.

Setting a module to ``None`` in ``sys.modules`` is what makes ``import`` of it fail; dropping
sumy's own module forces it to be imported again under that condition. ``monkeypatch`` puts
both back afterwards.
"""

import sys
import types
from importlib import import_module

import pytest


def reimport_without(monkeypatch, module, missing):
    """Import ``module`` from scratch, with ``missing`` unimportable."""
    # Its submodules too: `from breadability.readable import ...` is satisfied straight from
    # sys.modules when another test already imported it, without consulting the parent.
    for name in [missing, *(name for name in sys.modules if name.startswith(missing + "."))]:
        monkeypatch.setitem(sys.modules, name, None)

    # Importing a submodule also rebinds it as an attribute of its package, which sys.modules
    # alone does not undo -- `sumy.parsers.html` would keep pointing at this second copy of
    # the module, with its own classes, for the rest of the session.
    parent, _, attribute = module.rpartition(".")
    package = sys.modules.get(parent)
    if package is not None and hasattr(package, attribute):
        monkeypatch.setattr(package, attribute, getattr(package, attribute))

    monkeypatch.delitem(sys.modules, module, raising=False)

    return import_module(module)


def test_utils_import_without_requests(monkeypatch):
    utils = reimport_without(monkeypatch, "sumy.utils", missing="requests")

    assert utils.normalize_language("en") == "english"


def test_fetch_url_without_requests_explains_what_to_install(monkeypatch):
    utils = reimport_without(monkeypatch, "sumy.utils", missing="requests")

    with pytest.raises(ValueError, match="pip install requests"):
        utils.fetch_url("https://example.com/")


def test_html_parser_import_without_breadability(monkeypatch):
    html = reimport_without(monkeypatch, "sumy.parsers.html", missing="breadability")

    with pytest.raises(ValueError, match="pip install breadability"):
        html.HtmlParser("<p>Hello.</p>", url=None, tokenizer=None)


def test_html_parser_names_the_dependency_that_actually_failed(monkeypatch):
    """breadability itself needs lxml, and "install breadability" is no help then."""
    # breadability has to be imported again for the missing lxml to bite; an earlier test in
    # the session may have left it in sys.modules, already holding its lxml import.
    for name in [name for name in sys.modules if name.startswith("breadability")]:
        monkeypatch.delitem(sys.modules, name)

    html = reimport_without(monkeypatch, "sumy.parsers.html", missing="lxml")

    with pytest.raises(ValueError, match="lxml"):
        html.HtmlParser("<p>Hello.</p>", url=None, tokenizer=None)


def test_command_line_summarizers_import_without_docopt(monkeypatch):
    """The browser demo builds its summarizers the way the command line does."""
    main = reimport_without(monkeypatch, "sumy.__main__", missing="docopt")

    assert "lsa" in main.AVAILABLE_METHODS


class FakeResponse:
    """The part of a ``requests`` response that fetch_url uses."""

    content = b"<html>Downloaded in a tab.</html>"

    def raise_for_status(self):
        pass

    def close(self):
        pass


def test_fetch_url_uses_requests_in_the_browser_too(monkeypatch):
    """urllib3 sends requests' downloads through the browser's own XMLHttpRequest there."""
    requested = []
    fake_requests = types.SimpleNamespace(get=lambda url, **kwargs: requested.append(url) or FakeResponse())
    monkeypatch.setitem(sys.modules, "requests", fake_requests)
    monkeypatch.setattr(sys, "platform", "emscripten")

    from sumy.utils import fetch_url

    assert fetch_url("https://example.com/") == b"<html>Downloaded in a tab.</html>"
    assert requested == ["https://example.com/"]
