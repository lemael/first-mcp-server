"""Outils Buchung : appellent l'API REST du projet buchhaltung-fuer-alle
(Django REST Framework).

Contrat du backend :
- GET  /api/kategorien/  -> [{"id", "name"}]
- GET  /api/buchungen/   -> [{"id", "beschreibung", "betrag", "typ", "kategorie", "datum"}]
                            (aucun filtre côté backend : on filtre ici)
- POST /api/buchungen/   <- {"beschreibung", "betrag", "typ", "kategorie" (nom), "datum"}
Les chemins doivent finir par "/" (sinon Django répond 301).
Convention du frontend : une "Ausgabe" est enregistrée avec un betrag négatif.
"""

import json
from datetime import datetime

from app.services.mcp.errors import ToolExecutionError
from app.services.mcp.tools.buchung_api import backend_request

TYPEN = ["Einnahme", "Ausgabe"]

TOOLS = [
    {
        "name": "list_kategorien",
        "title": "List Categories",
        "description": "List all booking categories (id and name). "
                       "Use it to find a valid category name before add_buchung.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False
        },
        "annotations": {
            "readOnlyHint": True,
            "openWorldHint": True
        }
    },
    {
        "name": "list_buchungen",
        "title": "List Bookings",
        "description": "List bookings (newest first), optionally filtered by category, "
                       "type and date range. Expenses (Ausgabe) have a negative betrag.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "kategorie": {
                    "type": "string",
                    "description": "Category name, e.g. Software (see list_kategorien)"
                },
                "typ": {
                    "type": "string",
                    "enum": TYPEN,
                    "description": "Einnahme (income) or Ausgabe (expense)"
                },
                "von": {"type": "string", "description": "From date (inclusive), YYYY-MM-DD"},
                "bis": {"type": "string", "description": "To date (inclusive), YYYY-MM-DD"}
            },
            "additionalProperties": False
        },
        "annotations": {
            "readOnlyHint": True,
            "openWorldHint": True
        }
    },
    {
        "name": "add_buchung",
        "title": "Add Booking",
        "description": "Create a new booking (income or expense). "
                       "Call list_kategorien first to get a valid category name. "
                       "Always give betrag as a positive amount: the sign is set from typ.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "beschreibung": {
                    "type": "string",
                    "description": "Short description, max 255 characters, e.g. Laptop"
                },
                "betrag": {
                    "type": "number",
                    "description": "Positive amount in euros, max 2 decimals, e.g. 49.90"
                },
                "typ": {
                    "type": "string",
                    "enum": TYPEN,
                    "description": "Einnahme (income) or Ausgabe (expense)"
                },
                "kategorie": {
                    "type": "string",
                    "description": "Existing category name (see list_kategorien)"
                },
                "datum": {"type": "string", "description": "Booking date, YYYY-MM-DD"}
            },
            "required": ["beschreibung", "betrag", "typ", "kategorie", "datum"],
            "additionalProperties": False
        },
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True
        }
    },
]


def _check_date(field: str, value: str):
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ToolExecutionError(f"Argument '{field}' must use the format YYYY-MM-DD")


def _tool_list_kategorien(arguments: dict) -> dict:
    kategorien = backend_request("GET", "/api/kategorien/")
    return {"text": json.dumps(kategorien, ensure_ascii=False)}


def _tool_list_buchungen(arguments: dict) -> dict:
    for field in ("von", "bis"):
        if field in arguments:
            _check_date(field, arguments[field])

    buchungen = backend_request("GET", "/api/buchungen/")

    # Le backend ne filtre pas : on applique les filtres ici.
    kategorie = arguments.get("kategorie")
    if kategorie:
        buchungen = [b for b in buchungen
                     if str(b.get("kategorie", "")).casefold() == kategorie.casefold()]
    if "typ" in arguments:
        buchungen = [b for b in buchungen if b.get("typ") == arguments["typ"]]
    # Dates au format ISO (YYYY-MM-DD) : la comparaison de chaînes suffit.
    if "von" in arguments:
        buchungen = [b for b in buchungen if b.get("datum", "") >= arguments["von"]]
    if "bis" in arguments:
        buchungen = [b for b in buchungen if b.get("datum", "") <= arguments["bis"]]

    return {"text": json.dumps(buchungen, ensure_ascii=False)}


def _tool_add_buchung(arguments: dict) -> dict:
    beschreibung = arguments["beschreibung"].strip()
    if not beschreibung or len(beschreibung) > 255:
        raise ToolExecutionError("Argument 'beschreibung' must be 1 to 255 characters")

    betrag = arguments["betrag"]
    if betrag <= 0:
        raise ToolExecutionError("Argument 'betrag' must be a positive amount (the sign comes from 'typ')")

    _check_date("datum", arguments["datum"])

    # Même convention que le frontend (NeueBuchungView.vue) : Ausgabe en négatif.
    signed_betrag = -abs(betrag) if arguments["typ"] == "Ausgabe" else abs(betrag)

    payload = {
        "beschreibung": beschreibung,
        "betrag": f"{signed_betrag:.2f}",
        "typ": arguments["typ"],
        "kategorie": arguments["kategorie"],
        "datum": arguments["datum"],
    }

    buchung = backend_request("POST", "/api/buchungen/", json=payload)
    return {"text": "Booking created: " + json.dumps(buchung, ensure_ascii=False)}


IMPLEMENTATIONS = {
    "list_kategorien": _tool_list_kategorien,
    "list_buchungen": _tool_list_buchungen,
    "add_buchung": _tool_add_buchung,
}
