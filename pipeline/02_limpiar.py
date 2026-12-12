import duckdb
from pathlib import Path

DB_PATH = Path("olist.duckdb")
con = duckdb.connect(str(DB_PATH))

# Contadores para la bitácora
bitacora_entradas = []

def registrar(tabla, columna, que, por_que, filas):
    bitacora_entradas.append((tabla, columna, que, por_que, filas))

# ============================================================
# Decisión 1, 2 y 7: limpio.pedidos
# ============================================================
filas_pedidos = con.execute("SELECT COUNT(*) FROM crudo.pedidos").fetchone()[0]
pedidos_inconsistentes = con.execute("""
    SELECT COUNT(*) FROM crudo.pedidos
    WHERE (order_delivered_carrier_date IS NOT NULL AND order_purchase_timestamp IS NOT NULL
           AND CAST(order_delivered_carrier_date AS TIMESTAMP) < CAST(order_purchase_timestamp AS TIMESTAMP))
       OR (order_delivered_customer_date IS NOT NULL AND order_delivered_carrier_date IS NOT NULL
           AND CAST(order_delivered_customer_date AS TIMESTAMP) < CAST(order_delivered_carrier_date AS TIMESTAMP))
""").fetchone()[0]

con.execute("""
CREATE OR REPLACE TABLE limpio.pedidos AS
SELECT
    order_id AS id_pedido,
    customer_id AS id_cliente,
    order_status AS estado,
    CAST(order_purchase_timestamp AS TIMESTAMP) AS fecha_compra,
    CAST(order_approved_at AS TIMESTAMP) AS fecha_aprobacion,
    CAST(order_delivered_carrier_date AS TIMESTAMP) AS fecha_despacho,
    CAST(order_delivered_customer_date AS TIMESTAMP) AS fecha_entrega,
    CAST(order_estimated_delivery_date AS TIMESTAMP) AS fecha_estimada,
    (CASE 
        WHEN order_delivered_carrier_date IS NOT NULL AND order_purchase_timestamp IS NOT NULL
             AND CAST(order_delivered_carrier_date AS TIMESTAMP) < CAST(order_purchase_timestamp AS TIMESTAMP)
        THEN TRUE
        WHEN order_delivered_customer_date IS NOT NULL AND order_delivered_carrier_date IS NOT NULL
             AND CAST(order_delivered_customer_date AS TIMESTAMP) < CAST(order_delivered_carrier_date AS TIMESTAMP)
        THEN TRUE
        ELSE FALSE
    END) AS fecha_inconsistente
FROM crudo.pedidos
""")

registrar("pedidos", "id_pedido (era order_id)", "Renombrar columna y crear tabla limpia", "Nombres en español", filas_pedidos)
registrar("pedidos", "fecha_compra, fecha_aprobacion, fecha_despacho, fecha_entrega, fecha_estimada", "Convertir de texto a TIMESTAMP", "Tipos de dato correctos", filas_pedidos)
registrar("pedidos", "estado", "Renombrar columna (era order_status)", "Nombres en español", filas_pedidos)
registrar("pedidos", "fecha_inconsistente", "Agregar booleano: verdadero si fechas inconsistentes", "Marcar pedidos con problemas de fecha sin borrarlos", pedidos_inconsistentes)

# ============================================================
# Decisión 1 y 2: limpio.items
# ============================================================
filas_items = con.execute("SELECT COUNT(*) FROM crudo.items").fetchone()[0]
con.execute("""
CREATE OR REPLACE TABLE limpio.items AS
SELECT
    order_id AS id_pedido,
    CAST(order_item_id AS INTEGER) AS numero_item,
    product_id AS id_producto,
    seller_id AS id_vendedor,
    CAST(shipping_limit_date AS TIMESTAMP) AS fecha_limite_envio,
    CAST(price AS DECIMAL(12,2)) AS precio,
    CAST(freight_value AS DECIMAL(12,2)) AS flete
FROM crudo.items
""")
registrar("items", "id_pedido, numero_item, id_producto, id_vendedor, fecha_limite_envio, precio, flete", "Renombrar columnas y convertir tipos", "Nombres en español y tipos correctos", filas_items)

# ============================================================
# Decisión 1 y 2: limpio.pagos
# ============================================================
filas_pagos_raw = con.execute("SELECT COUNT(*) FROM crudo.pagos").fetchone()[0]
pedidos_con_varios_pagos = con.execute("""
    SELECT COUNT(*) FROM (SELECT order_id FROM crudo.pagos GROUP BY order_id HAVING COUNT(*) > 1)
""").fetchone()[0]
con.execute("""
CREATE OR REPLACE TABLE limpio.pagos AS
WITH pagos_tipo AS (
    SELECT
        order_id,
        payment_type,
        payment_value,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY CAST(payment_value AS DECIMAL(12,2)) DESC, payment_sequential) AS rn
    FROM crudo.pagos
),
agg AS (
    SELECT
        order_id AS id_pedido,
        CAST(SUM(CAST(payment_value AS DECIMAL(12,2))) AS DECIMAL(12,2)) AS total_pagado,
        COUNT(*) AS n_pagos
    FROM crudo.pagos
    GROUP BY order_id
)
SELECT
    a.id_pedido,
    a.total_pagado,
    a.n_pagos,
    pt.payment_type AS tipo_pago_principal
FROM agg a
JOIN pagos_tipo pt ON pt.order_id = a.id_pedido AND pt.rn = 1
""")
registrar("pagos", "id_pedido, total_pagado, n_pagos, tipo_pago_principal", "Agregar por pedido: suma de pagos, cantidad, tipo principal", "Una fila por pedido", filas_pagos_raw)
registrar("pagos", "tipo_pago_principal", "Tipo del pago de mayor valor por pedido", "Identificar forma de pago principal", pedidos_con_varios_pagos)

# ============================================================
# Decisión 4: limpio.resenas
# ============================================================
filas_resenas_raw = con.execute("SELECT COUNT(*) FROM crudo.resenas").fetchone()[0]
resenas_duplicadas = con.execute("""
    SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM crudo.resenas
""").fetchone()[0]
con.execute("""
CREATE OR REPLACE TABLE limpio.resenas AS
WITH resenas_orden AS (
    SELECT
        order_id AS id_pedido,
        CAST(review_score AS INTEGER) AS calificacion,
        CAST(review_answer_timestamp AS TIMESTAMP) AS fecha_respuesta,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY CAST(review_answer_timestamp AS TIMESTAMP) DESC NULLS LAST) AS rn
    FROM crudo.resenas
)
SELECT id_pedido, calificacion, fecha_respuesta
FROM resenas_orden
WHERE rn = 1
""")
registrar("resenas", "id_pedido, calificacion, fecha_respuesta", "Una fila por pedido: conserva la reseña de respuesta más reciente", "Evitar duplicados por pedido", filas_resenas_raw)

# ============================================================
# Decisión 3: limpio.productos
# ============================================================
filas_productos = con.execute("SELECT COUNT(*) FROM crudo.productos").fetchone()[0]
productos_sin_cat = con.execute("""
    SELECT COUNT(*) FROM crudo.productos
    WHERE product_category_name IS NULL OR trim(product_category_name) = ''
""").fetchone()[0]
con.execute("""
CREATE OR REPLACE TABLE limpio.productos AS
SELECT
    product_id AS id_producto,
    COALESCE(NULLIF(TRIM(p.product_category_name), ''), 'sin_categoria') AS categoria,
    COALESCE(t.product_category_name_english, p.product_category_name) AS categoria_ingles,
    CAST(product_name_lenght AS INTEGER) AS largo_nombre,
    CAST(product_description_lenght AS INTEGER) AS largo_descripcion,
    CAST(product_photos_qty AS INTEGER) AS cantidad_fotos,
    CAST(product_weight_g AS DECIMAL(12,2)) AS peso_g,
    CAST(product_length_cm AS DECIMAL(12,2)) AS largo_cm,
    CAST(product_height_cm AS DECIMAL(12,2)) AS alto_cm,
    CAST(product_width_cm AS DECIMAL(12,2)) AS ancho_cm
FROM crudo.productos p
LEFT JOIN crudo.traduccion t ON t.product_category_name = p.product_category_name
""")
registrar("productos", "categoria", "Categorías vacías o nulas pasan a 'sin_categoria'", "Estandarizar categoría", productos_sin_cat)
registrar("productos", "categoria_ingles", "Agregar columna con traducción del inglés", "Contar con categoría en inglés", filas_productos)

# ============================================================
# Decisión 6: limpio.clientes
# ============================================================
filas_clientes = con.execute("SELECT COUNT(*) FROM crudo.clientes").fetchone()[0]
con.execute("""
CREATE OR REPLACE TABLE limpio.clientes AS
SELECT
    customer_id AS id_cliente,
    customer_unique_id AS id_cliente_unico,
    customer_zip_code_prefix AS codigo_postal,
    LOWER(TRIM(customer_city)) AS ciudad,
    UPPER(customer_state) AS estado
FROM crudo.clientes
""")
registrar("clientes", "ciudad", "Minúscula y sin espacios sobrantes", "Estandarizar ciudad", filas_clientes)
registrar("clientes", "estado", "Mayúscula", "Estandarizar estado", filas_clientes)
registrar("clientes", "id_cliente_unico", "Conservar customer_unique_id con nuevo nombre", "Identificar cliente único", filas_clientes)

# ============================================================
# Decisión 6: limpio.vendedores
# ============================================================
filas_vendedores = con.execute("SELECT COUNT(*) FROM crudo.vendedores").fetchone()[0]
vendedores_ciudad_mal = con.execute("""
    SELECT COUNT(*) FROM crudo.vendedores
    WHERE STRPOS(seller_city, '/') > 0
       OR STRPOS(seller_city, ',') > 0
       OR STRPOS(seller_city, CHR(92)) > 0
""").fetchone()[0]
con.execute("""
CREATE OR REPLACE TABLE limpio.vendedores AS
SELECT
    seller_id AS id_vendedor,
    seller_zip_code_prefix AS codigo_postal,
    CASE
        WHEN STRPOS(seller_city, '/') > 0 THEN LOWER(TRIM(SPLIT_PART(seller_city, '/', 1)))
        WHEN STRPOS(seller_city, ',') > 0 THEN LOWER(TRIM(SPLIT_PART(seller_city, ',', 1)))
        WHEN STRPOS(seller_city, CHR(92)) > 0 THEN LOWER(TRIM(SPLIT_PART(seller_city, CHR(92), 1)))
        ELSE LOWER(TRIM(seller_city))
    END AS ciudad,
    UPPER(seller_state) AS estado
FROM crudo.vendedores
""")
registrar("vendedores", "ciudad", "Minúscula, sin espacios; si trae barra/coma/backslash, conserva texto antes del signo", "Estandarizar ciudad", filas_vendedores)
registrar("vendedores", "estado", "Mayúscula", "Estandarizar estado", filas_vendedores)

con.close()

# ============================================================
# Escribir reportes/bitacora.md
# ============================================================
lineas = []
lineas.append("# Bitácora de limpieza")
lineas.append("")
lineas.append("Registro de decisiones de limpieza aplicadas a la capa `limpio` de `olist.duckdb`. Se lee únicamente del esquema `crudo`. No se borró ninguna fila de `pedidos` ni de `items`.")
lineas.append("")
lineas.append("| # | Decisión | Tabla | Columna | Qué se hizo | Por qué | Filas afectadas |")
lineas.append("|---|----------|-------|---------|-------------|---------|-----------------|")
for i, (t, c, q, p, f) in enumerate(bitacora_entradas, 1):
    lineas.append(f"| {i} | {t} | {c} | {q} | {p} | {f:,} |")

lineas.append("")
lineas.append("## Resumen de filas en esquema limpio")
lineas.append("")
lineas.append("| Tabla | Filas |")
lineas.append("|-------|-------|")

con2 = duckdb.connect(str(DB_PATH), read_only=True)
tablas_limpio = ["pedidos", "items", "pagos", "resenas", "productos", "clientes", "vendedores"]
filas_resultado = {}
for tabla in tablas_limpio:
    f = con2.execute(f"SELECT COUNT(*) FROM limpio.{tabla}").fetchone()[0]
    filas_resultado[tabla] = f
    lineas.append(f"| {tabla} | {f:,} |")
con2.close()

lineas.append("")
lineas.append("## Resumen de la bitácora")
lineas.append("")
lineas.append(f"- Total de decisiones registradas: {len(bitacora_entradas)}")
lineas.append(f"- Pedidos con `fecha_inconsistente = verdadero`: {pedidos_inconsistentes:,}")
lineas.append(f"- Productos con `categoria = 'sin_categoria'`: {productos_sin_cat:,}")
lineas.append(f"- Reseñas duplicadas eliminadas (quedó una por pedido): {resenas_duplicadas:,}")
lineas.append(f"- Pedidos con varios pagos agregados: {pedidos_con_varios_pagos:,}")
lineas.append(f"- Vendedores con ciudad limpiada (barra/coma/backslash): {vendedores_ciudad_mal:,}")

reporte_path = Path("reportes/bitacora.md")
reporte_path.write_text("\n".join(lineas) + "\n", encoding="utf-8")

print("Bitácora generada en reportes/bitacora.md")
print("Tablas en esquema limpio:")
for tabla in tablas_limpio:
    print(f"  - {tabla}: {filas_resultado[tabla]:,} filas")
