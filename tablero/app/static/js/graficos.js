/* Tablero Olist - Frontend (graficos.js) */

/* ---------- Utilidades de formato ---------- */

function formatoNumero(num, decimales = 2) {
  if (num === null || num === undefined) {
    num = 0;
  }
  return num.toLocaleString("es-CO", {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  });
}

function formatoMoneda(num) {
  if (num === null || num === undefined) {
    num = 0;
  }
  return "R$ " + formatoNumero(num, 2);
}

function formatoPorcentaje(num) {
  if (num === null || num === undefined) {
    num = 0;
  }
  return formatoNumero(num, 2) + " %";
}

function traducirTipoPago(tipo) {
  const map = {
    credit_card: "Tarjeta de cr\u00e9dito",
    boleto: "Boleto bancario",
    voucher: "Bono",
    debit_card: "Tarjeta d\u00e9bito",
    not_specified: "No especificado",
  };
  return map[tipo] || tipo;
}

/* ---------- Estado de la p\u00e1gina ---------- */

let datosActuales = null;
let graficos = {};

const contenedorCargando = document.getElementById("cargando");
const contenidoPrincipal = document.getElementById("contenido");
const avisoError = document.getElementById("aviso-error");
const fechaConsulta = document.getElementById("fecha-consulta");

/* ---------- Filtros ---------- */

const filtroAnio = document.getElementById("filtro-anio");
const filtroEstado = document.getElementById("filtro-estado");
const btnLimpiar = document.getElementById("btn-limpiar");

function poblarFiltros(filtros) {
  filtroAnio.innerHTML = '<option value="">Todos</option>';
  (filtros.anios || []).forEach((a) => {
    const o = document.createElement("option");
    o.value = a;
    o.textContent = a;
    filtroAnio.appendChild(o);
  });

  filtroEstado.innerHTML = '<option value="">Todos</option>';
  (filtros.estados || []).forEach((e) => {
    const o = document.createElement("option");
    o.value = e;
    o.textContent = e;
    filtroEstado.appendChild(o);
  });
}

function obtenerParametrosFiltro() {
  const anio = filtroAnio.value ? parseInt(filtroAnio.value, 10) : null;
  const estado = filtroEstado.value || null;
  return { anio, estado };
}

/* ---------- Indicadores ---------- */

function renderIndicadores(ind) {
  const cont = document.getElementById("indicadores");
  cont.innerHTML = "";

  const tarjetas = [
    {
      clave: "ventas",
      etiqueta: "Ventas",
      valor: formatoMoneda(ind.ventas),
    },
    {
      clave: "pedidos",
      etiqueta: "Pedidos",
      valor: formatoNumero(ind.pedidos, 0),
    },
    {
      clave: "ticket",
      etiqueta: "Ticket promedio",
      valor: formatoMoneda(ind.ticket_promedio),
    },
    {
      clave: "clientes",
      etiqueta: "Clientes",
      valor: formatoNumero(ind.clientes, 0),
    },
    {
      clave: "calificacion",
      etiqueta: "Calificaci\u00f3n promedio",
      valor: formatoNumero(ind.calificacion_promedio, 2),
    },
    {
      clave: "entrega",
      etiqueta: "Entregas tard\u00edas",
      valor: formatoPorcentaje(ind.porcentaje_entrega_tardia),
    },
  ];

  tarjetas.forEach((t) => {
    const el = document.createElement("div");
    el.className = "tarjeta-indicador";
    el.innerHTML = `
      <div class="etiqueta-indicador">${t.etiqueta}</div>
      <div class="valor-indicador">${t.valor}</div>
    `;
    cont.appendChild(el);
  });
}

/* ---------- Pregunta 1: Ventas por mes (l\u00ednea) ---------- */

function renderPregunta1(datos) {
  const cont = document.createElement("div");
  cont.className = "pregunta";
  cont.innerHTML = `
    <h2 class="titulo-pregunta">1. \u00bfCu\u00e1nto vendemos y c\u00f3mo evolucionan las ventas mes a mes?</h2>
    <div class="grafico-contenedor"><canvas id="grafico-ventas-mes"></canvas></div>
    <p class="frase-lectura" id="frase-p1"></p>
  `;
  document.getElementById("preguntas").appendChild(cont);

  const lista = datos.ventas_por_mes || [];
  const etiquetas = lista.map((d) => d.mes);
  const valores = lista.map((d) => d.ventas);

  // Frase de lectura
  let frase = "";
  if (lista.length > 0) {
    const maxIdx = valores.indexOf(Math.max(...valores));
    const maxMes = etiquetas[maxIdx];
    const maxVal = valores[maxIdx];
    frase =
      "El mes con mayor ventas fue " +
      maxMes +
      " con " +
      formatoMoneda(maxVal) +
      ".";
  }
  document.getElementById("frase-p1").textContent = frase;

  const ctx = document.getElementById("grafico-ventas-mes").getContext("2d");
  graficos["grafico-ventas-mes"] = new Chart(ctx, {
    type: "line",
    data: {
      labels: etiquetas,
      datasets: [
        {
          label: "Ventas",
          data: valores,
          borderColor: "#22304C",
          backgroundColor: "rgba(34, 48, 76, 0.1)",
          fill: true,
          tension: 0.3,
          pointRadius: 3,
          pointHoverRadius: 5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => "R$ " + formatoNumero(ctx.parsed.y, 2),
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: {
            callback: (v) => "R$ " + formatoNumero(v, 0),
          },
          title: { display: true, text: "Ventas", color: "#5C6B85", font: { size: 12 } },
        },
        x: {
          title: { display: true, text: "Mes", color: "#5C6B85", font: { size: 12 } },
        },
      },
    },
  });
}

/* ---------- Pregunta 2: Categor\u00edas (Pareto) ---------- */

function renderPregunta2(datos) {
  const cont = document.createElement("div");
  cont.className = "pregunta";
  cont.innerHTML = `
    <h2 class="titulo-pregunta">2. \u00bfQu\u00e9 categor\u00edas concentran las ventas? (Pareto)</h2>
    <div class="grafico-contenedor"><canvas id="grafico-categorias"></canvas></div>
    <p class="frase-lectura" id="frase-p2"></p>
  `;
  document.getElementById("preguntas").appendChild(cont);

  const lista = datos.categorias || [];
  const etiquetas = lista.map((d) => d.categoria);
  const valores = lista.map((d) => d.ventas);
  const acumulado = lista.map((d) => d.porcentaje_acumulado);

  // Frase de lectura
  let frase = "";
  if (lista.length > 0) {
    frase =
      lista[0].categoria +
      " concentra el " +
      formatoNumero(lista[0].ventas / (datos.indicadores.ventas || 1) * 100, 2) +
      " % de las ventas.";
  }
  document.getElementById("frase-p2").textContent = frase;

  const ctx = document.getElementById("grafico-categorias").getContext("2d");
  graficos["grafico-categorias"] = new Chart(ctx, {
    type: "bar",
    data: {
      labels: etiquetas,
      datasets: [
        {
          label: "Ventas",
          data: valores,
          backgroundColor: "#22304C",
          borderRadius: 4,
        },
        {
          label: "Porcentaje acumulado",
          data: acumulado,
          type: "line",
          yAxisID: "y1",
          borderColor: "#B4552F",
          backgroundColor: "#B4552F",
          fill: false,
          tension: 0.3,
          pointRadius: 3,
          pointHoverRadius: 5,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        title: {
          display: true,
          text: "Ventas por categor\u00eda y porcentaje acumulado",
          color: "#22304C",
          font: { size: 14, weight: "600" },
          padding: { top: 12, bottom: 12 },
        },
        legend: { position: "bottom", labels: { color: "#5C6B85", font: { size: 12 } } },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              if (ctx.dataset.type === "line") {
                return "Acumulado: " + formatoNumero(ctx.parsed.y, 2) + " %";
              }
              return "Ventas: R$ " + formatoNumero(ctx.parsed.y, 2);
            },
          },
        },
      },
      scales: {
        x: {
          stacked: false,
          title: { display: true, text: "Ventas", color: "#5C6B85", font: { size: 12 } },
          ticks: { callback: (v) => "R$ " + formatoNumero(v, 0) },
        },
        y: {
          title: { display: true, text: "Categor\u00eda", color: "#5C6B85", font: { size: 12 } },
        },
        y1: {
          position: "right",
          min: 0,
          max: 100,
          title: { display: true, text: "Porcentaje acumulado (%)", color: "#B4552F", font: { size: 12 } },
          ticks: { callback: (v) => v + " %", color: "#B4552F" },
          grid: { drawOnChartArea: false },
        },
      },
    },
  });
}

/* ---------- Pregunta 3: Estados (barras) ---------- */

function renderPregunta3(datos) {
  const cont = document.createElement("div");
  cont.className = "pregunta";
  cont.innerHTML = `
    <h2 class="titulo-pregunta">3. \u00bfEn qu\u00e9 estados de Brasil est\u00e1n nuestros clientes?</h2>
    <div class="grafico-contenedor"><canvas id="grafico-estados"></canvas></div>
    <p class="frase-lectura" id="frase-p3"></p>
  `;
  document.getElementById("preguntas").appendChild(cont);

  const lista = datos.estados || [];
  const etiquetas = lista.map((d) => d.estado);
  const valores = lista.map((d) => d.clientes);
  const totalClientes = datos.indicadores.clientes || 1;

  // Frase de lectura
  let frase = "";
  if (lista.length > 0) {
    const pct = (valores[0] / totalClientes) * 100;
    frase =
      etiquetas[0] +
      " concentra el " +
      formatoNumero(pct, 2) +
      " % de los clientes.";
  }
  document.getElementById("frase-p3").textContent = frase;

  const ctx = document.getElementById("grafico-estados").getContext("2d");
  graficos["grafico-estados"] = new Chart(ctx, {
    type: "bar",
    data: {
      labels: etiquetas,
      datasets: [
        {
          label: "Clientes",
          data: valores,
          backgroundColor: "#22304C",
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => ctx.parsed.y + " clientes",
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: "Clientes", color: "#5C6B85", font: { size: 12 } },
          ticks: { callback: (v) => formatoNumero(v, 0) },
        },
        x: {
          title: { display: true, text: "Estado", color: "#5C6B85", font: { size: 12 } },
        },
      },
    },
  });
}

/* ---------- Pregunta 4: Formas de pago (anillo) ---------- */

function renderPregunta4(datos) {
  const cont = document.createElement("div");
  cont.className = "pregunta";
  cont.innerHTML = `
    <h2 class="titulo-pregunta">4. \u00bfC\u00f3mo pagan los clientes?</h2>
    <div class="grafico-contenedor"><canvas id="grafico-pagos"></canvas></div>
    <p class="frase-lectura" id="frase-p4"></p>
  `;
  document.getElementById("preguntas").appendChild(cont);

  const lista = datos.pagos || [];
  const etiquetas = lista.map((d) => traducirTipoPago(d.tipo));
  const valores = lista.map((d) => d.porcentaje_pedidos);

  // Frase de lectura
  let frase = "";
  if (lista.length > 0) {
    const tarjeta = lista.find((d) => d.tipo === "credit_card");
    if (tarjeta) {
      frase =
        "El " +
        formatoNumero(tarjeta.porcentaje_pedidos, 2) +
        " % de los pedidos se pagan con Tarjeta de cr\u00e9dito.";
    } else {
      frase =
        etiquetas[0] +
        " es el m\u00e9todo de pago con " +
        formatoNumero(valores[0], 2) +
        " % de los pedidos.";
    }
  }
  document.getElementById("frase-p4").textContent = frase;

  const ctx = document.getElementById("grafico-pagos").getContext("2d");
  graficos["grafico-pagos"] = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: etiquetas,
      datasets: [
        {
          data: valores,
          backgroundColor: ["#22304C", "#B4552F", "#2E7D5B", "#5C6B85"],
          borderWidth: 0,
          hoverOffset: 20,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "70%",
      plugins: {
        legend: { position: "bottom", labels: { color: "#5C6B85", font: { size: 12 } } },
        tooltip: {
          callbacks: {
            label: (ctx) => ctx.label + ": " + formatoNumero(ctx.parsed, 2) + " %",
          },
        },
      },
    },
  });
}

/* ---------- Pregunta 5: Entrega por mes (barras + l\u00ednea) ---------- */

function renderPregunta5(datos) {
  const cont = document.createElement("div");
  cont.className = "pregunta";
  cont.innerHTML = `
    <h2 class="titulo-pregunta">5. \u00bfEntregamos a tiempo?</h2>
    <div class="grafico-contenedor"><canvas id="grafico-entrega"></canvas></div>
    <p class="frase-lectura" id="frase-p5"></p>
  `;
  document.getElementById("preguntas").appendChild(cont);

  const lista = datos.entrega_por_mes || [];
  const etiquetas = lista.map((d) => d.mes);
  const diasProm = lista.map((d) => d.dias_promedio);
  const pctTardio = lista.map((d) => d.porcentaje_tardio);

  // Frase de lectura
  let frase = "";
  if (lista.length > 0) {
    const ultimo = lista[lista.length - 1];
    frase =
      "En " +
      ultimo.mes +
      " el tiempo promedio de entrega fue de " +
      formatoNumero(ultimo.dias_promedio, 1) +
      " d\u00edas con un " +
      formatoNumero(ultimo.porcentaje_tardio, 2) +
      " % de entregas tard\u00edas.";
  }
  document.getElementById("frase-p5").textContent = frase;

  const ctx = document.getElementById("grafico-entrega").getContext("2d");
  graficos["grafico-entrega"] = new Chart(ctx, {
    type: "bar",
    data: {
      labels: etiquetas,
      datasets: [
        {
          label: "D\u00edas promedio",
          data: diasProm,
          backgroundColor: "#22304C",
          borderRadius: 4,
        },
        {
          label: "% entregas tard\u00edas",
          data: pctTardio,
          type: "line",
          yAxisID: "y1",
          borderColor: "#B4552F",
          backgroundColor: "#B4552F",
          fill: false,
          tension: 0.3,
          pointRadius: 3,
          pointHoverRadius: 5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "bottom", labels: { color: "#5C6B85", font: { size: 12 } } },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              if (ctx.dataset.type === "line") {
                return "Tard\u00edas: " + formatoNumero(ctx.parsed.y, 2) + " %";
              }
              return "D\u00edas promedio: " + formatoNumero(ctx.parsed.y, 1);
            },
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: "D\u00edas promedio", color: "#5C6B85", font: { size: 12 } },
        },
        y1: {
          position: "right",
          min: 0,
          max: 100,
          title: { display: true, text: "% tard\u00edas", color: "#B4552F", font: { size: 12 } },
          ticks: { callback: (v) => v + " %", color: "#B4552F" },
          grid: { drawOnChartArea: false },
        },
        x: {
          title: { display: true, text: "Mes", color: "#5C6B85", font: { size: 12 } },
        },
      },
    },
  });
}

/* ---------- Pregunta 6: Satisfacci\u00f3n (barras distrib. + 2 cifras) ---------- */

function renderPregunta6(datos) {
  const cont = document.createElement("div");
  cont.className = "pregunta";
  cont.innerHTML = `
    <h2 class="titulo-pregunta">6. \u00bfQu\u00e9 tan satisfechos quedan los clientes y c\u00f3mo pesa una entrega tard\u00eda?</h2>
    <div class="grafico-contenedor" style="display:flex; gap:20px; align-items:stretch;">
      <div style="flex:1;"><canvas id="grafico-satisfaccion"></canvas></div>
      <div class="cifras-satisfaccion" style="display:flex; flex-direction:column; justify-content:center; min-width:200px;">
        <div class="cifra-sat">
          <div class="valor-cifra" id="cifra-prom-tiempo">0.00</div>
          <div class="etiqueta-cifra">Promedio a tiempo</div>
        </div>
        <div class="cifra-sat">
          <div class="valor-cifra" id="cifra-prom-tardio">0.00</div>
          <div class="etiqueta-cifra">Promedio tard\u00eda</div>
        </div>
      </div>
    </div>
    <p class="frase-lectura" id="frase-p6"></p>
  `;
  document.getElementById("preguntas").appendChild(cont);

  const sat = datos.satisfaccion || {};
  const distrib = sat.distribucion || {};
  const etiquetas = ["1", "2", "3", "4", "5"];
  const valores = etiquetas.map((e) => distrib[e] || 0);

  // Frase de lectura
  const promTiempo = sat.promedio_a_tiempo || 0;
  const promTardio = sat.promedio_tardio || 0;
  const dif = promTiempo - promTardio;
  const frase =
    "La calificaci\u00f3n promedio con entrega a tiempo es de " +
    formatoNumero(promTiempo, 2) +
    " y con entrega tard\u00eda de " +
    formatoNumero(promTardio, 2) +
    " (" +
    (dif > 0 ? "una diferencia de " + formatoNumero(dif, 2) + " puntos a favor de las entregas a tiempo" : "sin diferencia significativa") +
    ").";
  document.getElementById("frase-p6").textContent = frase;

  // Cifras
  document.getElementById("cifra-prom-tiempo").textContent = formatoNumero(promTiempo, 2);
  document.getElementById("cifra-prom-tardio").textContent = formatoNumero(promTardio, 2);

  const ctx = document.getElementById("grafico-satisfaccion").getContext("2d");
  graficos["grafico-satisfaccion"] = new Chart(ctx, {
    type: "bar",
    data: {
      labels: etiquetas,
      datasets: [
        {
          label: "Cantidad de calificaciones",
          data: valores,
          backgroundColor: "#22304C",
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => "Calificaci\u00f3n " + ctx.label + ": " + formatoNumero(ctx.parsed.y, 0) + " pedidos",
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: "Pedidos", color: "#5C6B85", font: { size: 12 } },
          ticks: { callback: (v) => formatoNumero(v, 0) },
        },
        x: {
          title: { display: true, text: "Calificaci\u00f3n (1 a 5)", color: "#5C6B85", font: { size: 12 } },
        },
      },
    },
  });
}

/* ---------- Pregunta 7: Vendedores (tabla) ---------- */

function renderPregunta7(datos) {
  const cont = document.createElement("div");
  cont.className = "pregunta";
  cont.innerHTML = `
    <h2 class="titulo-pregunta">7. \u00bfQui\u00e9nes son los vendedores que m\u00e1s venden?</h2>
    <div class="grafico-contenedor">
      <table class="tabla-vendedores">
        <thead>
          <tr>
            <th>Posici\u00f3n</th>
            <th>Vendedor</th>
            <th>Ciudad</th>
            <th>Estado</th>
            <th>Ventas</th>
            <th>Pedidos</th>
          </tr>
        </thead>
        <tbody id="tbody-vendedores"></tbody>
      </table>
    </div>
    <p class="frase-lectura" id="frase-p7"></p>
  `;
  document.getElementById("preguntas").appendChild(cont);

  const lista = datos.vendedores || [];
  const tbody = document.getElementById("tbody-vendedores");
  tbody.innerHTML = "";

  lista.forEach((v, i) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${i + 1}</td>
      <td><span class="codigo-vendedor">${(v.id_vendedor || "").substring(0, 8)}</span></td>
      <td>${v.ciudad || "-"}</td>
      <td>${v.estado || "-"}</td>
      <td>${formatoMoneda(v.ventas)}</td>
      <td>${formatoNumero(v.pedidos, 0)}</td>
    `;
    tbody.appendChild(tr);
  });

  // Frase de lectura
  let frase = "";
  if (lista.length > 0) {
    frase =
      "El vendedor " +
      (lista[0].id_vendedor || "").substring(0, 8) +
      " es quien m\u00e1s vende con " +
      formatoMoneda(lista[0].ventas) +
      " y " +
      formatoNumero(lista[0].pedidos, 0) +
      " pedidos.";
  }
  document.getElementById("frase-p7").textContent = frase;
}

/* ---------- Renderizado principal ---------- */

function renderizarDatos(datos) {
  datosActuales = datos;

  // Fecha de consulta
  const hoy = new Date();
  fechaConsulta.textContent =
    hoy.toLocaleDateString("es-CO") + " " + hoy.toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit" });

  // Indicadores
  renderIndicadores(datos.indicadores || {});

  // Preguntas
  const preguntasCont = document.getElementById("preguntas");
  preguntasCont.innerHTML = "";

  renderPregunta1(datos);
  renderPregunta2(datos);
  renderPregunta3(datos);
  renderPregunta4(datos);
  renderPregunta5(datos);
  renderPregunta6(datos);
  renderPregunta7(datos);

  // Mostrar contenido, ocultar cargando
  contenedorCargando.style.display = "none";
  avisoError.style.display = "none";
  contenidoPrincipal.style.display = "block";
}

function cargarDatos() {
  contenedorCargando.style.display = "block";
  contenidoPrincipal.style.display = "none";
  avisoError.style.display = "none";

  const params = new URLSearchParams(obtenerParametrosFiltro());
  const url = "/api/datos?" + params.toString();

  fetch(url)
    .then((resp) => {
      if (!resp.ok) {
        throw new Error("Error del servidor");
      }
      return resp.json();
    })
    .then((datos) => {
      if (datos.error) {
        throw new Error(datos.error);
      }
      renderizarDatos(datos);
    })
    .catch(() => {
      contenedorCargando.style.display = "none";
      contenidoPrincipal.style.display = "none";
      avisoError.style.display = "block";
    });
}

/* ---------- Inicializaci\u00f3n ---------- */

function init() {
  // Cargar filtros
  fetch("/api/filtros")
    .then((resp) => resp.json())
    .then((filtros) => {
      poblarFiltros(filtros);
      // Cargar datos iniciales
      cargarDatos();
    })
    .catch(() => {
      contenedorCargando.style.display = "none";
      avisoError.style.display = "block";
    });

  // Eventos de filtros
  filtroAnio.addEventListener("change", cargarDatos);
  filtroEstado.addEventListener("change", cargarDatos);
  btnLimpiar.addEventListener("click", () => {
    filtroAnio.value = "";
    filtroEstado.value = "";
    cargarDatos();
  });
}

init();
