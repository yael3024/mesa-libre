// Utilidades compartidas. Todo texto entra con textContent: los datos del CSV no se tratan como HTML.
const SVG = "http://www.w3.org/2000/svg";

export function el(tag, attrs = {}, ...hijos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (k === "class") n.className = v;
    else n.setAttribute(k, v === true ? "" : v);
  }
  n.append(...hijos.flat().filter((h) => h != null && h !== false));
  return n;
}

export function svg(tag, attrs = {}, ...hijos) {
  const n = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  n.append(...hijos);
  return n;
}

export const icono = (id, clase = "") => svg("svg", { "aria-hidden": "true", class: clase }, svg("use", { href: "#" + id }));
export const $ = (id) => document.getElementById(id);

const entero = new Intl.NumberFormat("es-MX", { maximumFractionDigits: 0 });
export const num = (v) => (v == null ? "Sin dato" : entero.format(v));
export const pesos = (v) => (v == null ? "Sin dato" : "$" + entero.format(v));
export const pct = (v) => (v == null ? "Sin dato" : entero.format(v) + " %");
export const calif = (v, d = 1) => (v == null ? "Sin dato" : v.toFixed(d));
export const km = (v) => (v == null ? "" : v < 1 ? Math.round(v * 1000) + " m" : v.toFixed(1) + " km");

export const COLOR = { baja: "#1E9E55", media: "#E5A400", alta: "#D22F27" };
const CATEGORIA = {
  "Mexicana": "mexicana", "Taquería": "taqueria", "Cortes y carnes": "cortes", "Café y desayunos": "cafe",
  "Bar y cervecería": "bar", "Mariscos": "mariscos", "Italiana": "italiana", "Asiática": "asiatica",
};

/** Fotografía si existe; si no, una ilustración por tipo de cocina (nunca una foto simulada). */
export function imagen(r, clase = "") {
  const tipo = CATEGORIA[r.categoria_cocina] ?? "autor";
  const caja = el("div", { class: `ilustracion il-${tipo} ${clase}` }, icono("c-" + tipo));
  if (r.foto_url) {
    const img = el("img", { src: r.foto_url, alt: `Fotografía de ${r.nombre}`, loading: "lazy" });
    img.addEventListener("error", () => img.remove());
    caja.append(img);
    if (r.foto_credito) caja.title = "Foto: " + r.foto_credito;
  }
  return caja;
}

export function anillo(valor, nivel, tam = 64) {
  const r = 27, largo = 2 * Math.PI * r;
  const s = svg("svg", { viewBox: "0 0 64 64", width: tam, height: tam, "aria-hidden": "true" },
    svg("circle", { cx: 32, cy: 32, r, class: "anillo-pista" }));
  if (valor > 0) s.append(svg("circle", {
    cx: 32, cy: 32, r, class: "anillo-valor", stroke: COLOR[nivel],
    "stroke-dasharray": `${(valor / 100) * largo} ${largo}`, transform: "rotate(-90 32 32)",
  }));
  return el("div", { class: "anillo" }, s, el("b", {}, valor == null ? "–" : `${Math.round(valor)}%`));
}

export const etiqueta = (nivel, niveles) => el("span", { class: `nivel n-${nivel ?? "nd"}` }, nivel ? niveles[nivel] : "Sin dato");

export function urlRuta(r, origen) {
  if (r.latitud == null) return null;
  const p = new URLSearchParams({ api: "1", destination: `${r.latitud},${r.longitud}` });
  if (origen) p.set("origin", origen.join(","));
  return "https://www.google.com/maps/dir/?" + p;
}

export function botonRuta(r, origen, clase = "boton") {
  const href = urlRuta(r, origen);
  return href && el("a", { class: clase, href, target: "_blank", rel: "noopener" }, icono("i-ruta"), "Cómo llegar");
}

/** Pestañas accesibles: flechas, inicio y fin. */
export function pestanas(lista, alCambiar) {
  const tabs = [...lista.querySelectorAll("[role=tab]")];
  const abrir = (t, foco) => {
    for (const x of tabs) {
      const si = x === t;
      x.setAttribute("aria-selected", si);
      x.tabIndex = si ? 0 : -1;
      $(x.getAttribute("aria-controls")).hidden = !si;
    }
    if (foco) t.focus();
    alCambiar?.(t.id);
  };
  lista.addEventListener("click", (e) => { const t = e.target.closest("[role=tab]"); if (t) abrir(t); });
  lista.addEventListener("keydown", (e) => {
    const i = tabs.indexOf(document.activeElement);
    const j = { ArrowRight: (i + 1) % tabs.length, ArrowLeft: (i - 1 + tabs.length) % tabs.length, Home: 0, End: tabs.length - 1 }[e.key];
    if (i >= 0 && j !== undefined) { e.preventDefault(); abrir(tabs[j], true); }
  });
  return (id) => abrir($(id));
}
