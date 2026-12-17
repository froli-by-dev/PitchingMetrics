
import os
from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    create_engine,
    Column,
    String,
    Text,
    Date,
    DateTime,
    Numeric,
    Float,
    SmallInteger,
    ForeignKey,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship, sessionmaker


# ==========================================
# 1. CONEXIÓN A POSTGRESQL
# ==========================================

DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/pitchingmetrics"
)

engine = create_engine(
    DB_URL,
    echo=False,
    pool_pre_ping=True,
    connect_args={
        "options": "-csearch_path=pitching_metrics,public"
    }
)

Base = declarative_base()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# ==========================================
# 2. REGISTRO GLOBAL DE USERNAMES
# ==========================================

class AccountUsername(Base):
    __tablename__ = "account_usernames"
    __table_args__ = {"schema": "public"}
    

    username = Column(String, primary_key=True)
    account_type = Column(String, nullable=False)
    account_id = Column(UUID(as_uuid=True), unique=True, nullable=False)

class AccountEmail(Base):
    __tablename__ = "account_emails"
    __table_args__ = {"schema": "public"}

    email = Column(String, primary_key=True)
    account_type = Column(String, nullable=False)
    account_id = Column(UUID(as_uuid=True), unique=True, nullable=False)

# ==========================================
# 3. MODELO PITCHER
# ==========================================

class Pitcher(Base):
    __tablename__ = "pitchers"
    __table_args__ = {"schema": "pitching_metrics"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    email = Column(String, nullable=False)
    password_hash = Column(Text, nullable=False)
    full_name = Column(String, nullable=False)

    avatar_url = Column(Text, nullable=True)
    birth_date = Column(Date, nullable=True)
    account_status = Column(String, nullable=False, default="active")

    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.now,
        onupdate=datetime.now
    )

    height_cm = Column(Numeric, nullable=True)
    weight_kg = Column(Numeric, nullable=True)
    throwing_hand = Column(String, nullable=True)
    experience_level = Column(String, nullable=True)

    username = Column(String, nullable=False)

    analisis = relationship(
        "AnalisisBiomecanico",
        back_populates="pitcher",
        cascade="all, delete-orphan"
    )


# ==========================================
# 4. MODELO COACH
# ==========================================

class Coach(Base):
    __tablename__ = "coaches"
    __table_args__ = {"schema": "pitching_metrics"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    username = Column(String, nullable=False)
    email = Column(String, nullable=False)
    password_hash = Column(Text, nullable=False)
    full_name = Column(String, nullable=False)

    specialization = Column(String, nullable=False)
    experience_years = Column(SmallInteger, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    account_status = Column(String, nullable=False, default="active")


# ==========================================
# 5. MODELO ORGANIZATION / ACADEMY
# ==========================================

class Organization(Base):
    __tablename__ = "organizations"
    __table_args__ = {"schema": "pitching_metrics"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    username = Column(String, nullable=False)
    email = Column(String, nullable=False)
    password_hash = Column(Text, nullable=False)

    organization_name = Column(String, nullable=False)
    avatar_url = Column(Text, nullable=True)
    description = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    account_status = Column(String, nullable=False, default="active")


# ==========================================
# 6. MODELO ANÁLISIS BIOMECÁNICO
# ==========================================

class AnalisisBiomecanico(Base):
    __tablename__ = "analisis_biomecanico"
    __table_args__ = {"schema": "pitching_metrics"}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    pitcher_id = Column(
        UUID(as_uuid=True),
        ForeignKey(Pitcher.__table__.c.id),
        nullable=False
    )


    video_filename = Column(String, nullable=True)
    angulo_codo = Column(Float, nullable=False)
    angulo_hombro = Column(Float, nullable=False)
    sugerencia = Column(String, nullable=False)

    inclinacion_torso = Column(Float, nullable=True)
    separacion_cadera_hombro = Column(Float, nullable=True)
    angulo_rodilla = Column(Float, nullable=True)
    distancia_zancada = Column(Float, nullable=True)
    tiempo_pie_a_liberacion = Column(Float, nullable=True)

    pitcher = relationship(
        "Pitcher",
        back_populates="analisis"
    )


# ==========================================
# 7. DEPENDENCIA DE BASE DE DATOS
# ==========================================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
