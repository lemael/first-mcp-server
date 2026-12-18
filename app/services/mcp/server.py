"""Poignée de main : server/discover et initialize."""

import logging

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
