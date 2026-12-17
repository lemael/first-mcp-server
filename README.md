MCP Server -- FastAPI-Implementierung
Ein MCP-Server (Model Context Protocol), implementiert mit FastAPI und

OAuth2-Authentifizierung.
Funktionen
·	🔐 OAuth2-Authentifizierung über Bearer Tokens
·	🚀 Vollständige MCP-Endpunkte (Discover, Initialize, Tools,

Resources, Prompts)
·	📡 Validierung von Tokens über einen externen Introspection-Dienst
·	🛠️ Entwicklungsmodus zum Testen ohne OAuth2
·	🌐 CORS-Konfiguration für MCP Inspector
Verfügbare Tools
1.	get_current_time -- Ruft das aktuelle Datum und die Uhrzeit für

eine IANA-Zeitzone ab.
2.	add_numbers -- Addiert zwei Zahlen.
3.	echo -- Gibt eine Nachricht unverändert zurück.
4.	concat_strings -- Verbindet mehrere Zeichenketten mit einem

optionalen Trennzeichen.
Lokale Installation
# Repository klonen
git clone https://github.com/ton-user/mcp-server-test.git
cd mcp-server-test

# Virtuelle Umgebung erstellen
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# oder
.venv\\Scripts\\activate  # Windows

# Abhängigkeiten installieren
pip install -r requirements.txt

# Umgebungsvariablen konfigurieren
cp .env.example .env
# .env mit den eigenen Parametern bearbeiten

Lokalen Server starten
uvicorn app.main:app --reload

Der Server wird unter http://localhost:8000 gestartet.
·	📚 Swagger-Dokumentation: http://localhost:8000/docs
·	🔌 MCP-Endpunkt: http://localhost:8000/api/mcp
Konfiguration
Umgebungsvariablen

Variable                    Beschreibung                    Beispiel

TOKEN_INTROSPECTION_URL   URL des                         https://oauth.example.com/introspect

OAuth2-Introspection-Dienstes
INTROSPECTION_TOKEN       Token zur Authentifizierung     your_token_here

beim Introspection-Dienst
DEV_MODE                  Aktiviert den Entwicklungsmodus true oder false

(umgeht die OAuth2-Validierung)
Entwicklungsmodus
Mit DEV_MODE=true in der .env-Datei akzeptiert der Server jedes

übermittelte Bearer Token, ohne dessen Gültigkeit zu überprüfen.
DEV_MODE=true

Deployment
Railway
# 1. Code auf GitHub pushen
git push origin main

# 2. Ein neues Projekt auf Railway erstellen
# 3. Das GitHub-Repository verbinden
# 4. Umgebungsvariablen in Railway konfigurieren
# 5. Deployment starten!

Railway verwendet die Procfile, um den Startbefehl der Anwendung zu

ermitteln.
Projektstruktur
app/
├── main.py                 # FastAPI-Anwendung
├── routes/
│   └── api.py              # API-Routen
├── controllers/
│   └── mcp_controller.py   # MCP-Controller
├── services/
│   ├── auth_service.py     # OAuth2-Validierung
│   └── mcp_service.py      # MCP-Geschäftslogik
└── security/
    ├── oauth2.py           # OAuth2-Schema
    └── token.py            # Token-Verwaltung


