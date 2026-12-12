import duckdb
from pathlib import Path

INSUMOS_DIR = Path("INSUMOS")
DB_PATH = Path("olist.duckdb")

# Mapeo: archivo CSV -> nombre de tabla en el esquema crudo
TABLAS = {
    "olist_orders_dataset.csv": "pedidos",
    "olist_order_items_dataset.csv": "items",
    "olist_order_payments_dataset.csv": "pagos",
    "olist_order_reviews_dataset.csv": "resenas",
    "olist_customers_dataset.csv": "clientes",
    "olist_products_dataset.csv": "productos",
    "olist_sellers_dataset.csv": "vendedores",
    "product_category_name_translation.csv": "traduccion",
}

# --- 1. Crear (o reemplazar) olist.duckdb con los tres esquemas ---
if DB_PATH.exists():
    DB_PATH.unlink()

con = duckdb.connect(str(DB_PATH))

for schema in ["crudo", "limpio", "estrella"]:
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")

# --- 2. Cargar los 8 CSV al esquema crudo, todas las columnas como texto ---
for archivo, tabla in TABLAS.items():
    ruta = INSUMOS_DIR / archivo
    con.execute(
        f"""
        CREATE OR REPLACE TABLE crudo.{tabla} AS
        SELECT * FROM read_csv_auto('{ruta}', all_varchar=true, header=true)
        """
    )

# --- 3. Generar reportes/inventario.md ---
lineas = []
lineas.append("# Inventario de datos - capa crudo")
lineas.append("")
lineas.append("Inventario de calidad de cada tabla cargada al esquema `crudo` de `olist.duckdb`. Todos los CSV se cargaron tal como llegan, con todas las columnas como texto. Cifras exactas, nunca aproximadas.")
lineas.append("")

# a) Tabla de filas y columnas
lineas.append("## a) Tablas crudas: filas y columnas")
lineas.append("")
lineas.append("| Tabla | Filas | Columnas |")
lineas.append("|-------|-------|----------|")

info_tablas = {}
for archivo, tabla in TABLAS.items():
    filas = con.execute(f"SELECT COUNT(*) FROM crudo.{tabla}").fetchone()[0]
    columnas = con.execute(
        "SELECT COUNT(*) FROM information_schema.columns WHERE table_schema='crudo' AND table_name=?", [tabla]
    ).fetchone()[0]
    info_tablas[tabla] = {"filas": filas, "columnas": columnas}
    lineas.append(f"| {tabla} | {filas:,} | {columnas} |")

lineas.append("")

# b) Hallazgos
lineas.append("## b) Hallazgos de calidad")
lineas.append("")

# 1. productos sin categoria
prod_sin_cat = con.execute(
    """
    SELECT COUNT(*) FROM crudo.productos
    WHERE product_category_name IS NULL OR trim(product_category_name) = ''
    """
).fetchone()[0]
lineas.append(f"- **Productos sin categoría:** {prod_sin_cat:,}")

# 2. review_id repetidos en resenas, y pedidos con más de una reseña
review_repetidos = con.execute(
    """
    SELECT COUNT(*) FROM (
        SELECT review_id FROM crudo.resenas GROUP BY review_id HAVING COUNT(*) > 1
    )
    """
).fetchone()[0]
pedidos_mas_una_resena = con.execute(
    """
    SELECT COUNT(*) FROM (
        SELECT order_id FROM crudo.resenas GROUP BY order_id HAVING COUNT(*) > 1
    )
    """
).fetchone()[0]
lineas.append(f"- **Valores de review_id repetidos en resenas:** {review_repetidos:,}")
lineas.append(f"- **Pedidos que tienen más de una reseña:** {pedidos_mas_una_resena:,}")

# 3. pedidos sin productos en items
pedidos_sin_items = con.execute(
    """
    SELECT COUNT(*) FROM crudo.pedidos p
    WHERE NOT EXISTS (SELECT 1 FROM crudo.items i WHERE i.order_id = p.order_id)
    """
).fetchone()[0]
lineas.append(f"- **Pedidos que no tienen ningún producto en items:** {pedidos_sin_items:,}")

# 4. pedidos sin pagos
pedidos_sin_pagos = con.execute(
    """
    SELECT COUNT(*) FROM crudo.pedidos p
    WHERE NOT EXISTS (SELECT 1 FROM crudo.pagos pa WHERE pa.order_id = p.order_id)
    """
).fetchone()[0]
lineas.append(f"- **Pedidos que no tienen ningún pago:** {pedidos_sin_pagos:,}")

# 5. categorias de producto no en traduccion
cats_sin_traduccion = con.execute(
    """
    SELECT COUNT(DISTINCT p.product_category_name) FROM crudo.productos p
    WHERE p.product_category_name IS NOT NULL AND trim(p.product_category_name) <> ''
      AND NOT EXISTS (
          SELECT 1 FROM crudo.traduccion t
          WHERE t.product_category_name = p.product_category_name
      )
    """
).fetchone()[0]
lineas.append(f"- **Categorías de producto que no aparecen en la tabla traduccion:** {cats_sin_traduccion:,}")

# 6. pedidos con fechas inconsistentes (despacho antes de compra, o entrega antes de despacho)
pedidos_fechas_invalidas = con.execute(
    """
    SELECT COUNT(*) FROM crudo.pedidos
    WHERE (order_delivered_carrier_date IS NOT NULL AND order_purchase_timestamp IS NOT NULL
           AND CAST(order_delivered_carrier_date AS TIMESTAMP) < CAST(order_purchase_timestamp AS TIMESTAMP))
       OR (order_delivered_customer_date IS NOT NULL AND order_delivered_carrier_date IS NOT NULL
           AND CAST(order_delivered_customer_date AS TIMESTAMP) < CAST(order_delivered_carrier_date AS TIMESTAMP))
    """
).fetchone()[0]
lineas.append(f"- **Pedidos donde la fecha de despacho es anterior a la compra, o la fecha de entrega es anterior al despacho:** {pedidos_fechas_invalidas:,}")

# 7. 10 ejemplos de ciudades de vendedores mal escritas (con barra, coma o números)
ciudades_mal = con.execute(
    """
    SELECT DISTINCT seller_city FROM crudo.vendedores
    WHERE seller_city LIKE '%/%' OR seller_city LIKE '%,%' OR seller_city ~ '[0-9]'
    ORDER BY seller_city
    LIMIT 10
    """
).fetchall()
lineas.append("- **10 ejemplos de ciudades de vendedores mal escritas (con barra, coma o números):**")
for (ciudad,) in ciudades_mal:
    lineas.append(f"    - `{ciudad}`")

# 8. clientes únicos vs customer_id
clientes_unicos, customer_ids, total_filas_clientes = con.execute(
    """
    SELECT
        COUNT(DISTINCT customer_unique_id),
        COUNT(DISTINCT customer_id),
        COUNT(*)
    FROM crudo.clientes
    """
).fetchone()
lineas.append(f"- **Clientes únicos (customer_unique_id):** {clientes_unicos:,}")
lineas.append(f"- **customer_id distintos:** {customer_ids:,}")
lineas.append(f"- **Total de filas en clientes:** {total_filas_clientes:,}")

con.close()

# Escribir el reporte
reporte_path = Path("reportes/inventario.md")
reporte_path.write_text("\n".join(lineas) + "\n", encoding="utf-8")

print("Inventario generado en reportes/inventario.md")
print("Tablas cargadas en el esquema crudo de olist.duckdb:")
for tabla, datos in info_tablas.items():
    print(f"  - {tabla}: {datos['filas']:,} filas, {datos['columnas']} columnas")
