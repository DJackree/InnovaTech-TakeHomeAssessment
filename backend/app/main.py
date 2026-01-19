from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.errors import register_error_handlers
from app.db.mongo import connect_mongo, disconnect_mongo, init_indexes_and_seed, ping_mongo
from app.routes import agents, conversations
from app.routes import ws as ws_routes


app = FastAPI(title="InnovaTech LLM Chat API")
register_error_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.allowed_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def _startup() -> None:
    connect_mongo()
    try:
        await init_indexes_and_seed()
    except Exception:
        # If Mongo isn't reachable (e.g. Docker not running), we still start the API
        # so /healthz can report unhealthy and developers can see a clear signal.
        pass


@app.on_event("shutdown")
async def _shutdown() -> None:
    await disconnect_mongo()


@app.get("/healthz")
async def healthz() -> dict:
    ok = await ping_mongo()
    return {"ok": bool(ok)}


app.include_router(agents.router, prefix="/agents", tags=["agents"])
app.include_router(conversations.router, prefix="/conversations", tags=["conversations"])
app.include_router(ws_routes.router, tags=["ws"])

