import httpx
import os

TOKEN_INTROSPECTION_URL = os.getenv("TOKEN_INTROSPECTION_URL")
INTROSPECTION_TOKEN = os.getenv("INTROSPECTION_TOKEN")
DEV_MODE = os.getenv("DEV_MODE", "false").lower() == "true"


async def validate_access_token(token: str):

    if DEV_MODE:
        return {"active": True, "token": token, "scope": "read write"}

    if not TOKEN_INTROSPECTION_URL:
        raise RuntimeError(
            "TOKEN_INTROSPECTION_URL is not configured"
        )

    headers = {}
    if INTROSPECTION_TOKEN:
        headers["Authorization"] = f"Bearer {INTROSPECTION_TOKEN}"

    async with httpx.AsyncClient() as client:

        response = await client.post(
            TOKEN_INTROSPECTION_URL,
            data={
                "token": token
            },
            headers=headers,
            timeout=10.0
        )

        response.raise_for_status()

        token_data = response.json()

        if not token_data.get("active", False):
            return None

        return token_data
