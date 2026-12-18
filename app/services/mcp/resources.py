"""Ressources : resources/list et resources/read."""

import base64
import logging
from pathlib import Path

from app.services.mcp.errors import InternalError, InvalidParamsError
from app.services.mcp.pagination import paginate

logger = logging.getLogger(__name__)

# Catalogue des ressources exposées par le serveur.
RESOURCES = [
    {
        "uri": "file:///project/app/main.py",
        "name": "main.py",
        "title": "FastAPI Application Entry Point",
        "description": "Creates the FastAPI app and loads the environment",
        "mimeType": "text/x-python"
    },
    {
        "uri": "file:///project/app/routes/api.py",
        "name": "api.py",
        "title": "API Routes",
        "description": "Defines the /api/mcp endpoint",
        "mimeType": "text/x-python"
    },
    {
        "uri": "file:///project/app/services/mcp/tools/__init__.py",
        "name": "tools/__init__.py",
        "title": "MCP Tools Registry",
        "description": "Registers the tools and handles tools/list and tools/call",
        "mimeType": "text/x-python"
    },
    {
        "uri": "file:///project/requirements.txt",
        "name": "requirements.txt",
        "title": "Python Dependencies",
        "description": "List of the project's Python packages",
        "mimeType": "text/plain"
    },
]

# Nombre de ressources par page (petit pour voir la pagination en action).
RESOURCES_PAGE_SIZE = 2

# Durée pendant laquelle le client peut garder la liste en cache.
RESOURCES_TTL_MS = 300_000  # 5 minutes


def list_resources(params: dict | None = None):

    return paginate(
        RESOURCES, "resources", params,
        RESOURCES_PAGE_SIZE, RESOURCES_TTL_MS
    )


# --- resources/read ----------------------------------------------------------

# Racine du projet : les URI "file:///project/..." pointent dans ce dossier.
PROJECT_ROOT = Path(__file__).resolve().parents[3]
PROJECT_URI_PREFIX = "file:///project/"

# Durée pendant laquelle le client peut garder le contenu lu en cache.
RESOURCE_READ_TTL_MS = 60_000  # 1 minute

# Taille maximale d'une ressource lue (évite de renvoyer un fichier énorme).
RESOURCE_MAX_BYTES = 1_000_000  # 1 Mo


def _resource_not_found(uri) -> InvalidParamsError:
    return InvalidParamsError("Resource not found", data={"uri": uri})


def _resolve_resource_path(uri: str) -> Path:
    """Transforme une URI du catalogue en chemin réel, en restant dans PROJECT_ROOT."""

    relative = uri[len(PROJECT_URI_PREFIX):]
    path = (PROJECT_ROOT / relative).resolve()

    # Protection contre la traversée de dossiers (../../etc/passwd, liens, ...).
    if not path.is_relative_to(PROJECT_ROOT):
        raise _resource_not_found(uri)

    return path


def read_resource(params: dict | None = None) -> dict:

    params = params or {}
    uri = params.get("uri")

    if not isinstance(uri, str) or not uri:
        raise InvalidParamsError("Missing resource uri")

    # Seules les ressources annoncées dans RESOURCES peuvent être lues :
    # aucune autre URI (ni aucun autre fichier du disque) n'est accessible.
    resource = next((r for r in RESOURCES if r["uri"] == uri), None)
    if resource is None or not uri.startswith(PROJECT_URI_PREFIX):
        raise _resource_not_found(uri)

    path = _resolve_resource_path(uri)
    if not path.is_file():
        raise _resource_not_found(uri)

    try:
        if path.stat().st_size > RESOURCE_MAX_BYTES:
            raise InternalError(f"Resource too large: {uri}")
        raw = path.read_bytes()
    except OSError:
        logger.exception("Cannot read resource %s", uri)
        raise InternalError(f"Cannot read resource: {uri}")

    content = {"uri": uri, "mimeType": resource.get("mimeType", "application/octet-stream")}

    try:
        content["text"] = raw.decode("utf-8")
    except UnicodeDecodeError:
        # Fichier binaire : renvoyé en base64 dans "blob".
        content["blob"] = base64.b64encode(raw).decode("ascii")

    return {
        "resultType": "complete",
        "contents": [content],
        "ttlMs": RESOURCE_READ_TTL_MS,
        "cacheScope": "private"
    }
