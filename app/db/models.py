"""Modelos ORM de SQLAlchemy que mapean las tablas de MySQL."""

from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Departamento(Base):
    """Departamentos encargados de atender incidentes del campus."""

    __tablename__ = "departamentos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    descripcion: Mapped[str | None] = mapped_column(String(255), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    usuarios: Mapped[list["Usuario"]] = relationship(back_populates="departamento")
    incidentes: Mapped[list["Incidente"]] = relationship(back_populates="departamento")


class Usuario(Base):
    """Usuarios del sistema: alumno, profesor o personal de departamento."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    matricula_o_nomina: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    nombre_completo: Mapped[str] = mapped_column(String(150), nullable=False)
    correo: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    rol: Mapped[str] = mapped_column(
        Enum("alumno", "profesor", "departamento", name="rol_usuario"),
        nullable=False,
        default="alumno",
    )
    departamento_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("departamentos.id", ondelete="SET NULL"), nullable=True
    )
    fecha_registro: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    departamento: Mapped[Departamento | None] = relationship(back_populates="usuarios")
    incidentes_creados: Mapped[list["Incidente"]] = relationship(
        back_populates="autor", foreign_keys="Incidente.usuario_id"
    )
    incidentes_resueltos: Mapped[list["Incidente"]] = relationship(
        back_populates="resolutor", foreign_keys="Incidente.resuelto_por_usuario_id"
    )


class Incidente(Base):
    """Reportes de incidentes dentro del campus universitario."""

    __tablename__ = "incidentes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False
    )
    departamento_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("departamentos.id", ondelete="RESTRICT"), nullable=False
    )
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    estado: Mapped[str] = mapped_column(
        Enum("no_completado", "completado", name="estado_incidente"),
        nullable=False,
        default="no_completado",
    )
    latitud: Mapped[Decimal] = mapped_column(Numeric(10, 8), nullable=False)
    longitud: Mapped[Decimal] = mapped_column(Numeric(11, 8), nullable=False)
    referencia_lugar: Mapped[str | None] = mapped_column(String(150), nullable=True)
    fecha_publicacion: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
    fecha_resolucion: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    resuelto_por_usuario_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True
    )

    autor: Mapped[Usuario] = relationship(
        back_populates="incidentes_creados", foreign_keys=[usuario_id]
    )
    resolutor: Mapped[Usuario | None] = relationship(
        back_populates="incidentes_resueltos", foreign_keys=[resuelto_por_usuario_id]
    )
    departamento: Mapped[Departamento] = relationship(back_populates="incidentes")
    imagenes: Mapped[list["ImagenIncidente"]] = relationship(
        back_populates="incidente", cascade="all, delete-orphan"
    )


class ImagenIncidente(Base):
    """Imágenes adjuntas a un reporte o a su evidencia de resolución."""

    __tablename__ = "imagenes_incidente"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incidente_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("incidentes.id", ondelete="CASCADE"), nullable=False
    )
    ruta_relativa: Mapped[str] = mapped_column(String(255), nullable=False)
    nombre_original: Mapped[str] = mapped_column(String(255), nullable=False)
    formato: Mapped[str] = mapped_column(String(15), nullable=False)
    peso_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    tipo_evidencia: Mapped[str] = mapped_column(
        Enum("reporte", "resolucion", name="tipo_evidencia"),
        nullable=False,
        default="reporte",
    )
    fecha_subida: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    incidente: Mapped[Incidente] = relationship(back_populates="imagenes")


class VotoIncidente(Base):
    """Votos de apoyo por usuario e incidente (1 voto por usuario)."""

    __tablename__ = "votos_incidente"

    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True
    )
    incidente_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("incidentes.id", ondelete="CASCADE"), primary_key=True
    )
    fecha_voto: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Comentario(Base):
    """Comentarios y notas oficiales de seguimiento en incidentes."""

    __tablename__ = "comentarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incidente_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("incidentes.id", ondelete="CASCADE"), nullable=False
    )
    usuario_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False
    )
    contenido: Mapped[str] = mapped_column(Text, nullable=False)
    es_nota_oficial: Mapped[bool] = mapped_column(Boolean, default=False)
    fecha_comentario: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
