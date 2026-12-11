"""Esquemas Pydantic para reportes de incidentes, estados y validación geográfica del campus."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator

from app.core.config import settings
from app.schemas.comentario_schema import ComentarioOut


class IncidenteCreate(BaseModel):
    """Datos del formulario multipart para crear un reporte (sin la foto)."""

    titulo: str = Field(..., min_length=3, max_length=200)
    descripcion: str = Field(..., min_length=5, max_length=5000)
    departamento_id: int = Field(..., gt=0, description="ID del departamento que atenderá el reporte")
    latitud: float = Field(..., ge=-90, le=90)
    longitud: float = Field(..., ge=-180, le=180)
    referencia_lugar: str | None = Field(default=None, max_length=150)

    @field_validator("titulo", "descripcion")
    @classmethod
    def limpiar_texto_obligatorio(cls, valor: str) -> str:
        """Elimina espacios sobrantes y rechaza textos vacíos."""
        limpio = " ".join(valor.split()).strip()
        if not limpio:
            raise ValueError("Este campo no puede estar vacío")
        return limpio

    @field_validator("referencia_lugar")
    @classmethod
    def limpiar_texto_opcional(cls, valor: str | None) -> str | None:
        """Normaliza la referencia opcional; si queda vacía se guarda como NULL."""
        if valor is None:
            return None
        limpio = " ".join(valor.split()).strip()
        return limpio or None

    @model_validator(mode="after")
    def validar_ubicacion_dentro_del_campus(self) -> "IncidenteCreate":
        """Rechaza coordenadas que caigan fuera del rectángulo geográfico del campus."""
        dentro_latitud = settings.CAMPUS_MIN_LAT <= self.latitud <= settings.CAMPUS_MAX_LAT
        dentro_longitud = settings.CAMPUS_MIN_LNG <= self.longitud <= settings.CAMPUS_MAX_LNG
        if not (dentro_latitud and dentro_longitud):
            raise ValueError(
                "La ubicación está fuera del campus universitario. "
                f"Latitud permitida: {settings.CAMPUS_MIN_LAT} a {settings.CAMPUS_MAX_LAT}; "
                f"longitud permitida: {settings.CAMPUS_MIN_LNG} a {settings.CAMPUS_MAX_LNG}"
            )
        return self


class ImagenIncidenteOut(BaseModel):
    """Imagen asociada a un incidente, con su URL pública lista para el frontend."""

    id: int
    ruta_relativa: str
    url: str
    nombre_original: str
    formato: str
    peso_bytes: int
    tipo_evidencia: str


class IncidenteOut(BaseModel):
    """Respuesta completa de un incidente para el frontend en PHP."""

    id: int
    usuario_id: int
    autor_nombre: str
    departamento_id: int
    departamento_nombre: str
    titulo: str
    descripcion: str
    estado: str
    latitud: float
    longitud: float
    referencia_lugar: str | None = None
    fecha_publicacion: datetime
    fecha_actualizacion: datetime
    fecha_resolucion: datetime | None = None
    resuelto_por_usuario_id: int | None = None
    imagenes: list[ImagenIncidenteOut] = Field(default_factory=list)


# ==========================================================
# Fase 3: feed, detalle, votos y pines del mapa
# ==========================================================


class IncidenteResumen(BaseModel):
    """Elemento del feed: datos esenciales sin las imágenes completas."""

    id: int
    usuario_id: int
    autor_nombre: str
    departamento_id: int
    departamento_nombre: str
    titulo: str
    descripcion: str
    estado: str
    latitud: float
    longitud: float
    referencia_lugar: str | None = None
    fecha_publicacion: datetime
    fecha_actualizacion: datetime
    fecha_resolucion: datetime | None = None
    imagen_portada: str | None = Field(
        default=None, description="URL de la primera imagen del reporte, si existe"
    )
    total_votos: int = Field(default=0, description="Votos de apoyo recibidos")
    voto_propio: bool = Field(default=False, description="Si el usuario actual ya votó")
    total_comentarios: int = Field(default=0, description="Comentarios del hilo")


class PaginaIncidentes(BaseModel):
    """Página del feed con metadatos de paginación."""

    items: list[IncidenteResumen]
    total: int
    pagina: int
    por_pagina: int
    total_paginas: int


class IncidenteDetalle(IncidenteOut):
    """Incidente completo con votos y comentarios del hilo."""

    total_votos: int = 0
    voto_propio: bool = False
    comentarios: list[ComentarioOut] = Field(default_factory=list)


class VotoRequest(BaseModel):
    """Cuerpo del endpoint de compatibilidad ``POST /votar``."""

    incidente_id: int = Field(..., gt=0, description="ID del incidente a apoyar")


class VotoEstado(BaseModel):
    """Respuesta al votar o quitar un voto."""

    incidente_id: int
    total_votos: int
    voto_propio: bool


class PinMapa(BaseModel):
    """Pin de un incidente sobre el croquis Leaflet del campus."""

    id: int
    titulo: str
    estado: str
    latitud: float
    longitud: float
    departamento_nombre: str
    total_votos: int
    fecha_publicacion: datetime


class MapaOut(BaseModel):
    """Pines del mapa y límites geográficos del campus para Leaflet."""

    limites_campus: dict[str, float]
    pines: list[PinMapa]
