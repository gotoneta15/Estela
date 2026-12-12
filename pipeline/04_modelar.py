import duckdb
from pathlib import Path

DB_PATH = Path("olist.duckdb")
con = duckdb.connect(str(DB_PATH))

# --- estrella.dim_cliente ---
con.execute("""
CREATE OR REPLACE TABLE estrella.dim_cliente AS
SELECT
    id_cliente,
    id_cliente_unico,
    ciudad,
    estado
FROM limpio.clientes
""")

# --- estrella.dim_producto ---
con.execute("""
CREATE OR REPLACE TABLE estrella.dim_producto AS
SELECT
    id_producto,
    categoria,
    categoria_ingles,
    CAST(peso_g AS DECIMAL(12,2)) AS peso_gramos
FROM limpio.productos
""")

# --- estrella.dim_vendedor ---
con.execute("""
CREATE OR REPLACE TABLE estrella.dim_vendedor AS
SELECT
    id_vendedor,
    ciudad,
    estado
FROM limpio.vendedores
""")

# --- estrella.dim_fecha ---
# Rango de fechas entre la primera y última fecha_compra en limpio.pedidos
con.execute("""
CREATE OR REPLACE TABLE estrella.dim_fecha AS
WITH rango AS (
    SELECT
        CAST(MIN(fecha_compra) AS DATE) AS fecha_min,
        CAST(MAX(fecha_compra) AS DATE) AS fecha_max
    FROM limpio.pedidos
    WHERE fecha_compra IS NOT NULL
),
calendario AS (
    SELECT CAST(gs AS DATE) AS fecha
    FROM rango,
    LATERAL generate_series(fecha_min, fecha_max, INTERVAL 1 DAY) AS t(gs)
)
SELECT
    fecha,
    CAST(EXTRACT(year FROM fecha) AS INTEGER) AS anio,
    CAST(EXTRACT(quarter FROM fecha) AS INTEGER) AS trimestre,
    CAST(EXTRACT(month FROM fecha) AS INTEGER) AS mes,
    CAST(EXTRACT(day FROM fecha) AS INTEGER) AS dia,
    CAST(EXTRACT(dow FROM fecha) AS INTEGER) AS dia_semana
FROM calendario
ORDER BY fecha
""")

# --- estrella.dim_pedido ---
con.execute("""
CREATE OR REPLACE TABLE estrella.dim_pedido AS
WITH pedidos_con_resena AS (
    SELECT
        p.id_pedido,
        p.estado,
        pa.tipo_pago_principal,
        pa.total_pagado,
        pa.n_pagos,
        r.calificacion,
        CAST(DATE_DIFF('day', p.fecha_compra, p.fecha_entrega) AS INTEGER) AS dias_entrega,
        (CASE WHEN p.fecha_entrega IS NOT NULL AND p.fecha_estimada IS NOT NULL
                  AND p.fecha_entrega > p.fecha_estimada THEN TRUE ELSE FALSE END) AS entrega_tardia,
        p.fecha_inconsistente
    FROM limpio.pedidos p
    LEFT JOIN limpio.pagos pa ON pa.id_pedido = p.id_pedido
    LEFT JOIN limpio.resenas r ON r.id_pedido = p.id_pedido
)
SELECT * FROM pedidos_con_resena
""")

# --- estrella.hechos_ventas ---
con.execute("""
CREATE OR REPLACE TABLE estrella.hechos_ventas AS
SELECT
    i.id_pedido,
    i.numero_item,
    p.id_cliente,
    i.id_producto,
    i.id_vendedor,
    CAST(p.fecha_compra AS DATE) AS fecha_compra,
    i.precio,
    i.flete,
    CAST((i.precio + i.flete) AS DECIMAL(12,2)) AS total
FROM limpio.items i
JOIN limpio.pedidos p ON p.id_pedido = i.id_pedido
""")

# ============================================================
# Comprobaciones
# ============================================================
tablas_estrella = ["dim_cliente", "dim_producto", "dim_vendedor", "dim_fecha", "dim_pedido", "hechos_ventas"]
filas_estrella = {}
for t in tablas_estrella:
    filas_estrella[t] = con.execute(f"SELECT COUNT(*) FROM estrella.{t}").fetchone()[0]

# b) hechos_ventas vs limpio.items
filas_items_limpio = con.execute("SELECT COUNT(*) FROM limpio.items").fetchone()[0]
suma_precio_items = con.execute("SELECT CAST(SUM(precio) AS DECIMAL(18,2)) FROM limpio.items").fetchone()[0]
suma_precio_hechos = con.execute("SELECT CAST(SUM(precio) AS DECIMAL(18,2)) FROM estrella.hechos_ventas").fetchone()[0]
mismas_filas = filas_estrella["hechos_ventas"] == filas_items_limpio
misma_suma_precio = suma_precio_hechos == suma_precio_items

# c) 0 filas huérfanas en cada dimensión
hu_factura_pedido = con.execute("""
    SELECT COUNT(*) FROM estrella.hechos_ventas h
    WHERE NOT EXISTS (SELECT 1 FROM estrella.dim_pedido d WHERE d.id_pedido = h.id_pedido)
""").fetchone()[0]
hu_factura_cliente = con.execute("""
    SELECT COUNT(*) FROM estrella.hechos_ventas h
    WHERE NOT EXISTS (SELECT 1 FROM estrella.dim_cliente d WHERE d.id_cliente = h.id_cliente)
""").fetchone()[0]
hu_factura_producto = con.execute("""
    SELECT COUNT(*) FROM estrella.hechos_ventas h
    WHERE NOT EXISTS (SELECT 1 FROM estrella.dim_producto d WHERE d.id_producto = h.id_producto)
""").fetchone()[0]
hu_factura_vendedor = con.execute("""
    SELECT COUNT(*) FROM estrella.hechos_ventas h
    WHERE NOT EXISTS (SELECT 1 FROM estrella.dim_vendedor d WHERE d.id_vendedor = h.id_vendedor)
""").fetchone()[0]
hu_factura_fecha = con.execute("""
    SELECT COUNT(*) FROM estrella.hechos_ventas h
    WHERE NOT EXISTS (SELECT 1 FROM estrella.dim_fecha d WHERE d.fecha = h.fecha_compra)
""").fetchone()[0]

con.close()

print("Esquema estrella creado en olist.duckdb (lectura solo de limpio).")
print("")
print("a) Filas de cada tabla del esquema estrella:")
print("| Tabla | Filas |")
print("|-------|-------|")
for t in tablas_estrella:
    print(f"| {t} | {filas_estrella[t]:,} |")
print("")
print("b) Comparación hechos_ventas vs limpio.items:")
print(f"  - Filas limpio.items: {filas_items_limpio:,}")
print(f"  - Filas hechos_ventas: {filas_estrella['hechos_ventas']:,}")
print(f"  - Mismas filas: {'SÍ' if mismas_filas else 'NO'}")
print(f"  - Suma precio limpio.items: {suma_precio_items:,.2f}")
print(f"  - Suma precio hechos_ventas: {suma_precio_hechos:,.2f}")
print(f"  - Misma suma de precio: {'SÍ' if misma_suma_precio else 'NO'}")
print("")
print("c) Filas huérfanas en hechos_ventas (deben ser 0):")
print(f"  - Sin pedido en dim_pedido: {hu_factura_pedido}")
print(f"  - Sin cliente en dim_cliente: {hu_factura_cliente}")
print(f"  - Sin producto en dim_producto: {hu_factura_producto}")
print(f"  - Sin vendedor en dim_vendedor: {hu_factura_vendedor}")
print(f"  - Sin fecha en dim_fecha: {hu_factura_fecha}")
