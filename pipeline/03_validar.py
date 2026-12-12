import duckdb
from pathlib import Path

DB_PATH = Path("olist.duckdb")
con = duckdb.connect(str(DB_PATH), read_only=True)

reglas = []

def registrar(numero, descripcion, resultado, cifra, detalle=""):
    reglas.append((numero, descripcion, resultado, cifra, detalle))

# ============================================================
# Regla 1: limpio.pedidos tiene las mismas filas que crudo.pedidos y id_pedido no se repite.
# ============================================================
filas_crudo_pedidos = con.execute("SELECT COUNT(*) FROM crudo.pedidos").fetchone()[0]
filas_limpio_pedidos = con.execute("SELECT COUNT(*) FROM limpio.pedidos").fetchone()[0]
id_pedido_repetidos = con.execute("""
    SELECT COUNT(*) - COUNT(DISTINCT id_pedido) FROM limpio.pedidos
""").fetchone()[0]
ok1 = (filas_crudo_pedidos == filas_limpio_pedidos) and (id_pedido_repetidos == 0)
cifra1 = f"{filas_limpio_pedidos:,} filas (crudo: {filas_crudo_pedidos:,}); id_pedido repetidos: {id_pedido_repetidos}"
registrar(1, "limpio.pedidos tiene las mismas filas que crudo.pedidos y id_pedido no se repite",
          "APROBADA" if ok1 else "FALLIDA", cifra1)

# ============================================================
# Regla 2: limpio.items tiene las mismas filas que crudo.items.
# ============================================================
filas_crudo_items = con.execute("SELECT COUNT(*) FROM crudo.items").fetchone()[0]
filas_limpio_items = con.execute("SELECT COUNT(*) FROM limpio.items").fetchone()[0]
ok2 = filas_crudo_items == filas_limpio_items
cifra2 = f"{filas_limpio_items:,} filas (crudo: {filas_crudo_items:,})"
registrar(2, "limpio.items tiene las mismas filas que crudo.items",
          "APROBADA" if ok2 else "FALLIDA", cifra2)

# ============================================================
# Regla 3: La suma de precio y la suma de flete en limpio.items son iguales a las de crudo.items.
# ============================================================
suma_precio_limpio = con.execute("SELECT CAST(SUM(precio) AS DECIMAL(18,2)) FROM limpio.items").fetchone()[0]
suma_flete_limpio = con.execute("SELECT CAST(SUM(flete) AS DECIMAL(18,2)) FROM limpio.items").fetchone()[0]
suma_precio_crudo = con.execute("SELECT CAST(SUM(CAST(price AS DECIMAL(12,2))) AS DECIMAL(18,2)) FROM crudo.items").fetchone()[0]
suma_flete_crudo = con.execute("SELECT CAST(SUM(CAST(freight_value AS DECIMAL(12,2))) AS DECIMAL(18,2)) FROM crudo.items").fetchone()[0]
ok3 = (suma_precio_limpio == suma_precio_crudo) and (suma_flete_limpio == suma_flete_crudo)
cifra3 = f"precio limpio: {suma_precio_limpio:,.2f} = crudo: {suma_precio_crudo:,.2f} | flete limpio: {suma_flete_limpio:,.2f} = crudo: {suma_flete_crudo:,.2f}"
registrar(3, "Suma de precio y suma de flete en limpio.items iguales a crudo.items",
          "APROBADA" if ok3 else "FALLIDA", cifra3)

# ============================================================
# Regla 4: La suma de total_pagado en limpio.pagos es igual a la suma de payment_value en crudo.pagos.
# ============================================================
suma_total_pagado = con.execute("SELECT CAST(SUM(total_pagado) AS DECIMAL(18,2)) FROM limpio.pagos").fetchone()[0]
suma_payment_value = con.execute("SELECT CAST(SUM(CAST(payment_value AS DECIMAL(12,2))) AS DECIMAL(18,2)) FROM crudo.pagos").fetchone()[0]
ok4 = suma_total_pagado == suma_payment_value
cifra4 = f"total_pagado limpio: {suma_total_pagado:,.2f} = crudo payment_value: {suma_payment_value:,.2f}"
registrar(4, "Suma de total_pagado en limpio.pagos igual a suma de payment_value en crudo.pagos",
          "APROBADA" if ok4 else "FALLIDA", cifra4)

# ============================================================
# Regla 5: En limpio.resenas y en limpio.pagos, id_pedido no se repite.
# ============================================================
resenas_rep = con.execute("SELECT COUNT(*) - COUNT(DISTINCT id_pedido) FROM limpio.resenas").fetchone()[0]
pagos_rep = con.execute("SELECT COUNT(*) - COUNT(DISTINCT id_pedido) FROM limpio.pagos").fetchone()[0]
ok5 = (resenas_rep == 0) and (pagos_rep == 0)
cifra5 = f"resenas: id_pedido repetidos {resenas_rep} | pagos: id_pedido repetidos {pagos_rep}"
registrar(5, "En limpio.resenas y en limpio.pagos, id_pedido no se repite",
          "APROBADA" if ok5 else "FALLIDA", cifra5)

# ============================================================
# Regla 6: Todas las calificaciones están entre 1 y 5, y no hay precios ni fletes negativos.
# ============================================================
calif_fuera = con.execute("SELECT COUNT(*) FROM limpio.resenas WHERE calificacion < 1 OR calificacion > 5").fetchone()[0]
precio_neg = con.execute("SELECT COUNT(*) FROM limpio.items WHERE precio < 0").fetchone()[0]
flete_neg = con.execute("SELECT COUNT(*) FROM limpio.items WHERE flete < 0").fetchone()[0]
total_negativos = calif_fuera + precio_neg + flete_neg
ok6 = total_negativos == 0
cifra6 = f"calificaciones fuera de rango: {calif_fuera} | precios negativos: {precio_neg} | fletes negativos: {flete_neg}"
registrar(6, "Todas las calificaciones entre 1 y 5, y no hay precios ni fletes negativos",
          "APROBADA" if ok6 else "FALLIDA", cifra6)

# ============================================================
# Regla 7: Ningún pedido tiene fecha_entrega anterior a fecha_compra.
# ============================================================
entrega_antes_compra = con.execute("""
    SELECT COUNT(*) FROM limpio.pedidos
    WHERE fecha_entrega IS NOT NULL AND fecha_compra IS NOT NULL
      AND fecha_entrega < fecha_compra
""").fetchone()[0]
ok7 = entrega_antes_compra == 0
cifra7 = f"pedidos con fecha_entrega anterior a fecha_compra: {entrega_antes_compra}"
registrar(7, "Ningún pedido tiene fecha_entrega anterior a fecha_compra",
          "APROBADA" if ok7 else "FALLIDA", cifra7)

# ============================================================
# Regla 8: Todo item encuentra su pedido en limpio.pedidos, su producto en limpio.productos y su vendedor en limpio.vendedores.
# ============================================================
items_sin_pedido = con.execute("""
    SELECT COUNT(*) FROM limpio.items i
    WHERE NOT EXISTS (SELECT 1 FROM limpio.pedidos p WHERE p.id_pedido = i.id_pedido)
""").fetchone()[0]
items_sin_producto = con.execute("""
    SELECT COUNT(*) FROM limpio.items i
    WHERE NOT EXISTS (SELECT 1 FROM limpio.productos pr WHERE pr.id_producto = i.id_producto)
""").fetchone()[0]
items_sin_vendedor = con.execute("""
    SELECT COUNT(*) FROM limpio.items i
    WHERE NOT EXISTS (SELECT 1 FROM limpio.vendedores v WHERE v.id_vendedor = i.id_vendedor)
""").fetchone()[0]
total_huerfanos = items_sin_pedido + items_sin_producto + items_sin_vendedor
ok8 = total_huerfanos == 0
cifra8 = f"items sin pedido: {items_sin_pedido} | sin producto: {items_sin_producto} | sin vendedor: {items_sin_vendedor}"
registrar(8, "Todo item encuentra su pedido, producto y vendedor",
          "APROBADA" if ok8 else "FALLIDA", cifra8)

con.close()

# ============================================================
# Escribir reportes/reporte_validacion.md
# ============================================================
lineas = []
lineas.append("# Reporte de validación")
lineas.append("")
lineas.append("Validación de reglas de negocio sobre el esquema `limpio` de `olist.duckdb`. Cada regla termina en APROBADA o FALLIDA con la cifra que lo demuestra. No se modificó ninguna tabla.")
lineas.append("")
lineas.append("| # | Regla | Resultado | Cifra |")
lineas.append("|---|-------|-----------|-------|")
for num, desc, res, cifra, _ in reglas:
    lineas.append(f"| {num} | {desc} | {res} | {cifra} |")

lineas.append("")
lineas.append("## Detalle de las sumas (reglas 3 y 4)")
lineas.append("")
lineas.append("| Suma | limpio.items | crudo.items | Diferencia |")
lineas.append("|------|--------------|-------------|------------|")
lineas.append(f"| Precio | {suma_precio_limpio:,.2f} | {suma_precio_crudo:,.2f} | {suma_precio_limpio - suma_precio_crudo:,.2f} |")
lineas.append(f"| Flete | {suma_flete_limpio:,.2f} | {suma_flete_crudo:,.2f} | {suma_flete_limpio - suma_flete_crudo:,.2f} |")
lineas.append("")
lineas.append(f"| Suma total_pagado en limpio.pagos | {suma_total_pagado:,.2f} |")
lineas.append(f"| Suma payment_value en crudo.pagos | {suma_payment_value:,.2f} |")
lineas.append(f"| Diferencia | {suma_total_pagado - suma_payment_value:,.2f} |")

lineas.append("")
lineas.append("## Resumen")
aprobadas = sum(1 for _, _, res, _, _ in reglas if res == "APROBADA")
fallidas = sum(1 for _, _, res, _, _ in reglas if res == "FALLIDA")
lineas.append(f"- Reglas totales: {len(reglas)}")
lineas.append(f"- APROBADAS: {aprobadas}")
lineas.append(f"- FALLIDAS: {fallidas}")
lineas.append("")
lineas.append("No se modificó ninguna tabla.")

reporte_path = Path("reportes/reporte_validacion.md")
reporte_path.write_text("\n".join(lineas) + "\n", encoding="utf-8")

print("Reporte de validación generado en reportes/reporte_validacion.md")
print("")
print("| # | Regla | Resultado | Cifra |")
print("|---|-------|-----------|-------|")
for num, desc, res, cifra, _ in reglas:
    print(f"| {num} | {desc} | {res} | {cifra} |")
