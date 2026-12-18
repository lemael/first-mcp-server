"""Outils de démonstration : heure, addition, echo, concaténation.

Chaque module d'outils expose :
- TOOLS : les définitions annoncées dans tools/list
- IMPLEMENTATIONS : nom de l'outil -> fonction(arguments) qui renvoie
  {"text": ..., "structured": ... (facultatif)}
"""

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.services.mcp.errors import ToolExecutionError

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


IMPLEMENTATIONS = {
    "get_current_time": _tool_get_current_time,
    "add_numbers": _tool_add_numbers,
    "echo": _tool_echo,
    "concat_strings": _tool_concat_strings,
}
