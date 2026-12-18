
import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.services.mcp import (
    InternalError,
    InvalidParamsError,
    call_tool,
    initialize,
    server_discover,
    list_tools,
    list_resources,
    read_resource,
    list_prompts
)

logger = logging.getLogger(__name__)


def success_response(request_id, result: dict) -> dict:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": result
    }


def error_response(request_id, code: int, message: str, data=None) -> dict:
    error = {
        "code": code,
        "message": message
    }
    if data is not None:
        error["data"] = data

    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": error
    }


# --- Une fonction par méthode MCP ---------------------------------------

async def handle_server_discover(request_id, params: dict) -> dict:
    return success_response(request_id, server_discover(params))


async def handle_initialize(request_id, params: dict) -> dict:
    return success_response(request_id, initialize(params))


async def handle_ping(request_id, params: dict) -> dict:
    return success_response(request_id, {})


async def handle_tools_list(request_id, params: dict) -> dict:
    try:
        return success_response(request_id, list_tools(params))
    except InvalidParamsError as exc:
        return error_response(request_id, -32602, str(exc))


async def handle_tools_call(request_id, params: dict) -> dict:
    try:
        # Thread séparé : les outils Buchung font des appels HTTP bloquants.
        return success_response(request_id, await run_in_threadpool(call_tool, params))
    except InvalidParamsError as exc:
        return error_response(request_id, -32602, str(exc))


async def handle_resources_list(request_id, params: dict) -> dict:
    try:
        return success_response(request_id, list_resources(params))
    except InvalidParamsError as exc:
        return error_response(request_id, -32602, str(exc))


async def handle_resources_read(request_id, params: dict) -> dict:
    try:
        return success_response(request_id, read_resource(params))
    except InvalidParamsError as exc:
        return error_response(request_id, -32602, str(exc), exc.data)
    except InternalError as exc:
        return error_response(request_id, -32603, str(exc))


async def handle_prompts_list(request_id, params: dict) -> dict:
    try:
        return success_response(request_id, list_prompts(params))
    except InvalidParamsError as exc:
        return error_response(request_id, -32602, str(exc))


# Table de routage : nom de la méthode MCP -> fonction qui la traite.
# Pour ajouter une méthode, écrire sa fonction puis l'ajouter ici.
METHOD_HANDLERS = {
    "server/discover": handle_server_discover,
    "initialize": handle_initialize,
    "ping": handle_ping,
    "tools/list": handle_tools_list,
    "tools/call": handle_tools_call,
    "resources/list": handle_resources_list,
    "resources/read": handle_resources_read,
    "prompts/list": handle_prompts_list,
}


async def entry(data: dict):

    method = data.get("method")
    params = data.get("params") or {}
    request_id = data.get("id")

    logger.info("MCP Request: %s", data)

    handler = METHOD_HANDLERS.get(method)

    if handler is None:
        return error_response(request_id, -32601, "Method not found")

    return await handler(request_id, params)

