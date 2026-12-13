import os
from pathlib import Path

from dotenv import load_dotenv
import psycopg2


def _buscar_env():
    """Busca el archivo .env subiendo directorios desde este archivo hasta la raíz del proyecto."""
    archivo = Path(__file__).resolve()
    for padre in archivo.parents:
        candidato = padre / ".env"
        if candidato.exists():
            return candidato
    return None


def get_conexion():
    """Abre una conexión a Supabase con psycopg2 usando sslmode=require.

    Lee DATABASE_URL de .env (python-dotenv) o del entorno (Vercel).
    Nunca imprime la cadena de conexión ni la contraseña.
    """
    env_path = _buscar_env()
    if env_path:
        load_dotenv(env_path)

    database_url = os.getenv("DATABASE_URL")
    if not database_url or database_url.strip() == "":
        raise RuntimeError("DATABASE_URL no está configurada")

    # Nunca mostrar la cadena de conexión ni la contraseña
    print("Conexión a Supabase (cadena oculta por seguridad).")

    # Asegurar sslmode=require sin duplicar si ya existe
    if "sslmode=" not in database_url:
        separador = "&" if "?" in database_url else "?"
        database_url = f"{database_url}{separador}sslmode=require"

    conn = psycopg2.connect(database_url)
    conn.autocommit = True
    return conn


def cerrar_conexion(conn):
    """Cierra la conexión si está abierta."""
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
