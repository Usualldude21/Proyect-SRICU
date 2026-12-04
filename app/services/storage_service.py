"""Servicio de almacenamiento local: validación de imágenes con Pillow, UUID4 y escritura por chunks.

Flujo de guardado:
1. Se recibe un ``UploadFile`` (multipart/form-data) y se escribe por bloques de 1 MB en un
   archivo temporal dentro de ``storage/incidentes/AAAA/MM/``.
2. Se corta la escritura si se supera ``MAX_UPLOAD_SIZE_MB``.
3. Pillow valida que el archivo sea realmente JPEG, PNG o WEBP (no basta con la extensión).
4. El temporal se renombra a ``<uuid4>.<ext>`` para evitar colisiones.
5. Se devuelve la ruta relativa con barras ``/`` lista para guardarse en MySQL y usarse en URLs.
"""

from __future__ import annotations

import logging
import os
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import aiofiles
from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

from app.core.config import settings


logger = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 1024  # 1 MB por bloque
FORMATOS_PERMITIDOS = {
    "JPEG": "jpg",
    "PNG": "png",
    "WEBP": "webp",
}
MIME_TYPES_PERMITIDOS = {
    "image/jpeg",
    "image/jpg",
    "image/pjpeg",
    "image/png",
    "image/webp",
    # Algunos clientes (PHP/cURL) envían el archivo sin un MIME específico.
    "application/octet-stream",
    "",
}


class ErrorAlmacenamiento(Exception):
    """Error base del servicio de almacenamiento."""


class ImagenDemasiadoGrandeError(ErrorAlmacenamiento):
    """La imagen supera el límite configurado en MAX_UPLOAD_SIZE_MB."""


class FormatoImagenInvalidoError(ErrorAlmacenamiento):
    """El archivo no es una imagen real o su formato no está permitido."""


@dataclass(frozen=True)
class ImagenGuardada:
    """Resultado de guardar una imagen en disco."""

    ruta_relativa: str
    nombre_original: str
    formato: str
    peso_bytes: int
    ruta_absoluta: Path


def _limite_bytes() -> int:
    """Tamaño máximo permitido por imagen, expresado en bytes."""
    return settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024


def _limpiar_nombre_original(nombre: str | None, formato: str) -> str:
    """Normaliza el nombre original para guardarlo en MySQL sin rutas ni caracteres raros."""
    # Los navegadores pueden enviar rutas tipo "C:\fakepath\foto.jpg".
    base = (nombre or "").replace("\\", "/").replace("\x00", "")
    base = Path(base).name.strip()
    if not base:
        base = f"imagen.{formato}"
    return base[:255]


def _validar_imagen(ruta: Path) -> str:
    """Abre la imagen con Pillow y devuelve su formato real (JPEG, PNG o WEBP)."""
    try:
        with Image.open(ruta) as imagen:
            formato = (imagen.format or "").upper()
            if formato not in FORMATOS_PERMITIDOS:
                raise FormatoImagenInvalidoError(
                    "Formato no permitido. Solo se aceptan imágenes JPEG, PNG o WEBP"
                )
            # verify() detecta archivos truncados o corruptos sin decodificar toda la imagen.
            imagen.verify()
            return formato
    except FormatoImagenInvalidoError:
        raise
    except UnidentifiedImageError as exc:
        raise FormatoImagenInvalidoError(
            "El archivo no es una imagen válida"
        ) from exc
    except Image.DecompressionBombError as exc:
        raise FormatoImagenInvalidoError(
            "La imagen es demasiado grande en resolución"
        ) from exc
    except (OSError, ValueError, SyntaxError) as exc:
        raise FormatoImagenInvalidoError(
            "La imagen está dañada o no se puede leer"
        ) from exc


async def guardar_imagen(archivo: UploadFile) -> ImagenGuardada:
    """Valida y guarda una imagen pesada por bloques, devolviendo sus datos para MySQL.

    Lanza ``ImagenDemasiadoGrandeError`` si supera el límite y
    ``FormatoImagenInvalidoError`` si no es una imagen JPEG/PNG/WEBP real.
    """
    if archivo is None or not archivo.filename:
        raise FormatoImagenInvalidoError("No se recibió ninguna imagen válida")

    content_type = (archivo.content_type or "").split(";")[0].strip().lower()
    if content_type not in MIME_TYPES_PERMITIDOS:
        raise FormatoImagenInvalidoError(
            "El archivo debe ser una imagen JPEG, PNG o WEBP"
        )

    ahora = datetime.now()
    carpeta_destino = settings.incidentes_dir / f"{ahora.year:04d}" / f"{ahora.month:02d}"

    identificador = uuid.uuid4().hex
    ruta_temporal = carpeta_destino / f".{identificador}.tmp"
    limite = _limite_bytes()
    total_bytes = 0

    try:
        carpeta_destino.mkdir(parents=True, exist_ok=True)

        async with aiofiles.open(ruta_temporal, "wb") as destino:
            while True:
                bloque = await archivo.read(CHUNK_SIZE)
                if not bloque:
                    break
                total_bytes += len(bloque)
                if total_bytes > limite:
                    raise ImagenDemasiadoGrandeError(
                        f"La imagen supera el límite de {settings.MAX_UPLOAD_SIZE_MB} MB"
                    )
                await destino.write(bloque)

        if total_bytes == 0:
            raise FormatoImagenInvalidoError("La imagen está vacía")

        formato = _validar_imagen(ruta_temporal)
        extension = FORMATOS_PERMITIDOS[formato]
        ruta_final = carpeta_destino / f"{identificador}.{extension}"

        # os.replace es atómico dentro del mismo sistema de archivos.
        os.replace(ruta_temporal, ruta_final)

        ruta_relativa = ruta_final.relative_to(settings.incidentes_dir).as_posix()
        return ImagenGuardada(
            ruta_relativa=ruta_relativa,
            nombre_original=_limpiar_nombre_original(archivo.filename, extension),
            formato=extension,
            peso_bytes=total_bytes,
            ruta_absoluta=ruta_final,
        )
    except ErrorAlmacenamiento:
        raise
    except OSError as exc:
        logger.exception("No se pudo escribir la imagen en %s", carpeta_destino)
        raise ErrorAlmacenamiento("No se pudo escribir la imagen en disco") from exc
    finally:
        # Si algo falló, no dejamos archivos temporales huérfanos.
        if ruta_temporal.exists():
            try:
                ruta_temporal.unlink()
            except OSError:
                logger.warning("No se pudo eliminar el temporal %s", ruta_temporal)


def eliminar_imagen(ruta_relativa: str) -> None:
    """Borra una imagen del disco de forma segura (sin permitir salir de storage/incidentes)."""
    if not ruta_relativa:
        return
    try:
        base = settings.incidentes_dir.resolve()
        ruta = (base / ruta_relativa).resolve()
        if ruta != base and base not in ruta.parents:
            logger.warning("Ruta de imagen fuera de storage/incidentes: %s", ruta_relativa)
            return
        ruta.unlink(missing_ok=True)
    except OSError:
        logger.exception("No se pudo eliminar la imagen %s", ruta_relativa)


def url_publica(ruta_relativa: str) -> str:
    """Convierte una ruta relativa de disco en la URL servida por ``/media``."""
    return f"/media/{ruta_relativa.lstrip('/')}"
