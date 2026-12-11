"""Punto de entrada principal: inicializa FastAPI, CORS, routers y archivos estáticos."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.routers import (
    auth,
    dashboard,
    departamentos,
    incidentes,
    mapa,
)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Asegura las carpetas locales de almacenamiento al arrancar el servidor."""
    settings.ensure_storage_dirs()
    yield


# Las carpetas deben existir antes de montar StaticFiles.
settings.ensure_storage_dirs()

app = FastAPI(
    title="SRICU API - Reporte de Incidentes Universitarios",
    version="0.2.0",
    description=(
        "Backend de la plataforma de reporte de incidentes universitarios. "
        "Fase 1: autenticación. Fase 2: reportes con fotografías y mapa offline."
    ),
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
app.include_router(departamentos.router)
app.include_router(incidentes.router)
app.include_router(incidentes.router_votos)
app.include_router(dashboard.router)
app.include_router(mapa.router)

# Fotografías de los incidentes: /media/2026/12/<uuid>.jpg
app.mount(
    "/media",
    StaticFiles(directory=settings.incidentes_dir),
    name="media",
)

# Mosaicos offline de OpenStreetMap: /tiles/{z}/{x}/{y}.png
app.mount(
    "/tiles",
    StaticFiles(directory=settings.map_tiles_dir),
    name="tiles",
)


@app.get("/", tags=["Salud"])
def healthcheck() -> dict[str, str]:
    """Endpoint básico de verificación de estado del servidor."""
    return {"status": "ok", "servicio": "SRICU Backend"}
