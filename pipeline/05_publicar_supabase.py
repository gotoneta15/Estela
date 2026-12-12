import os
import sys
from pathlib import Path
from datetime import date, datetime
from decimal import Decimal
import math

from dotenv import load_dotenv
import duckdb
import psycopg2
from psycopg2.extras import execute_values

# ============================================================
# 1. Leer DATABASE_URL de .env con python-dotenv
# ============================================================
load_dotenv()
database_url = os.getenv("DATABASE_URL")

if not database_url or database_url.strip() == "" or database_url.strip() == "PEGUE_AQUI_SU_CADENA":
    print("ERROR: DATABASE_URL no está configurada en el archivo .env.")
    print("Configure la variable DATABASE_URL con su cadena de conexión de Supabase.")
    sys.exit(1)

# Nunca imprimir la cadena de conexión ni la contraseña
print("DATABASE_URL leída de .env (oculta por seguridad).")

# ============================================================
# 2. Abrir olist.duckdb en modo solo lectura y leer las 6 tablas del esquema estrella
# ============================================================
DB_PATH = Path("olist.duckdb")
if not DB_PATH.exists():
    print("ERROR: No se encuentra el archivo olist.duckdb.")
    sys.exit(1)

con_duck = duckdb.connect(str(DB_PATH), read_only=True)

tablas = [
    "dim_cliente",
    "dim_producto",
    "dim_vendedor",
    "dim_fecha",
    "dim_pedido",
    "hechos_ventas",
]

datos = {}
filas_duckdb = {}
columnas_duckdb = {}
tipos_duckdb = {}

for t in tablas:
    cols = con_duck.execute(f"""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_schema='estrella' AND table_name='{t}'
        ORDER BY ordinal_position
    """).fetchall()
    columnas_duckdb[t] = [c[0] for c in cols]
    tipos_duckdb[t] = [c[1] for c in cols]
    filas = con_duck.execute(f"SELECT * FROM estrella.{t}").fetchall()
    datos[t] = filas
    filas_duckdb[t] = len(filas)

con_duck.close()

# ============================================================
# Mapeo de tipos DuckDB -> PostgreSQL
# ============================================================
def duck_to_pg(tipo_duck):
    t = tipo_duck.upper()
    if t == "VARCHAR":
        return "TEXT"
    if t.startswith("DECIMAL"):
        return "NUMERIC(12,2)"
    if t == "DATE":
        return "DATE"
    if t in ("INTEGER", "BIGINT"):
        return "INTEGER"
    if t == "BOOLEAN":
        return "BOOLEAN"
    if t == "TIMESTAMP":
        return "TIMESTAMP"
    return "TEXT"

# ============================================================
# Definición de tablas y llaves primarias para Supabase
# ============================================================
tablas_pg = {
    "dim_cliente": {
        "columnas": [
            ("id_cliente", "TEXT", "PRIMARY KEY"),
            ("id_cliente_unico", "TEXT", ""),
            ("ciudad", "TEXT", ""),
            ("estado", "TEXT", ""),
        ],
        "pk": "id_cliente",
    },
    "dim_producto": {
        "columnas": [
            ("id_producto", "TEXT", "PRIMARY KEY"),
            ("categoria", "TEXT", ""),
            ("categoria_ingles", "TEXT", ""),
            ("peso_gramos", "NUMERIC(12,2)", ""),
        ],
        "pk": "id_producto",
    },
    "dim_vendedor": {
        "columnas": [
            ("id_vendedor", "TEXT", "PRIMARY KEY"),
            ("ciudad", "TEXT", ""),
            ("estado", "TEXT", ""),
        ],
        "pk": "id_vendedor",
    },
    "dim_fecha": {
        "columnas": [
            ("fecha", "DATE", "PRIMARY KEY"),
            ("anio", "INTEGER", ""),
            ("trimestre", "INTEGER", ""),
            ("mes", "INTEGER", ""),
            ("dia", "INTEGER", ""),
            ("dia_semana", "INTEGER", ""),
        ],
        "pk": "fecha",
    },
    "dim_pedido": {
        "columnas": [
            ("id_pedido", "TEXT", "PRIMARY KEY"),
            ("estado", "TEXT", ""),
            ("tipo_pago_principal", "TEXT", ""),
            ("total_pagado", "NUMERIC(12,2)", ""),
            ("n_pagos", "INTEGER", ""),
            ("calificacion", "INTEGER", ""),
            ("dias_entrega", "INTEGER", ""),
            ("entrega_tardia", "BOOLEAN", ""),
            ("fecha_inconsistente", "BOOLEAN", ""),
        ],
        "pk": "id_pedido",
    },
    "hechos_ventas": {
        "columnas": [
            ("id_pedido", "TEXT", ""),
            ("numero_item", "INTEGER", ""),
            ("id_cliente", "TEXT", ""),
            ("id_producto", "TEXT", ""),
            ("id_vendedor", "TEXT", ""),
            ("fecha_compra", "DATE", ""),
            ("precio", "NUMERIC(12,2)", ""),
            ("flete", "NUMERIC(12,2)", ""),
            ("total", "NUMERIC(12,2)", ""),
        ],
        "pk": None,
        "indices": ["fecha_compra", "id_pedido", "id_cliente", "id_producto", "id_vendedor"],
    },
}

# ============================================================
# Función para convertir valores vacíos/NaN/NaT en None (NULL)
# ============================================================
def a_none(valor):
    if valor is None:
        return None
    if isinstance(valor, float) and math.isnan(valor):
        return None
    if isinstance(valor, (date, datetime)):
        return valor
    return valor

# ============================================================
# 3. Conectar a Supabase con psycopg2 usando sslmode=require
# ============================================================
conn_string = database_url
if "sslmode=" not in conn_string:
    separator = "&" if "?" in conn_string else "?"
    conn_string = f"{conn_string}{separator}sslmode=require"

try:
    conn_pg = psycopg2.connect(conn_string)
except Exception as e:
    print(f"ERROR al conectar a Supabase: {e}")
    sys.exit(1)

conn_pg.autocommit = False
cur = conn_pg.cursor()

try:
    # 4. Crear el esquema estrella si no existe. Nada en public.
    cur.execute("CREATE SCHEMA IF NOT EXISTS estrella")
    conn_pg.commit()
    print("Esquema 'estrella' verificado en Supabase.")

    # 5. Para cada tabla: borrar si existe y volver a crear
    for t in tablas:
        def_pg = tablas_pg[t]
        cols_sql = ", ".join(
            f'"{nombre}" {tipo} {extra}'.strip() for nombre, tipo, extra in def_pg["columnas"]
        )
        cur.execute(f'DROP TABLE IF EXISTS estrella."{t}"')
        cur.execute(f'CREATE TABLE estrella."{t}" ({cols_sql})')
        conn_pg.commit()
        print(f"Tabla estrella.{t} creada en Supabase.")

        # 6. Insertar datos por lotes de 5.000 con execute_values
        filas = datos[t]
        nombres_cols = ", ".join(f'"{c}"' for c in columnas_duckdb[t])
        placeholders = ", ".join(["%s"] * len(columnas_duckdb[t]))
        insert_sql = f'INSERT INTO estrella."{t}" ({nombres_cols}) VALUES %s'

        lote = 5000
        total_insertadas = 0
        for i in range(0, len(filas), lote):
            bloque = filas[i:i + lote]
            bloque_limpio = []
            for fila in bloque:
                bloque_limpio.append(tuple(a_none(v) for v in fila))
            execute_values(cur, insert_sql, bloque_limpio)
            total_insertadas += len(bloque_limpio)
            print(f"  {t}: insertadas {total_insertadas:,} de {len(filas):,} filas")

        conn_pg.commit()
        print(f"  {t}: {total_insertadas:,} filas insertadas en Supabase.")

    # 7. Crear llave primaria de cada dimensión e índices en hechos_ventas
    for t in tablas:
        def_pg = tablas_pg[t]
        if def_pg["pk"]:
            cur.execute(
                f'ALTER TABLE estrella."{t}" ADD PRIMARY KEY ("{def_pg["pk"]}")'
            )
            conn_pg.commit()
            print(f"Llave primaria creada en estrella.{t} ({def_pg['pk']}).")

    for idx in tablas_pg["hechos_ventas"]["indices"]:
        cur.execute(
            f'CREATE INDEX IF NOT EXISTS idx_hechos_ventas_{idx} ON estrella.hechos_ventas("{idx}")'
        )
        conn_pg.commit()
        print(f"Índice creado en estrella.hechos_ventas ({idx}).")

    # 8. Comparar DuckDB contra Supabase
    print("")
    print("=== Comparación DuckDB vs Supabase ===")

    con_duck2 = duckdb.connect(str(DB_PATH), read_only=True)
    comparativa = []
    todo_coincide = True

    for t in tablas:
        filas_duck = filas_duckdb[t]
        filas_pg = cur.execute(f'SELECT COUNT(*) FROM estrella."{t}"').fetchone()[0]
        coincide = filas_duck == filas_pg
        if not coincide:
            todo_coincide = False
        comparativa.append((t, filas_duck, filas_pg, "SÍ" if coincide else "NO"))

    # Suma de precio de hechos_ventas
    if "hechos_ventas" in datos:
        suma_duck = con_duck2.execute(
            "SELECT CAST(SUM(precio) AS DECIMAL(18,2)) FROM estrella.hechos_ventas"
        ).fetchone()[0]
        suma_pg = cur.execute(
            "SELECT CAST(SUM(precio) AS NUMERIC(18,2)) FROM estrella.hechos_ventas"
        ).fetchone()[0]
        coincide_suma = suma_duck == suma_pg
        if not coincide_suma:
            todo_coincide = False
        print(f"Suma de precio hechos_ventas - DuckDB: {suma_duck:,.2f} | Supabase: {suma_pg:,.2f} | Coincide: {'SÍ' if coincide_suma else 'NO'}")

    con_duck2.close()

    if not todo_coincide:
        print("ERROR: Algunas cifras no coinciden entre DuckDB y Supabase.")
        sys.exit(1)

    print("")
    print("Todas las tablas coinciden entre DuckDB y Supabase.")

    # Escribir reportes/publicacion_supabase.md
    from datetime import datetime as dt
    fecha_publicacion = dt.now().strftime("%Y-%m-%d %H:%M:%S")

    lineas = []
    lineas.append("# Publicación en Supabase")
    lineas.append("")
    lineas.append(f"Fecha de publicación: {fecha_publicacion}")
    lineas.append("")
    lineas.append("El esquema `estrella` de `olist.duckdb` se publicó en Supabase (esquema `estrella`, nunca en `public`).")
    lineas.append("")
    lineas.append("## Tabla comparativa: filas en DuckDB vs Supabase")
    lineas.append("")
    lineas.append("| Tabla | Filas en DuckDB | Filas en Supabase | Coincide |")
    lineas.append("|-------|-----------------|-------------------|----------|")
    for t, fd, fs, c in comparativa:
        lineas.append(f"| {t} | {fd:,} | {fs:,} | {c} |")
    lineas.append("")
    lineas.append(f"Suma de precio hechos_ventas - DuckDB: {suma_duck:,.2f} | Supabase: {suma_pg:,.2f} | Coincide: {'SÍ' if coincide_suma else 'NO'}")
    lineas.append("")
    lineas.append("La publicación se puede volver a ejecutar sin fallar (usa DROP TABLE IF EXISTS + CREATE TABLE).")

    reporte_path = Path("reportes/publicacion_supabase.md")
    reporte_path.write_text("\n".join(lineas) + "\n", encoding="utf-8")

    print("")
    print("Reporte generado en reportes/publicacion_supabase.md")
    print("")
    print("| Tabla | Filas en DuckDB | Filas en Supabase | Coincide |")
    print("|-------|-----------------|-------------------|----------|")
    for t, fd, fs, c in comparativa:
        print(f"| {t} | {fd:,} | {fs:,} | {c} |")

except Exception as e:
    conn_pg.rollback()
    print(f"ERROR durante la publicación: {e}")
    sys.exit(1)
finally:
    cur.close()
    conn_pg.close()
    print("Conexión a Supabase cerrada.")
