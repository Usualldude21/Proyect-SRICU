"""Esquemas Pydantic para autenticación, usuarios y roles."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LoginRequest(BaseModel):
    """Datos requeridos para iniciar sesión."""

    correo: str = Field(..., min_length=3, max_length=150)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("correo")
    @classmethod
    def normalizar_correo(cls, value: str) -> str:
        correo_limpio = value.strip().lower()
        if "@" not in correo_limpio:
            raise ValueError("El correo electrónico no tiene un formato válido")
        return correo_limpio


class UsuarioInfo(BaseModel):
    """Datos básicos del usuario autenticado."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    matricula_o_nomina: str
    nombre_completo: str
    correo: str
    rol: str
    departamento_id: int | None = None


class LoginResponse(BaseModel):
    """Respuesta JSON de POST /auth/login para el frontend en PHP."""

    access_token: str
    token_type: str = "bearer"
    usuario_id: int
    rol: str
    departamento_id: int | None = None
    usuario: UsuarioInfo
