# MCP Server – FastAPI-Implementierung

Ein MCP-Server (Model Context Protocol), implementiert mit FastAPI und OAuth2-Authentifizierung.

## Funktionen

- 🔐 OAuth2-Authentifizierung über Bearer Tokens
- 🚀 Vollständige MCP-Endpunkte (Discover, Initialize, Tools, Resources, Prompts)
- 📡 Validierung von Tokens über einen externen Introspection-Dienst
- 🛠️ Entwicklungsmodus zum Testen ohne OAuth2
- 🌐 CORS-Konfiguration für MCP Inspector
- 📒 Buchungs-Tools, die die REST-API des Projekts *buchhaltung-fuer-alle* aufrufen

## Verfügbare Tools

### Demo-Tools

1. **get_current_time** – Ruft das aktuelle Datum und die Uhrzeit für eine IANA-Zeitzone ab.
2. **add_numbers** – Addiert zwei Zahlen.
3. **echo** – Gibt eine Nachricht unverändert zurück.
4. **concat_strings** – Verbindet mehrere Zeichenketten mit einem optionalen Trennzeichen.

### Buchungs-Tools

Diese Tools leiten die Anfragen an das Django-Backend von *buchhaltung-fuer-alle* weiter
(Variable `BUCHUNG_API_URL`). Die Geschäftsregeln bleiben im Backend.

5. **list_kategorien** – Listet alle Kategorien (`id`, `name`) auf.
6. **list_buchungen** – Listet die Buchungen auf, optional gefiltert nach `kategorie`,
   `typ` (`Einnahme`/`Ausgabe`) und Zeitraum (`von`, `bis`, Format `YYYY-MM-DD`).
7. **add_buchung** – Legt eine Buchung an (`beschreibung`, `betrag`, `typ`, `kategorie`, `datum`).
   Der Betrag wird immer positiv übergeben; eine `Ausgabe` wird – wie im Frontend – negativ gespeichert.

## Lokale Installation

```bash
# Repository klonen
git clone https://github.com/lemael/first-mcp-server.git
cd first-mcp-server

# Virtuelle Umgebung erstellen
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# oder
.venv\Scripts\activate  # Windows

# Abhängigkeiten installieren
pip install -r requirements.txt

# Umgebungsvariablen konfigurieren
cp .env.example .env
# .env mit den eigenen Parametern bearbeiten
```

## Lokalen Server starten

```bash
uvicorn app.main:app --reload
```

Der Server wird unter `http://localhost:8000` gestartet.

- 📚 Swagger-Dokumentation: http://localhost:8000/docs
- 🔌 MCP-Endpunkt: http://localhost:8000/api/mcp

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

Die Tests laufen ohne Netzwerk: das Buchungs-Backend wird simuliert.
Sie werden bei jedem Push und Pull Request automatisch über GitHub Actions ausgeführt.

## Konfiguration

### Umgebungsvariablen

| Variable | Beschreibung | Beispiel |
|----------|--------------|----------|
| `TOKEN_INTROSPECTION_URL` | URL des OAuth2-Introspection-Dienstes | `https://oauth.example.com/introspect` |
| `INTROSPECTION_TOKEN` | Token zur Authentifizierung beim Introspection-Dienst | `your_token_here` |
| `DEV_MODE` | Aktiviert den Entwicklungsmodus (umgeht die OAuth2-Validierung) | `true` oder `false` |
| `BUCHUNG_API_URL` | Basis-URL des Backends *buchhaltung-fuer-alle*, **ohne** `/api` | `https://backend-production-e186.up.railway.app` |

### Entwicklungsmodus

Mit `DEV_MODE=true` in der `.env`-Datei akzeptiert der Server jedes übermittelte Bearer Token,
ohne dessen Gültigkeit zu überprüfen. **In Produktion immer `DEV_MODE=false` setzen.**

```bash
DEV_MODE=true
```

### Sicherheit des Buchungs-Backends

Das Django-Backend hat derzeit weder Authentifizierung noch Berechtigungen: jeder, der die URL kennt,
kann Buchungen lesen, anlegen, ändern oder löschen. Das Senden eines Tokens an das Backend ist in
`app/services/mcp/tools/buchung_api.py` deshalb vorerst auskommentiert. Sobald Django
`TokenAuthentication` + `IsAuthenticated` verwendet, dort wieder aktivieren und `BUCHUNG_API_TOKEN` setzen.

## Deployment

### Railway

```bash
# 1. Code auf GitHub pushen
git push origin main

# 2. Ein neues Projekt auf Railway erstellen
# 3. Das GitHub-Repository verbinden
# 4. Umgebungsvariablen in Railway konfigurieren
# 5. Deployment starten!
```

Railway verwendet die `Procfile`, um den Startbefehl der Anwendung zu ermitteln.

## Projektstruktur

```
app/
├── main.py                     # FastAPI-Anwendung
├── routes/
│   └── api.py                  # API-Routen
├── controllers/
│   └── mcp_controller.py       # MCP-Controller
├── services/
│   ├── auth_service.py         # OAuth2-Validierung
│   └── mcp/                    # MCP-Geschäftslogik
│       ├── server.py           # server/discover, initialize
│       ├── errors.py           # Gemeinsame Exceptions
│       ├── pagination.py       # Cursor für die */list-Methoden
│       ├── resources.py        # resources/list, resources/read
│       ├── prompts.py          # prompts/list
│       └── tools/
│           ├── __init__.py     # Registry: tools/list, tools/call
│           ├── validation.py   # Validierung der Argumente
│           ├── basic.py        # Demo-Tools
│           ├── buchung.py      # Buchungs-Tools
│           └── buchung_api.py  # HTTP-Client für das Buchungs-Backend
└── security/
    ├── oauth2.py               # OAuth2-Schema
    └── token.py                # Token-Verwaltung
tests/                          # pytest-Tests
```

### Neue Tools hinzufügen

Ein Modul in `app/services/mcp/tools/` mit einer Liste `TOOLS` und einem Dictionary
`IMPLEMENTATIONS` anlegen und es in `TOOL_MODULES` in `tools/__init__.py` eintragen.
