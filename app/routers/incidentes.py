"""Rutas de incidentes: POST /incidentes con foto (Fase 2).

El feed (GET /incidentes) y los votos se agregan en la Fase 3.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import requiere_creador_de_reporte
from app.db.database import get_db
from app.db.models import Departamento, ImagenIncidente, Incidente, Usuario
from app.schemas.incidente_schema import (
    ImagenIncidenteOut,
    IncidenteCreate,
    IncidenteOut,
)
from app.services.storage_service import (
    ErrorAlmacenamiento,
    FormatoImagenInvalidoError,
    ImagenDemasiadoGrandeError,
    eliminar_imagen,
    guardar_imagen,
    url_publica,
)


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/incidentes", tags=["Incidentes"])


def _imagen_a_schema(imagen: ImagenIncidente) -> ImagenIncidenteOut:
    """Convierte una fila de ``imagenes_incidente`` al JSON que consume el frontend."""
    return ImagenIncidenteOut(
        id=imagen.id,
        ruta_relativa=imagen.ruta_relativa,
        url=url_publica(imagen.ruta_relativa),
        nombre_original=imagen.nombre_original,
        formato=imagen.formato,
        peso_bytes=imagen.peso_bytes,
        tipo_evidencia=imagen.tipo_evidencia,
    )


def _incidente_a_schema(incidente: Incidente) -> IncidenteOut:
    """Arma la respuesta completa del incidente con autor, departamento e imágenes."""
    return IncidenteOut(
        id=incidente.id,
        usuario_id=incidente.usuario_id,
        autor_nombre=incidente.autor.nombre_completo if incidente.autor else "",
        departamento_id=incidente.departamento_id,
        departamento_nombre=incidente.departamento.nombre if incidente.departamento else "",
        titulo=incidente.titulo,
        descripcion=incidente.descripcion,
        estado=incidente.estado,
        latitud=float(incidente.latitud),
        longitud=float(incidente.longitud),
        referencia_lugar=incidente.referencia_lugar,
        fecha_publicacion=incidente.fecha_publicacion,
        fecha_actualizacion=incidente.fecha_actualizacion,
        fecha_resolucion=incidente.fecha_resolucion,
        resuelto_por_usuario_id=incidente.resuelto_por_usuario_id,
        imagenes=[_imagen_a_schema(imagen) for imagen in incidente.imagenes],
    )


def validar_datos_incidente(
    titulo: Annotated[str, Form(min_length=3, max_length=200)],
    descripcion: Annotated[str, Form(min_length=5, max_length=5000)],
    departamento_id: Annotated[int, Form(gt=0)],
    latitud: Annotated[float, Form(ge=-90, le=90)],
    longitud: Annotated[float, Form(ge=-180, le=180)],
    referencia_lugar: Annotated[str | None, Form(max_length=150)] = None,
) -> IncidenteCreate:
    """Recibe los campos del formulario y aplica la validación del campus con Pydantic."""
    try:
        return IncidenteCreate(
            titulo=titulo,
            descripcion=descripcion,
            departamento_id=departamento_id,
            latitud=latitud,
            longitud=longitud,
            referencia_lugar=referencia_lugar,
        )
    except ValidationError as exc:
        detalles = [
            {
                "loc": ["body", *error.get("loc", ())],
                "msg": error.get("msg", "Dato inválido"),
                "type": error.get("type", "value_error"),
            }
            for error in exc.errors()
        ]
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=detalles,
        ) from exc


@router.post(
    "",
    response_model=IncidenteOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un reporte de incidente con una fotografía",
)
async def crear_incidente(
    datos: Annotated[IncidenteCreate, Depends(validar_datos_incidente)],
    foto: Annotated[UploadFile, File(description="Fotografía del incidente (JPEG, PNG o WEBP)")],
    token_data: Annotated[dict, Depends(requiere_creador_de_reporte)],
    db: Annotated[Session, Depends(get_db)],
) -> IncidenteOut:
    """Registra un reporte creado por un alumno o profesor.

    - Requiere ``Authorization: Bearer <token>``.
    - Solo los roles ``alumno`` y ``profesor`` pueden crear reportes.
    - Recibe ``multipart/form-data`` con los datos del reporte y la foto.
    - Valida que las coordenadas estén dentro del campus y que la imagen sea real.
    - Si falla la inserción en MySQL, borra la foto recién guardada.
    """
    usuario = db.get(Usuario, token_data["usuario_id"])
    if usuario is None or not usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no válido o inactivo",
        )

    departamento = db.get(Departamento, datos.departamento_id)
    if departamento is None or not departamento.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El departamento seleccionado no existe o está inactivo",
        )

    try:
        imagen_guardada = await guardar_imagen(foto)
    except ImagenDemasiadoGrandeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=str(exc),
        ) from exc
    except FormatoImagenInvalidoError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=str(exc),
        ) from exc
    except ErrorAlmacenamiento as exc:
        logger.exception("Error inesperado al guardar la imagen")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo guardar la imagen del incidente",
        ) from exc

    incidente = Incidente(
        usuario_id=usuario.id,
        departamento_id=departamento.id,
        titulo=datos.titulo,
        descripcion=datos.descripcion,
        estado="no_completado",
        latitud=datos.latitud,
        longitud=datos.longitud,
        referencia_lugar=datos.referencia_lugar,
    )
    incidente.imagenes.append(
        ImagenIncidente(
            ruta_relativa=imagen_guardada.ruta_relativa,
            nombre_original=imagen_guardada.nombre_original,
            formato=imagen_guardada.formato,
            peso_bytes=imagen_guardada.peso_bytes,
            tipo_evidencia="reporte",
        )
    )

    try:
        db.add(incidente)
        db.commit()
        db.refresh(incidente)
    except SQLAlchemyError as exc:
        db.rollback()
        eliminar_imagen(imagen_guardada.ruta_relativa)
        logger.exception("No se pudo registrar el incidente en MySQL")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo registrar el incidente en la base de datos",
        ) from exc

    return _incidente_a_schema(incidente)
