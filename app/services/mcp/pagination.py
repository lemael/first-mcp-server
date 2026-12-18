"""Pagination commune (tools/list, resources/list, prompts/list)."""

import base64

from app.services.mcp.errors import InvalidParamsError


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


def paginate(items: list, key: str, params: dict | None,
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
