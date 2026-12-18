# MCP Server - FastAPI Implementation

Un serveur MCP (Model Context Protocol) implémenté avec FastAPI et authentification OAuth2.

## Fonctionnalités

- 🔐 Authentification OAuth2 Bearer token
- 🚀 Endpoints MCP complets (discover, initialize, tools, resources, prompts)
- 📡 Validation des tokens contre un service d'introspection externe
- 🛠️ Mode développement pour tester sans OAuth2
- 🌐 CORS configuré pour MCP Inspector

## Outils disponibles

1. **get_current_time** - Récupère la date/heure actuelle dans une timezone IANA
2. **add_numbers** - Additionne deux nombres
3. **echo** - Renvoie un message
4. **concat_strings** - Concatène des chaînes avec séparateur optionnel

## Installation locale

```bash
# Cloner le repo
git clone https://github.com/ton-user/mcp-server-test.git
cd mcp-server-test

# Créer l'environnement virtuel
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# ou
.venv\Scripts\activate  # Windows

# Installer les dépendances
pip install -r requirements.txt

# Configurer les variables d'environnement
cp .env.example .env
# Éditer .env avec tes paramètres
```

## Lancer localement

```bash
uvicorn app.main:app --reload
```

Le serveur démarre sur `http://localhost:8000`

- 📚 Documentation Swagger: http://localhost:8000/docs
- 🔌 Endpoint MCP: http://localhost:8000/api/mcp

## Configuration

### Variables d'environnement

| Variable | Description | Exemple |
|----------|-------------|---------|
| `TOKEN_INTROSPECTION_URL` | URL du service d'introspection OAuth2 | `https://oauth.example.com/introspect` |
| `INTROSPECTION_TOKEN` | Token pour s'authentifier auprès du service | `your_token_here` |
| `DEV_MODE` | Active le mode développement (bypass OAuth2) | `true` ou `false` |

## Mode développement

Avec `DEV_MODE=true` dans `.env`, le serveur accepte n'importe quel Bearer token sans validation.

```bash
DEV_MODE=true
```

## Déploiement

### Railway

```bash
# 1. Pousser le code sur GitHub
git push origin main

# 2. Créer un projet sur Railway
# 3. Connecter ton repo GitHub
# 4. Configurer les variables d'environnement dans Railway
# 5. Déployer !
```

Railway lira le `Procfile` pour savoir comment lancer l'app.

## Architecture

```
app/
├── main.py              # Application FastAPI
├── routes/
│   └── api.py          # Routes API
├── controllers/
│   └── mcp_controller.py # Contrôleur MCP
├── services/
│   ├── auth_service.py  # Validation OAuth2
│   └── mcp/             # Logique MCP
│       ├── server.py        # server/discover, initialize
│       ├── errors.py        # Exceptions communes
│       ├── pagination.py    # Curseurs des méthodes */list
│       ├── resources.py     # resources/list, resources/read
│       ├── prompts.py       # prompts/list
│       └── tools/
│           ├── __init__.py      # Registre : tools/list, tools/call
│           ├── validation.py    # Validation des arguments
│           ├── basic.py         # Outils de démo
│           ├── buchung.py       # Outils Buchung
│           └── buchung_api.py   # Client HTTP du backend Buchung
└── security/
    ├── oauth2.py        # Schéma OAuth2
    └── token.py         # Gestion des tokens
```

## License

MIT
