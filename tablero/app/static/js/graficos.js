const API_BASE = "";
let graficos = {};

const COLOR_PRINCIPAL = "#22304C";
const COLOR_DESTACAR = "#B4552F";
const COLOR_POSITIVO = "#2E7D5B";
const COLOR_SECUNDARIO = "#5C6B85";

const COLORS = [
  "#22304C", "#B4552F", "#2E7D5B", "#5C6B85",
  "#4A5B70", "#8A6D3B", "#6B4FA1", "#D97B29",
  "#2E7D5B", "#5C6B85"
];

function formatearNumero(valor, decimales = 0) {
  const partes = valor.toFixed(decimales).split(".");
  const entero = partes[0].replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const decimal = decimales > 0 ? "," + partes[1] : "";
  return entero + decimal;
}

function formatearMoneda(valor) {
  return "R$ " + formatearNumero(valor, 2);
}

function formatearEntero(valor) {
  return formatearNumero(valor, 0);
}

function mapearTipoPago(tipo) {
  const mapa = {
    credit_card: "Tarjeta de cr&eacute;dito",
    boleto: "Boleto bancario",
    voucher: "Bono",
    debit_card: "Tarjeta d&eacute;bito"
  };
  return mapa[tipo] || tipo;
}

function mostrarCargando(mostrar) {
  const el = document.getElementById("cargando");
  if (el) el.style.display = mostrar ? "flex" : "none";
}

function mostrarError(mostrar) {
  const el = document.getElementById("alerta-error");
  if (el) el.style.display = mostrar ? "block" : "none";
}

async function cargarFiltros() {
  try {
    const resp = await fetch("/api/filtros");
    if (!resp.ok) throw new Error("Error al obtener filtros");
    const datos = await resp.json();

    const selAnio = document.getElementById("filtro-anio");
    const selEstado = document.getElementById("filtro-estado");

    selAnio.innerHTML = '<option value="">Todos</option>';
    (datos.años || []).forEach(a => {
      const opt = document.createElement("option");
      opt.value = a;
      opt.textContent = a;
      selAnio.appendChild(opt);
    });

    selEstado.innerHTML = '<option value="">Todos</option>';
    (datos.estados || []).forEach(e => {
      const opt = document.createElement("option");
      opt.value = e;
      opt.textContent = e;
      selEstado.appendChild(opt);
    });
  } catch (e) {
    console.error("Error cargando filtros:", e);
  }
}

async function cargarDatos() {
  mostrarCargando(true);
  mostrarError(false);

  const selAnio = document.getElementById("filtro-anio");
  const selEstado = document.getElementById("filtro-estado");
  const params = new URLSearchParams();
  if (selAnio.value) params.append("anio", selAnio.value);
  if (selEstado.value) params.append("estado", selEstado.value);

  try {
    const resp = await fetch("/api/datos?" + params.toString());
    if (!resp.ok) throw new Error("Error del servidor");
    const datos = await resp.json();

    if (datos.error) {
      mostrarError(true);
      mostrarCargando(false);
      return;
    }

    renderizarIndicadores(datos.indicadores);
    renderizarPregunta1(datos.ventas_por_mes);
    renderizarPregunta2(datos.categorias);
    renderizarPregunta3(datos.estados);
    renderizarPregunta4(datos.pagos);
    renderizarPregunta5(datos.entrega_por_mes);
    renderizarPregunta6(datos.satisfaccion);
    renderizarPregunta7(datos.vendedores);

    actualizarFecha();
  } catch (e) {
    console.error("Error cargando datos:", e);
    mostrarError(true);
  } finally {
    mostrarCargando(false);
  }
}

function renderizarIndicadores(ind) {
  document.getElementById("val-ventas").textContent = formatearMoneda(ind.ventas);
  document.getElementById("val-flete").textContent = formatearMoneda(ind.flete);
  document.getElementById("val-pedidos").textContent = formatearEntero(ind.pedidos);
  document.getElementById("val-ticket").textContent = formatearMoneda(ind.ticket_promedio);
  document.getElementById("val-clientes").textContent = formatearEntero(ind.clientes);
  document.getElementById("val-calificacion").textContent = ind.calificacion_promedio.toFixed(2).replace(".", ",");
  document.getElementById("val-tardia").textContent = ind.porcentaje_entrega_tardia.toFixed(2).replace(".", ",") + " %";
}

function actualizarFecha() {
  const ahora = new Date();
  const opciones = { day: "2-digit", month: "2-digit", year: "numeric" };
  document.getElementById("footer-fecha").textContent = ahora.toLocaleDateString("es-CO", opciones);
}

function destruirGrafico(id) {
  if (graficos[id]) {
    graficos[id].destroy();
    graficos[id] = null;
  }
}

function renderizarPregunta1(ventasPorMes) {
  destruirGrafico("p1");
  const ctx = document.getElementById("grafico-ventas-mes").getContext("2d");
  graficos.p1 = new Chart(ctx, {
    type: "line",
    data: {
      labels: ventasPorMes.map(v => v.mes),
      datasets: [{
        label: "Ventas (R$)",
        data: ventasPorMes.map(v => v.ventas),
        borderColor: COLOR_PRINCIPAL,
        backgroundColor: "rgba(34, 48, 76, 0.1)",
        fill: true,
        tension: 0.3,
        pointRadius: 3
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, ticks: { callback: v => "R$ " + formatearNumero(v, 0) } }
      }
    }
  });

  if (ventasPorMes.length > 0) {
    const mejor = ventasPorMes.reduce((a, b) => a.ventas > b.ventas ? a : b);
    document.getElementById("frase-p1").textContent =
      "El mes " + mejor.mes + " registr&oacute; las mayores ventas con R$ " + formatearNumero(mejor.ventas, 0) + ".";
  }
}

function renderizarPregunta2(categorias) {
  destruirGrafico("p2");
  const ctx = document.getElementById("grafico-categorias").getContext("2d");

  const total = categorias.reduce((s, c) => s + c.ventas, 0);
  const labels = categorias.map(c => c.categoria);
  const datos = categorias.map(c => c.ventas);
  const acumulado = categorias.map(c => c.porcentaje_acumulado);

  graficos.p2 = new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [{
        label: "Ventas (R$)",
        data: datos,
        backgroundColor: COLOR_PRINCIPAL
      }]
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { beginAtZero: true, ticks: { callback: v => "R$ " + formatearNumero(v, 0) } }
      }
    }
  });

  if (categorias.length > 0) {
    const top = categorias[0];
    document.getElementById("frase-p2").textContent =
      top.categoria + " concentra el " + top.porcentaje_acumulado.toFixed(2).replace(".", ",") + "% de las ventas.";
  }
}

function renderizarPregunta3(estados) {
  destruirGrafico("p3");
  const ctx = document.getElementById("grafico-estados").getContext("2d");
  graficos.p3 = new Chart(ctx, {
    type: "bar",
    data: {
      labels: estados.map(e => e.estado),
      datasets: [{
        label: "Ventas (R$)",
        data: estados.map(e => e.ventas),
        backgroundColor: COLOR_PRINCIPAL
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, ticks: { callback: v => "R$ " + formatearNumero(v, 0) } }
      }
    }
  });

  if (estados.length > 0) {
    const total = estados.reduce((s, e) => s + e.ventas, 0);
    const pct = (estados[0].ventas / total * 100).toFixed(2).replace(".", ",");
    document.getElementById("frase-p3").textContent =
      estados[0].estado + " concentra el " + pct + "% de las ventas.";
  }
}

function renderizarPregunta4(pagos) {
  destruirGrafico("p4");
  const ctx = document.getElementById("grafico-pagos").getContext("2d");

  const total = pagos.reduce((s, p) => s + p.porcentaje_pedidos, 0);
  const labels = pagos.map(p => mapearTipoPago(p.tipo));
  const datos = pagos.map(p => p.porcentaje_pedidos);

  graficos.p4 = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: labels,
      datasets: [{
        data: datos,
        backgroundColor: COLORS.slice(0, pagos.length),
        borderColor: "#FFFFFF",
        borderWidth: 2
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "right", labels: { color: varColorSecundario() } },
        tooltip: { callbacks: { label: ctx => ctx.label + ": " + ctx.parsed + "%" } }
      }
    }
  });

  const tarjeta = pagos.find(p => /tarjeta/i.test(p.tipo));
  if (tarjeta) {
    document.getElementById("frase-p4").textContent =
      "El " + tarjeta.porcentaje_pedidos.toFixed(2).replace(".", ",") + "% de los pedidos se pagan con tarjeta de cr&eacute;dito.";
  }
}

function varColorSecundario() {
  return COLOR_SECUNDARIO;
}

function renderizarPregunta5(entregaPorMes) {
  destruirGrafico("p5");
  const ctx = document.getElementById("grafico-entrega").getContext("2d");

  graficos.p5 = new Chart(ctx, {
    type: "bar",
    data: {
      labels: entregaPorMes.map(e => e.mes),
      datasets: [{
        label: "Días promedio",
        data: entregaPorMes.map(e => e.dias_promedio),
        backgroundColor: COLOR_PRINCIPAL
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, title: { display: true, text: "Días promedio" } }
      }
    }
  });

  if (entregaPorMes.length > 0) {
    const promedioTardio = entregaPorMes.reduce((s, e) => s + e.porcentaje_tardio, 0) / entregaPorMes.length;
    document.getElementById("frase-p5").textContent =
      "En promedio el " + promedioTardio.toFixed(2).replace(".", ",") + "% de las entregas llegan tarde.";
  }
}

function renderizarPregunta6(satisfaccion) {
  destruirGrafico("p6");
  const ctx = document.getElementById("grafico-satisfaccion").getContext("2d");

  const labels = satisfaccion.distribucion.map(d => d.calificacion);
  const datos = satisfaccion.distribucion.map(d => d.cantidad);

  graficos.p6 = new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [{
        label: "Cantidad de pedidos",
        data: datos,
        backgroundColor: datos.map((d, i) => i === 4 ? COLOR_POSITIVO : COLOR_PRINCIPAL)
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, title: { display: true, text: "Pedidos" } }
      }
    }
  });

  const resumen = document.getElementById("satisfaccion-resumen");
  resumen.innerHTML =
    '<div><div class="valor">' + satisfaccion.promedio_a_tiempo.toFixed(2).replace(".", ",") + '</div><div class="etiqueta">Promedio a tiempo</div></div>' +
    '<div><div class="valor">' + satisfaccion.promedio_tardio.toFixed(2).replace(".", ",") + '</div><div class="etiqueta">Promedio tard&iacute;o</div></div>';

  document.getElementById("frase-p6").textContent =
    "Las entregas a tiempo tienen una calificaci&oacute;n promedio de " +
    satisfaccion.promedio_a_tiempo.toFixed(2).replace(".", ",") +
    ", frente a " + satisfaccion.promedio_tardio.toFixed(2).replace(".", ",") + " cuando llegan tarde.";
}

function renderizarPregunta7(vendedores) {
  const tbody = document.getElementById("tbody-vendedores");
  tbody.innerHTML = "";

  vendedores.forEach((v, i) => {
    const codigo = (v.id_vendedor || "").substring(0, 8);
    const fila = document.createElement("tr");
    fila.innerHTML =
      '<td>' + (i + 1) + '</td>' +
      '<td>' + escapeHtml(codigo) + '</td>' +
      '<td>' + escapeHtml(v.ciudad) + '</td>' +
      '<td>' + escapeHtml(v.estado) + '</td>' +
      '<td>' + formatearMoneda(v.ventas) + '</td>' +
      '<td>' + formatearEntero(v.pedidos) + '</td>';
    tbody.appendChild(fila);
  });

  if (vendedores.length > 0) {
    document.getElementById("frase-p7").textContent =
      vendedores[0].ciudad + " concentra al vendedor con mayores ventas: R$ " + formatearNumero(vendedores[0].ventas, 0) + ".";
  }
}

function escapeHtml(texto) {
  if (!texto) return "";
  const div = document.createElement("div");
  div.textContent = texto;
  return div.innerHTML;
}

document.addEventListener("DOMContentLoaded", () => {
  cargarFiltros();
  cargarDatos();

  document.getElementById("filtro-anio").addEventListener("change", cargarDatos);
  document.getElementById("filtro-estado").addEventListener("change", cargarDatos);
  document.getElementById("btn-limpiar").addEventListener("click", () => {
    document.getElementById("filtro-anio").value = "";
    document.getElementById("filtro-estado").value = "";
    cargarDatos();
  });
});
