# Reporte de validación

Validación de reglas de negocio sobre el esquema `limpio` de `olist.duckdb`. Cada regla termina en APROBADA o FALLIDA con la cifra que lo demuestra. No se modificó ninguna tabla.

| # | Regla | Resultado | Cifra |
|---|-------|-----------|-------|
| 1 | limpio.pedidos tiene las mismas filas que crudo.pedidos y id_pedido no se repite | APROBADA | 99,441 filas (crudo: 99,441); id_pedido repetidos: 0 |
| 2 | limpio.items tiene las mismas filas que crudo.items | APROBADA | 112,650 filas (crudo: 112,650) |
| 3 | Suma de precio y suma de flete en limpio.items iguales a crudo.items | APROBADA | precio limpio: 13,591,643.70 = crudo: 13,591,643.70 | flete limpio: 2,256,599.44 = crudo: 2,256,599.44 |
| 4 | Suma de total_pagado en limpio.pagos igual a suma de payment_value en crudo.pagos | APROBADA | total_pagado limpio: 16,008,872.12 = crudo payment_value: 16,008,872.12 |
| 5 | En limpio.resenas y en limpio.pagos, id_pedido no se repite | APROBADA | resenas: id_pedido repetidos 0 | pagos: id_pedido repetidos 0 |
| 6 | Todas las calificaciones entre 1 y 5, y no hay precios ni fletes negativos | APROBADA | calificaciones fuera de rango: 0 | precios negativos: 0 | fletes negativos: 0 |
| 7 | Ningún pedido tiene fecha_entrega anterior a fecha_compra | APROBADA | pedidos con fecha_entrega anterior a fecha_compra: 0 |
| 8 | Todo item encuentra su pedido, producto y vendedor | APROBADA | items sin pedido: 0 | sin producto: 0 | sin vendedor: 0 |

## Detalle de las sumas (reglas 3 y 4)

| Suma | limpio.items | crudo.items | Diferencia |
|------|--------------|-------------|------------|
| Precio | 13,591,643.70 | 13,591,643.70 | 0.00 |
| Flete | 2,256,599.44 | 2,256,599.44 | 0.00 |

| Suma total_pagado en limpio.pagos | 16,008,872.12 |
| Suma payment_value en crudo.pagos | 16,008,872.12 |
| Diferencia | 0.00 |

## Resumen
- Reglas totales: 8
- APROBADAS: 8
- FALLIDAS: 0

No se modificó ninguna tabla.
