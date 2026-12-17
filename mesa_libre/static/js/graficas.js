// Gráficas con Plotly, que se descarga solo al acercarse a Análisis. Cada una ofrece los mismos datos en tabla.
import { $, calif, COLOR, el, num, pct, pesos } from "./util.js";
import { estado } from "./estado.js";

const TINTA = "#0B1B33", TENUE = "#535D6C", LINEA = "#E2D6C4", AZUL = "#2B5797";
const PAPEL = "#FBF6ED";
const OSCURO = { baja: TINTA, media: TINTA, alta: "#fff" };
const CONFIG = { displayModeBar: false, responsive: true, scrollZoom: false, doubleClick: false };
const PLOTLY = "/static/vendor/plotly-cartesian.min.js?v=3.7.0";
let ultimo = null, cerca = false, carga = null, fallo = false;
const pendientes = new Set();

const base = (extra = {}) => ({
  font: { family: "Figtree, sans-serif", size: 13, color: TENUE }, paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
  margin: { l: 8, r: 24, t: 8, b: 8 }, showlegend: false, dragmode: false, separators: ".,",
  hoverlabel: { bgcolor: PAPEL, bordercolor: LINEA, font: { family: "Figtree, sans-serif", color: TINTA, size: 13 }, align: "left" }, ...extra,
});
const eje = (extra = {}) => ({ gridcolor: LINEA, linecolor: LINEA, zeroline: false, fixedrange: true, automargin: true, ...extra });

function lienzo(clave) {
  const fig = document.querySelector(`[data-g="${clave}"]`);
  let div = fig.querySelector(".lienzo");
  if (!div) {
    div = el("div", { class: "lienzo" });
    fig.append(div, el("details", { class: "tabla-datos" }, el("summary", {}, "Ver datos en tabla"), el("div", {})));
  }
  return { fig, div };
}

/** Descarga Plotly una sola vez y vuelve a dibujar. Mientras tanto, las tablas ya funcionan. */
function cargarPlotly() {
  if (window.Plotly || carga) return;
  const listo = (mal) => { fallo = mal; ["ocupacion", "zonas", "precio"].forEach((k) => pendientes.add(k)); pintar(); };
  carga = el("script", { src: PLOTLY, onload: () => listo(false), onerror: () => listo(true) });
  document.head.append(carga);
}

function reintentar() {
  carga?.remove();
  carga = null; fallo = false;
  pendientes.add(pestana);
  pintar();
  $("a-" + pestana).focus();   // el botón pulsado desaparece
}

const espera = () => (fallo
  ? el("div", { class: "vacio", role: "status" }, el("p", {}, "No se pudo cargar la gráfica. Revisa tu conexión; los datos siguen en la tabla."), el("button", { type: "button", class: "enlace", onclick: reintentar }, "Reintentar"))
  : el("p", { class: "vacio" }, "Cargando gráfica…"));

function dibujar(clave, trazas, layout, cab, filas, alClic) {
  const { fig, div } = lienzo(clave);
  fig.querySelector(".tabla-datos > div").replaceChildren(el("table", {}, el("thead", {}, el("tr", {}, cab.map((t) => el("th", { scope: "col" }, t)))),
    el("tbody", {}, filas.map((f) => el("tr", {}, f.map((v, i) => el(i ? "td" : "th", i ? {} : { scope: "row" }, String(v))))))));
  // Plotly suelta la altura un instante al cambiar el tamaño de la ventana.
  div.style.minHeight = filas.length ? `${layout.height}px` : "";
  if (!filas.length) { window.Plotly?.purge(div); div.replaceChildren(el("p", { class: "vacio" }, "Sin datos con estos filtros")); return; }
  if (!window.Plotly) { div.replaceChildren(espera()); return cargarPlotly(); }
  if (div.querySelector(".vacio")) div.replaceChildren();
  Plotly.react(div, trazas, base(layout), CONFIG).then(() => {
    div.removeAllListeners?.("plotly_click");
    if (alClic) div.on("plotly_click", (e) => alClic(e.points[0]));
  });
}

const barras = (datos, texto, color, globo, nombre = (d) => d.nombre) => {
  const d = [...datos].reverse();
  return [{ type: "bar", orientation: "h", y: d.map(nombre), x: d.map((x) => x.valor), customdata: d.map((x) => x.nombre), text: d.map((x) => texto(x.valor)),
    textposition: "outside", cliponaxis: false, textfont: { color: TINTA }, marker: { color: typeof color === "function" ? d.map(color) : color, cornerradius: 4 },
    width: 0.62, hovertemplate: d.map(globo).map((t) => t + "<extra></extra>") }];
};
const ejesBarras = (datos, extra) => ({ height: Math.max(150, datos.length * 32 + 24),
  xaxis: eje({ visible: false, range: [0, Math.max(1, ...datos.map((d) => d.valor)) * 1.16] }), yaxis: eje({ showgrid: false, tickfont: { color: TINTA }, ticksuffix: "  " }), ...extra });
const nivelDe = (v) => (v <= opciones.limites.baja ? "baja" : v <= opciones.limites.media ? "media" : "alta");
const unidades = (n) => (n === 1 ? "1 restaurante" : `${n} restaurantes`);

const PINTAR = {
  ocupacion({ analisis: a, restaurantes }, op) {
    const h = a.horario.filter((x) => x.media != null), act = h.map((x) => x.momento === estado.momento);
    dibujar("horario", [{ type: "scatter", mode: "lines+markers+text", x: h.map((x) => x.nombre), y: h.map((x) => x.media), text: h.map((x) => pct(x.media)), textposition: h.map((x, i) => (x.media < Math.max(h[i - 1]?.media ?? 0, h[i + 1]?.media ?? 0) && x.media <= Math.min(h[i - 1]?.media ?? 101, h[i + 1]?.media ?? 101) ? "bottom center" : "top center")),
      textfont: { color: TINTA, size: 14 }, line: { color: AZUL, width: 2 }, marker: { size: act.map((s) => (s ? 15 : 9)), color: AZUL, opacity: 1, line: { color: PAPEL, width: 2 } }, cliponaxis: false,
      hovertemplate: "<b>%{y:.1f} %</b><br>%{x}<extra></extra>" }],
      { height: 270, margin: { l: 8, r: 24, t: 24, b: 8 }, yaxis: eje({ range: [0, 100], tickvals: [0, op.limites.baja, op.limites.media, 100], ticksuffix: " %" }), xaxis: eje({ showgrid: false, tickfont: { color: TINTA }, range: [-0.4, h.length - 0.6] }) },
      ["Momento", "Promedio", "Restaurantes"], h.map((x) => [x.nombre, pct(x.media), x.n]));
    const s = [...a.horario].reverse(), hay = a.horario.some((x) => x.n);
    dibujar("saturacion", Object.entries(op.niveles).map(([k, nombre]) => ({ type: "bar", orientation: "h", name: nombre, y: s.map((x) => x.nombre), x: s.map((x) => x.niveles[k]),
      text: s.map((x) => (x.niveles[k] / x.n >= 0.04 ? x.niveles[k] : "")), textposition: "inside", insidetextanchor: "middle", textangle: 0, constraintext: "none", textfont: { color: OSCURO[k], size: 13 },
      marker: { color: COLOR[k], line: { color: PAPEL, width: 2 } }, width: 0.62, hovertemplate: `<b>%{x}</b> ${nombre.toLowerCase()}<br>%{y}<extra></extra>` })),
      { height: 270, barmode: "stack", showlegend: true, legend: { orientation: "h", y: 1.16, x: 0, traceorder: "normal", itemclick: false, itemdoubleclick: false, font: { color: TINTA } }, margin: { l: 8, r: 8, t: 34, b: 8 },
        xaxis: eje({ visible: false }), yaxis: eje({ showgrid: false, tickfont: { color: TINTA }, ticksuffix: "  " }) },
      ["Momento", ...Object.values(op.niveles)], hay ? a.horario.map((x) => [x.nombre, ...Object.keys(op.niveles).map((k) => x.niveles[k])]) : []);
    const orden = [...restaurantes].sort((x, y) => (y.ocupacion ?? -1) - (x.ocupacion ?? -1));
    $("calor").replaceChildren(orden.length ? el("table", {}, el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "Restaurante"),
      Object.entries(op.momentos).map(([m, n]) => el("th", { scope: "col", class: m === estado.momento ? "actual" : "" }, n)))),
      el("tbody", {}, orden.map((r) => el("tr", {}, el("th", { scope: "row" }, el("button", { type: "button", class: "enlace", onclick: () => elegir(r.id) }, r.nombre)),
        Object.keys(op.momentos).map((m) => { const c = r.horarios[m];
          return el("td", { class: `c-${c.nivel ?? "nd"}`, title: `${r.nombre}, ${op.momentos[m].toLowerCase()}: ${pct(c.pct)}` }, c.pct == null ? "–" : Math.round(c.pct) + (c.apertura === "dudoso" ? "*" : "")); })))))
      : el("p", { class: "vacio" }, "Sin datos con estos filtros"));
  },
  zonas({ analisis: a }) {
    const z = a.zonas;
    dibujar("zonas", barras(z, pct, (d) => COLOR[nivelDe(d.valor)], (d) => `<b>${d.valor} %</b><br>${d.nombre}<br>${unidades(d.n)}`, (d) => `${d.nombre} (${d.n})`), ejesBarras(z),
      ["Zona", "Ocupación promedio", "Restaurantes"], z.map((d) => [d.nombre, pct(d.valor), d.n]), (p) => alternar("zonas", p.customdata));
    dibujar("cocinas", barras(a.cocinas, num, AZUL, (d) => `<b>${unidades(d.n)}</b><br>${d.nombre}`), ejesBarras(a.cocinas), ["Cocina", "Restaurantes"], a.cocinas.map((d) => [d.nombre, d.n]), (p) => alternar("cocinas", p.customdata));
    dibujar("precios", barras(a.precios, pesos, AZUL, (d) => `<b>${pesos(d.valor)}</b><br>${d.nombre}<br>${unidades(d.n)}`), ejesBarras(a.precios), ["Cocina", "Precio promedio", "Restaurantes"],
      a.precios.map((d) => [d.nombre, pesos(d.valor), d.n]), (p) => alternar("cocinas", p.customdata));
  },
  precio({ analisis: a, restaurantes }) {
    for (const [clave, campo, titulo, fmt, pre] of [["precio", "precio_promedio_mxn", "Precio promedio (MXN)", pesos, "$"], ["resenas", "resenas", "Cantidad de reseñas", num, ""]]) {
      const d = restaurantes.filter((r) => r[campo] != null && r.calificacion != null), c = a.correlaciones[clave];
      dibujar(clave, [{ type: "scatter", mode: "markers", x: d.map((r) => r[campo]), y: d.map((r) => r.calificacion), customdata: d.map((r) => r.id),
        marker: { size: d.map((r) => (r.id === estado.seleccion ? 17 : 11)), color: AZUL, opacity: 0.8, line: { color: PAPEL, width: 2 } },
        hovertemplate: d.map((r) => `<b>${r.nombre}</b><br>${calif(r.calificacion)} de calificación<br>${fmt(r[campo])}${clave === "resenas" ? " reseñas" : ""}<extra></extra>`) }],
        { height: 340, hovermode: "closest", margin: { l: 8, r: 16, t: 12, b: 8 }, xaxis: eje({ title: { text: titulo, standoff: 12 }, tickprefix: pre, tickformat: ",d", rangemode: "tozero", nticks: 6 }), yaxis: eje({ title: { text: "Calificación", standoff: 10 }, tickformat: ".1f", dtick: 0.1 }) },
        ["Restaurante", titulo, "Calificación"], d.map((r) => [r.nombre, fmt(r[campo]), calif(r.calificacion)]), (p) => elegir(p.customdata));
      const { fig } = lienzo(clave);
      let nota = fig.querySelector(".lectura");
      if (!nota) fig.querySelector("figcaption").append(nota = el("p", { class: "nota lectura" }));
      const fuerza = Math.abs(c.r) < 0.2 ? "casi nula" : Math.abs(c.r) < 0.4 ? "débil" : Math.abs(c.r) < 0.7 ? "moderada" : "fuerte";
      nota.textContent = c.r == null ? `Con ${unidades(c.n)} no se puede estimar la relación.` : `Relación ${fuerza} (r = ${c.r.toFixed(2)}, ${c.n} restaurantes). No indica causa.`;
    }
  },
  ranking({ restaurantes }) {
    const C = { calificacion: ["calificacion", -1, calif], resenas: ["resenas", -1, num], menos: ["ocupacion", 1, pct], mas: ["ocupacion", -1, pct], barato: ["precio_promedio_mxn", 1, pesos], caro: ["precio_promedio_mxn", -1, pesos] };
    const [campo, signo, fmt] = C[$("criterio").value];
    // En "menor ocupación" no compiten los que podrían estar cerrados.
    const d = restaurantes.filter((r) => r[campo] != null && !($("criterio").value === "menos" && ["dudoso", "cerrado"].includes(r.apertura)))
      .sort((a, b) => signo * (a[campo] - b[campo]) || (b.resenas ?? 0) - (a.resenas ?? 0)).slice(0, 10);
    const max = Math.max(1, ...d.map((r) => r[campo]));
    $("ranking").replaceChildren(d.length ? el("ol", { class: "ranking" }, d.map((r) => el("li", {}, el("button", { type: "button", class: "enlace", onclick: () => elegir(r.id) }, r.nombre),
      el("span", { class: "barra" }, el("i", { style: `width:${(r[campo] / max) * 100}%;background:${campo === "ocupacion" ? COLOR[r.nivel] : AZUL}` })), el("b", {}, fmt(r[campo]))))) : el("p", { class: "vacio" }, "Sin datos con estos filtros"));
  },
};

let opciones, elegir, alternar, pestana = "ocupacion";
export function iniciarGraficas(op, acciones) {
  opciones = op; ({ elegir, alternar } = acciones);
  $("criterio").addEventListener("change", () => PINTAR.ranking(ultimo));
  // En el teléfono la sección está oculta: solo cuenta como cercana al abrir la vista Análisis.
  new IntersectionObserver((entradas, obs) => {
    if (!entradas.some((e) => e.isIntersecting)) return;
    obs.disconnect();
    cerca = true;
    pintar();
  }, { rootMargin: "200px 0px" }).observe(document.querySelector(".analisis"));
}

const visible = () => $("pa-" + pestana).offsetParent !== null;
function pintar() {
  if (!cerca || !ultimo || !pendientes.has(pestana) || !visible()) return;
  pendientes.delete(pestana);
  PINTAR[pestana](ultimo, opciones);
}
export function verPestana(p) { pestana = p; pintar(); }
/** Solo se dibuja la pestaña visible; las demás quedan pendientes. */
export function pintarGraficas(datos) { if (datos) ultimo = datos; if (datos) Object.keys(PINTAR).forEach((k) => pendientes.add(k)); pintar(); }
export function repintarSeleccion() { pendientes.add("precio"); pintar(); }
