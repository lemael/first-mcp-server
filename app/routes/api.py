from typing import Any

from fastapi import APIRouter, Body, Depends, Response

from app.security.token import get_token
from app.controllers.mcp_controller import entry


router = APIRouter(
    prefix="/api",
    tags=["API"]
)

# Une requête d'exemple par méthode MCP : choisissables dans la liste
# déroulante "Examples" de /docs.
MCP_EXAMPLES = {
    "initialize": {
        "summary": "initialize",
        "description": "Ouvre la session et récupère les capacités du serveur.",
        "value": {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "_meta": {
                    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                    "io.modelcontextprotocol/clientInfo": {
                        "name": "swagger-ui",
                        "version": "1.0.0"
                    },
                    "io.modelcontextprotocol/clientCapabilities": {}
                }
            }
        },
    },
    "tools/list": {
        "summary": "tools/list",
        "description": "Liste les outils exposés par le serveur.",
        "value": {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {"cursor": "b2Zmc2V0OjI="}},
    },
    "tools/call add_numbers": {
        "summary": "tools/call (add_numbers)",
        "description": "Appelle l'outil add_numbers : renvoie un texte et un structuredContent.",
        "value": {"jsonrpc": "2.0", "id": 6, "method": "tools/call",
                  "params": {"name": "add_numbers", "arguments": {"a": 2, "b": 3}}},
    },
    "tools/call get_current_time": {
        "summary": "tools/call (get_current_time)",
        "description": "Appelle l'outil get_current_time avec un fuseau horaire.",
        "value": {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
                  "params": {"name": "get_current_time", "arguments": {"timezone": "Europe/Berlin"}}},
    },
    "tools/call echo": {
        "summary": "tools/call (echo)",
        "description": "Appelle l'outil echo : renvoie le message tel quel.",
        "value": {"jsonrpc": "2.0", "id": 8, "method": "tools/call",
                  "params": {"name": "echo", "arguments": {"message": "Bonjour MCP"}}},
    },
    "tools/call concat_strings": {
        "summary": "tools/call (concat_strings)",
        "description": "Concatène des lettres : ['M','C','P'] donne 'MCP'.",
        "value": {"jsonrpc": "2.0", "id": 10, "method": "tools/call",
                  "params": {"name": "concat_strings", "arguments": {"parts": ["M", "C", "P"]}}},
    },
    "tools/call erreur": {
        "summary": "tools/call (arguments invalides → isError)",
        "description": "Argument manquant : l'outil renvoie isError: true.",
        "value": {"jsonrpc": "2.0", "id": 9, "method": "tools/call",
                  "params": {"name": "add_numbers", "arguments": {"a": 2}}},
    },
    "resources/list": {
        "summary": "resources/list",
        "description": "Liste les ressources exposées par le serveur.",
        "value": {"jsonrpc": "2.0", "id": 3, "method": "resources/list", "params": {}},
    },
    "resources/read": {
        "summary": "resources/read",
        "description": "Lit le contenu d'une ressource annoncée par resources/list.",
        "value": {"jsonrpc": "2.0", "id": 11, "method": "resources/read",
                  "params": {"uri": "file:///project/requirements.txt"}},
    },
    "resources/read introuvable": {
        "summary": "resources/read (ressource introuvable → -32602)",
        "description": "URI inconnue : erreur -32602 Resource not found.",
        "value": {"jsonrpc": "2.0", "id": 12, "method": "resources/read",
                  "params": {"uri": "file:///project/inexistant.txt"}},
    },
    "prompts/list": {
        "summary": "prompts/list (page 1)",
        "description": "Liste les prompts exposés par le serveur. Sans cursor : première page.",
        "value": {"jsonrpc": "2.0", "id": 4, "method": "prompts/list", "params": {}},
    },
    "prompts/list page 2": {
        "summary": "prompts/list (page 2)",
        "description": "Page suivante : le cursor est le nextCursor renvoyé par la page 1.",
        "value": {"jsonrpc": "2.0", "id": 4, "method": "prompts/list", "params": {"cursor": "b2Zmc2V0OjI="}},
    },
    "unknown": {
        "summary": "méthode inconnue (erreur -32601)",
        "description": "Montre la réponse d'erreur pour une méthode non gérée.",
        "value": {"jsonrpc": "2.0", "id": 5, "method": "methode/inconnue", "params": {}},
    },
}


@router.post("/mcp")
async def mcp_endpoint(
    payload: dict[str, Any] = Body(..., openapi_examples=MCP_EXAMPLES),
    token: dict = Depends(get_token)
):
    # Notification (pas d'"id") : aucune réponse attendue -> 202 sans body.
    if "id" not in payload:
        return Response(status_code=202)

    return await entry(payload)


