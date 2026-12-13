from flask import Blueprint, request, jsonify, render_template

from ..models.db import get_conexion, cerrar_conexion
from ..models import consultas

bp = Blueprint("tablero", __name__)


@bp.route("/")
def index():
    """Entrega la página del tablero."""
    return render_template("index.html")


@bp.route("/api/filtros")
def filtros():
    """Entrega los años y estados disponibles para los filtros."""
    conn = None
    try:
        conn = get_conexion()
        datos = consultas.obtener_filtros(conn)
        return jsonify(datos)
    except Exception:
        return jsonify({"error": "No se pudieron obtener los filtros"}), 500
    finally:
        cerrar_conexion(conn)


@bp.route("/api/datos")
def datos():
    """Entrega todos los indicadores y respuestas a las 7 preguntas de negocio.

    Parámetros opcionales de query string: anio (int), estado (str).
    """
    conn = None
    try:
        conn = get_conexion()
        anio = request.args.get("anio", type=int)
        estado = request.args.get("estado", type=str)
        datos = consultas.obtener_todos_los_datos(conn, anio=anio, estado=estado)
        return jsonify(datos)
    except Exception:
        return jsonify({"error": "No se pudieron obtener los datos de la base de datos"}), 500
    finally:
        cerrar_conexion(conn)


@bp.route("/salud")
def salud():
    """Responde si la conexión a Supabase funciona. Nunca muestra la cadena de conexión."""
    conn = None
    try:
        conn = get_conexion()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        cur.close()
        return jsonify({"estado": "ok"})
    except Exception:
        return jsonify({"estado": "error", "detalle": "No se pudo conectar a la base de datos"}), 500
    finally:
        cerrar_conexion(conn)
