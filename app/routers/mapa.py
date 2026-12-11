"""Rutas del mapa: pines y coordenadas de incidentes para Leaflet."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.security import obtener_usuario_actual
from app.db.database import get_db
from app.db.models import Incidente, VotoIncidente
from app.schemas.incidente_schema import MapaOut, PinMapa


router = APIRouter(prefix="/mapa", tags=["Mapa"])


@router.get(
    "",
    response_model=MapaOut,
    summary="Pines de incidentes y límites del campus para el croquis",
)
def obtener_pines(
    token_data: Annotated[dict, Depends(obtener_usuario_actual)],
    db: Annotated[Session, Depends(get_db)],
    estado: str = Query("todos", pattern="^(no_completado|completado|todos)$"),
) -> MapaOut:
    """Coordenadas de todos los incidentes visibles sobre el mapa offline.

    El mapa Leaflet del frontend usa ``limites_campus`` para encuadrar la vista
    y bloquear clics fuera del campus al reportar.
    """
    consulta = select(Incidente)
    if estado in ("no_completado", "completado"):
        consulta = consulta.where(Incidente.estado == estado)

    incidentes = db.execute(
        consulta.options(selectinload(Incidente.departamento))
    ).scalars().all()

    ids = [incidente.id for incidente in incidentes]
    votos: dict[int, int] = {}
    if ids:
        filas = db.execute(
            select(VotoIncidente.incidente_id, func.count().label("total"))
            .where(VotoIncidente.incidente_id.in_(ids))
            .group_by(VotoIncidente.incidente_id)
        ).all()
        votos = {incidente_id: total for incidente_id, total in filas}

    pines = [
        PinMapa(
            id=incidente.id,
            titulo=incidente.titulo,
            estado=incidente.estado,
            latitud=float(incidente.latitud),
            longitud=float(incidente.longitud),
            departamento_nombre=(
                incidente.departamento.nombre if incidente.departamento else ""
            ),
            total_votos=votos.get(incidente.id, 0),
            fecha_publicacion=incidente.fecha_publicacion,
        )
        for incidente in incidentes
    ]

    return MapaOut(
        limites_campus={
            "min_lat": settings.CAMPUS_MIN_LAT,
            "max_lat": settings.CAMPUS_MAX_LAT,
            "min_lng": settings.CAMPUS_MIN_LNG,
            "max_lng": settings.CAMPUS_MAX_LNG,
        },
        pines=pines,
    )
