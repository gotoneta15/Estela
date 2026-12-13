import os
import sys
import math
from pathlib import Path
from datetime import date, datetime
from decimal import Decimal

from dotenv import load_dotenv
import duckdb
import psycopg2
from psycopg2.extras import execute_values

# ============================================================
# 1. Leer DATABASE_URL de .env con python-dotenv
#    Si no existe o todavía dice el placeholder, se detiene con
#    un mensaje claro. Nunca imprime la cadena ni la contraseña.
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
    cols = con_duck.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_schema='estrella' AND table_name=? ORDER BY ordinal_position",
        [t],
    ).fetchall()
    columnas_duckdb[t] = [c[0] for c in cols]
    tipos_duckdb[t] = [c[1] for c in cols]
    filas = con_duck.execute(f'SELECT * FROM estrella."{t}"').fetchall()
    datos[t] = filas
    filas_duckdb[t] = len(filas)

con_duck.close()

# ============================================================
# Mapeo de tipos DuckDB -> PostgreSQL
# texto -> TEXT; precio, flete, total, total_pagado -> NUMERIC(12,2);
# enteros -> INTEGER; fechas -> DATE o TIMESTAMP; booleanos -> BOOLEAN
# ============================================================
def duck_to_pg(tipo_duck):
    t = tipo_duck.upper()
    if t in ("VARCHAR", "TEXT", "CHARACTER VARYING"):
        return "TEXT"
    if t.startswith("DECIMAL") or t.startswith("NUMERIC"):
        return "NUMERIC(12,2)"
    if t == "DATE":
        return "DATE"
    if t == "TIMESTAMP":
        return "TIMESTAMP"
    if t in ("INTEGER", "BIGINT", "SMALLINT"):
        return "INTEGER"
    if t == "BOOLEAN":
        return "BOOLEAN"
    return "TEXT"

# ============================================================
# Llaves primarias de cada dimensión e índices de hechos_ventas
# ============================================================
pks = {
    "dim_cliente": "id_cliente",
    "dim_producto": "id_producto",
    "dim_vendedor": "id_vendedor",
    "dim_fecha": "fecha",
    "dim_pedido": "id_pedido",
    "hechos_ventas": None,
}

indices_hechos = ["fecha_compra", "id_pedido", "id_cliente", "id_producto", "id_vendedor"]

# ============================================================
# Convertir valores vacíos (NaN, NaT) en None (NULL)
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
    # 4. Crear el esquema estrella si no existe. Nada en el esquema public.
    cur.execute("CREATE SCHEMA IF NOT EXISTS estrella")
    conn_pg.commit()
    print("Esquema 'estrella' verificado en Supabase.")

    # 5. Para cada tabla: la borra si existe y la vuelve a crear con las mismas
    #    columnas y tipos equivalentes de PostgreSQL.
    for t in tablas:
        columnas_sql = ", ".join(
            f'"{nombre}" {duck_to_pg(tipo)}'
            for nombre, tipo in zip(columnas_duckdb[t], tipos_duckdb[t])
        )
        cur.execute(f'DROP TABLE IF EXISTS estrella."{t}"')
        cur.execute(f'CREATE TABLE estrella."{t}" ({columnas_sql})')
        conn_pg.commit()
        print(f"Tabla estrella.{t} creada en Supabase.")

        # 6. Insertar los datos por lotes de 5.000 filas con execute_values,
        #    convirtiendo valores vacíos (NaN, NaT) en NULL.
        filas = datos[t]
        nombres_cols = ", ".join(f'"{c}"' for c in columnas_duckdb[t])
        insert_sql = f'INSERT INTO estrella."{t}" ({nombres_cols}) VALUES %s'

        lote = 5000
        total_insertadas = 0
        for i in range(0, len(filas), lote):
            bloque = filas[i:i + lote]
            bloque_limpio = [tuple(a_none(v) for v in fila) for fila in bloque]
            execute_values(cur, insert_sql, bloque_limpio)
            total_insertadas += len(bloque_limpio)
            print(f"  {t}: insertadas {total_insertadas:,} de {len(filas):,} filas")

        conn_pg.commit()
        print(f"  {t}: {total_insertadas:,} filas insertadas en Supabase.")

    # 7. Crear la llave primaria de cada dimensión y los índices en hechos_ventas.
    for t in tablas:
        pk = pks[t]
        if pk:
            cur.execute(f'ALTER TABLE estrella."{t}" ADD PRIMARY KEY ("{pk}")')
            conn_pg.commit()
            print(f"Llave primaria creada en estrella.{t} ({pk}).")

    for idx in indices_hechos:
        cur.execute(
            f'CREATE INDEX IF NOT EXISTS idx_hechos_ventas_{idx} '
            f'ON estrella.hechos_ventas("{idx}")'
        )
        conn_pg.commit()
        print(f"Índice creado en estrella.hechos_ventas ({idx}).")

    # 8. Comparar DuckDB contra Supabase: filas de cada tabla y suma de precio.
    print("")
    print("=== Comparación DuckDB vs Supabase ===")

    # Crear un cursor nuevo para las consultas de comparación (evita problemas
    # de estado del cursor tras los commits de DDL y DML previos).
    cur_cmp = conn_pg.cursor()

    con_duck2 = duckdb.connect(str(DB_PATH), read_only=True)
    comparativa = []
    todo_coincide = True

    for t in tablas:
        filas_duck = filas_duckdb[t]
        cur_cmp.execute(f'SELECT COUNT(*) FROM estrella."{t}"')
        filas_pg = cur_cmp.fetchone()[0]
        coincide = filas_duck == filas_pg
        if not coincide:
            todo_coincide = False
        comparativa.append((t, filas_duck, filas_pg, "SÍ" if coincide else "NO"))

    # Suma de precio de hechos_ventas
    suma_duck = con_duck2.execute(
        "SELECT CAST(SUM(precio) AS DECIMAL(18,2)) FROM estrella.hechos_ventas"
    ).fetchone()[0]
    cur_cmp.execute(
        "SELECT CAST(SUM(precio) AS NUMERIC(18,2)) FROM estrella.hechos_ventas"
    )
    suma_pg = cur_cmp.fetchone()[0]
    coincide_suma = suma_duck == suma_pg
    if not coincide_suma:
        todo_coincide = False
    print(f"Suma de precio hechos_ventas - DuckDB: {suma_duck:,.2f} | Supabase: {suma_pg:,.2f} | Coincide: {'SÍ' if coincide_suma else 'NO'}")

    con_duck2.close()
    cur_cmp.close()

    if not todo_coincide:
        print("ERROR: Algunas cifras no coinciden entre DuckDB y Supabase.")
        sys.exit(1)

    print("")
    print("Todas las tablas coinciden entre DuckDB y Supabase.")

    # Escribir reportes/publicacion_supabase.md
    fecha_publicacion = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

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
