# Arquitectura del tablero analítico Olist

## 1. Propósito

Un tablero web profesional en Python con Flask y arquitectura MVC que responde 7 preguntas de negocio sobre el marketplace Olist. No lleva agentes de IA adentro. Lee siempre del esquema estrella de Supabase (PostgreSQL) usando `DATABASE_URL`, tanto en local como publicado en Vercel. No lee `olist.duckdb`.

## 2. Estructura de archivos y responsabilidades

Todo reside dentro de la carpeta `tablero/` para poder publicarla sola en Vercel.

| Ruta del archivo | Capa (MVC) | Responsabilidad |
|---|---|---|
| `tablero/app/__init__.py` | Modelo/Controlador | Crea la aplicación Flask mediante la función `create_app()`. Registra los blueprints/rutas y apunta a las carpetas de templates y static. |
| `tablero/app/models/db.py` | Modelo | Función `get_conexion()` que abre una conexión a Supabase con `sslmode=require` leyendo `DATABASE_URL` de `.env` con python-dotenv, y función `cerrar_conexion()` que la cierra. Una conexión por petición. |
| `tablero/app/models/consultas.py` | Modelo | Una función por pregunta de negocio (7 funciones) más las funciones de indicadores y de filtros. Todas reciben parámetros (año, estado) y ejecutan solo consultas `SELECT` con parámetros sobre el esquema `estrella` de Supabase. Nunca arman SQL pegando texto del usuario. |
| `tablero/app/controllers/rutas.py` | Controlador | Define las rutas de Flask: `GET /`, `GET /api/filtros`, `GET /api/datos`, `GET /salud`. Cada ruta llama a las funciones del modelo y devuelve la respuesta (HTML o JSON) a la vista. Maneja errores con código 500 sin mostrar la cadena de conexión. |
| `tablero/app/views/templates/index.html` | Vista | Página HTML única del tablero: encabezado, barra de filtros (año y estado), 6 indicadores, 7 tarjetas de preguntas con sus gráficos, y pie de página. Todo en español. |
| `tablero/app/static/css/style.css` | Vista (estática) | Estilos del tablero: diseño profesional sobrio, fondo claro, tarjetas blancas, rejilla responsiva (2 columnas en portátil, 1 en celular). |
| `tablero/app/static/js/graficos.js` | Vista (estática) | Chart.js con 7 gráficos: línea (ventas mes a mes), barras horizontales Pareto (categorías), barras (estados), anillo (pagos), barras mes (entrega), distribución barras (satisfacción), tabla vendedores. Formateo es-CO (punto miles, coma decimales, R$). |
| `tablero/api/index.py` | Entrada Vercel | Punto de entrada para Vercel. Importa `create_app` desde `tablero.app` y expone la variable `app` para que Vercel la sirva como función serverless. |
| `tablero/vercel.json` | Configuración | Configuración de despliegue en Vercel (ruta del punto de entrada, rutas de archivos estáticos si fuera necesario). |
| `tablero/requirements.txt` | Dependencias | Librerías que necesita el tablero en Vercel: `flask`, `psycopg2-binary`, `python-dotenv`. Nunca `duckdb` ni `pandas`. |
| `tablero/iniciar_local.py` | Entrada local | Inicia la aplicación en `http://localhost:5000` ejecutando `uv run`. Carga `.env`, crea la app con `create_app()` y arranca el servidor de desarrollo de Flask. |

## 3. Rutas de Flask

### GET /
Entrega la página del tablero (`index.html` renderizada). No recibe parámetros obligatorios. Los filtros se aplican desde el frontend llamando a `/api/datos`.

### GET /api/filtros
Entrega los valores disponibles para los filtros del tablero:
- `anios`: lista de años de compra disponibles (ej. `[2016, 2017, 2018]`).
- `estados`: lista de estados de Brasil con clientes (ej. `["SP", "RJ", "MG", ...]`).

Respuesta JSON:
```json
{
  "anios": [2016, 2017, 2018],
  "estados": ["SP", "RJ", "MG", "RS", "PR", "SC", "BA"]
}
```

### GET /api/datos
Recibe parámetros opcionales por query string: `anio` (entero) y `estado` (texto). Entrega en un solo JSON todo lo que el tablero necesita: indicadores y las 7 preguntas de negocio.

Contrato exacto del JSON de respuesta:

| Llave | Tipo | Descripción | Ejemplo |
|---|---|---|---|
| `indicadores` | objeto | Cifras globales del tablero | `{ "ventas": 13591643.70, "flete": 2256599.44, "pedidos": 99441, "ticket_promedio": 136.68, "clientes": 96096, "calificacion_promedio": 4.12, "porcentaje_entrega_tardia": 12.5 }` |
| `ventas_por_mes` | lista de objetos | Evolución de ventas mes a mes | `[ { "mes": "2017-01", "ventas": 450000.00 }, ... ]` |
| `categorias` | lista de objetos | 10 primeras categorías con ventas y porcentaje acumulado (Pareto) | `[ { "categoria": "beleza_saude", "ventas": 2100000.00, "porcentaje_acumulado": 15.45 }, ... ]` |
| `estados` | lista de objetos | 10 primeros estados con clientes | `[ { "estado": "SP", "clientes": 45000 }, ... ]` |
| `pagos` | lista de objetos | Tipo de pago y porcentaje de pedidos | `[ { "tipo": "boleto", "porcentaje_pedidos": 45.2 }, ... ]` |
| `entrega_por_mes` | lista de objetos | Días promedio de entrega y porcentaje tardío por mes | `[ { "mes": "2017-01", "dias_promedio": 12.3, "porcentaje_tardio": 10.5 }, ... ]` |
| `satisfaccion` | objeto | Distribución de calificaciones 1-5 y promedio a tiempo vs tardía | `{ "distribucion": { "1": 200, "2": 500, "3": 1200, "4": 8000, "5": 88000 }, "promedio_a_tiempo": 4.3, "promedio_tardio": 3.1 }` |
| `vendedores` | lista de objetos | 10 primeros vendedores con ciudad, estado, ventas y pedidos | `[ { "id_vendedor": "abc123", "ciudad": "Sao Paulo", "estado": "SP", "ventas": 150000.00, "pedidos": 1100 }, ... ]` |

Ejemplo completo (valores ilustrativos):
```json
{
  "indicadores": {
    "ventas": 13591643.70,
    "flete": 2256599.44,
    "pedidos": 99441,
    "ticket_promedio": 136.68,
    "clientes": 96096,
    "calificacion_promedio": 4.12,
    "porcentaje_entrega_tardia": 12.5
  },
  "ventas_por_mes": [
    { "mes": "2016-09", "ventas": 120000.00 },
    { "mes": "2016-10", "ventas": 450000.00 }
  ],
  "categorias": [
    { "categoria": "beleza_saude", "ventas": 2100000.00, "porcentaje_acumulado": 15.45 },
    { "categoria": "saude_seguranca", "ventas": 1800000.00, "porcentaje_acumulado": 28.70 }
  ],
  "estados": [
    { "estado": "SP", "clientes": 45000 },
    { "estado": "RJ", "clientes": 12000 }
  ],
  "pagos": [
    { "tipo": "boleto", "porcentaje_pedidos": 45.2 },
    { "tipo": "cartao_credito", "porcentaje_pedidos": 32.1 }
  ],
  "entrega_por_mes": [
    { "mes": "2017-01", "dias_promedio": 12.3, "porcentaje_tardio": 10.5 }
  ],
  "satisfaccion": {
    "distribucion": { "1": 200, "2": 500, "3": 1200, "4": 8000, "5": 88000 },
    "promedio_a_tiempo": 4.3,
    "promedio_tardio": 3.1
  },
  "vendedores": [
    { "id_vendedor": "v001", "ciudad": "Sao Paulo", "estado": "SP", "ventas": 150000.00, "pedidos": 1100 }
  ]
}
```

### GET /salud
Responde si la conexión a Supabase funciona. Respuesta JSON simple, por ejemplo `{ "estado": "ok" }` o `{ "estado": "error", "detalle": "..." }`. Nunca muestra la cadena de conexión ni la contraseña.

## 4. Tablas y columnas del esquema estrella usadas por cada pregunta

| Pregunta | Tablas usadas | Columnas clave |
|---|---|---|
| 1. Ventas y evolución mensual | `hechos_ventas`, `dim_fecha` | `hechos_ventas.precio`, `hechos_ventas.fecha_compra`, `dim_fecha.anio`, `dim_fecha.mes` |
| 2. Categorías (Pareto) | `hechos_ventas`, `dim_producto` | `hechos_ventas.precio`, `dim_producto.categoria` |
| 3. Estados de clientes | `hechos_ventas`, `dim_cliente` | `dim_cliente.estado`, `dim_cliente.id_cliente_unico` |
| 4. Formas de pago | `hechos_ventas`, `dim_pedido` | `dim_pedido.tipo_pago_principal`, `dim_pedido.id_pedido` |
| 5. Entrega a tiempo | `hechos_ventas`, `dim_pedido` | `dim_pedido.dias_entrega`, `dim_pedido.entrega_tardia`, `dim_pedido.fecha_inconsistente` |
| 6. Satisfacción y entrega tardía | `hechos_ventas`, `dim_pedido` | `dim_pedido.calificacion`, `dim_pedido.entrega_tardia`, `dim_pedido.dias_entrega` |
| 7. Vendedores top | `hechos_ventas`, `dim_vendedor` | `hechos_ventas.precio`, `dim_vendedor.id_vendedor`, `dim_vendedor.ciudad`, `dim_vendedor.estado` |

Reglas de cálculo obligatorias:
- **Ventas** = `SUM(hechos_ventas.precio)`. El flete (`hechos_ventas.flete`) se muestra aparte.
- **Pedidos** = `COUNT(DISTINCT hechos_ventas.id_pedido)`.
- **Ticket promedio** = ventas / pedidos.
- **Clientes** = `COUNT(DISTINCT dim_cliente.id_cliente_unico)`.
- Preguntas 4, 5 y 6 se calculan **por pedido**: primero se obtienen los `id_pedido` distintos de `hechos_ventas` (con filtros) y luego se une con `dim_pedido`. Nunca se cuenta un pedido dos veces.
- Entrega tardía y días de entrega solo sobre pedidos que tienen `dias_entrega` (no nulo).

## 5. Filtros

- `anio`: Todos, 2016, 2017, 2018.
- `estado`: Todos y cada estado de Brasil con clientes.
- Todos los indicadores y gráficos responden a los filtros aplicados.

## 6. Ejecución en local y en Vercel

### En local
`tablero/iniciar_local.py` importa `create_app` desde `tablero.app`, crea la aplicación y ejecuta `app.run()` en `http://localhost:5000`. Se inicia con `uv run`. Carga `DATABASE_URL` de `.env` con python-dotenv.

### En Vercel
`tablero/api/index.py` importa `create_app` desde `tablero.app` y expone la variable `app` como el objeto WSGI que Vercel consume como función serverless. `vercel.json` configura la ruta del punto de entrada.

## 7. Reglas de seguridad y conexión

- Solo consultas de lectura (`SELECT`) con parámetros. Nunca se arma SQL pegando texto del usuario.
- Una conexión por petición, con `sslmode=require`, que se cierra al terminar. Sin sentencias preparadas.
- La cadena de conexión está en `.env` (`DATABASE_URL`) y se lee con python-dotenv. Nunca se imprime ni se almacena en código ni reportes.
- Las librerías se instalan con `uv add`. Nunca `pip`.

## 8. Siguiente subagente

Tras esta entrega de arquitectura, le sigue el **subagente Backend**, que programa `tablero/app/models/`, `tablero/app/controllers/`, `tablero/app/__init__.py`, `tablero/api/index.py`, `tablero/iniciar_local.py` y `tablero/requirements.txt` según este contrato, y prueba cada ruta.
