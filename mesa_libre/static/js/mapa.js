// Mapa con Leaflet: marcadores por ocupación, límites municipales y punto de partida.
import { $, anillo, botonRuta, calif, COLOR, el, etiqueta, pesos, pct } from "./util.js";
import { estado } from "./estado.js";

let mapa, grupo, marcaOrigen, niveles, alSeleccionar, eligiendo = null, idsPrevios = "";
const marcadores = new Map();
const datos = new Map();

function iconoDe(r) {
  const sel = estado.seleccion === r.id;
  const texto = r.ocupacion == null ? "–" : String(Math.round(r.ocupacion));
  return L.divIcon({ className: "", iconSize: [34, 40], iconAnchor: [17, 40], popupAnchor: [0, -36],
    html: `<span class="marca-mapa m-${r.nivel ?? "nd"}${sel ? " sel" : ""}"><i>${texto}</i></span>` });
}

/** Grupo: anillo con el reparto de niveles y el total al centro. */
function iconoGrupo(c) {
  const hijos = c.getAllChildMarkers(), n = { baja: 0, media: 0, alta: 0, nd: 0 };
  hijos.forEach((m) => { n[m.options.nivel ?? "nd"] += 1; });
  let a = 0;
  const tramos = Object.entries(n).filter(([, v]) => v).map(([k, v]) => `${COLOR[k] ?? "#5c6675"} ${a}% ${(a += (v / hijos.length) * 100)}%`);
  return L.divIcon({ className: "", iconSize: [42, 42],
    html: `<span class="grupo-mapa" style="background:conic-gradient(${tramos.join(",")})"><i>${hijos.length}</i></span>` });
}

function ventana(r) {
  return el("div", { class: "ventana" },
    el("strong", {}, r.nombre), el("p", {}, `${r.tipo_cocina} · ${r.zona}`),
    el("div", { class: "ventana-fila" }, anillo(r.ocupacion, r.nivel, 52),
      el("div", {}, etiqueta(r.nivel, niveles), el("p", {}, `★ ${calif(r.calificacion)} · ${pesos(r.precio_promedio_mxn)}`))),
    ["dudoso", "cerrado"].includes(r.apertura) && el("p", { class: "dudoso" }, r.apertura === "cerrado" ? "Cerrado en este horario" : "Podría estar cerrado: horario no verificado"),
    el("div", { class: "ventana-fila" }, el("button", { type: "button", class: "enlace", onclick: () => alSeleccionar(r.id, "detalle") }, "Ver detalle"), botonRuta(r, estado.origen, "enlace")));
}

export function iniciarMapa(opciones, { seleccionar, mover, fijarOrigen }) {
  niveles = opciones.niveles; alSeleccionar = seleccionar;
  mapa = L.map("mapa", { zoomControl: false, minZoom: 7 }).setView([20.63, -100.39], 12);
  mapa.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');
  L.control.zoom({ position: "topright", zoomInTitle: "Acercar", zoomOutTitle: "Alejar" }).addTo(mapa);
  L.control.scale({ imperial: false }).addTo(mapa);
  const losetas = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(mapa);
  let avisado = false;
  losetas.on("tileerror", () => {
    if (avisado) return;
    avisado = true;
    $("mapa").classList.add("sin-fondo");
  });
  grupo = L.markerClusterGroup({ maxClusterRadius: 28, disableClusteringAtZoom: 18, showCoverageOnHover: false,
    iconCreateFunction: iconoGrupo }).addTo(mapa);

  const { baja, media } = opciones.limites;
  const rangos = { baja: `0–${baja}`, media: `${baja + 1}–${media}`, alta: `${media + 1}–100` };
  const leyenda = L.control({ position: "bottomright" });
  leyenda.onAdd = () => el("div", { class: "leyenda" }, Object.entries(niveles).map(([k, v]) =>
    el("span", {}, el("i", { style: `background:${COLOR[k]}` }), `${v} (${rangos[k]} %)`)));
  leyenda.addTo(mapa);

  fetch("/api/municipios.geojson").then((r) => (r.ok ? r.json() : Promise.reject(r.status))).then((g) => {
    const con = new Set(opciones.cobertura.con_datos);
    const capa = L.geoJSON(g, { style: { color: "#021637", weight: 1.5, opacity: 0.55, fillOpacity: 0.02 },
      onEachFeature: (f, c) => c.bindTooltip(() => f.properties.nombre + (con.has(f.properties.nombre) ? "" : ": sin restaurantes registrados"), { sticky: true }) }).addTo(mapa);
    L.control.layers(null, { "Límites municipales": capa }, { position: "topleft" }).addTo(mapa);
  }).catch((e) => console.warn("Sin límites municipales:", e));

  mapa.on("moveend", () => { const b = mapa.getBounds(); mover([b.getSouth(), b.getWest(), b.getNorth(), b.getEast()].map((x) => +x.toFixed(5))); });
  mapa.on("click", (e) => { if (!eligiendo) return; const fin = eligiendo; elegirPunto(null); fin([+e.latlng.lat.toFixed(5), +e.latlng.lng.toFixed(5)]); });
  $("cancelar-punto").addEventListener("click", () => { elegirPunto(null); fijarOrigen(null); });
  new ResizeObserver(() => mapa.invalidateSize()).observe($("mapa"));
}

export function elegirPunto(fn) {
  eligiendo = fn;
  $("mapa-ayuda").hidden = !fn;
  $("mapa").classList.toggle("eligiendo", !!fn);
}

export function pintarOrigen(origen) {
  marcaOrigen?.remove();
  marcaOrigen = origen && L.marker(origen, { icon: L.divIcon({ className: "", iconSize: [20, 20], html: '<span class="origen-mapa"></span>' }),
    keyboard: false, title: "Tu punto de partida", zIndexOffset: 500 }).addTo(mapa);
}

export function pintarMapa(lista) {
  const ids = new Set();
  const nuevos = [];
  for (const r of lista) {
    if (r.latitud == null) continue;
    ids.add(r.id); datos.set(r.id, r);
    const m = marcadores.get(r.id);
    if (m) {
      m.options.nivel = r.nivel;
      m.setIcon(iconoDe(r));
      if (m.isPopupOpen()) m.setPopupContent(ventana(r));
      continue;
    }
    const n = L.marker([r.latitud, r.longitud], { icon: iconoDe(r), nivel: r.nivel, title: r.nombre, alt: `${r.nombre}, ${pct(r.ocupacion)} de ocupación` })
      .bindPopup(() => ventana(datos.get(r.id)), { minWidth: 210, autoPanPadding: [30, 30] });
    n.on("click", () => alSeleccionar(r.id, "mapa"));
    marcadores.set(r.id, n); nuevos.push(n);
  }
  for (const [id, m] of marcadores) if (!ids.has(id)) { grupo.removeLayer(m); marcadores.delete(id); }
  grupo.addLayers(nuevos);
  grupo.refreshClusters();
  const firma = [...ids].sort((a, b) => a - b).join();
  if (firma !== idsPrevios && ids.size && !estado.filtros.areaVisible) encuadrar();
  idsPrevios = firma;
}

export function encuadrar() {
  const b = L.latLngBounds([...marcadores.values()].map((m) => m.getLatLng()));
  if (b.isValid()) mapa.fitBounds(b, { padding: [40, 40], maxZoom: 15 });
}

export function marcarSeleccion() {
  for (const [id, m] of marcadores) m.setIcon(iconoDe(datos.get(id)));
}

export function irA(id) {
  const m = marcadores.get(id);
  if (!m) return;
  mapa.setView(m.getLatLng(), Math.max(mapa.getZoom(), 15), { animate: false });
  grupo.zoomToShowLayer(m, () => m.openPopup());
}
