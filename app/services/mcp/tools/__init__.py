"""Registre des outils : tools/list et tools/call.

Pour ajouter un groupe d'outils : créer un module avec TOOLS et
IMPLEMENTATIONS, puis l'ajouter à TOOL_MODULES ci-dessous.
"""

import json
import logging

from app.services.mcp.errors import InvalidParamsError, ToolExecutionError
from app.services.mcp.pagination import paginate
from app.services.mcp.tools import basic, buchung
from app.services.mcp.tools.validation import validate_arguments

logger = logging.getLogger(__name__)

TOOL_MODULES = [basic, buchung]

TOOLS = [tool for module in TOOL_MODULES for tool in module.TOOLS]
TOOL_IMPLEMENTATIONS = {
    name: function
    for module in TOOL_MODULES
    for name, function in module.IMPLEMENTATIONS.items()
}

# Nombre d'outils par page : assez grand pour tout renvoyer en une page.
TOOLS_PAGE_SIZE = 20

# Durée pendant laquelle le client peut garder la liste en cache.
TOOLS_TTL_MS = 300_000  # 5 minutes


def list_tools(params: dict | None = None):

    return paginate(
        TOOLS, "tools", params,
        TOOLS_PAGE_SIZE, TOOLS_TTL_MS
    )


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
    errors = validate_arguments(tool["inputSchema"], arguments)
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
