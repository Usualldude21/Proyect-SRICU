"""Catálogo público de departamentos activos para el formulario de reportes."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Departamento
from app.schemas.departamento_schema import DepartamentoOut


router = APIRouter(prefix="/departamentos", tags=["Departamentos"])


@router.get(
    "",
    response_model=list[DepartamentoOut],
    summary="Departamentos activos que atienden incidentes",
)
def listar_departamentos(
    db: Annotated[Session, Depends(get_db)],
) -> list[DepartamentoOut]:
    """Lista los departamentos activos; usada por el select del formulario PHP."""
    departamentos = db.execute(
        select(Departamento)
        .where(Departamento.activo.is_(True))
        .order_by(Departamento.nombre.asc())
    ).scalars().all()
    return [DepartamentoOut.model_validate(departamento) for departamento in departamentos]
