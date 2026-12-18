"""Tests des outils Buchung, avec un faux backend (aucun appel réseau)."""

import json

import httpx
import pytest

from app.services.mcp import call_tool
from app.services.mcp.tools import buchung_api

KATEGORIEN = [{"id": 1, "name": "Bürobedarf"}, {"id": 2, "name": "Software"}]
BUCHUNGEN = [
    {"id": 1, "beschreibung": "Strom", "betrag": "-24.00", "typ": "Ausgabe",
     "kategorie": "Bürobedarf", "datum": "2026-08-22"},
    {"id": 2, "beschreibung": "Lohn", "betrag": "2000.00", "typ": "Einnahme",
     "kategorie": "Software", "datum": "2026-08-17"},
    {"id": 3, "beschreibung": "Miete", "betrag": "-600.00", "typ": "Ausgabe",
     "kategorie": "Bürobedarf", "datum": "2026-08-12"},
]


class FakeBackend:
    """Imite l'API Django REST de buchhaltung-fuer-alle."""

    def __init__(self):
        self.requests = []

    def __call__(self, method, url, **kwargs):
        self.requests.append({"method": method, "url": url, **kwargs})
        request = httpx.Request(method, url)
        path = url.removeprefix("https://backend.test")

        if not path.endswith("/"):
            # Comme Django : redirection vers l'URL avec "/" final.
            return httpx.Response(301, request=request, headers={"Location": url + "/"})
        if method == "GET" and path == "/api/kategorien/":
            return httpx.Response(200, request=request, json=KATEGORIEN)
        if method == "GET" and path == "/api/buchungen/":
            return httpx.Response(200, request=request, json=BUCHUNGEN)
        if method == "POST" and path == "/api/buchungen/":
            body = kwargs["json"]
            if body["kategorie"] not in [k["name"] for k in KATEGORIEN]:
                return httpx.Response(400, request=request, json={
                    "kategorie": [f"Object with name={body['kategorie']} does not exist."]
                })
            return httpx.Response(201, request=request, json={"id": 99, **body})
        return httpx.Response(404, request=request)


@pytest.fixture
def backend(monkeypatch):
    fake = FakeBackend()
    monkeypatch.setattr(buchung_api, "BUCHUNG_API_URL", "https://backend.test")
    monkeypatch.setattr(buchung_api.httpx, "request", fake)
    return fake


def run(name, arguments):
    return call_tool({"name": name, "arguments": arguments})


def payload(result):
    return json.loads(result["content"][0]["text"].removeprefix("Booking created: "))


VALID_BUCHUNG = {"beschreibung": "Laptop", "betrag": 500, "typ": "Ausgabe",
                 "kategorie": "Software", "datum": "2026-12-18"}


def test_list_kategorien(backend):
    result = run("list_kategorien", {})
    assert result["isError"] is False
    assert payload(result) == KATEGORIEN
    assert backend.requests[0]["url"] == "https://backend.test/api/kategorien/"


def test_list_buchungen_without_filter(backend):
    assert payload(run("list_buchungen", {})) == BUCHUNGEN


def test_list_buchungen_filters(backend):
    result = run("list_buchungen", {"kategorie": "bürobedarf", "typ": "Ausgabe",
                                    "von": "2026-08-15", "bis": "2026-08-31"})
    assert [b["id"] for b in payload(result)] == [1]


@pytest.mark.parametrize("arguments, message", [
    ({"typ": "Kosten"}, "must be one of: Einnahme, Ausgabe"),
    ({"von": "15.08.2026"}, "format YYYY-MM-DD"),
])
def test_list_buchungen_invalid_arguments(backend, arguments, message):
    result = run("list_buchungen", arguments)
    assert result["isError"] is True
    assert message in result["content"][0]["text"]
    assert backend.requests == []


def test_add_ausgabe_is_sent_negative(backend):
    result = run("add_buchung", VALID_BUCHUNG)
    assert result["isError"] is False
    sent = backend.requests[0]
    assert sent["method"] == "POST"
    assert sent["url"] == "https://backend.test/api/buchungen/"
    assert sent["json"]["betrag"] == "-500.00"


def test_add_einnahme_is_sent_positive(backend):
    run("add_buchung", {**VALID_BUCHUNG, "typ": "Einnahme", "betrag": 49.9})
    assert backend.requests[0]["json"]["betrag"] == "49.90"


def test_add_unknown_kategorie_returns_backend_error(backend):
    result = run("add_buchung", {**VALID_BUCHUNG, "kategorie": "Essen"})
    assert result["isError"] is True
    assert "400" in result["content"][0]["text"]
    assert "does not exist" in result["content"][0]["text"]


@pytest.mark.parametrize("change, message", [
    ({"betrag": -5}, "positive amount"),
    ({"betrag": 0}, "positive amount"),
    ({"typ": "Kosten"}, "must be one of"),
    ({"datum": "18.12.2026"}, "format YYYY-MM-DD"),
    ({"beschreibung": "   "}, "1 to 255 characters"),
    ({"beschreibung": "x" * 256}, "1 to 255 characters"),
])
def test_add_buchung_rejects_invalid_input(backend, change, message):
    result = run("add_buchung", {**VALID_BUCHUNG, **change})
    assert result["isError"] is True
    assert message in result["content"][0]["text"]
    assert backend.requests == []


def test_add_buchung_requires_beschreibung(backend):
    arguments = {k: v for k, v in VALID_BUCHUNG.items() if k != "beschreibung"}
    result = run("add_buchung", arguments)
    assert "Missing required argument: 'beschreibung'" in result["content"][0]["text"]


def test_backend_not_configured(monkeypatch):
    monkeypatch.setattr(buchung_api, "BUCHUNG_API_URL", "")
    result = run("list_kategorien", {})
    assert result["isError"] is True
    assert "BUCHUNG_API_URL" in result["content"][0]["text"]


def test_backend_unreachable(monkeypatch):
    def unreachable(method, url, **kwargs):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(buchung_api, "BUCHUNG_API_URL", "https://backend.test")
    monkeypatch.setattr(buchung_api.httpx, "request", unreachable)
    result = run("list_kategorien", {})
    assert result["isError"] is True
    assert "unreachable" in result["content"][0]["text"]
