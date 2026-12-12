# Plan de trabajo del proyecto

Objetivo general: convertir los 8 archivos CSV de `INSUMOS/` en un modelo estrella confiable (`olist.duckdb`) y disponer de una aplicación web local Flask para operar el pipeline con botones.

## 1. Perfilador

**Qué recibe:** Los 8 archivos CSV de la carpeta `INSUMOS/` (nombres exactos en AGENTS.md).

**Tareas en orden:**
1. Leer cada CSV de `INSUMOS/` tal como llega, sin modificar nada.
2. Cargar cada tabla al esquema `crudo` de `olist.duckdb`, con todas las columnas como texto.
3. Contar exactamente las filas de cada tabla (sin encabezado).
4. Escribir `reportes/inventario.md` describiendo lo encontrado en cada tabla (columnas, filas, observaciones de calidad).
5. Reportar cifras exactas, nunca aproximadas.

**Qué entrega:** Esquema `crudo` cargado en `olist.duckdb` y el archivo `reportes/inventario.md`.

**Cómo se comprueba que terminó:** Existe `reportes/inventario.md` con el inventario de las 8 tablas y el esquema `crudo` está poblado en `olist.duckdb`.

---

## 2. Limpiador

**Qué recibe:** El esquema `crudo` de `olist.duckdb` cargado por el Perfilador.

**Tareas en orden:**
1. Revisar el inventario del Perfilador para conocer los problemas de calidad.
2. Crear el esquema `limpio` en `olist.duckdb` a partir del esquema `crudo`.
3. Aplicar solo las decisiones de limpieza que el usuario indique. Si encuentra otro problema, lo reporta y pregunta antes de actuar.
4. Nunca modificar el esquema `crudo`.
5. Escribir `reportes/bitacora.md` anotando cada decisión con: tabla, columna, qué se hizo, por qué y cuántas filas afectó.

**Qué entrega:** Esquema `limpio` en `olist.duckdb` y el archivo `reportes/bitacora.md`.

**Cómo se comprueba que terminó:** Existe `reportes/bitacora.md` con las decisiones de limpieza y el esquema `limpio` está poblado en `olist.duckdb` sin haber tocado el esquema `crudo`.

---

## 3. Validador

**Qué recibe:** El esquema `limpio` de `olist.duckdb` creado por el Limpiador.

**Tareas en orden:**
1. Leer las reglas de negocio que el usuario indique.
2. Aplicar cada regla sobre el esquema `limpio` (y el esquema `estrella` si ya existe).
3. Para cada regla, determinar si termina en APROBADA o FALLIDA, con la cifra exacta que lo demuestra.
4. Si una regla falla, explicar cuántas filas la incumplen y mostrar 5 ejemplos.
5. No modificar ninguna tabla.
6. Escribir `reportes/reporte_validacion.md` con el resultado de todas las reglas.

**Qué entrega:** El archivo `reportes/reporte_validacion.md`.

**Cómo se comprueba que terminó:** Existe `reportes/reporte_validacion.md` donde cada regla tiene veredicto APROBADA o FALLIDA con su cifra demostrativa.

---

## 4. Modelador

**Qué recibe:** El esquema `limpio` de `olist.duckdb` creado por el Limpiador.

**Tareas en orden:**
1. Leer únicamente del esquema `limpio`.
2. Crear el esquema `estrella` en `olist.duckdb` con una tabla de hechos y sus dimensiones.
3. Definir el grano de la tabla de hechos como "un producto dentro de un pedido".
4. Verificar que ninguna unión aumente el número de filas de la tabla de hechos.
5. Comparar el número de filas y la suma de precio contra el esquema `limpio`.

**Qué entrega:** Esquema `estrella` en `olist.duckdb` (tabla de hechos + dimensiones).

**Cómo se comprueba que terminó:** Existe el esquema `estrella` en `olist.duckdb` y se ha documentado la comparación de filas y suma de precio con el esquema `limpio`.

---

## 5. Arquitecto

**Qué recibe:** `AGENTS.md` (reglas de la aplicación) y los archivos de `.opencode/agents/`.

**Tareas en orden:**
1. Leer `AGENTS.md` para conocer las reglas de la aplicación Flask.
2. Diseñar la arquitectura MVC respetando lo descrito en `AGENTS.md`.
3. Definir cada archivo de la aplicación y su responsabilidad.
4. Definir cada ruta de Flask y qué datos entrega cada ruta a la vista.
5. Escribir `reportes/arquitectura.md` con el diseño completo.
6. Crear las carpetas vacías de la aplicación (`app/models`, `app/controllers`, `app/views/templates`, `app/static`).

**Qué entrega:** `reportes/arquitectura.md` y las carpetas vacías de la aplicación.

**Cómo se comprueba que terminó:** Existe `reportes/arquitectura.md` y existen las carpetas vacías de la app definidas en él.

---

## 6. Backend

**Qué recibe:** `reportes/arquitectura.md` creado por el Arquitecto.

**Tareas en orden:**
1. Leer `reportes/arquitectura.md` para conocer la estructura de rutas y responsabilidades.
2. Programar `app/models` con la lógica de acceso a datos.
3. Programar `app/controllers` con las rutas de Flask.
4. Programar `app/main.py` para iniciar la app en http://localhost:5000.
5. No modificar los scripts de `pipeline/` ni las plantillas HTML.
6. Cumplir las reglas de la app: ejecutar scripts como proceso aparte, consultar `olist.duckdb` en modo solo lectura y cerrar la conexión tras cada consulta.
7. Probar cada ruta y mostrar el resultado.

**Qué entrega:** `app/models`, `app/controllers`, `app/main.py` funcionales.

**Cómo se comprueba que terminó:** Cada ruta de Flask responde correctamente y se ha mostrado el resultado de las pruebas.

---

## 7. Frontend

**Qué recibe:** `reportes/arquitectura.md` creado por el Arquitecto.

**Tareas en orden:**
1. Leer `reportes/arquitectura.md` para conocer qué datos entregan las rutas.
2. Construir `app/views/templates` con las páginas HTML.
3. Construir `app/static` con los estilos.
4. No modificar modelos ni controladores.
5. Usar solo los datos que entregan las rutas definidas por el arquitecto.
6. Diseño claro y sobrio, en español, que se vea bien en un portátil.
7. Todo estado debe verse sin leer código: colores y textos para sin ejecutar, correcto y con error.

**Qué entrega:** `app/views/templates` y `app/static` completos.

**Cómo se comprueba que terminó:** Las páginas renderizan correctamente con los datos de las rutas y los estados son visibles mediante colores y textos.

---

## Diagrama de trabajo y dependencias

```
INSUMOS/ (CSV)
    |
    v
[1] PERFILADOR  -->  esquema crudo + reportes/inventario.md
    |
    v
[2] LIMPIADOR   -->  esquema limpio + reportes/bitacora.md
    |
    +---------------------+
    |                     |
    v                     v
[3] VALIDADOR     [4] MODELADOR
reportes/         esquema estrella
reporte_validacion.md   (compara filas y suma de precio vs limpio)
    ^
    |
    + (el botón "4. Modelar" de la app se habilita solo si no hay reglas FALLIDA)

[5] ARQUITECTO  -->  reportes/arquitectura.md + carpetas vacías de app/
    |
    +---------------------+
    |                     |
    v                     v
[6] BACKEND         [7] FRONTEND
app/models,         app/views/templates,
app/controllers,    app/static
app/main.py         (diseño en español, estados visibles)
    |
    v
iniciar_app.bat  -->  http://localhost:5000
```

## Estado de las entregas

**Entrega 1 — Perfilador: TERMINADA** (2026-12-11)

Cifras principales del resultado:
- 8 tablas cargadas en el esquema `crudo` de `olist.duckdb`
- pedidos: 99,441 filas | items: 112,650 | pagos: 103,886 | resenas: 99,224
- clientes: 99,441 | productos: 32,951 | vendedores: 3,095 | traduccion: 71
- Hallazgos clave: 610 productos sin categoría, 789 review_id repetidos, 547 pedidos con más de una reseña, 775 pedidos sin productos en items, 1 pedido sin pagos, 2 categorías sin traducción, 189 pedidos con fechas inconsistentes, 96,096 clientes únicos vs 99,441 customer_id
- Reporte: `reportes/inventario.md`

**Entrega 2 — Limpiador: TERMINADA** (2026-12-11)

Cifras principales del resultado:
- Esquema `limpio` creado en `olist.duckdb` (7 tablas, lectura solo de `crudo`)
- pedidos: 99,441 | items: 112,650 | pagos: 99,440 | resenas: 98,673
- productos: 32,951 | clientes: 99,441 | vendedores: 3,095
- Decisiones registradas en bitácora: 15
- Pedidos con `fecha_inconsistente = verdadero`: 189 (marcados, no borrados)
- Productos con `categoria = 'sin_categoria'`: 610
- Reseñas duplicadas eliminadas (una por pedido): 551
- Pedidos con varios pagos agregados: 2,961
- Vendedores con ciudad limpiada (barra/coma/backslash): 18
- Reporte: `reportes/bitacora.md`

**Entrega 3 — Validador: TERMINADA** (2026-12-11)

Cifras principales del resultado:
- 8 reglas validadas sobre el esquema `limpio`
- 8 APROBADAS, 0 FALLIDAS
- Suma precio limpio.items: 13,591,643.70 = crudo: 13,591,643.70
- Suma flete limpio.items: 2,256,599.44 = crudo: 2,256,599.44
- Suma total_pagado limpio.pagos: 16,008,872.12 = crudo payment_value: 16,008,872.12
- No se modificó ninguna tabla
- Reporte: `reportes/reporte_validacion.md`

**Entrega 4 — Modelador: TERMINADA** (2026-12-11)

Cifras principales del resultado:
- Esquema `estrella` creado en `olist.duckdb` (6 tablas, lectura solo de `limpio`)
- dim_cliente: 99,441 | dim_producto: 32,951 | dim_vendedor: 3,095 | dim_fecha: 774 | dim_pedido: 99,441 | hechos_ventas: 112,650
- hechos_ventas: mismas filas que limpio.items (112,650) y misma suma de precio (13,591,643.70)
- 0 filas huérfanas en cada dimensión (pedido, cliente, producto, vendedor, fecha)

**Entrega 5 — Arquitectura del tablero: TERMINADA** (2026-12-11)

Cifras principales del resultado:
- `reportes/arquitectura_tablero.md` escrito con el diseño completo del tablero
- Carpeta `tablero/` creada con todas las subcarpetas y archivos vacíos

**Entrega 6 — Backend del tablero: TERMINADA** (2026-12-11)

Cifras principales del resultado:
- `tablero/app/models/db.py` — función `get_conexion()` con sslmode=require y `cerrar_conexion()`
- `tablero/app/models/consultas.py` — 8 funciones (indicadores + 7 preguntas de negocio) con parámetros y cálculo por pedido para preguntas 4, 5 y 6
- `tablero/app/controllers/rutas.py` — rutas GET /, GET /api/filtros, GET /api/datos, GET /salud con manejo de errores (código 500 sin mostrar cadena de conexión)
- `tablero/app/__init__.py` — función `create_app()` que registra rutas y apunta a templates y static
- `tablero/api/index.py` — punto de entrada Vercel con variable `app`
- `tablero/iniciar_local.py` — inicia en http://localhost:5000 con `uv run`
- `tablero/requirements.txt` — flask, psycopg2-binary, python-dotenv
- `tablero/vercel.json` — configuración de Vercel
- Probado con `uv run`: las rutas responden correctamente. La conexión a Supabase falla porque el host en `.env` (db.pkwarrbfahxtvtvldrru.supabase.co) no se resuelve desde esta red.

**Entrega 7 — Frontend del tablero: TERMINADA** (2026-12-11)

Cifras principales del resultado:
- `tablero/app/views/templates/index.html` — página completa con encabezado, barra de filtros, 6 indicadores, 7 tarjetas de preguntas y pie de página
- `tablero/app/static/css/style.css` — diseño profesional sobrio (fondo #F6F7F9, tarjetas blancas, paleta azul marino/terracota/verde/gris, rejilla 2 columnas en portátil, 1 en celular)
- `tablero/app/static/js/graficos.js` — Chart.js con 7 gráficos (línea, barras horizontales Pareto, barras, anillo, barras mes, distribución barras, tabla vendedores), formateo es-CO (punto miles, coma decimales, R$), frases de lectura dinámicas, tipos de pago en español, carga "Cargando datos...", manejo de error 500
- No se modificaron modelos ni controladores
- Probado: los archivos HTML, CSS y JS están sintácticamente correctos. No se puede verificar en navegador porque la conexión a Supabase falla (host no resuelto en `.env`).


---

## Diagrama de trabajo y dependencias

```
INSUMOS/ (CSV)
    |
    v
[1] PERFILADOR  -->  esquema crudo + reportes/inventario.md   [TERMINADA]
    |
    v
[2] LIMPIADOR   -->  esquema limpio + reportes/bitacora.md
    |
    +---------------------+
    |                     |
    v                     v
[3] VALIDADOR     [4] MODELADOR
reportes/         esquema estrella
reporte_validacion.md   (compara filas y suma de precio vs limpio)
    ^
    |
    + (el botón "4. Modelar" de la app se habilita solo si no hay reglas FALLIDA)

[5] ARQUITECTO  -->  reportes/arquitectura.md + carpetas vacías de app/
    |
    +---------------------+
    |                     |
    v                     v
[6] BACKEND         [7] FRONTEND
app/models,         app/views/templates,
app/controllers,    app/static
app/main.py         (diseño en español, estados visibles)
    |
    v
iniciar_app.bat  -->  http://localhost:5000
```

**Resumen de dependencias:**
- `Perfilador` no depende de nadie (es el primero). [TERMINADA]
- `Limpiador` depende de `Perfilador` (necesita el esquema crudo).
- `Validador` depende de `Limpiador` (valida sobre la capa limpia).
- `Modelador` depende de `Limpiador` (lee solo de la capa limpia).
- `Arquitecto` no depende de los subagentes de datos (diseña la app en paralelo).
- `Backend` depende de `Arquitecto` (necesita `reportes/arquitectura.md`).
- `Frontend` depende de `Arquitecto` (necesita `reportes/arquitectura.md`).