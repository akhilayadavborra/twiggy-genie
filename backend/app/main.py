import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import DATABASE_PATH
from backend.init_db import initialize_database
from backend.app.agent import router as agent_router
from backend.app.routes import auth, me, restaurants, cart, orders
from mcp_server.server import mcp, app as mcp_http_app


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Seed the database only when it does not exist.
    # Existing users, tokens, carts, and orders are preserved.
    if not DATABASE_PATH.exists():
        initialize_database()

    # FastMCP's session manager must run for the entire app lifetime.
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie Commerce API",
    description=(
        "Commerce backend, Gemini-powered food-ordering assistant, "
        "and authenticated Streamable HTTP MCP server."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

default_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

configured_origins = os.getenv("CORS_ORIGINS", "")
allowed_origins = (
    [origin.strip() for origin in configured_origins.split(",") if origin.strip()]
    if configured_origins.strip()
    else default_origins
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(me.router)
app.include_router(restaurants.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(agent_router)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Twiggy Genie Commerce API and MCP",
    }


# Mount after the API routes. The MCP app already defines its /mcp route.
# Its session manager is started by this FastAPI app's lifespan above.
app.mount("/", mcp_http_app)
