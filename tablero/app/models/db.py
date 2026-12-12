import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv


def get_conexion():
    """Abre una conexión a Supabase leyendo DATABASE_URL de .env o del entorno.

    Busca el archivo .env en la raíz del proyecto. Si existe, lo carga con
    python-dotenv. En Vercel, la variable viene del entorno directamente.
    Siempre usa sslmode=require.
    """
    # Ruta al archivo .env en la raíz del proyecto (4 niveles arriba desde
    # tablero/app/models/db.py -> project_root)
    env_path = Path(__file__).resolve().parents[3] / ".env"
    if env_path.exists():
        load_dotenv(dotenv_path=str(env_path))

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL no está configurada")

    # Asegurar sslmode=require
    if "sslmode=" not in database_url:
        separator = "&" if "?" in database_url else "?"
        database_url = f"{database_url}{separator}sslmode=require"

    conn = psycopg2.connect(database_url)
    return conn


def cerrar_conexion(conn):
    """Cierra la conexión de forma segura."""
    if conn:
        conn.close()
