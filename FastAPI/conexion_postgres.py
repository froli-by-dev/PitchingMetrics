
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base

# Cargar las variables del archivo .env
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("No se encontró DATABASE_URL en el archivo .env")

# Conexión con PostgreSQL
engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True
)

# Sesiones para consultar y modificar la base de datos
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base para los modelos de SQLAlchemy
Base = declarative_base()


# Prueba de conexión

# Prueba de conexión
if __name__ == "__main__":
    try:
        with engine.connect() as connection:
            print("¡Conexión exitosa!")
            
            
            resultado = connection.execute(text("""
                SELECT table_name, column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = 'pitching_metrics'
                AND table_name IN ('pitchers', 'coaches', 'organizations')
                ORDER BY table_name, ordinal_position;
                """))

            print("\\nESTRUCTURA DE LAS TABLAS:")

            for fila in resultado:
                print(f"{fila[0]} | {fila[1]} | {fila[2]}")


            print("Tablas encontradas:")

            for fila in resultado:
                print("-", fila[0])

    except Exception as error:
        print("Error al conectar con PostgreSQL:")
        print(error)
