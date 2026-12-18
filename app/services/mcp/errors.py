"""Exceptions communes du serveur MCP."""


class InvalidParamsError(ValueError):
    """Paramètres de requête invalides (erreur JSON-RPC -32602)."""

    def __init__(self, message: str, data: dict | None = None):
        super().__init__(message)
        self.data = data


class InternalError(Exception):
    """Erreur interne du serveur (erreur JSON-RPC -32603)."""


class ToolExecutionError(Exception):
    """Erreur pendant l'exécution d'un outil (renvoyée avec isError: true)."""
