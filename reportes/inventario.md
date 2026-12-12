# Inventario de datos - capa crudo

Inventario de calidad de cada tabla cargada al esquema `crudo` de `olist.duckdb`. Todos los CSV se cargaron tal como llegan, con todas las columnas como texto. Cifras exactas, nunca aproximadas.

## a) Tablas crudas: filas y columnas

| Tabla | Filas | Columnas |
|-------|-------|----------|
| pedidos | 99,441 | 8 |
| items | 112,650 | 7 |
| pagos | 103,886 | 5 |
| resenas | 99,224 | 7 |
| clientes | 99,441 | 5 |
| productos | 32,951 | 9 |
| vendedores | 3,095 | 4 |
| traduccion | 71 | 2 |

## b) Hallazgos de calidad

- **Productos sin categoría:** 610
- **Valores de review_id repetidos en resenas:** 789
- **Pedidos que tienen más de una reseña:** 547
- **Pedidos que no tienen ningún producto en items:** 775
- **Pedidos que no tienen ningún pago:** 1
- **Categorías de producto que no aparecen en la tabla traduccion:** 2
- **Pedidos donde la fecha de despacho es anterior a la compra, o la fecha de entrega es anterior al despacho:** 189
- **10 ejemplos de ciudades de vendedores mal escritas (con barra, coma o números):**
    - `4482255`
    - `auriflama/sp`
    - `barbacena/ minas gerais`
    - `carapicuiba / sao paulo`
    - `cariacica / es`
    - `jacarei / sao paulo`
    - `maua/sao paulo`
    - `mogi das cruzes / sp`
    - `novo hamburgo, rio grande do sul, brasil`
    - `pinhais/pr`
- **Clientes únicos (customer_unique_id):** 96,096
- **customer_id distintos:** 99,441
- **Total de filas en clientes:** 99,441
