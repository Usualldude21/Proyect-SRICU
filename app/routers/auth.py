"""Rutas de autenticación: POST /auth/login y verificación de sesión."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import (
    crear_access_token,
    obtener_usuario_actual,
    verificar_password,
)
from app.db.database import get_db
from app.db.models import Usuario
from app.schemas.usuario_schema import LoginRequest, LoginResponse, UsuarioInfo


router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    """Autentica al usuario por correo y contraseña y devuelve su token JWT y rol."""
    usuario = (
        db.query(Usuario)
        .filter(func.lower(Usuario.correo) == payload.correo)
        .first()
    )

    if usuario is None or not verificar_password(payload.password, usuario.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos",
        )

    if not usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="La cuenta de usuario está desactivada",
        )

    token = crear_access_token(
        usuario_id=usuario.id,
        rol=usuario.rol,
        departamento_id=usuario.departamento_id,
    )

    return LoginResponse(
        access_token=token,
        usuario_id=usuario.id,
        rol=usuario.rol,
        departamento_id=usuario.departamento_id,
        usuario=UsuarioInfo.model_validate(usuario),
    )


@router.get("/me", response_model=UsuarioInfo)
def leer_usuario_actual(
    token_data: dict = Depends(obtener_usuario_actual),
    db: Session = Depends(get_db),
) -> UsuarioInfo:
    """Devuelve la información del usuario autenticado según el token Bearer."""
    usuario = db.query(Usuario).filter(Usuario.id == token_data["usuario_id"]).first()
    if usuario is None or not usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no válido o inactivo",
        )
    return UsuarioInfo.model_validate(usuario)
