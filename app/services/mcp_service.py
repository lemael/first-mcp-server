import base64
import json
import logging
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

logger = logging.getLogger(__name__)

# Version "moderne" du protocole (découverte via server/discover).
PROTOCOL_VERSION = "2026-07-28"

# Versions "anciennes" (poignée de main via initialize) que l'on accepte.
LEGACY_PROTOCOL_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26"]

SERVER_INFO = {
    "name": "my-mcp-server",
    "version": "1.0.0"
}

SERVER_CAPABILITIES = {
    "tools": {},
    "resources": {},
    "prompts": {}
}


def _log_client(params: dict):
    metadata = params.get("_meta") or {}
    logger.info(
        "Client: version=%s info=%s",
        metadata.get("io.modelcontextprotocol/protocolVersion", params.get("protocolVersion")),
        metadata.get("io.modelcontextprotocol/clientInfo", params.get("clientInfo")),
    )


def server_discover(params: dict) -> dict:
    """Réponse à server/discover (protocole 2026-07-28)."""

    _log_client(params)

    return {
        "resultType": "complete",
        "supportedVersions": [PROTOCOL_VERSION],
        "capabilities": SERVER_CAPABILITIES,
        "serverInfo": SERVER_INFO
    }


def initialize(params: dict) -> dict:
    """Réponse à initialize (protocoles 2025-xx) : on reprend la version
    du client si on la connaît, sinon on propose la plus récente."""

    _log_client(params)

    requested = params.get("protocolVersion")
    if requested in LEGACY_PROTOCOL_VERSIONS:
        version = requested
    else:
        version = LEGACY_PROTOCOL_VERSIONS[0]

    return {
        "protocolVersion": version,
        "capabilities": SERVER_CAPABILITIES,
        "serverInfo": SERVER_INFO
    }


class InvalidParamsError(ValueError):
    """Paramètres de requête invalides (erreur JSON-RPC -32602)."""

    def __init__(self, message: str, data: dict | None = None):
        super().__init__(message)
        self.data = data


class InternalError(Exception):
    """Erreur interne du serveur (erreur JSON-RPC -32603)."""


# --- Pagination commune (resources/list, prompts/list, ...) ---------------

def _encode_cursor(offset: int) -> str:
    return base64.urlsafe_b64encode(f"offset:{offset}".encode()).decode()


def _decode_cursor(cursor: str) -> int:
    try:
        decoded = base64.urlsafe_b64decode(cursor.encode()).decode()
        prefix, value = decoded.split(":", 1)
        offset = int(value)
    except Exception:
        raise InvalidParamsError("Invalid cursor")

    if prefix != "offset" or offset < 0:
        raise InvalidParamsError("Invalid cursor")

    return offset


def _paginate(items: list, key: str, params: dict | None,
              page_size: int, ttl_ms: int) -> dict:
    """Renvoie une page de `items` sous la clé `key`, avec nextCursor s'il en reste."""

    params = params or {}
    cursor = params.get("cursor")

    offset = _decode_cursor(cursor) if cursor else 0
    page = items[offset:offset + page_size]

    result = {
        "resultType": "complete",
        key: page,
        "ttlMs": ttl_ms,
        "cacheScope": "public"
    }

    next_offset = offset + page_size
    if next_offset < len(items):
        result["nextCursor"] = _encode_cursor(next_offset)

    return result


# --- Tools -----------------------------------------------------------------

# Catalogue des outils exposés par le serveur.
# Règles de la spec pour "name" : 1 à 128 caractères, uniquement A-Z a-z 0-9 _ - .
# "inputSchema" est obligatoire (JSON Schema 2020-12 par défaut, jamais null).
TOOLS = [
    {
        "name": "get_current_time",
        "title": "Current Time",
        "description": "Get the current date and time in a given IANA timezone",
        "inputSchema": {
            "type": "object",
            "properties": {
                "timezone": {
                    "type": "string",
                    "description": "IANA timezone name, e.g. Europe/Berlin (default: UTC)"
                }
            },
            "additionalProperties": False
        },
        "annotations": {
            "readOnlyHint": True
        }
    },
    {
        "name": "add_numbers",
        "title": "Add Numbers",
        "description": "Add two numbers and return their sum",
        "inputSchema": {
            "type": "object",
            "properties": {
                "a": {"type": "number", "description": "First number"},
                "b": {"type": "number", "description": "Second number"}
            },
            "required": ["a", "b"],
            "additionalProperties": False
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "sum": {"type": "number"}
            },
            "required": ["sum"]
        },
        "annotations": {
            "readOnlyHint": True
        }
    },
    {
        "name": "echo",
        "title": "Echo",
        "description": "Return the given message unchanged (useful for testing)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "description": "The message to send back"
                }
            },
            "required": ["message"],
            "additionalProperties": False
        },
        "annotations": {
            "readOnlyHint": True
        }
    },
    {
        "name": "concat_strings",
        "title": "Concatenate Letters",
        "description": "Concatenate letters or strings into one string, with an optional separator",
        "inputSchema": {
            "type": "object",
            "properties": {
                "parts": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Letters or strings to join, in order, e.g. [\"a\", \"b\", \"c\"]"
                },
                "separator": {
                    "type": "string",
                    "description": "Text inserted between parts (default: empty string)"
                }
            },
            "required": ["parts"],
            "additionalProperties": False
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "result": {"type": "string"},
                "length": {"type": "integer"}
            },
            "required": ["result", "length"]
        },
        "annotations": {
            "readOnlyHint": True
        }
    },
]

# Nombre d'outils par page (petit pour voir la pagination en action).
TOOLS_PAGE_SIZE = 5

# Durée pendant laquelle le client peut garder la liste en cache.
TOOLS_TTL_MS = 300_000  # 5 minutes


def list_tools(params: dict | None = None):

    return _paginate(
        TOOLS, "tools", params,
        TOOLS_PAGE_SIZE, TOOLS_TTL_MS
    )


# --- tools/call --------------------------------------------------------------

class ToolExecutionError(Exception):
    """Erreur pendant l'exécution d'un outil (renvoyée avec isError: true)."""


_JSON_TYPES = {
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
}


def _validate_arguments(schema: dict, arguments: dict) -> list[str]:
    """Validation simple d'un inputSchema de type object : champs requis,
    types des propriétés et additionalProperties: false."""

    errors = []
    properties = schema.get("properties", {})

    for field in schema.get("required", []):
        if field not in arguments:
            errors.append(f"Missing required argument: '{field}'")

    for field, value in arguments.items():
        if field not in properties:
            if schema.get("additionalProperties") is False:
                errors.append(f"Unexpected argument: '{field}'")
            continue

        field_schema = properties[field]
        expected = field_schema.get("type")
        check = _JSON_TYPES.get(expected)
        if check and not check(value):
            errors.append(f"Argument '{field}' must be of type {expected}")
            continue

        if expected == "array":
            min_items = field_schema.get("minItems")
            if min_items is not None and len(value) < min_items:
                errors.append(
                    f"Argument '{field}' must contain at least {min_items} item(s)"
                )

            item_type = field_schema.get("items", {}).get("type")
            item_check = _JSON_TYPES.get(item_type)
            if item_check:
                for index, item in enumerate(value):
                    if not item_check(item):
                        errors.append(
                            f"Argument '{field}[{index}]' must be of type {item_type}"
                        )

    return errors


# Une fonction par outil : reçoit les arguments validés, renvoie un dict
# {"text": ..., "structured": ... (facultatif)}.

def _tool_get_current_time(arguments: dict) -> dict:
    tz_name = arguments.get("timezone", "UTC")
    try:
        tz = ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError):
        raise ToolExecutionError(
            f"Unknown timezone: '{tz_name}'. Use an IANA name such as Europe/Berlin."
        )

    now = datetime.now(tz)
    return {"text": f"Current time in {tz_name}: {now.isoformat(timespec='seconds')}"}


def _tool_add_numbers(arguments: dict) -> dict:
    total = arguments["a"] + arguments["b"]
    return {
        "text": f"{arguments['a']} + {arguments['b']} = {total}",
        "structured": {"sum": total}
    }


def _tool_echo(arguments: dict) -> dict:
    return {"text": arguments["message"]}


def _tool_concat_strings(arguments: dict) -> dict:
    separator = arguments.get("separator", "")
    result = separator.join(arguments["parts"])
    return {
        "text": result,
        "structured": {"result": result, "length": len(result)}
    }


TOOL_IMPLEMENTATIONS = {
    "get_current_time": _tool_get_current_time,
    "add_numbers": _tool_add_numbers,
    "echo": _tool_echo,
    "concat_strings": _tool_concat_strings,
}


def _tool_error(message: str) -> dict:
    return {
        "resultType": "complete",
        "content": [{"type": "text", "text": message}],
        "isError": True
    }


def call_tool(params: dict | None = None) -> dict:

    params = params or {}
    name = params.get("name")
    arguments = params.get("arguments")

    if arguments is None:
        arguments = {}

    # Erreurs de protocole (JSON-RPC -32602) : requête mal formée ou outil inconnu.
    if not isinstance(name, str) or not name:
        raise InvalidParamsError("Missing tool name")

    tool = next((t for t in TOOLS if t["name"] == name), None)
    implementation = TOOL_IMPLEMENTATIONS.get(name)
    if tool is None or implementation is None:
        raise InvalidParamsError(f"Unknown tool: {name}")

    if not isinstance(arguments, dict):
        raise InvalidParamsError("'arguments' must be an object")

    # Erreurs d'exécution (isError: true) : l'IA peut lire le message et corriger.
    errors = _validate_arguments(tool["inputSchema"], arguments)
    if errors:
        return _tool_error("Invalid arguments: " + "; ".join(errors))

    try:
        output = implementation(arguments)
    except ToolExecutionError as exc:
        return _tool_error(str(exc))
    except Exception:
        logger.exception("Tool %s failed", name)
        return _tool_error(f"Tool '{name}' failed unexpectedly")

    result = {
        "resultType": "complete",
        "content": [{"type": "text", "text": output["text"]}],
        "isError": False
    }

    if "structured" in output:
        result["structuredContent"] = output["structured"]
        # La spec demande aussi le JSON sérialisé dans un bloc texte,
        # pour les clients qui ne lisent pas structuredContent.
        result["content"].append(
            {"type": "text", "text": json.dumps(output["structured"])}
        )

    return result


# --- Resources -------------------------------------------------------------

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
        "uri": "file:///project/app/services/mcp_service.py",
        "name": "mcp_service.py",
        "title": "MCP Service",
        "description": "Business logic for tools, resources and prompts",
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

    return _paginate(
        RESOURCES, "resources", params,
        RESOURCES_PAGE_SIZE, RESOURCES_TTL_MS
    )


# --- resources/read ----------------------------------------------------------

# Racine du projet : les URI "file:///project/..." pointent dans ce dossier.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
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


# --- Prompts ---------------------------------------------------------------

# Catalogue des prompts exposés par le serveur.
PROMPTS = [
    {
        "name": "code_review",
        "title": "Request Code Review",
        "description": "Asks the LLM to analyze code quality and suggest improvements",
        "arguments": [
            {
                "name": "code",
                "description": "The code to review",
                "required": True
            }
        ]
    },
    {
        "name": "explain_code",
        "title": "Explain Code",
        "description": "Asks the LLM to explain what a piece of code does",
        "arguments": [
            {
                "name": "code",
                "description": "The code to explain",
                "required": True
            },
            {
                "name": "level",
                "description": "Audience level: beginner, intermediate or expert",
                "required": False
            }
        ]
    },
    {
        "name": "summarize_text",
        "title": "Summarize Text",
        "description": "Asks the LLM to summarize a text in a few sentences",
        "arguments": [
            {
                "name": "text",
                "description": "The text to summarize",
                "required": True
            }
        ]
    },
]

# Nombre de prompts par page. Volontairement petit pour voir la pagination
# (nextCursor) en action ; à augmenter quand le catalogue grandit.
PROMPTS_PAGE_SIZE = 2

# Durée pendant laquelle le client peut garder la liste en cache.
PROMPTS_TTL_MS = 600_000  # 10 minutes


def list_prompts(params: dict | None = None):

    return _paginate(
        PROMPTS, "prompts", params,
        PROMPTS_PAGE_SIZE, PROMPTS_TTL_MS
    )
