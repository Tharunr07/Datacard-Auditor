"""The one-command website: pages and API at one address, closed to other sites."""

from __future__ import annotations

import http.client
import json
import re
import threading
from pathlib import Path

import pytest

from datacard_auditor import web

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def site(tmp_path, monkeypatch):
    for name in ("DATACARD_LLM_API_KEY", "DATACARD_LLM_MODEL", "DATACARD_LLM_API_KEY_ENV"):
        monkeypatch.delenv(name, raising=False)
    httpd = web.start(0, runs_base=tmp_path / "runs", uploads_base=tmp_path / "uploads")
    thread = threading.Thread(target=httpd.serve_forever, args=(0.02,), daemon=True)
    thread.start()
    yield httpd.server_address[1]
    httpd.shutdown()
    httpd.server_close()
    thread.join(timeout=5)


def call(port, method, path, body=None, **headers):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    conn.request(method, path, body=body, headers=headers)
    response = conn.getresponse()
    data = response.read()
    conn.close()
    return response, data


def test_pages_say_the_api_is_here_and_files_are_served(site) -> None:
    for path in ("/", "/upload.html", "/upload.html?audit=x"):
        response, data = call(site, "GET", path)
        assert response.status == 200 and web.MARK in data
    response, data = call(site, "GET", "/data/register.json")
    assert response.status == 200 and json.loads(data)["total"] == 258
    app = (ROOT / "frontend/assets/app.js").read_text(encoding="utf-8")
    assert re.search(rb'name="([^"]+)"', web.MARK)[1].decode() in app


@pytest.mark.parametrize(
    "path",
    [
        "/../README.md",
        "/%2e%2e/README.md",
        "/..%5cREADME.md",
        "/C:/Windows/win.ini",
        "/tools/build_data.py",
        "/assets",
        "/none.html",
        "/%00",
    ],
)
def test_nothing_outside_the_website_is_served(site, path) -> None:
    assert call(site, "GET", path)[0].status == 404


def test_api_answers_and_says_whether_a_key_is_set(site, monkeypatch) -> None:
    assert json.loads(call(site, "GET", "/api/health")[1])["model_ready"] is False
    monkeypatch.setenv("DATACARD_LLM_MODEL", "some/model")
    monkeypatch.setenv("DATACARD_LLM_API_KEY", "not-a-real-credential")
    data = call(site, "GET", "/api/health")[1]
    assert json.loads(data)["model_ready"] is True
    assert b"not-a-real-credential" not in data


def test_other_sites_cannot_use_it(site) -> None:
    here = f"http://127.0.0.1:{site}"
    assert call(site, "POST", "/api/upload-audits", "{}", Origin=here)[0].status == 400
    for origin in ("https://example.com", "null", "http://127.0.0.1:1"):
        response, _ = call(site, "POST", "/api/upload-audits", "{}", Origin=origin)
        assert response.status == 403
        assert response.getheader("Access-Control-Allow-Origin") is None
    assert call(site, "GET", "/api/health", Host="example.com")[0].status == 403


def test_a_busy_port_is_skipped() -> None:
    first = web.start(0)
    try:
        port = first.server_address[1]
        second = web.start(port, tries=20)
        try:
            assert second.server_address[1] != port
        finally:
            second.server_close()
    finally:
        first.server_close()


def test_key_is_asked_for_hidden_and_never_printed(monkeypatch, capsys) -> None:
    for name in (*web.DEFAULT_KEY_SETTINGS, "DATACARD_LLM_API_KEY", "DATACARD_LLM_API_KEY_ENV"):
        # Set first so the test's environment is put back afterwards.
        monkeypatch.setenv(name, "x")
        monkeypatch.delenv(name)
    monkeypatch.setattr(web.getpass, "getpass", lambda prompt: "")
    web.ask_key()
    assert not web.model_ready()
    monkeypatch.setattr(web.getpass, "getpass", lambda prompt: " typed-value ")
    web.ask_key()
    assert web.model_ready()
    assert "typed-value" not in capsys.readouterr().out


def test_website_works_from_a_subfolder_and_is_published_only_by_hand() -> None:
    for file in [*(ROOT / "frontend").glob("*.html"), *(ROOT / "frontend/assets").glob("*.js")]:
        text = file.read_text(encoding="utf-8")
        assert not re.search(r"""(href|src)=["']/|fetch\(["']/""", text), file.name
    workflow = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
    triggers = workflow.split("\non:\n")[1].split("\n\n")[0]
    assert triggers.strip() == "workflow_dispatch:"
