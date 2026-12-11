"""Rutas de incidentes: creación, feed, detalle, votos, comentarios y cierre."""

import logging
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.security import (
    obtener_usuario_actual,
    requiere_creador_de_reporte,
    requiere_departamento,
)
from app.db.database import get_db
from app.db.models import (
    Comentario,
    Departamento,
    ImagenIncidente,
    Incidente,
    Usuario,
    VotoIncidente,
)
from app.schemas.comentario_schema import ComentarioCreate, ComentarioOut
from app.schemas.incidente_schema import (
    ImagenIncidenteOut,
    IncidenteCreate,
    IncidenteDetalle,
    IncidenteOut,
    IncidenteResumen,
    PaginaIncidentes,
    VotoEstado,
    VotoRequest,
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


# ==========================================================
# Fase 3: feed, detalle, votos, comentarios y cierre
# ==========================================================


def _contar_votos(db: Session, ids: list[int]) -> dict[int, int]:
    """Total de votos de apoyo agrupados por incidente."""
    if not ids:
        return {}
    filas = db.execute(
        select(VotoIncidente.incidente_id, func.count().label("total"))
        .where(VotoIncidente.incidente_id.in_(ids))
        .group_by(VotoIncidente.incidente_id)
    ).all()
    return {incidente_id: total for incidente_id, total in filas}


def _contar_comentarios(db: Session, ids: list[int]) -> dict[int, int]:
    """Número de comentarios por incidente (para el feed)."""
    if not ids:
        return {}
    filas = db.execute(
        select(Comentario.incidente_id, func.count().label("total"))
        .where(Comentario.incidente_id.in_(ids))
        .group_by(Comentario.incidente_id)
    ).all()
    return {incidente_id: total for incidente_id, total in filas}


def _votos_del_usuario(db: Session, usuario_id: int, ids: list[int]) -> set[int]:
    """IDs de incidente que el usuario ya votó."""
    if not ids:
        return set()
    filas = db.execute(
        select(VotoIncidente.incidente_id).where(
            VotoIncidente.usuario_id == usuario_id,
            VotoIncidente.incidente_id.in_(ids),
        )
    ).scalars().all()
    return set(filas)


def _obtener_incidente(db: Session, incidente_id: int) -> Incidente:
    """Carga un incidente con sus relaciones o lanza 404."""
    incidente = db.execute(
        select(Incidente)
        .options(
            selectinload(Incidente.autor),
            selectinload(Incidente.departamento),
            selectinload(Incidente.imagenes),
        )
        .where(Incidente.id == incidente_id)
    ).scalar_one_or_none()
    if incidente is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El incidente solicitado no existe",
        )
    return incidente


def _resumen_desde_incidente(
    incidente: Incidente,
    total_votos: int = 0,
    voto_propio: bool = False,
    total_comentarios: int = 0,
) -> IncidenteResumen:
    """Construye el elemento del feed a partir del ORM."""
    portada = next(
        (url_publica(imagen.ruta_relativa) for imagen in incidente.imagenes),
        None,
    )
    return IncidenteResumen(
        id=incidente.id,
        usuario_id=incidente.usuario_id,
        autor_nombre=incidente.autor.nombre_completo if incidente.autor else "",
        departamento_id=incidente.departamento_id,
        departamento_nombre=(
            incidente.departamento.nombre if incidente.departamento else ""
        ),
        titulo=incidente.titulo,
        descripcion=incidente.descripcion,
        estado=incidente.estado,
        latitud=float(incidente.latitud),
        longitud=float(incidente.longitud),
        referencia_lugar=incidente.referencia_lugar,
        fecha_publicacion=incidente.fecha_publicacion,
        fecha_actualizacion=incidente.fecha_actualizacion,
        fecha_resolucion=incidente.fecha_resolucion,
        imagen_portada=portada,
        total_votos=total_votos,
        voto_propio=voto_propio,
        total_comentarios=total_comentarios,
    )


@router.get("", response_model=PaginaIncidentes, summary="Feed de incidentes")
def listar_incidentes(
    token_data: Annotated[dict, Depends(obtener_usuario_actual)],
    db: Annotated[Session, Depends(get_db)],
    estado: str | None = Query(
        None, pattern="^(no_completado|completado)$", description="Filtro por estado"
    ),
    departamento_id: int | None = Query(None, gt=0, description="Filtro por departamento"),
    busqueda: str | None = Query(
        None, max_length=200, description="Búsqueda libre en título y descripción"
    ),
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(10, ge=1, le=50),
) -> PaginaIncidentes:
    """Lista paginada de reportes con filtros, votos y comentarios.

    - Requiere ``Authorization: Bearer <token>`` (cualquier rol).
    - Ordena por fecha de publicación, lo más reciente primero.
    """
    condiciones = []
    if estado:
        condiciones.append(Incidente.estado == estado)
    if departamento_id:
        condiciones.append(Incidente.departamento_id == departamento_id)
    if busqueda:
        termino = f"%{busqueda.strip()}%"
        condiciones.append(
            (Incidente.titulo.like(termino)) | (Incidente.descripcion.like(termino))
        )

    consulta = select(Incidente)
    if condiciones:
        consulta = consulta.where(*condiciones)

    total = db.scalar(select(func.count()).select_from(consulta.subquery())) or 0
    total_paginas = max(1, -(-total // por_pagina))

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
    comentarios = _contar_comentarios(db, ids)
    propios = _votos_del_usuario(db, token_data["usuario_id"], ids)

    items = [
        _resumen_desde_incidente(
            incidente,
            total_votos=votos.get(incidente.id, 0),
            voto_propio=incidente.id in propios,
            total_comentarios=comentarios.get(incidente.id, 0),
        )
        for incidente in incidentes
    ]
    return PaginaIncidentes(
        items=items,
        total=total,
        pagina=pagina,
        por_pagina=por_pagina,
        total_paginas=total_paginas,
    )


def _detalle_desde_incidente(
    db: Session, incidente: Incidente, usuario_id: int
) -> IncidenteDetalle:
    """Arma la respuesta completa con votos y comentarios ordenados."""
    total_votos = db.scalar(
        select(func.count()).where(VotoIncidente.incidente_id == incidente.id)
    ) or 0
    voto_propio = db.scalar(
        select(func.count()).where(
            VotoIncidente.incidente_id == incidente.id,
            VotoIncidente.usuario_id == usuario_id,
        )
    )
    filas = db.execute(
        select(Comentario, Usuario)
        .join(Usuario, Comentario.usuario_id == Usuario.id)
        .where(Comentario.incidente_id == incidente.id)
        .order_by(Comentario.fecha_comentario.asc())
    ).all()
    comentarios = [
        ComentarioOut(
            id=comentario.id,
            incidente_id=comentario.incidente_id,
            usuario_id=comentario.usuario_id,
            autor_nombre=autor.nombre_completo,
            autor_rol=autor.rol,
            contenido=comentario.contenido,
            es_nota_oficial=comentario.es_nota_oficial,
            fecha_comentario=comentario.fecha_comentario,
        )
        for comentario, autor in filas
    ]
    base = _incidente_a_schema(incidente)
    return IncidenteDetalle(
        **base.model_dump(),
        total_votos=total_votos,
        voto_propio=bool(voto_propio),
        comentarios=comentarios,
    )


@router.get(
    "/{incidente_id}",
    response_model=IncidenteDetalle,
    summary="Detalle de un incidente con su hilo de comentarios",
)
def obtener_incidente(
    incidente_id: int,
    token_data: Annotated[dict, Depends(obtener_usuario_actual)],
    db: Annotated[Session, Depends(get_db)],
) -> IncidenteDetalle:
    """Devuelve un reporte completo con imágenes, votos y seguimiento."""
    incidente = _obtener_incidente(db, incidente_id)
    return _detalle_desde_incidente(db, incidente, token_data["usuario_id"])


@router.post(
    "/{incidente_id}/voto",
    response_model=VotoEstado,
    summary="Apoyar un incidente (1 voto por usuario)",
)
def votar_incidente(
    incidente_id: int,
    token_data: Annotated[dict, Depends(obtener_usuario_actual)],
    db: Annotated[Session, Depends(get_db)],
) -> VotoEstado:
    """Registra el voto de apoyo del usuario autenticado (idempotente)."""
    incidente = _obtener_incidente(db, incidente_id)

    existe = db.scalar(
        select(func.count()).where(
            VotoIncidente.usuario_id == token_data["usuario_id"],
            VotoIncidente.incidente_id == incidente.id,
        )
    )
    if not existe:
        db.add(
            VotoIncidente(
                usuario_id=token_data["usuario_id"],
                incidente_id=incidente.id,
            )
        )
        try:
            db.commit()
        except SQLAlchemyError as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya registraste tu voto para este incidente",
            ) from exc

    total = db.scalar(
        select(func.count()).where(VotoIncidente.incidente_id == incidente.id)
    )
    return VotoEstado(
        incidente_id=incidente.id,
        total_votos=total or 0,
        voto_propio=True,
    )


@router.delete(
    "/{incidente_id}/voto",
    response_model=VotoEstado,
    summary="Quitar el voto de apoyo",
)
def quitar_voto(
    incidente_id: int,
    token_data: Annotated[dict, Depends(obtener_usuario_actual)],
    db: Annotated[Session, Depends(get_db)],
) -> VotoEstado:
    """Elimina el voto del usuario autenticado sobre el incidente."""
    incidente = _obtener_incidente(db, incidente_id)

    db.query(VotoIncidente).filter(
        VotoIncidente.usuario_id == token_data["usuario_id"],
        VotoIncidente.incidente_id == incidente.id,
    ).delete(synchronize_session=False)
    db.commit()

    total = db.scalar(
        select(func.count()).where(VotoIncidente.incidente_id == incidente.id)
    )
    return VotoEstado(
        incidente_id=incidente.id,
        total_votos=total or 0,
        voto_propio=False,
    )


# Alias de compatibilidad solicitado en el cronograma: POST /votar
router_votos = APIRouter(prefix="/votar", tags=["Incidentes"])


@router_votos.post(
    "",
    response_model=VotoEstado,
    summary="Apoyar un incidente (alias POST /votar)",
)
def votar_incidente_alias(
    payload: VotoRequest,
    token_data: Annotated[dict, Depends(obtener_usuario_actual)],
    db: Annotated[Session, Depends(get_db)],
) -> VotoEstado:
    """Alias del voto anidado; recibe ``{"incidente_id": N}`` en el cuerpo JSON."""
    return votar_incidente(payload.incidente_id, token_data, db)


@router.get(
    "/{incidente_id}/comentarios",
    response_model=list[ComentarioOut],
    summary="Hilo de comentarios de un incidente",
)
def listar_comentarios(
    incidente_id: int,
    token_data: Annotated[dict, Depends(obtener_usuario_actual)],
    db: Annotated[Session, Depends(get_db)],
) -> list[ComentarioOut]:
    """Comentarios cronológicos; los de departamento se marcan como nota oficial."""
    incidente = _obtener_incidente(db, incidente_id)
    filas = db.execute(
        select(Comentario, Usuario)
        .join(Usuario, Comentario.usuario_id == Usuario.id)
        .where(Comentario.incidente_id == incidente.id)
        .order_by(Comentario.fecha_comentario.asc())
    ).all()
    return [
        ComentarioOut(
            id=comentario.id,
            incidente_id=comentario.incidente_id,
            usuario_id=comentario.usuario_id,
            autor_nombre=autor.nombre_completo,
            autor_rol=autor.rol,
            contenido=comentario.contenido,
            es_nota_oficial=comentario.es_nota_oficial,
            fecha_comentario=comentario.fecha_comentario,
        )
        for comentario, autor in filas
    ]


@router.post(
    "/{incidente_id}/comentarios",
    response_model=ComentarioOut,
    status_code=status.HTTP_201_CREATED,
    summary="Publicar un comentario o nota oficial",
)
def crear_comentario(
    incidente_id: int,
    payload: ComentarioCreate,
    token_data: Annotated[dict, Depends(obtener_usuario_actual)],
    db: Annotated[Session, Depends(get_db)],
) -> ComentarioOut:
    """Agrega un comentario al hilo; el personal de departamento genera notas oficiales."""
    incidente = _obtener_incidente(db, incidente_id)
    usuario = db.get(Usuario, token_data["usuario_id"])
    if usuario is None or not usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no válido o inactivo",
        )

    comentario = Comentario(
        incidente_id=incidente.id,
        usuario_id=usuario.id,
        contenido=payload.contenido,
        es_nota_oficial=usuario.rol == "departamento",
    )
    db.add(comentario)
    try:
        db.commit()
        db.refresh(comentario)
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("No se pudo guardar el comentario")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo guardar el comentario",
        ) from exc

    return ComentarioOut(
        id=comentario.id,
        incidente_id=comentario.incidente_id,
        usuario_id=comentario.usuario_id,
        autor_nombre=usuario.nombre_completo,
        autor_rol=usuario.rol,
        contenido=comentario.contenido,
        es_nota_oficial=comentario.es_nota_oficial,
        fecha_comentario=comentario.fecha_comentario,
    )


@router.patch(
    "/{incidente_id}/completar",
    response_model=IncidenteDetalle,
    summary="Marcar un incidente como completado con nota y evidencia opcional",
)
async def completar_incidente(
    incidente_id: int,
    token_data: Annotated[dict, Depends(requiere_departamento)],
    db: Annotated[Session, Depends(get_db)],
    foto_evidencia: Annotated[
        UploadFile | None,
        File(description="Fotografía de evidencia de la resolución (opcional)"),
    ] = None,
    comentario_cierre: Annotated[
        str | None,
        Form(max_length=2000, description="Nota de resolución (opcional)"),
    ] = None,
) -> IncidenteDetalle:
    """Cierra un reporte asignado al departamento del técnico autenticado.

    - Requiere rol ``departamento``; solo puede cerrar incidentes de su propia área.
    - Guarda una nota de resolución como comentario oficial si se envía.
    - Guarda la foto de evidencia con ``tipo_evidencia = resolucion``.
    """
    incidente = _obtener_incidente(db, incidente_id)

    if incidente.departamento_id != token_data.get("departamento_id"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo puedes completar incidentes de tu departamento",
        )
    if incidente.estado == "completado":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El incidente ya fue marcado como completado",
        )

    # Validar la nota antes de guardar la imagen para no dejar archivos huérfanos.
    nota_cierre: ComentarioCreate | None = None
    if comentario_cierre is not None and comentario_cierre.strip():
        try:
            nota_cierre = ComentarioCreate(contenido=comentario_cierre)
        except ValidationError as exc:
            detalles = [
                {
                    "loc": ["body", "comentario_cierre", *error.get("loc", ())],
                    "msg": error.get("msg", "Dato inválido"),
                    "type": error.get("type", "value_error"),
                }
                for error in exc.errors()
            ]
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=detalles,
            ) from exc

    imagen_evidencia = None
    if foto_evidencia is not None and foto_evidencia.filename:
        try:
            imagen_evidencia = await guardar_imagen(foto_evidencia)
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
            logger.exception("Error inesperado al guardar la evidencia")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="No se pudo guardar la imagen de evidencia",
            ) from exc

    incidente.estado = "completado"
    incidente.fecha_resolucion = datetime.now()
    incidente.resuelto_por_usuario_id = token_data["usuario_id"]

    if nota_cierre is not None:
        db.add(
            Comentario(
                incidente_id=incidente.id,
                usuario_id=token_data["usuario_id"],
                contenido=nota_cierre.contenido,
                es_nota_oficial=True,
            )
        )

    if imagen_evidencia is not None:
        incidente.imagenes.append(
            ImagenIncidente(
                ruta_relativa=imagen_evidencia.ruta_relativa,
                nombre_original=imagen_evidencia.nombre_original,
                formato=imagen_evidencia.formato,
                peso_bytes=imagen_evidencia.peso_bytes,
                tipo_evidencia="resolucion",
            )
        )

    try:
        db.commit()
        db.refresh(incidente)
    except SQLAlchemyError as exc:
        db.rollback()
        if imagen_evidencia is not None:
            eliminar_imagen(imagen_evidencia.ruta_relativa)
        logger.exception("No se pudo cerrar el incidente en MySQL")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo actualizar el incidente en la base de datos",
        ) from exc

    # Recarga con las relaciones frescas para la respuesta.
    db.refresh(incidente)
    incidente = _obtener_incidente(db, incidente.id)
    return _detalle_desde_incidente(db, incidente, token_data["usuario_id"])

@router.delete(
    "/{incidente_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar un incidente junto con sus comentarios, votos e imágenes",
)
def eliminar_incidente(
    incidente_id: int,
    token_data: Annotated[dict, Depends(requiere_departamento)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    """Elimina permanentemente un reporte asignado al departamento autenticado.

- Requiere rol ``departamento`` y pertenecer al área del incidente.
- Borra el registro en MySQL (``ON DELETE CASCADE`` elimina comentarios, votos e imágenes en BD).
- Elimina los archivos físicos de las fotografías en disco.
    """
    incidente = _obtener_incidente(db, incidente_id)

    if incidente.departamento_id != token_data.get("departamento_id"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo puedes eliminar incidentes de tu departamento",
        )

    rutas_imagenes = [imagen.ruta_relativa for imagen in incidente.imagenes]

    try:
        db.delete(incidente)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("No se pudo eliminar el incidente en MySQL")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo eliminar el incidente de la base de datos",
        ) from exc

    for ruta in rutas_imagenes:
        eliminar_imagen(ruta)
