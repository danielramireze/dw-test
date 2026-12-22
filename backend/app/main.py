from contextlib import asynccontextmanager

from fastapi import FastAPI

from .db import init_db
from .routers import espacios, mensajes, reportes, usuarios, workspace


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Espacios API", version="0.1.0", lifespan=lifespan)

app.include_router(usuarios.router, prefix="/api")
app.include_router(workspace.router, prefix="/api")
app.include_router(espacios.router, prefix="/api")
app.include_router(mensajes.router, prefix="/api")
app.include_router(reportes.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"ok": True}
