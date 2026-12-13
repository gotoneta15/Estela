# Publicación en Supabase

Fecha de publicación: 2026-12-12 20:01:12

El esquema `estrella` de `olist.duckdb` se publicó en Supabase (esquema `estrella`, nunca en `public`).

## Tabla comparativa: filas en DuckDB vs Supabase

| Tabla | Filas en DuckDB | Filas en Supabase | Coincide |
|-------|-----------------|-------------------|----------|
| dim_cliente | 99,441 | 99,441 | SÍ |
| dim_producto | 32,951 | 32,951 | SÍ |
| dim_vendedor | 3,095 | 3,095 | SÍ |
| dim_fecha | 774 | 774 | SÍ |
| dim_pedido | 99,441 | 99,441 | SÍ |
| hechos_ventas | 112,650 | 112,650 | SÍ |

Suma de precio hechos_ventas - DuckDB: 13,591,643.70 | Supabase: 13,591,643.70 | Coincide: SÍ

La publicación se puede volver a ejecutar sin fallar (usa DROP TABLE IF EXISTS + CREATE TABLE).
