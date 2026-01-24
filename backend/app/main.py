from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.errors import register_error_handlers
from app.db.mongo import connect_mongo, disconnect_mongo, init_indexes_and_seed, ping_mongo
from app.routes import agents, conversations
from app.routes import ws as ws_routes
from app.services.llm import get_llm


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Startup
    connect_mongo()
    try:
        await init_indexes_and_seed()
    except Exception:
        # If Mongo isn't reachable (e.g. Docker not running), we still start the API
        # so /healthz can report unhealthy and developers can see a clear signal.
        pass

    yield

    # Shutdown
    await disconnect_mongo()


app = FastAPI(title="InnovaTech LLM Chat API", lifespan=lifespan)
register_error_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.allowed_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/healthz")
async def healthz(deep: bool = False) -> dict:
    """
    Health check endpoint.

    - Always checks Mongo connectivity
    - Optionally (deep=true) checks the configured LLM connectivity
      without generating tokens (Gemini: GET model metadata).
    """
    mongo_ok = bool(await ping_mongo())

    llm_provider = (settings.llm_provider or "gemini").strip().lower()
    llm_info: dict = {
        "provider": llm_provider,
        "configured": bool(settings.gemini_api_key) if llm_provider == "gemini" else True,
    }

    llm_ok: bool | None = None
    llm_error: str | None = None

    if deep:
        try:
            llm = get_llm()
            ping_fn = getattr(llm, "ping", None)
            if callable(ping_fn):
                llm_ok, llm_error = await ping_fn()
            else:
                # If a provider doesn't implement ping, fall back to "configured" only.
                llm_ok = bool(llm_info.get("configured"))
        except Exception as e:
            llm_ok = False
            llm_error = str(e) or e.__class__.__name__

        llm_info["ok"] = bool(llm_ok)
        if llm_error:
            llm_info["error"] = llm_error

    # Keep legacy shape (`ok`) but add richer details.
    ok = mongo_ok and (bool(llm_ok) if deep else True)
    return {
        "ok": bool(ok),
        "mongo": {"ok": mongo_ok},
        "llm": llm_info,
    }


app.include_router(agents.router, prefix="/agents", tags=["agents"])
app.include_router(conversations.router, prefix="/conversations", tags=["conversations"])
app.include_router(ws_routes.router, tags=["ws"])

