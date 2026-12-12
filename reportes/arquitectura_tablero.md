# Arquitectura del tablero analítico Olist

## 1. Responsabilidad de cada archivo

### Modelos
| Archivo | Responsabilidad |
|---------|-----------------|
| `tablero/app/__init__.py` | Crea y configura la aplicación Flask mediante la función `create_app()`. Registra blueprints, configura variables de entorno y establece el contexto de la app. |
| `tablero/app/models/db.py` | Gestiona la conexión a Supabase (PostgreSQL). Abre una conexión por petición con `sslmode=require`, la cierra al terminar. Expone una función `get_conexion()` que retorna una conexión psycopg2 lista para usar. |
| `tablero/app/models/consultas.py` | Contiene una función por cada pregunta de negocio (7 funciones). Cada función ejecuta una consulta SELECT con parámetros contra el esquema `estrella` de Supabase y retorna los datos listos para serializar a JSON. No modifica ninguna tabla. |

### Controladores
| Archivo | Responsabilidad |
|---------|-----------------|
| `tablero/app/controllers/rutas.py` | Define las rutas de Flask: `GET /`, `GET /api/filtros`, `GET /api/datos`, `GET /salud`. Recibe parámetros de consulta, llama a las funciones de `consultas.py` y retorna las respuestas (HTML o JSON). |

### Vistas
| Archivo | Responsabilidad |
|---------|-----------------|
| `tablero/app/views/templates/index.html` | Página principal del tablero. Muestra los 7 indicadores, los 7 gráficos/tableros de las 7 preguntas y los controles de filtro (año y estado). Consume el JSON de `/api/datos`. |

### Estáticos
| Archivo | Responsabilidad |
|---------|-----------------|
| `tablero/app/static/css/style.css` | Estilos del tablero: diseño claro, sobrio, en español, adaptado a portátil. Colores para estados (sin ejecutar, correcto, error, tardío, a tiempo). |
| `tablero/app/static/js/graficos.js` | Lógica de frontend: llama a `/api/datos`, renderiza los 7 gráficos (líneas, barras, pastel, mapa de estados, etc.) y aplica los filtros. |

### Despliegue
| Archivo | Responsabilidad |
|---------|-----------------|
| `tablero/api/index.py` | Punto de entrada para Vercel. Importa `create_app` de `tablero.app` y expone la variable `app` para que Vercel sirva la aplicación. |
| `tablero/vercel.json` | Configuración de Vercel: rutas, entorno, funciones serverless. |
| `tablero/requirements.txt` | Librerías para Vercel: `flask`, `psycopg2-binary`, `python-dotenv`. Nunca `duckdb` ni `pandas`. |
| `tablero/iniciar_local.py` | Inicia el tablero localmente en `http://localhost:5000` usando `uv run`. Carga `.env` con `python-dotenv` y ejecuta `create_app()`. |

---

## 2. Rutas de Flask

| Ruta | Método | Parámetros | Respuesta | Descripción |
|------|--------|------------|-----------|-------------|
| `GET /` | GET | Ninguna | HTML | Entrega la página principal del tablero (`index.html`). |
| `GET /api/filtros` | GET | Ninguna | JSON | Entrega los años disponibles (Todos, 2016, 2017, 2018) y los estados de cliente disponibles. |
| `GET /api/datos` | GET | `anio` (opcional), `estado` (opcional) | JSON | Entrega en un solo JSON todos los indicadores y las 7 preguntas, filtrados por año y/o estado. |
| `GET /salud` | GET | Ninguna | JSON | Responde si la conexión a Supabase funciona, sin mostrar la cadena de conexión. |

---

## 3. Contrato del JSON de `/api/datos`

```json
{
  "indicadores": {
    "ventas": 13591643.70,
    "flete": 2256599.44,
    "pedidos": 99441,
    "ticket_promedio": 136.68,
    "clientes": 96096,
    "calificacion_promedio": 4.29,
    "porcentaje_entrega_tardia": 8.10
  },
  "ventas_por_mes": [
    { "mes": "2017-01", "ventas": 450000.00, "pedidos": 3200 },
    { "mes": "2017-02", "ventas": 480000.00, "pedidos": 3400 }
  ],
  "categorias": [
    { "categoria": "health_beauty", "ventas": 1258681.34, "porcentaje_acumulado": 9.26 },
    { "categoria": "watches_gifts", "ventas": 1205005.68, "porcentaje_acumulado": 18.14 }
  ],
  "estados": [
    { "estado": "SP", "clientes": 45000, "ventas": 5200000.00 },
    { "estado": "RJ", "clientes": 12000, "ventas": 1500000.00 }
  ],
  "pagos": [
    { "tipo": "credit_card", "porcentaje_pedidos": 65.4 },
    { "tipo": "boleto", "porcentaje_pedidos": 19.2 }
  ],
  "entrega_por_mes": [
    { "mes": "2017-01", "dias_promedio": 12.5, "porcentaje_tardio": 8.1 },
    { "mes": "2017-02", "dias_promedio": 11.8, "porcentaje_tardio": 6.4 }
  ],
  "satisfaccion": {
    "distribucion": [
      { "calificacion": 1, "cantidad": 1200 },
      { "calificacion": 2, "cantidad": 2400 },
      { "calificacion": 3, "cantidad": 8500 },
      { "calificacion": 4, "cantidad": 25000 },
      { "calificacion": 5, "cantidad": 62000 }
    ],
    "promedio_a_tiempo": 4.45,
    "promedio_tardio": 2.57
  },
  "vendedores": [
    { "id_vendedor": "abc123", "ciudad": "sao paulo", "estado": "SP", "ventas": 450000.00, "pedidos": 3200 },
    { "id_vendedor": "def456", "ciudad": "rio de janeiro", "estado": "RJ", "ventas": 320000.00, "pedidos": 2400 }
  ]
}
```

**Esquema de llaves:**

| Llave | Tipo | Descripción |
|-------|------|-------------|
| `indicadores.ventas` | número (decimal) | Suma de `precio` de `estrella.hechos_ventas` |
| `indicadores.flete` | número (decimal) | Suma de `flete` de `estrella.hechos_ventas` |
| `indicadores.pedidos` | entero | Cantidad de `id_pedido` distintos en `hechos_ventas` |
| `indicadores.ticket_promedio` | número (decimal) | `ventas / pedidos` |
| `indicadores.clientes` | entero | Cantidad de `id_cliente_unico` distintos |
| `indicadores.calificacion_promedio` | número (decimal) | Promedio de `calificacion` en `dim_pedido` |
| `indicadores.porcentaje_entrega_tardia` | número (decimal) | Porcentaje de pedidos con `entrega_tardia = true` |
| `ventas_por_mes` | array de objetos | `mes` (string), `ventas` (decimal), `pedidos` (entero) |
| `categorias` | array de objetos | `categoria` (string), `ventas` (decimal), `porcentaje_acumulado` (decimal) — top 10 |
| `estados` | array de objetos | `estado` (string), `clientes` (entero), `ventas` (decimal) — top 10 |
| `pagos` | array de objetos | `tipo` (string), `porcentaje_pedidos` (decimal) |
| `entrega_por_mes` | array de objetos | `mes` (string), `dias_promedio` (decimal), `porcentaje_tardio` (decimal) |
| `satisfaccion.distribucion` | array de objetos | `calificacion` (entero 1-5), `cantidad` (entero) |
| `satisfaccion.promedio_a_tiempo` | número (decimal) | Promedio de calificación en entregas a tiempo |
| `satisfaccion.promedio_tardio` | número (decimal) | Promedio de calificación en entregas tardías |
| `vendedores` | array de objetos | `id_vendedor` (string), `ciudad` (string), `estado` (string), `ventas` (decimal), `pedidos` (entero) — top 10 |

---

## 4. Tablas y columnas del esquema estrella por pregunta

| Pregunta | Tabla(s) usada(s) | Columnas clave |
|----------|-------------------|----------------|
| 1. Ventas y evolución mensual | `estrella.hechos_ventas` + `estrella.dim_fecha` | `precio`, `fecha_compra` (join con `dim_fecha.fecha`) |
| 2. Categorías (Pareto) | `estrella.hechos_ventas` + `estrella.dim_producto` | `precio`, `id_producto` (join con `dim_producto.id_producto`, columna `categoria`) |
| 3. Estados de clientes | `estrella.hechos_ventas` + `estrella.dim_cliente` | `id_cliente` (join con `dim_cliente.id_cliente`, columna `estado`) |
| 4. Formas de pago | `estrella.hechos_ventas` + `estrella.dim_pedido` | `id_pedido` (join con `dim_pedido.id_pedido`, columna `tipo_pago_principal`) — por pedido, no por producto |
| 5. Entregas a tiempo | `estrella.hechos_ventas` + `estrella.dim_pedido` | `id_pedido` (join con `dim_pedido.id_pedido`, columnas `entrega_tardia`, `dias_entrega`) — solo pedidos con `dias_entrega` |
| 6. Satisfacción | `estrella.hechos_ventas` + `estrella.dim_pedido` | `id_pedido` (join con `dim_pedido.id_pedido`, columnas `calificacion`, `entrega_tardia`) |
| 7. Vendedores top | `estrella.hechos_ventas` + `estrella.dim_vendedor` | `precio`, `id_vendedor` (join con `dim_vendedor.id_vendedor`, columnas `ciudad`, `estado`) |

**Regla de joins por pedido (preguntas 4, 5, 6):** Primero se obtienen los `id_pedido` distintos de `hechos_ventas` (aplicando filtros de año y estado), luego se une con `dim_pedido` para calcular formas de pago, entrega tardía y satisfacción. Nunca se cuenta un pedido dos veces.

---

## 5. Funcionamiento local y en Vercel

### En local
1. El usuario ejecuta `uv run python tablero/iniciar_local.py`.
2. `iniciar_local.py` carga `.env` con `python-dotenv`, importa `create_app` desde `tablero.app` y ejecuta la app en `http://localhost:5000`.
3. Cada petición abre una conexión a Supabase con `sslmode=require` y la cierra al terminar.

### En Vercel
1. `tablero/api/index.py` importa `create_app` desde `tablero.app`.
2. Expone la variable `app = create_app()` para que Vercel sirva la aplicación como función serverless.
3. `tablero/vercel.json` configura las rutas y el entorno de serverless.
4. Las librerías en `tablero/requirements.txt` son solo: `flask`, `psycopg2-binary`, `python-dotenv`.

---

## 6. Reglas de seguridad y conexión

- Todas las consultas son `SELECT` con parámetros (psycopg2 `%s`). Nunca se arma SQL concatenando texto del usuario.
- Una conexión por petición, con `sslmode=require`, que se cierra al terminar.
- Sin sentencias preparadas.
- Nunca se muestra la cadena `DATABASE_URL` ni la contraseña en código, reportes ni chat.
