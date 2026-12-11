"""Configuración global: carga .env, coordenadas límite del campus y rutas multiplataforma con pathlib."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Variables de entorno y rutas base del proyecto."""

    DATABASE_URL: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 480

    CAMPUS_MIN_LAT: float
    CAMPUS_MAX_LAT: float
    CAMPUS_MIN_LNG: float
    CAMPUS_MAX_LNG: float

    MAX_UPLOAD_SIZE_MB: int = 25
    CORS_ORIGINS: str = "http://localhost:8080,http://localhost,http://127.0.0.1:8080"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def storage_dir(self) -> Path:
        """Directorio raíz de almacenamiento local."""
        return BASE_DIR / "storage"

    @property
    def incidentes_dir(self) -> Path:
        """Directorio donde se guardan las fotografías de los incidentes."""
        return self.storage_dir / "incidentes"

    @property
    def map_tiles_dir(self) -> Path:
        """Directorio donde se alojan los mosaicos offline de OpenStreetMap."""
        return self.storage_dir / "map_tiles"

    @property
    def cors_origins_list(self) -> list[str]:
        """Lista de orígenes permitidos para CORS."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    def ensure_storage_dirs(self) -> None:
        """Crea las carpetas de almacenamiento local si no existen."""
        self.incidentes_dir.mkdir(parents=True, exist_ok=True)
        self.map_tiles_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
