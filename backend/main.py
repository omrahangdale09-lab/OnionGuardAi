import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api.routes import router
from backend.database.db import init_db
from ml.paths import ROOT

_default_origins = ["http://localhost:3000", "http://127.0.0.1:3000"]
_env_origins = os.getenv("CORS_ORIGINS", "")
allow_origins = (
    [o.strip() for o in _env_origins.split(",") if o.strip()]
    if _env_origins
    else _default_origins
)

app = FastAPI(title="OnionGuard AI", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=allow_origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router, prefix="/api")


@app.on_event("startup")
def startup():
    init_db()


FRONTEND_OUT = Path(os.getenv("FRONTEND_OUT_DIR", ROOT / "frontend" / "out"))
if FRONTEND_OUT.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_OUT), html=True), name="frontend")
