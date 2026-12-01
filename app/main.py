"""Punto de entrada principal: inicializa FastAPI, CORS, routers y archivos estáticos."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import auth


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Asegura las carpetas locales de almacenamiento al arrancar el servidor."""
    settings.ensure_storage_dirs()
    yield


app = FastAPI(
    title="SRICU API - Reporte de Incidentes Universitarios",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)


@app.get("/", tags=["Salud"])
def healthcheck() -> dict[str, str]:
    """Endpoint básico de verificación de estado del servidor."""
    return {"status": "ok", "servicio": "SRICU Backend"}
