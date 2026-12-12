"""Consultas SQL para el tablero analítico Olist.

Una función por pregunta de negocio y una para los indicadores.
Todas reciben `anio` y `estado` opcionales y usan parámetros.
Respeta las definiciones de negocio de AGENTS.md.
"""


def _where_filtros(anio=None, estado=None, alias="h"):
    """Construye JOINs y cláusula WHERE para filtrar hechos_ventas por año y estado.

    Retorna (joins_sql, where_sql, params).
    """
    joins = []
    where = []
    params = []

    if anio:
        joins.append(f"JOIN estrella.dim_fecha f ON f.fecha = {alias}.fecha_compra")
        where.append("f.anio = %s")
        params.append(anio)

    if estado:
        joins.append(f"JOIN estrella.dim_cliente c ON c.id_cliente = {alias}.id_cliente")
        where.append("c.estado = %s")
        params.append(estado)

    join_str = " ".join(joins)
    where_str = " WHERE " + " AND ".join(where) if where else ""
    return join_str, where_str, params


def obtener_indicadores(conn, anio=None, estado=None):
    """Indicadores principales: ventas, flete, pedidos, ticket_promedio,
    clientes, calificacion_promedio, porcentaje_entrega_tardia."""
    joins, where, params = _where_filtros(anio, estado, "h")

    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT
                COALESCE(SUM(h.precio), 0) as ventas,
                COALESCE(SUM(h.flete), 0) as flete,
                COUNT(DISTINCT h.id_pedido) as pedidos
            FROM estrella.hechos_ventas h
            {joins}{where}
        """, params)
        row = cur.fetchone()
        ventas = float(row[0]) if row[0] else 0.0
        flete = float(row[1]) if row[1] else 0.0
        pedidos = int(row[2]) if row[2] else 0

    ticket_promedio = round(ventas / pedidos, 2) if pedidos > 0 else 0.0

    # Clientes: id_cliente_unico distintos
    joins_c, where_c, params_c = _where_filtros(anio, estado, "h")
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT COUNT(DISTINCT c.id_cliente_unico)
            FROM estrella.hechos_ventas h
            JOIN estrella.dim_cliente c ON c.id_cliente = h.id_cliente
            {where_c}
        """, params_c)
        clientes = int(cur.fetchone()[0])

    # Calificación promedio y entrega tardía desde dim_pedido (por pedido)
    joins_p, where_p, params_p = _where_filtros(anio, estado, "h")
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT
                COALESCE(AVG(p.calificacion), 0) as calificacion_promedio,
                COALESCE(COUNT(*) FILTER (WHERE p.entrega_tardia = true), 0) as pedidos_tardios,
                COUNT(*) as total_pedidos
            FROM (
                SELECT DISTINCT h.id_pedido
                FROM estrella.hechos_ventas h
                {joins_p}{where_p}
            ) hp
            JOIN estrella.dim_pedido p ON p.id_pedido = hp.id_pedido
        """, params_p)
        row = cur.fetchone()
        calificacion_promedio = float(row[0]) if row[0] else 0.0
        pedidos_tardios = int(row[1]) if row[1] else 0
        total_pedidos = int(row[2]) if row[2] else 0

    porcentaje_entrega_tardia = (
        round(pedidos_tardios / total_pedidos * 100, 2) if total_pedidos > 0 else 0.0
    )

    return {
        "ventas": round(ventas, 2),
        "flete": round(flete, 2),
        "pedidos": pedidos,
        "ticket_promedio": ticket_promedio,
        "clientes": clientes,
        "calificacion_promedio": round(calificacion_promedio, 2),
        "porcentaje_entrega_tardia": porcentaje_entrega_tardia,
    }


def obtener_ventas_por_mes(conn, anio=None, estado=None):
    """Evolución de las ventas mes a mes."""
    joins, where, params = _where_filtros(anio, estado, "h")

    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT
                TO_CHAR(f.fecha, 'YYYY-MM') as mes,
                COALESCE(SUM(h.precio), 0) as ventas,
                COUNT(DISTINCT h.id_pedido) as pedidos
            FROM estrella.hechos_ventas h
            JOIN estrella.dim_fecha f ON f.fecha = h.fecha_compra
            {joins}{where}
            GROUP BY TO_CHAR(f.fecha, 'YYYY-MM')
            ORDER BY mes
        """, params)
        return [
            {"mes": r[0], "ventas": round(float(r[1]), 2), "pedidos": int(r[2])}
            for r in cur.fetchall()
        ]


def obtener_categorias(conn, anio=None, estado=None):
    """Top 10 categorías con ventas y porcentaje acumulado (Pareto)."""
    joins, where, params = _where_filtros(anio, estado, "h")

    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT
                p.categoria as categoria,
                COALESCE(SUM(h.precio), 0) as ventas
            FROM estrella.hechos_ventas h
            JOIN estrella.dim_producto p ON p.id_producto = h.id_producto
            {joins}{where}
            GROUP BY p.categoria
            ORDER BY ventas DESC
            LIMIT 10
        """, params)
        filas = cur.fetchall()

    total_ventas = sum(float(r[1]) for r in filas)
    resultado = []
    acumulado = 0.0
    for categoria, ventas in filas:
        ventas = float(ventas)
        acumulado += ventas
        porcentaje_acumulado = round(acumulado / total_ventas * 100, 2) if total_ventas > 0 else 0.0
        resultado.append({
            "categoria": categoria,
            "ventas": round(ventas, 2),
            "porcentaje_acumulado": porcentaje_acumulado,
        })
    return resultado


def obtener_estados(conn, anio=None, estado=None):
    """Top 10 estados de clientes con cantidad de clientes y ventas."""
    joins, where, params = _where_filtros(anio, estado, "h")

    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT
                c.estado as estado,
                COUNT(DISTINCT c.id_cliente_unico) as clientes,
                COALESCE(SUM(h.precio), 0) as ventas
            FROM estrella.hechos_ventas h
            JOIN estrella.dim_cliente c ON c.id_cliente = h.id_cliente
            {joins}{where}
            GROUP BY c.estado
            ORDER BY ventas DESC
            LIMIT 10
        """, params)
        return [
            {"estado": r[0], "clientes": int(r[1]), "ventas": round(float(r[2]), 2)}
            for r in cur.fetchall()
        ]


def obtener_pagos(conn, anio=None, estado=None):
    """Porcentaje de pedidos por tipo de pago (calculado por pedido)."""
    joins, where, params = _where_filtros(anio, estado, "h")

    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT
                p.tipo_pago_principal as tipo,
                COUNT(*) as cantidad_pedidos
            FROM (
                SELECT DISTINCT h.id_pedido
                FROM estrella.hechos_ventas h
                {joins}{where}
            ) hp
            JOIN estrella.dim_pedido p ON p.id_pedido = hp.id_pedido
            GROUP BY p.tipo_pago_principal
            ORDER BY cantidad_pedidos DESC
        """, params)
        filas = cur.fetchall()

    total_pedidos = sum(int(r[1]) for r in filas)
    return [
        {
            "tipo": r[0] or "sin_especificar",
            "porcentaje_pedidos": round(int(r[1]) / total_pedidos * 100, 2) if total_pedidos > 0 else 0.0,
        }
        for r in filas
    ]


def obtener_entrega_por_mes(conn, anio=None, estado=None):
    """Días promedio de entrega y porcentaje tardío por mes.
    Solo pedidos que tienen dias_entrega."""
    joins, where, params = _where_filtros(anio, estado, "h")

    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT
                TO_CHAR(f.fecha, 'YYYY-MM') as mes,
                COALESCE(AVG(p.dias_entrega), 0) as dias_promedio,
                COALESCE(
                    COUNT(*) FILTER (WHERE p.entrega_tardia = true)::numeric
                    / NULLIF(COUNT(*), 0) * 100,
                    0
                ) as porcentaje_tardio
            FROM (
                SELECT DISTINCT h.id_pedido, h.fecha_compra
                FROM estrella.hechos_ventas h
                {joins}{where}
            ) hp
            JOIN estrella.dim_pedido p ON p.id_pedido = hp.id_pedido
            JOIN estrella.dim_fecha f ON f.fecha = hp.fecha_compra
            WHERE p.dias_entrega IS NOT NULL
            GROUP BY TO_CHAR(f.fecha, 'YYYY-MM')
            ORDER BY mes
        """, params)
        return [
            {
                "mes": r[0],
                "dias_promedio": round(float(r[1]), 2) if r[1] else 0.0,
                "porcentaje_tardio": round(float(r[2]), 2) if r[2] else 0.0,
            }
            for r in cur.fetchall()
        ]


def obtener_satisfaccion(conn, anio=None, estado=None):
    """Distribución de calificaciones 1-5 y promedio a tiempo vs tardío."""
    joins, where, params = _where_filtros(anio, estado, "h")

    # Distribución de calificaciones
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT
                p.calificacion as calificacion,
                COUNT(*) as cantidad
            FROM (
                SELECT DISTINCT h.id_pedido
                FROM estrella.hechos_ventas h
                {joins}{where}
            ) hp
            JOIN estrella.dim_pedido p ON p.id_pedido = hp.id_pedido
            GROUP BY p.calificacion
            ORDER BY p.calificacion
        """, params)
        distribucion = [
            {"calificacion": int(r[0]), "cantidad": int(r[1])}
            for r in cur.fetchall()
        ]

    # Promedio a tiempo vs tardío
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT
                COALESCE(AVG(p.calificacion) FILTER (WHERE p.entrega_tardia = false), 0) as promedio_a_tiempo,
                COALESCE(AVG(p.calificacion) FILTER (WHERE p.entrega_tardia = true), 0) as promedio_tardio
            FROM (
                SELECT DISTINCT h.id_pedido
                FROM estrella.hechos_ventas h
                {joins}{where}
            ) hp
            JOIN estrella.dim_pedido p ON p.id_pedido = hp.id_pedido
        """, params)
        row = cur.fetchone()
        promedio_a_tiempo = float(row[0]) if row[0] else 0.0
        promedio_tardio = float(row[1]) if row[1] else 0.0

    return {
        "distribucion": distribucion,
        "promedio_a_tiempo": round(promedio_a_tiempo, 2),
        "promedio_tardio": round(promedio_tardio, 2),
    }


def obtener_vendedores(conn, anio=None, estado=None):
    """Top 10 vendedores con ciudad, estado, ventas y pedidos."""
    joins, where, params = _where_filtros(anio, estado, "h")

    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT
                v.id_vendedor,
                v.ciudad,
                v.estado,
                COALESCE(SUM(h.precio), 0) as ventas,
                COUNT(DISTINCT h.id_pedido) as pedidos
            FROM estrella.hechos_ventas h
            JOIN estrella.dim_vendedor v ON v.id_vendedor = h.id_vendedor
            {joins}{where}
            GROUP BY v.id_vendedor, v.ciudad, v.estado
            ORDER BY ventas DESC
            LIMIT 10
        """, params)
        return [
            {
                "id_vendedor": r[0],
                "ciudad": r[1],
                "estado": r[2],
                "ventas": round(float(r[3]), 2),
                "pedidos": int(r[4]),
            }
            for r in cur.fetchall()
        ]
