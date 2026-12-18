"""Prompts : prompts/list."""

from app.services.mcp.pagination import paginate

# Catalogue des prompts exposés par le serveur.
PROMPTS = [
    {
        "name": "code_review",
        "title": "Request Code Review",
        "description": "Asks the LLM to analyze code quality and suggest improvements",
        "arguments": [
            {
                "name": "code",
                "description": "The code to review",
                "required": True
            }
        ]
    },
    {
        "name": "explain_code",
        "title": "Explain Code",
        "description": "Asks the LLM to explain what a piece of code does",
        "arguments": [
            {
                "name": "code",
                "description": "The code to explain",
                "required": True
            },
            {
                "name": "level",
                "description": "Audience level: beginner, intermediate or expert",
                "required": False
            }
        ]
    },
    {
        "name": "summarize_text",
        "title": "Summarize Text",
        "description": "Asks the LLM to summarize a text in a few sentences",
        "arguments": [
            {
                "name": "text",
                "description": "The text to summarize",
                "required": True
            }
        ]
    },
]

# Nombre de prompts par page. Volontairement petit pour voir la pagination
# (nextCursor) en action ; à augmenter quand le catalogue grandit.
PROMPTS_PAGE_SIZE = 2

# Durée pendant laquelle le client peut garder la liste en cache.
PROMPTS_TTL_MS = 600_000  # 10 minutes


def list_prompts(params: dict | None = None):

    return paginate(
        PROMPTS, "prompts", params,
        PROMPTS_PAGE_SIZE, PROMPTS_TTL_MS
    )
