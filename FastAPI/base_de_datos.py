from datetime import datetime

from sqlalchemy import (
    Column,
    String,
    Text,
    Date,
    DateTime,
    Numeric,
    SmallInteger,
    Float,
    ForeignKey,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from conexion_postgres import Base, engine, SessionLocal


# ==========================================
# 1. MODELO: PITCHERS
# ==========================================

class Pitcher(Base):
    __tablename__ = "pitchers"
    __table_args__ = {"schema": "pitching_metrics"}

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    username = Column(String(30), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(Text, nullable=False)
    full_name = Column(String(180), nullable=False)

    avatar_url = Column(Text, nullable=True)
    birth_date = Column(Date, nullable=True)
    account_status = Column(String(20), nullable=False, default="active")

    created_at = Column(DateTime(timezone=False), nullable=False)
    updated_at = Column(DateTime(timezone=False), nullable=False)

    height_cm = Column(Numeric, nullable=True)
    weight_kg = Column(Numeric, nullable=True)
    throwing_hand = Column(String, nullable=True)
    experience_level = Column(String, nullable=True)

    analisis = relationship(
        "AnalisisBiomecanico",
        back_populates="pitcher",
        cascade="all, delete-orphan"
    )


# ==========================================
# 2. MODELO: COACHES
# ==========================================

class Coach(Base):
    __tablename__ = "coaches"
    __table_args__ = {"schema": "pitching_metrics"}

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    username = Column(String(30), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(Text, nullable=False)
    full_name = Column(String(180), nullable=False)

    specialization = Column(String(120), nullable=True)
    experience_years = Column(SmallInteger, nullable=True)
    account_status = Column(String(20), nullable=False, default="active")

    created_at = Column(DateTime(timezone=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False)


# ==========================================
# 3. MODELO: ORGANIZATIONS
# ==========================================

class Organization(Base):
    __tablename__ = "organizations"
    __table_args__ = {"schema": "pitching_metrics"}

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    username = Column(String(30), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(Text, nullable=False)
    organization_name = Column(String(180), nullable=False)

    avatar_url = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    account_status = Column(String(20), nullable=False, default="active")

    created_at = Column(DateTime(timezone=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False)


# ==========================================
# 4. MODELO: ANÁLISIS BIOMECÁNICO
# ==========================================
# Este modelo conserva los campos que utiliza main.py.
# Primero debemos crear esta tabla en PostgreSQL.

class AnalisisBiomecanico(Base):
    __tablename__ = "analisis_biomecanico"
    __table_args__ = {"schema": "pitching_metrics"}

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    pitcher_id = Column(
        UUID(as_uuid=True),
        ForeignKey("pitching_metrics.pitchers.id"),
        nullable=False
    )

    fecha = Column(
        DateTime(timezone=False),
        default=datetime.now,
        nullable=False
    )

    angulo_codo = Column(Float, nullable=False)
    angulo_hombro = Column(Float, nullable=False)
    sugerencia = Column(String(500), nullable=False)

    pitcher = relationship("Pitcher", back_populates="analisis")
