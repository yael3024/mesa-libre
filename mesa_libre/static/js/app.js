// Une estado, API y componentes.
import { $, el, COLOR, icono, pestanas, pesos } from "./util.js";
import { alCambiar, cambiar, consulta, consultaBase, estado, filtrosActivos, vacios } from "./estado.js";
import { elegirPunto, iniciarMapa, irA, marcarSeleccion, pintarMapa, pintarOrigen } from "./mapa.js";
import { detalleVacio, pintarDetalle, pintarKpis, pintarRecomendados, pintarTarjetas, refrescarCorazones } from "./tarjetas.js";
import { iniciarGraficas, pintarGraficas, repintarSeleccion, verPestana } from "./graficas.js";

let op, datos, pedido, pedidoDetalle, abrirLateral;
const PESOS = { ocupacion: "Poca gente", calidad: "Calificación", precio: "Precio bajo", cercania: "Cercanía" };
const movil = matchMedia("(max-width: 760px)");

const espera = (fn, ms = 250) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

async function api(ruta, signal) {
  const r = await fetch("/api/" + ruta, { signal });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error([j.error ?? `Error ${r.status}`, ...(j.detalle ?? [])].join(". "));
  return j;
}

function avisar(texto, clase = "") {
  const a = $("aviso");
  a.className = "aviso " + clase;
  a.hidden = !texto;
  a.replaceChildren(...(texto ? [el("span", {}, texto), el("button", { type: "button", class: "enlace", onclick: () => avisar("") }, "Cerrar")] : []));
}

// ---------- Datos ----------
async function actualizar() {
  pedido?.abort();
  pedido = new AbortController();
  document.body.classList.add("cargando");
  try {
    datos = await api("panel?" + consulta(), pedido.signal);
    pintar();
    if ($("aviso").classList.contains("error") && !op.carga.error) avisar("");
  } catch (e) {
    if (e.name === "AbortError") return;
    console.error(e);
    avisar("No se pudieron actualizar los datos. " + (e.message === "Failed to fetch" ? "Revisa que el servidor siga encendido." : e.message), "error");
  }
  document.body.classList.remove("cargando");
}

function pintar() {
  pintarKpis(datos.kpis, op.niveles, op.momentos[estado.momento]);
  pintarFacetas(datos.facetas);
  pintarMapa(datos.restaurantes);
  pintarTarjetas(datos.restaurantes, op.niveles, seleccionar);
  pintarRecomendados(datos.recomendaciones, datos.restaurantes, op.niveles, op.umbral_cierre, seleccionar);
  pintarGraficas(datos);
  $("analisis-alcance").textContent = `${datos.kpis.cumplen} de ${datos.kpis.total} restaurantes, ${op.momentos[estado.momento].toLowerCase()}`;
  const n = filtrosActivos();
  $("limpiar").disabled = !n;
  $("limpiar").textContent = n ? `Limpiar (${n})` : "Limpiar";
  $("n-filtros-movil").textContent = n || "";
  $("ver-resultados").textContent = `Ver ${datos.kpis.cumplen} resultados`;
}

async function cargarDetalle() {
  if (estado.seleccion == null) return detalleVacio();
  pedidoDetalle?.abort();
  pedidoDetalle = new AbortController();
  try { pintarDetalle(await api(`restaurantes/${estado.seleccion}?${consultaBase()}`, pedidoDetalle.signal), op, seleccionar); }
  catch (e) { if (e.name !== "AbortError") avisar("No se pudo abrir el restaurante. " + e.message, "error"); }
}

// ---------- Selección ----------
async function seleccionar(id, desde) {
  estado.seleccion = id;
  document.querySelectorAll(".tarjeta").forEach((t) => t.classList.toggle("sel", +t.dataset.id === id));
  marcarSeleccion();
  repintarSeleccion();
  abrirLateral("t-det");
  if (movil.matches && desde !== "mapa") verVista("mapa");
  if (desde !== "mapa") irA(id);
  await cargarDetalle();
  $("p-det").scrollTop = 0;
  if (desde !== "mapa") {
    const suave = !matchMedia("(prefers-reduced-motion: reduce)").matches;
    document.querySelector(".lateral").scrollIntoView({ block: movil.matches ? "start" : "nearest", behavior: suave ? "smooth" : "auto" });
    $("detalle-nombre")?.focus({ preventScroll: true });
  }
}

// ---------- Filtros ----------
function pintarFacetas(facetas) {
  for (const [clave, lista] of Object.entries(facetas)) {
    const caja = $("f-" + clave);
    const foco = caja.contains(document.activeElement) ? document.activeElement.value : null;
    caja.replaceChildren(...lista.map(({ valor, n }) => {
      const puesto = estado.filtros[clave].has(valor);
      return el("label", { class: "casilla" + (n || puesto ? "" : " nada") },
        el("input", { type: "checkbox", value: valor, checked: puesto, onchange: () => alternar(clave, valor) }),
        clave === "niveles" && el("i", { class: "punto", style: `background:${COLOR[valor]}` }),
        el("span", {}, clave === "niveles" ? op.niveles[valor] : valor), el("small", {}, n));
    }));
    if (foco != null) [...caja.querySelectorAll("input")].find((i) => i.value === foco)?.focus({ preventScroll: true });
  }
}

function alternar(clave, valor) {
  const s = estado.filtros[clave];
  s.has(valor) ? s.delete(valor) : s.add(valor);
  cambiar();
}

function sincronizarControles() {
  const f = estado.filtros;
  $("buscar").value = f.q;
  $("precio-min").value = f.precioMin;
  $("precio-max").value = f.precioMax;
  $("calif-min").value = f.califMin;
  $("dist-max").value = f.distMax;
  $("solo-favoritos").checked = f.soloFavoritos;
  $("area-visible").checked = f.areaVisible;
  textoDistancia();
}

function textoDistancia() {
  const d = estado.filtros.distMax;
  $("f-distancia").disabled = !estado.origen;
  $("dist-texto").textContent = !estado.origen ? "Elige un punto de partida para usarla."
    : d >= 20 ? "Sin límite" : `Hasta ${d} km en línea recta`;
}

function fijarOrigen(origen, opcion = "") {
  estado.origen = origen;
  $("ubicacion").value = opcion;
  const porDistancia = [...$("orden").options].find((o) => o.value === "distancia");
  porDistancia.disabled = !origen;
  if (!origen && estado.orden === "distancia") { estado.orden = "ocupacion"; $("orden").value = "ocupacion"; }
  pintarOrigen(origen);
  textoDistancia();
  cambiar({}, "momento");
}

function elegirUbicacion(v) {
  elegirPunto(null);
  if (v === "gps") {
    if (!navigator.geolocation) { avisar("Tu navegador no ofrece ubicación. Elige una zona o un punto en el mapa."); return fijarOrigen(null); }
    avisar("Buscando tu ubicación…");
    navigator.geolocation.getCurrentPosition(
      (p) => {
        if ($("ubicacion").value !== "gps") return;
        avisar("");
        fijarOrigen([+p.coords.latitude.toFixed(5), +p.coords.longitude.toFixed(5)], "gps");
      },
      () => {
        if ($("ubicacion").value !== "gps") return;
        avisar("No se pudo obtener tu ubicación. Elige una zona o un punto en el mapa.");
        fijarOrigen(null);
      },
      { timeout: 10000, maximumAge: 300000 });
  } else if (v === "mapa") {
    avisar("");
    if (movil.matches) verVista("mapa");
    $("mapa").scrollIntoView({ block: "center" });
    elegirPunto((p) => fijarOrigen(p, "mapa"));
  } else {
    avisar("");
    const z = v && op.zonas[+v.slice(5)];
    fijarOrigen(z ? [z.lat, z.lon] : null, v);
  }
}

// ---------- Recomendador ----------
function pintarPesos() {
  const w = estado.perfil === "propio" ? estado.pesos : op.perfiles[estado.perfil].pesos;
  for (const k of Object.keys(PESOS)) { $("peso-" + k).value = w[k]; $("peso-" + k).nextElementSibling.textContent = w[k]; }
}

const enviarPesos = espera(() => cambiar({}, "perfil"));
function pesoPropio(e) {
  const w = Object.fromEntries(Object.keys(PESOS).map((k) => [k, +$("peso-" + k).value]));
  if (!Object.values(w).some(Boolean)) w[e.target.id.slice(5)] = 5;
  estado.pesos = w;
  estado.perfil = "propio";
  document.querySelectorAll("[name=perfil]").forEach((r) => { r.checked = false; });
  pintarPesos();
  enviarPesos();
}

function armarRecomendador() {
  for (const [k, p] of Object.entries(op.perfiles)) {
    $("perfiles").append(el("label", {},
      el("input", { type: "radio", name: "perfil", value: k, checked: k === estado.perfil, onchange: () => { cambiar({ perfil: k }, "perfil"); pintarPesos(); } }),
      el("span", {}, p.nombre)));
  }
  for (const [k, t] of Object.entries(PESOS)) {
    $("pesos").append(el("label", {}, el("span", {}, t),
      el("input", { type: "range", id: "peso-" + k, min: "0", max: "100", step: "5", oninput: pesoPropio }), el("output", {})));
  }
  op.cocinas.forEach((c) => $("cocina-preferida").append(el("option", {}, c)));
  $("cocina-preferida").addEventListener("change", (e) => cambiar({ cocinaPreferida: e.target.value }, "perfil"));
  pintarPesos();
}

// ---------- Vistas en tableta y teléfono ----------
function verVista(v) {
  document.body.dataset.vista = v;
  document.querySelectorAll(".vistas [data-vista]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.vista === v)));
  if (v === "analisis") pintarGraficas();
}

// Con el panel de filtros abierto, el foco no debe salir de él.
const fondoInerte = (si) => document.querySelectorAll(".cabecera, .vistas, main").forEach((n) => { n.inert = si; });

function verFiltros(si) {
  document.body.classList.toggle("con-filtros", si);
  fondoInerte(si);
  $(si ? "cerrar-filtros" : "abrir-filtros").focus();
}

// ---------- Inicio ----------
function armarControles() {
  for (const [k, t] of Object.entries(op.momentos)) {
    $("momentos").append(el("label", {},
      el("input", { type: "radio", name: "momento", value: k, checked: k === estado.momento, onchange: () => cambiar({ momento: k }, "momento") }),
      el("span", {}, icono("m-" + k), t)));
  }
  op.zonas.forEach((z, i) => $("ubicacion-zonas").append(el("option", { value: "zona:" + i }, z.nombre)));
  $("precio-min").placeholder = pesos(op.precio[0]);
  $("precio-max").placeholder = pesos(op.precio[1]);
  $("cobertura").textContent = `Hay datos de ${op.cobertura.con_datos.length} de los ${op.cobertura.total_municipios} municipios.`;
  $("procedencia").textContent = `${op.origen_datos} No es ocupación en tiempo real. Los horarios de apertura no están verificados.`;
  $("calidad").replaceChildren(...(op.carga.avisos.length ? op.carga.avisos : ["Sin avisos."]).map((t) => el("li", {}, t)));

  const fijar = (clave, valor) => { estado.filtros[clave] = valor; cambiar(); };
  $("buscar").addEventListener("input", espera((e) => fijar("q", e.target.value.trim())));
  const precio = espera(() => {
    const leer = (id) => { const v = $(id).value; return v !== "" && +v >= 0 && +v <= 1e6 ? v : ""; };
    estado.filtros.precioMin = leer("precio-min");
    estado.filtros.precioMax = leer("precio-max");
    cambiar();
  }, 400);
  $("precio-min").addEventListener("input", precio);
  $("precio-max").addEventListener("input", precio);
  $("calif-min").addEventListener("change", (e) => fijar("califMin", e.target.value));
  const distancia = espera(() => cambiar());
  $("dist-max").addEventListener("input", (e) => { estado.filtros.distMax = +e.target.value; textoDistancia(); distancia(); });
  $("solo-favoritos").addEventListener("change", (e) => fijar("soloFavoritos", e.target.checked));
  $("area-visible").addEventListener("change", (e) => fijar("areaVisible", e.target.checked));
  $("limpiar").addEventListener("click", () => { estado.filtros = vacios(); sincronizarControles(); cambiar(); });
  $("ubicacion").addEventListener("change", (e) => elegirUbicacion(e.target.value));
  $("orden").addEventListener("change", (e) => { estado.orden = e.target.value; if (datos) pintarTarjetas(datos.restaurantes, op.niveles, seleccionar); });

  document.querySelectorAll(".vistas [data-vista]").forEach((b) => b.addEventListener("click", () => verVista(b.dataset.vista)));
  $("abrir-filtros").addEventListener("click", () => verFiltros(true));
  $("cerrar-filtros").addEventListener("click", () => verFiltros(false));
  $("ver-resultados").addEventListener("click", () => verFiltros(false));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && document.body.classList.contains("con-filtros")) verFiltros(false); });
  // Al cambiar el ancho se cierra el panel deslizable y se dibuja lo que estaba oculto.
  matchMedia("(max-width: 1100px)").addEventListener("change", () => {
    document.body.classList.remove("con-filtros");
    fondoInerte(false);
  });
  movil.addEventListener("change", () => pintarGraficas());

  abrirLateral = pestanas(document.querySelector(".lateral [role=tablist]"));
  pestanas(document.querySelector(".analisis [role=tablist]"), (id) => verPestana(id.slice(2)));
}

async function iniciar() {
  try { op = await api("opciones"); }
  catch (e) { return avisar("No se pudo iniciar Mesa Libre. " + e.message, "error"); }
  armarControles();
  armarRecomendador();
  const mover = espera((b) => { estado.bbox = b; if (estado.filtros.areaVisible) cambiar(); }, 300);
  iniciarMapa(op, { seleccionar, mover, fijarOrigen });
  iniciarGraficas(op, { elegir: (id) => seleccionar(id, "grafica"), alternar });
  detalleVacio();
  $("n-favoritos").textContent = estado.favoritos.size;
  if (op.carga.error) avisar("El CSV más reciente tiene errores y se usan los datos anteriores. " + op.carga.error, "error");
  alCambiar((motivo) => {
    $("n-favoritos").textContent = estado.favoritos.size;
    refrescarCorazones();
    if (motivo === "favoritos") return;
    actualizar();
    if (motivo === "momento") cargarDetalle();
  });
  await actualizar();
}

iniciar();
