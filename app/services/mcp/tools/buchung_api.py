"""Client HTTP vers l'API REST du projet fullstack (Buchungen).

Le serveur MCP ne fait que relayer : les règles métier (validation,
droits, base de données) restent dans le backend du projet fullstack.
"""

import logging
import os

import httpx

from app.services.mcp.errors import ToolExecutionError

logger = logging.getLogger(__name__)

BUCHUNG_API_URL = os.getenv("BUCHUNG_API_URL", "").rstrip("/")

# SÉCURITÉ DÉSACTIVÉE POUR LE MOMENT : le backend Django n'a encore ni
# authentification ni permission, il ignorerait ce token. À réactiver quand
# TokenAuthentication + IsAuthenticated seront en place côté Django.
# BUCHUNG_API_TOKEN = os.getenv("BUCHUNG_API_TOKEN", "")
BUCHUNG_API_TIMEOUT = 10  # secondes


def backend_request(method: str, path: str, **kwargs):
    """Appelle l'API du backend et renvoie le JSON. Toute erreur devient une
    ToolExecutionError, renvoyée à l'IA avec isError: true."""

    if not BUCHUNG_API_URL:
        raise ToolExecutionError("Booking backend is not configured (BUCHUNG_API_URL missing)")

    headers = {"Accept": "application/json"}
    # if BUCHUNG_API_TOKEN:
    #     headers["Authorization"] = f"Bearer {BUCHUNG_API_TOKEN}"

    try:
        response = httpx.request(
            method, f"{BUCHUNG_API_URL}{path}",
            headers=headers, timeout=BUCHUNG_API_TIMEOUT, **kwargs
        )
    except httpx.HTTPError:
        logger.exception("Booking backend unreachable: %s %s", method, path)
        raise ToolExecutionError("Booking backend is unreachable, try again later")

    if response.status_code >= 400:
        # Le message du backend (ex. "Kategorie existiert nicht") aide l'IA à corriger.
        raise ToolExecutionError(
            f"Booking backend error {response.status_code}: {response.text[:300]}"
        )

    try:
        return response.json()
    except ValueError:
        raise ToolExecutionError("Booking backend returned an invalid response")
