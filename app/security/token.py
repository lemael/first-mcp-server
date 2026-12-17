from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials

from app.security.oauth2 import bearer_scheme
from app.services.auth_service import validate_access_token


def _unauthorized(request: Request, detail: str) -> HTTPException:
    # resource_metadata indique aux clients MCP (Inspector, Claude...) où
    # trouver le serveur d'autorisation pour lancer la connexion OAuth.
    metadata_url = (
        f"{str(request.base_url).rstrip('/')}"
        f"/.well-known/oauth-protected-resource{request.url.path}"
    )
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={
            "WWW-Authenticate": f'Bearer resource_metadata="{metadata_url}"'
        },
    )


async def get_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)
):
    if credentials is None:
        raise _unauthorized(request, "Not authenticated")

    token_data = await validate_access_token(credentials.credentials)

    if not token_data:
        raise _unauthorized(request, "Invalid authentication credentials")

    return token_data
