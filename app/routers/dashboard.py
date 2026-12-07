"""Rutas exclusivas para departamentos: GET /dashboard/pendientes y estadísticas."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.security import requiere_departamento
from app.db.database import get_db
from app.db.models import Comentario, Incidente, VotoIncidente
from app.routers.incidentes import _contar_votos, _resumen_desde_incidente
from app.schemas.incidente_schema import IncidenteResumen


router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get(
    "/resumen",
    summary="Conteo de incidentes por estado para el departamento autenticado",
)
def resumen_departamento(
    token_data: Annotated[dict, Depends(requiere_departamento)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, int]:
    """KPIs del departamento: pendientes, completados, votos recibidos y comentarios."""
    departamento_id = token_data.get("departamento_id")
    if departamento_id is None:
        return {"pendientes": 0, "completados": 0, "votos_recibidos": 0, "comentarios": 0}

    propios = select(Incidente.id).where(Incidente.departamento_id == departamento_id)
    pendientes = db.scalar(
        select(func.count())
        .select_from(Incidente)
        .where(
            Incidente.departamento_id == departamento_id,
            Incidente.estado == "no_completado",
        )
    )
    completados = db.scalar(
        select(func.count())
        .select_from(Incidente)
        .where(
            Incidente.departamento_id == departamento_id,
            Incidente.estado == "completado",
        )
    )
    votos_recibidos = db.scalar(
        select(func.count()).select_from(VotoIncidente).where(
            VotoIncidente.incidente_id.in_(propios)
        )
    )
    comentarios = db.scalar(
        select(func.count()).select_from(Comentario).where(
            Comentario.incidente_id.in_(propios)
        )
    )
    return {
        "pendientes": pendientes or 0,
        "completados": completados or 0,
        "votos_recibidos": votos_recibidos or 0,
        "comentarios": comentarios or 0,
    }


@router.get(
    "/pendientes",
    response_model=list[IncidenteResumen],
    summary="Incidentes pendientes del departamento, ordenados por apoyo",
)
def pendientes_departamento(
    token_data: Annotated[dict, Depends(requiere_departamento)],
    db: Annotated[Session, Depends(get_db)],
    estado: str = Query("no_completado", pattern="^(no_completado|completado|todos)$"),
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(20, ge=1, le=100),
) -> list[IncidenteResumen]:
    """Lista los reportes del propio departamento, los más votados primero.

    El parámetro ``estado`` permite ver también los completados o todos.
    """
    departamento_id = token_data.get("departamento_id")

    consulta = select(Incidente).where(Incidente.departamento_id == departamento_id)
    if estado in ("no_completado", "completado"):
        consulta = consulta.where(Incidente.estado == estado)

    incidentes = db.execute(
        consulta.options(
            selectinload(Incidente.autor),
            selectinload(Incidente.departamento),
            selectinload(Incidente.imagenes),
        )
        .order_by(Incidente.fecha_publicacion.desc())
        .offset((pagina - 1) * por_pagina)
        .limit(por_pagina)
    ).scalars().all()

    ids = [incidente.id for incidente in incidentes]
    votos = _contar_votos(db, ids)

    resumen = [
        _resumen_desde_incidente(incidente, total_votos=votos.get(incidente.id, 0))
        for incidente in incidentes
    ]
    # Ordena por votos dentro de la página (los más apoyados arriba).
    resumen.sort(key=lambda item: item.total_votos, reverse=True)
    return resumen
