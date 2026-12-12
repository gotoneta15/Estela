# Bitácora de limpieza

Registro de decisiones de limpieza aplicadas a la capa `limpio` de `olist.duckdb`. Se lee únicamente del esquema `crudo`. No se borró ninguna fila de `pedidos` ni de `items`.

| # | Decisión | Tabla | Columna | Qué se hizo | Por qué | Filas afectadas |
|---|----------|-------|---------|-------------|---------|-----------------|
| 1 | pedidos | id_pedido (era order_id) | Renombrar columna y crear tabla limpia | Nombres en español | 99,441 |
| 2 | pedidos | fecha_compra, fecha_aprobacion, fecha_despacho, fecha_entrega, fecha_estimada | Convertir de texto a TIMESTAMP | Tipos de dato correctos | 99,441 |
| 3 | pedidos | estado | Renombrar columna (era order_status) | Nombres en español | 99,441 |
| 4 | pedidos | fecha_inconsistente | Agregar booleano: verdadero si fechas inconsistentes | Marcar pedidos con problemas de fecha sin borrarlos | 189 |
| 5 | items | id_pedido, numero_item, id_producto, id_vendedor, fecha_limite_envio, precio, flete | Renombrar columnas y convertir tipos | Nombres en español y tipos correctos | 112,650 |
| 6 | pagos | id_pedido, total_pagado, n_pagos, tipo_pago_principal | Agregar por pedido: suma de pagos, cantidad, tipo principal | Una fila por pedido | 103,886 |
| 7 | pagos | tipo_pago_principal | Tipo del pago de mayor valor por pedido | Identificar forma de pago principal | 2,961 |
| 8 | resenas | id_pedido, calificacion, fecha_respuesta | Una fila por pedido: conserva la reseña de respuesta más reciente | Evitar duplicados por pedido | 99,224 |
| 9 | productos | categoria | Categorías vacías o nulas pasan a 'sin_categoria' | Estandarizar categoría | 610 |
| 10 | productos | categoria_ingles | Agregar columna con traducción del inglés | Contar con categoría en inglés | 32,951 |
| 11 | clientes | ciudad | Minúscula y sin espacios sobrantes | Estandarizar ciudad | 99,441 |
| 12 | clientes | estado | Mayúscula | Estandarizar estado | 99,441 |
| 13 | clientes | id_cliente_unico | Conservar customer_unique_id con nuevo nombre | Identificar cliente único | 99,441 |
| 14 | vendedores | ciudad | Minúscula, sin espacios; si trae barra/coma/backslash, conserva texto antes del signo | Estandarizar ciudad | 3,095 |
| 15 | vendedores | estado | Mayúscula | Estandarizar estado | 3,095 |

## Resumen de filas en esquema limpio

| Tabla | Filas |
|-------|-------|
| pedidos | 99,441 |
| items | 112,650 |
| pagos | 99,440 |
| resenas | 98,673 |
| productos | 32,951 |
| clientes | 99,441 |
| vendedores | 3,095 |

## Resumen de la bitácora

- Total de decisiones registradas: 15
- Pedidos con `fecha_inconsistente = verdadero`: 189
- Productos con `categoria = 'sin_categoria'`: 610
- Reseñas duplicadas eliminadas (quedó una por pedido): 551
- Pedidos con varios pagos agregados: 2,961
- Vendedores con ciudad limpiada (barra/coma/backslash): 18
