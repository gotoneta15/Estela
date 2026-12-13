from decimal import Decimal
from datetime import date

import psycopg2.extras


def _convertir_fila(fila):
    """Convierte una fila (dict) de psycopg2 a tipos serializables en JSON."""
    resultado = {}
    for clave, valor in fila.items():
        if isinstance(valor, Decimal):
            resultado[clave] = float(valor)
        elif isinstance(valor, date):
            resultado[clave] = valor.isoformat()
        else:
            resultado[clave] = valor
    return resultado


def _ejecutar(conn, sql, params=None):
    """Ejecuta una consulta SELECT con parámetros y devuelve lista de dicts."""
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(sql, params or [])
    filas = cur.fetchall()
    cur.close()
    return [_convertir_fila(f) for f in filas]


def _clausula_filtros(anio, estado, alias_fecha="df", alias_cliente="dc"):
    """Devuelve (clausula WHERE, lista de parametros) para filtros opcionales."""
    condiciones = []
    params = []
    if anio is not None:
        condiciones.append(f"{alias_fecha}.anio = %s")
        params.append(anio)
        condiciones.append(f"{alias_fecha}.anio = %s")  # para el IS NULL del patrón
        params.append(anio)
    else:
        condiciones.append("1 = 1")
    if estado is not None:
        condiciones.append(f"{alias_cliente}.estado = %s")
        params.append(estado)
        condiciones.append(f"{alias_cliente}.estado = %s")
        params.append(estado)
    else:
        condiciones.append("1 = 1")
    return " WHERE " + " AND ".join(condiciones), params


def _clausula_filtros_simple(anio, estado, alias_fecha="df", alias_cliente="dc"):
    """Devuelve (clausula WHERE, lista de parametros) usando patron IS NULL o valor."""
    condiciones = []
    params = []
    if anio is not None:
        condiciones.append(f"(%s IS NULL OR {alias_fecha}.anio = %s)")
        params.extend([anio, anio])
    if estado is not None:
        condiciones.append(f"(%s IS NULL OR {alias_cliente}.estado = %s)")
        params.extend([estado, estado])
    if condiciones:
        return " WHERE " + " AND ".join(condiciones), params
    return "", params


def _pedidos_filtrados_sql(anio, estado):
    """CTE que devuelve id_pedido distintos y fecha_compra de hechos_ventas con filtros aplicados."""
    where, params = _clausula_filtros_simple(anio, estado, "df", "dc")
    sql = f"""
        SELECT DISTINCT hv.id_pedido, hv.fecha_compra
        FROM estrella.hechos_ventas hv
        LEFT JOIN estrella.dim_fecha df ON hv.fecha_compra = df.fecha
        LEFT JOIN estrella.dim_cliente dc ON hv.id_cliente = dc.id_cliente
        {where}
    """
    return sql, params


# ============================================================
# Filtros
# ============================================================

def obtener_filtros(conn):
    """Devuelve los años y estados disponibles para los filtros."""
    anios = _ejecutar(
        conn,
        "SELECT DISTINCT anio FROM estrella.dim_fecha ORDER BY anio",
    )
    estados = _ejecutar(
        conn,
        "SELECT DISTINCT estado FROM estrella.dim_cliente ORDER BY estado",
    )
    return {
        "anios": [r["anio"] for r in anios],
        "estados": [r["estado"] for r in estados],
    }


# ============================================================
# Indicadores globales
# ============================================================

def obtener_indicadores(conn, anio=None, estado=None):
    """Calcula los indicadores globales del tablero."""
    where, params = _clausula_filtros_simple(anio, estado, "df", "dc")

    sql = f"""
        SELECT
            COALESCE(SUM(hv.precio), 0) AS ventas,
            COALESCE(SUM(hv.flete), 0) AS flete,
            COUNT(DISTINCT hv.id_pedido) AS pedidos,
            COUNT(DISTINCT dc.id_cliente_unico) AS clientes
        FROM estrella.hechos_ventas hv
        LEFT JOIN estrella.dim_fecha df ON hv.fecha_compra = df.fecha
        LEFT JOIN estrella.dim_cliente dc ON hv.id_cliente = dc.id_cliente
        {where}
    """
    fila = _ejecutar(conn, sql, params)[0]

    ventas = float(fila["ventas"] or 0)
    flete = float(fila["flete"] or 0)
    pedidos = int(fila["pedidos"] or 0)
    clientes = int(fila["clientes"] or 0)
    ticket_promedio = round(ventas / pedidos, 2) if pedidos > 0 else 0.0

    # Calificación promedio y entrega tardía se calculan por pedido
    pf_sql, pf_params = _pedidos_filtrados_sql(anio, estado)

    sql_cal = f"""
        WITH pedidos_filtrados AS (
            {pf_sql}
        )
        SELECT AVG(dp.calificacion) AS calificacion_promedio
        FROM pedidos_filtrados pf
        JOIN estrella.dim_pedido dp ON pf.id_pedido = dp.id_pedido
        WHERE dp.calificacion IS NOT NULL
    """
    fila_cal = _ejecutar(conn, sql_cal, pf_params)[0]
    calificacion_promedio = round(float(fila_cal["calificacion_promedio"] or 0), 2)

    sql_entrega = f"""
        WITH pedidos_filtrados AS (
            {pf_sql}
        ),
        pedidos_entrega AS (
            SELECT pf.id_pedido, dp.entrega_tardia
            FROM pedidos_filtrados pf
            JOIN estrella.dim_pedido dp ON pf.id_pedido = dp.id_pedido
            WHERE dp.dias_entrega IS NOT NULL
        )
        SELECT
            COUNT(*) AS total_con_entrega,
            COUNT(CASE WHEN entrega_tardia THEN 1 END) AS pedidos_tardios
        FROM pedidos_entrega
    """
    fila_ent = _ejecutar(conn, sql_entrega, pf_params)[0]
    total_con_entrega = int(fila_ent["total_con_entrega"] or 0)
    pedidos_tardios = int(fila_ent["pedidos_tardios"] or 0)
    porcentaje_entrega_tardia = (
        round(pedidos_tardios / total_con_entrega * 100, 2)
        if total_con_entrega > 0
        else 0.0
    )

    return {
        "ventas": round(ventas, 2),
        "flete": round(flete, 2),
        "pedidos": pedidos,
        "ticket_promedio": ticket_promedio,
        "clientes": clientes,
        "calificacion_promedio": calificacion_promedio,
        "porcentaje_entrega_tardia": porcentaje_entrega_tardia,
    }


# ============================================================
# Pregunta 1: Ventas y evolución mensual
# ============================================================

def obtener_ventas_por_mes(conn, anio=None, estado=None):
    where, params = _clausula_filtros_simple(anio, estado, "df", "dc")
    sql = f"""
        SELECT df.anio, df.mes, SUM(hv.precio) AS ventas
        FROM estrella.hechos_ventas hv
        JOIN estrella.dim_fecha df ON hv.fecha_compra = df.fecha
        LEFT JOIN estrella.dim_cliente dc ON hv.id_cliente = dc.id_cliente
        {where}
        GROUP BY df.anio, df.mes
        ORDER BY df.anio, df.mes
    """
    filas = _ejecutar(conn, sql, params)
    resultado = []
    for r in filas:
        mes = f"{r['anio']}-{r['mes']:02d}"
        resultado.append({"mes": mes, "ventas": round(float(r["ventas"] or 0), 2)})
    return resultado


# ============================================================
# Pregunta 2: Categorías (Pareto)
# ============================================================

def obtener_categorias(conn, anio=None, estado=None):
    where, params = _clausula_filtros_simple(anio, estado, "df", "dc")
    sql = f"""
        SELECT dp.categoria, SUM(hv.precio) AS ventas
        FROM estrella.hechos_ventas hv
        JOIN estrella.dim_producto dp ON hv.id_producto = dp.id_producto
        LEFT JOIN estrella.dim_fecha df ON hv.fecha_compra = df.fecha
        LEFT JOIN estrella.dim_cliente dc ON hv.id_cliente = dc.id_cliente
        {where}
        GROUP BY dp.categoria
        ORDER BY ventas DESC
        LIMIT 10
    """
    filas = _ejecutar(conn, sql, params)
    total_ventas = sum(float(r["ventas"] or 0) for r in filas)
    acumulado = 0.0
    resultado = []
    for r in filas:
        v = float(r["ventas"] or 0)
        acumulado += v
        pct_acum = round(acumulado / total_ventas * 100, 2) if total_ventas > 0 else 0.0
        resultado.append({
            "categoria": r["categoria"],
            "ventas": round(v, 2),
            "porcentaje_acumulado": pct_acum,
        })
    return resultado


# ============================================================
# Pregunta 3: Estados de clientes
# ============================================================

def obtener_estados(conn, anio=None, estado=None):
    where, params = _clausula_filtros_simple(anio, estado, "df", "dc")
    sql = f"""
        SELECT dc.estado, COUNT(DISTINCT dc.id_cliente_unico) AS clientes
        FROM estrella.hechos_ventas hv
        JOIN estrella.dim_cliente dc ON hv.id_cliente = dc.id_cliente
        LEFT JOIN estrella.dim_fecha df ON hv.fecha_compra = df.fecha
        {where}
        GROUP BY dc.estado
        ORDER BY clientes DESC
        LIMIT 10
    """
    filas = _ejecutar(conn, sql, params)
    return [
        {"estado": r["estado"], "clientes": int(r["clientes"] or 0)}
        for r in filas
    ]


# ============================================================
# Pregunta 4: Formas de pago (por pedido)
# ============================================================

def obtener_pagos(conn, anio=None, estado=None):
    pf_sql, pf_params = _pedidos_filtrados_sql(anio, estado)
    sql = f"""
        WITH pedidos_filtrados AS (
            {pf_sql}
        )
        SELECT dp.tipo_pago_principal AS tipo, COUNT(*) AS cantidad_pedidos
        FROM pedidos_filtrados pf
        JOIN estrella.dim_pedido dp ON pf.id_pedido = dp.id_pedido
        GROUP BY dp.tipo_pago_principal
        ORDER BY cantidad_pedidos DESC
    """
    filas = _ejecutar(conn, sql, pf_params)
    total = sum(int(r["cantidad_pedidos"] or 0) for r in filas)
    resultado = []
    for r in filas:
        cant = int(r["cantidad_pedidos"] or 0)
        pct = round(cant / total * 100, 2) if total > 0 else 0.0
        resultado.append({
            "tipo": r["tipo"],
            "porcentaje_pedidos": pct,
        })
    return resultado


# ============================================================
# Pregunta 5: Entrega a tiempo (por pedido, solo con dias_entrega)
# ============================================================

def obtener_entrega_por_mes(conn, anio=None, estado=None):
    pf_sql, pf_params = _pedidos_filtrados_sql(anio, estado)
    sql = f"""
        WITH pedidos_filtrados AS (
            {pf_sql}
        )
        SELECT df.anio, df.mes,
               AVG(dp.dias_entrega) AS dias_promedio,
               COUNT(*) AS total_con_entrega,
               COUNT(CASE WHEN dp.entrega_tardia THEN 1 END) AS pedidos_tardios
        FROM pedidos_filtrados pf
        JOIN estrella.dim_fecha df ON pf.fecha_compra = df.fecha
        JOIN estrella.dim_pedido dp ON pf.id_pedido = dp.id_pedido
        WHERE dp.dias_entrega IS NOT NULL
        GROUP BY df.anio, df.mes
        ORDER BY df.anio, df.mes
    """
    filas = _ejecutar(conn, sql, pf_params)
    resultado = []
    for r in filas:
        total = int(r["total_con_entrega"] or 0)
        tardios = int(r["pedidos_tardios"] or 0)
        pct_tardio = round(tardios / total * 100, 2) if total > 0 else 0.0
        resultado.append({
            "mes": f"{r['anio']}-{r['mes']:02d}",
            "dias_promedio": round(float(r["dias_promedio"] or 0), 2),
            "porcentaje_tardio": pct_tardio,
        })
    return resultado


# ============================================================
# Pregunta 6: Satisfacción y entrega tardía (por pedido)
# ============================================================

def obtener_satisfaccion(conn, anio=None, estado=None):
    pf_sql, pf_params = _pedidos_filtrados_sql(anio, estado)

    # Distribución de calificaciones 1-5
    sql_dist = f"""
        WITH pedidos_filtrados AS (
            {pf_sql}
        )
        SELECT dp.calificacion, COUNT(*) AS cantidad
        FROM pedidos_filtrados pf
        JOIN estrella.dim_pedido dp ON pf.id_pedido = dp.id_pedido
        WHERE dp.calificacion IS NOT NULL
        GROUP BY dp.calificacion
        ORDER BY dp.calificacion
    """
    filas_dist = _ejecutar(conn, sql_dist, pf_params)
    distribucion = {}
    for r in filas_dist:
        distribucion[str(r["calificacion"])] = int(r["cantidad"] or 0)

    # Promedio a tiempo vs tardía (solo pedidos con dias_entrega)
    sql_prom = f"""
        WITH pedidos_filtrados AS (
            {pf_sql}
        ),
        pedidos_entrega AS (
            SELECT dp.calificacion, dp.entrega_tardia
            FROM pedidos_filtrados pf
            JOIN estrella.dim_pedido dp ON pf.id_pedido = dp.id_pedido
            WHERE dp.dias_entrega IS NOT NULL AND dp.calificacion IS NOT NULL
        )
        SELECT
            AVG(CASE WHEN NOT entrega_tardia THEN calificacion END) AS promedio_a_tiempo,
            AVG(CASE WHEN entrega_tardia THEN calificacion END) AS promedio_tardio
        FROM pedidos_entrega
    """
    filas_prom = _ejecutar(conn, sql_prom, pf_params)[0]

    return {
        "distribucion": distribucion,
        "promedio_a_tiempo": round(float(filas_prom["promedio_a_tiempo"] or 0), 2),
        "promedio_tardio": round(float(filas_prom["promedio_tardio"] or 0), 2),
    }


# ============================================================
# Pregunta 7: Vendedores que más venden
# ============================================================

def obtener_vendedores(conn, anio=None, estado=None):
    where, params = _clausula_filtros_simple(anio, estado, "df", "dc")
    sql = f"""
        SELECT dv.id_vendedor, dv.ciudad, dv.estado,
               SUM(hv.precio) AS ventas,
               COUNT(DISTINCT hv.id_pedido) AS pedidos
        FROM estrella.hechos_ventas hv
        JOIN estrella.dim_vendedor dv ON hv.id_vendedor = dv.id_vendedor
        LEFT JOIN estrella.dim_fecha df ON hv.fecha_compra = df.fecha
        LEFT JOIN estrella.dim_cliente dc ON hv.id_cliente = dc.id_cliente
        {where}
        GROUP BY dv.id_vendedor, dv.ciudad, dv.estado
        ORDER BY ventas DESC
        LIMIT 10
    """
    filas = _ejecutar(conn, sql, params)
    return [
        {
            "id_vendedor": r["id_vendedor"],
            "ciudad": r["ciudad"],
            "estado": r["estado"],
            "ventas": round(float(r["ventas"] or 0), 2),
            "pedidos": int(r["pedidos"] or 0),
        }
        for r in filas
    ]


# ============================================================
# Agregado: todos los datos para /api/datos
# ============================================================

def obtener_todos_los_datos(conn, anio=None, estado=None):
    """Ejecuta todas las consultas con una sola conexión y devuelve el JSON del contrato."""
    return {
        "indicadores": obtener_indicadores(conn, anio, estado),
        "ventas_por_mes": obtener_ventas_por_mes(conn, anio, estado),
        "categorias": obtener_categorias(conn, anio, estado),
        "estados": obtener_estados(conn, anio, estado),
        "pagos": obtener_pagos(conn, anio, estado),
        "entrega_por_mes": obtener_entrega_por_mes(conn, anio, estado),
        "satisfaccion": obtener_satisfaccion(conn, anio, estado),
        "vendedores": obtener_vendedores(conn, anio, estado),
    }
