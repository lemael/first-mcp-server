from fastapi.security import HTTPBearer

# Affiche un bouton "Authorize" dans /docs où l'on colle directement le jeton,
# et lit l'en-tête "Authorization: Bearer <jeton>" des requêtes.
# auto_error=False : c'est get_token() qui renvoie le 401, avec l'en-tête
# WWW-Authenticate complet dont les clients MCP ont besoin.
bearer_scheme = HTTPBearer(auto_error=False)
