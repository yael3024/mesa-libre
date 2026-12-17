// KPIs, tarjetas, recomendaciones y panel de detalle.
import { $, anillo, botonRuta, calif, COLOR, el, etiqueta, icono, imagen, km, num, pct, pesos } from "./util.js";
import { alternarFavorito, estado } from "./estado.js";

const POR_PAGINA = 9;
let todas = false;
const incierto = (r) => +["dudoso", "cerrado"].includes(r.apertura);
const nulo = (v, peor) => (v == null ? peor : v);
export const ORDEN = {
  // Los que podrían estar cerrados van al final, no al principio.
  ocupacion: (a, b) => incierto(a) - incierto(b) || nulo(a.ocupacion, 999) - nulo(b.ocupacion, 999),
  calificacion: (a, b) => nulo(b.calificacion, -1) - nulo(a.calificacion, -1) || nulo(b.resenas, 0) - nulo(a.resenas, 0),
  precio: (a, b) => nulo(a.precio_promedio_mxn, 1e9) - nulo(b.precio_promedio_mxn, 1e9),
  resenas: (a, b) => nulo(b.resenas, -1) - nulo(a.resenas, -1),
  distancia: (a, b) => nulo(a.distancia_km, 1e9) - nulo(b.distancia_km, 1e9),
  nombre: (a, b) => a.nombre.localeCompare(b.nombre, "es"),
};

export function corazon(r) {
  const si = estado.favoritos.has(r.id);
  return el("button", { type: "button", class: "icono favorito", "aria-pressed": String(si), "data-fav": r.id,
    "aria-label": `${si ? "Quitar de" : "Guardar en"} favoritos: ${r.nombre}`,
    onclick: (e) => { e.stopPropagation(); alternarFavorito(r.id); } }, icono("i-corazon"));
}

export function refrescarCorazones() {
  document.querySelectorAll("[data-fav]").forEach((b) => {
    const si = estado.favoritos.has(+b.dataset.fav);
    b.setAttribute("aria-pressed", String(si));
    b.setAttribute("aria-label", b.getAttribute("aria-label").replace(/^(Quitar de|Guardar en)/, si ? "Quitar de" : "Guardar en"));
  });
}

export function pintarKpis(k, niveles, momento) {
  const dato = (valor, texto) => el("div", { class: "kpi" }, el("strong", {}, valor), el("span", {}, texto));
  const conDato = k.niveles.baja + k.niveles.media + k.niveles.alta;
  const reparto = el("div", { class: "reparto", "aria-hidden": "true" }, Object.keys(niveles).filter((n) => k.niveles[n]).map((n) =>
    el("i", { style: `flex:${k.niveles[n]};background:${COLOR[n]}` })));
  $("kpis").replaceChildren(
    dato(num(k.total), "Restaurantes registrados"), dato(num(k.cumplen), "Cumplen tus filtros"),
    dato(pct(k.ocupacion), `Ocupación promedio, ${momento.toLowerCase()}`),
    dato(pesos(k.precio), "Precio promedio"), dato(calif(k.calificacion, 2), "Calificación promedio"),
    el("div", { class: "kpi kpi-niveles" }, conDato ? reparto : el("div", { class: "reparto" }),
      el("div", { class: "kpi-tres" }, Object.entries(niveles).map(([n, t]) => el("div", {}, el("strong", {}, num(k.niveles[n])), el("span", {}, el("i", { style: `background:${COLOR[n]}` }), t))))));
}

function aviso(r) {
  if (r.apertura === "dudoso") return el("p", { class: "dudoso" }, "Podría estar cerrado");
  if (r.apertura === "cerrado") return el("p", { class: "dudoso" }, "Cerrado en este horario");
  return null;
}

function tarjeta(r, niveles, seleccionar) {
  return el("article", { class: "tarjeta" + (estado.seleccion === r.id ? " sel" : ""), "data-id": r.id },
    imagen(r),
    el("div", { class: "tarjeta-texto" }, el("h3", {}, r.nombre),
      el("p", {}, icono("i-estrella", "estrella"), el("b", {}, calif(r.calificacion)), ` (${num(r.resenas)} reseñas)`),
      el("p", {}, r.zona + (r.distancia_km != null ? `, a ${km(r.distancia_km)}` : "")), el("p", {}, r.tipo_cocina), el("p", {}, `${pesos(r.precio_promedio_mxn)} promedio`), aviso(r),
      el("button", { type: "button", class: "enlace", "aria-label": `Ver detalle de ${r.nombre}`, onclick: () => seleccionar(r.id, "lista") }, "Ver detalle")),
    el("div", { class: "tarjeta-ocupacion" }, corazon(r), anillo(r.ocupacion, r.nivel), etiqueta(r.nivel, niveles)));
}

export function pintarTarjetas(lista, niveles, seleccionar) {
  const orden = [...lista].sort((a, b) => ORDEN[estado.orden](a, b) || a.id - b.id);
  const ver = todas ? orden : orden.slice(0, POR_PAGINA);
  $("h-resultados").textContent = lista.length === 1 ? "1 restaurante" : `${lista.length} restaurantes`;
  $("tarjetas").replaceChildren(...(ver.length ? ver.map((r) => tarjeta(r, niveles, seleccionar))
    : [el("div", { class: "vacio" }, el("strong", {}, estado.filtros.soloFavoritos && !estado.favoritos.size ? "Aún no tienes favoritos" : "Ningún restaurante cumple estos filtros"),
      el("p", {}, estado.filtros.soloFavoritos && !estado.favoritos.size ? "Usa el corazón de una tarjeta para guardarla aquí." : "Quita alguno o límpialos para ver más opciones."))]));
  const b = $("ver-mas");
  b.hidden = orden.length <= POR_PAGINA;
  b.textContent = todas ? "Ver menos" : `Ver los ${orden.length} restaurantes`;
  b.onclick = () => { todas = !todas; pintarTarjetas(lista, niveles, seleccionar); if (!todas) $("h-resultados").scrollIntoView({ block: "start" }); };
}

export function pintarRecomendados(rec, lista, niveles, umbral, seleccionar) {
  const por = new Map(lista.map((r) => [r.id, r]));
  $("recomendados").replaceChildren(...rec.lista.map((x) => {
    const r = por.get(x.id);
    return el("li", {}, el("button", { type: "button", onclick: () => seleccionar(r.id, "recomendados") },
      el("span", { class: "rec-texto" }, el("b", {}, r.nombre), el("small", {}, x.motivos.join(", ")), etiqueta(r.nivel, niveles)),
      el("span", { class: "rec-puntos" }, el("b", {}, Math.round(x.puntos)), el("small", {}, "de 100"))));
  }));
  if (!rec.lista.length) $("recomendados").append(el("li", { class: "vacio" }, el("strong", {}, "Sin recomendaciones"), el("p", {}, "Prueba otro horario o quita filtros.")));
  const ex = rec.excluidos, notas = [];
  if (ex.dudoso) notas.push(`${ex.dudoso} quedaron fuera porque su ocupación es de ${umbral} % o menos y su horario no está verificado: podrían estar cerrados.`);
  if (ex.cerrado) notas.push(`${ex.cerrado} están cerrados en este horario.`);
  if (ex.sin_dato) notas.push(`${ex.sin_dato} no tienen dato de ocupación.`);
  if (!estado.origen) notas.push("La cercanía no cuenta hasta que elijas un punto de partida.");
  $("rec-nota").textContent = notas.join(" ");
}

export function detalleVacio() {
  $("p-det").replaceChildren(el("div", { class: "vacio" }, el("strong", {}, "Elige un restaurante"), el("p", {}, "Selecciónalo en el mapa, en una tarjeta o en las recomendaciones.")));
}

export function pintarDetalle(r, op, seleccionar) {
  const barras = Object.entries(op.momentos).map(([m, nombre]) => {
    const h = r.horarios[m];
    const duda = h.apertura === "dudoso" || h.apertura === "cerrado";
    return el("li", { class: m === estado.momento ? "actual" : "" }, icono("m-" + m), el("span", {}, nombre),
      el("span", { class: "barra" }, el("i", { style: `width:${h.pct ?? 0}%;background:${COLOR[h.nivel] ?? "transparent"}` })),
      el("b", {}, pct(h.pct) + (duda ? "*" : "")));
  });
  const hay = (estadoApertura) => Object.values(r.horarios).some((h) => h.apertura === estadoApertura);
  const nota = hay("dudoso") ? `* ${hay("cerrado") ? "Cerrado, o con una ocupación" : "Ocupación"} tan baja que el lugar podría estar cerrado. Confirma su horario.`
    : hay("cerrado") && "* Cerrado en ese horario.";
  const fila = (x, yo) => el("tr", { class: yo ? "yo" : "" },
    el("th", { scope: "row" }, yo ? x.nombre : el("button", { type: "button", class: "enlace", onclick: () => seleccionar(x.id, "detalle") }, x.nombre)),
    el("td", {}, el("i", { class: "punto", style: `background:${COLOR[x.nivel] ?? "#9AA1AB"}` }), pct(x.ocupacion)), el("td", {}, calif(x.calificacion)), el("td", {}, pesos(x.precio_promedio_mxn)));
  const dato = (t, v) => v && [el("dt", {}, t), el("dd", {}, v)];
  // replaceChildren escribiría "false" o "null" si una parte opcional no aplica.
  $("p-det").replaceChildren(...[
    imagen(r, "grande"),
    el("div", { class: "detalle-titulo" }, el("h2", { tabindex: "-1", id: "detalle-nombre" }, r.nombre), corazon(r)),
    el("p", { class: "detalle-calif" }, icono("i-estrella", "estrella"), el("b", {}, calif(r.calificacion)), ` (${num(r.resenas)} reseñas)`),
    el("dl", {}, dato("Cocina", r.tipo_cocina), dato("Precio promedio", pesos(r.precio_promedio_mxn)), dato("Zona", r.zona),
      dato("Municipio", r.municipio), dato("Dirección", r.direccion), dato("Distancia", r.distancia_km != null && km(r.distancia_km) + " en línea recta")),
    el("h3", {}, "Ocupación estimada"), el("ul", { class: "horarios" }, barras),
    nota && el("p", { class: "nota" }, nota),
    el("p", { class: "mejor-hora" }, r.menor_ocupacion
      ? ["Horario con menor ocupación: ", el("b", {}, `${op.momentos[r.menor_ocupacion.momento]}, ${pct(r.menor_ocupacion.pct)}`)] : "No hay un horario con datos confiables."),
    botonRuta(r, estado.origen),
    el("h3", {}, "Comparación con similares"),
    el("table", { class: "similares" }, el("thead", {}, el("tr", {}, ["Restaurante", op.momentos[estado.momento], "Calif.", "Precio"].map((t) => el("th", { scope: "col" }, t)))),
      el("tbody", {}, fila(r, true), r.similares.map((x) => fila(x)))),
    el("p", { class: "nota" }, "Similares por tipo de cocina, precio y calificación."),
  ].filter(Boolean));
}
