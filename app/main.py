from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.api import router


app = FastAPI(
    title="My Mcp Server",
    description="This is a FastAPI server for managing MCP.",
    version="0.1.0"
)

# Autorise MCP Inspector (page web sur le port 6274) à appeler le serveur
# directement depuis le navigateur.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:6274", "http://127.0.0.1:6274"],
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["WWW-Authenticate", "Mcp-Session-Id"],
)

app.include_router(router)

