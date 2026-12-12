from flask import Blueprint, jsonify, render_template, request

from ..models.db import get_conexion, cerrar_conexion
from ..models import consultas

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    """Entrega la página principal del tablero."""
    return render_template("index.html")


@bp.route("/api/filtros")
def filtros():
    """Entrega los años y estados disponibles para los filtros."""
    conn = get_conexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT DISTINCT anio FROM estrella.dim_fecha ORDER BY anio")
            años = [r[0] for r in cur.fetchall()]
            cur.execute("SELECT DISTINCT estado FROM estrella.dim_cliente ORDER BY estado")
            estados = [r[0] for r in cur.fetchall()]
        return jsonify({"años": años, "estados": estados})
    except Exception as e:
        return jsonify({"error": f"Error al obtener filtros: {str(e)}"}), 500
    finally:
        cerrar_conexion(conn)


@bp.route("/api/datos")
def datos():
    """Entrega en un solo JSON todos los indicadores y las 7 preguntas."""
    anio = request.args.get("anio", type=int)
    estado = request.args.get("estado", type=str)

    conn = get_conexion()
    try:
        resultado = {
            "indicadores": consultas.obtener_indicadores(conn, anio, estado),
            "ventas_por_mes": consultas.obtener_ventas_por_mes(conn, anio, estado),
            "categorias": consultas.obtener_categorias(conn, anio, estado),
            "estados": consultas.obtener_estados(conn, anio, estado),
            "pagos": consultas.obtener_pagos(conn, anio, estado),
            "entrega_por_mes": consultas.obtener_entrega_por_mes(conn, anio, estado),
            "satisfaccion": consultas.obtener_satisfaccion(conn, anio, estado),
            "vendedores": consultas.obtener_vendedores(conn, anio, estado),
        }
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"error": f"Error al consultar la base de datos: {str(e)}"}), 500
    finally:
        cerrar_conexion(conn)


@bp.route("/salud")
def salud():
    """Responde si la conexión a Supabase funciona, sin mostrar la cadena."""
    conn = get_conexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        return jsonify({"estado": "ok", "mensaje": "Conexión a Supabase correcta"})
    except Exception as e:
        return jsonify({"estado": "error", "mensaje": "No se pudo conectar a la base de datos"}), 500
    finally:
        cerrar_conexion(conn)
