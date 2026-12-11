"""Esquemas Pydantic para el catálogo de departamentos."""

from pydantic import BaseModel, ConfigDict


class DepartamentoOut(BaseModel):
    """Departamento activo disponible en el formulario de reportes."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    descripcion: str | None = None
