"""Logique du serveur MCP, découpée par responsabilité :

- server.py      : poignée de main (server/discover, initialize)
- errors.py      : exceptions communes
- pagination.py  : curseurs pour les méthodes */list
- tools/         : outils (un module par groupe : basic, buchung, ...)
- resources.py   : resources/list et resources/read
- prompts.py     : prompts/list
"""

from app.services.mcp.errors import InternalError, InvalidParamsError, ToolExecutionError
from app.services.mcp.prompts import list_prompts
from app.services.mcp.resources import list_resources, read_resource
from app.services.mcp.server import initialize, server_discover
from app.services.mcp.tools import call_tool, list_tools

__all__ = [
    "InternalError", "InvalidParamsError", "ToolExecutionError",
    "server_discover", "initialize",
    "list_tools", "call_tool",
    "list_resources", "read_resource",
    "list_prompts",
]
