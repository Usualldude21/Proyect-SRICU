"""Esquemas Pydantic para comentarios y notas de seguimiento."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class ComentarioCreate(BaseModel):
    """Datos para publicar un comentario o nota oficial en un incidente."""

    contenido: str = Field(..., min_length=2, max_length=2000)

    @field_validator("contenido")
    @classmethod
    def limpiar_contenido(cls, valor: str) -> str:
        """Elimina espacios sobrantes y rechaza comentarios vacíos."""
        limpio = " ".join(valor.split()).strip()
        if not limpio:
            raise ValueError("El comentario no puede estar vacío")
        return limpio


class ComentarioOut(BaseModel):
    """Comentario visible en el hilo de seguimiento de un incidente."""

    id: int
    incidente_id: int
    usuario_id: int
    autor_nombre: str
    autor_rol: str
    contenido: str
    es_nota_oficial: bool
    fecha_comentario: datetime
