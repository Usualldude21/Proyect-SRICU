"""Seguridad: hashing/verificación de contraseñas (bcrypt) y generación/validación de tokens JWT."""

from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings


bearer_scheme = HTTPBearer(auto_error=False)


def hashear_password(password: str) -> str:
    """Genera el hash bcrypt de una contraseña en texto plano."""
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("La contraseña no puede exceder los 72 bytes")
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def verificar_password(password_plana: str, password_hash: str) -> bool:
    """Compara una contraseña en texto plano contra su hash bcrypt almacenado."""
    try:
        return bcrypt.checkpw(
            password_plana.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except ValueError:
        return False


def crear_access_token(
    usuario_id: int,
    rol: str,
    departamento_id: int | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """Crea un JWT firmado con usuario_id, rol y departamento_id en el payload."""
    expiracion = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    )
    payload: dict[str, Any] = {
        "sub": str(usuario_id),
        "usuario_id": usuario_id,
        "rol": rol,
        "departamento_id": departamento_id,
        "exp": expiracion,
    }
    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


def decodificar_token(token: str) -> dict[str, Any]:
    """Decodifica y valida un token JWT; lanza HTTP 401 si es inválido o expiró."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El token ha expirado",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if "usuario_id" not in payload or "rol" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token con estructura incompleta",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload


def obtener_usuario_actual(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any]:
    """Dependencia FastAPI que extrae y valida el usuario del header Authorization Bearer."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No autenticado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return decodificar_token(credentials.credentials)


ROLES_CREADORES_REPORTE = frozenset({"alumno", "profesor"})


def requiere_creador_de_reporte(
    token_data: dict[str, Any] = Depends(obtener_usuario_actual),
) -> dict[str, Any]:
    """Permite crear reportes únicamente a usuarios con rol ``alumno`` o ``profesor``."""
    if token_data.get("rol") not in ROLES_CREADORES_REPORTE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo los alumnos y profesores pueden crear reportes",
        )
    return token_data


def requiere_departamento(
    token_data: dict[str, Any] = Depends(obtener_usuario_actual),
) -> dict[str, Any]:
    """Permite el acceso únicamente a usuarios con rol ``departamento``."""
    if token_data.get("rol") != "departamento":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta acción es exclusiva del personal de departamento",
        )
    return token_data
