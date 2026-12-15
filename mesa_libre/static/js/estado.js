// Estado único del dashboard. Cambiarlo siempre pasa por cambiar(), que avisa a app.js.
const CLAVE = "mesa-libre-favoritos";

function leerFavoritos() {
  try { return new Set(JSON.parse(localStorage.getItem(CLAVE) ?? "[]").filter(Number.isInteger)); }
  catch { return new Set(); }
}

export const vacios = () => ({
  q: "", municipios: new Set(), zonas: new Set(), cocinas: new Set(), niveles: new Set(),
  precioMin: "", precioMax: "", califMin: "", distMax: 20, soloFavoritos: false, areaVisible: false,
});

export const estado = {
  momento: "comida", origen: null, perfil: "equilibrado", pesos: null, cocinaPreferida: "",
  orden: "ocupacion", seleccion: null, bbox: null, favoritos: leerFavoritos(), filtros: vacios(),
};

const oyentes = [];
export const alCambiar = (fn) => oyentes.push(fn);
export function cambiar(parcial = {}, motivo = "filtros") {
  Object.assign(estado, parcial);
  oyentes.forEach((fn) => fn(motivo));
}

export function alternarFavorito(id) {
  estado.favoritos.has(id) ? estado.favoritos.delete(id) : estado.favoritos.add(id);
  try { localStorage.setItem(CLAVE, JSON.stringify([...estado.favoritos])); } catch { /* modo privado: duran la sesión */ }
  cambiar({}, estado.filtros.soloFavoritos ? "filtros" : "favoritos");
}

export function filtrosActivos() {
  const f = estado.filtros;
  return f.municipios.size + f.zonas.size + f.cocinas.size + f.niveles.size + !!f.q + !!f.precioMin + !!f.precioMax
    + !!f.califMin + (!!estado.origen && f.distMax < 20) + f.soloFavoritos + f.areaVisible;
}

export function consultaBase() {
  const p = new URLSearchParams({ momento: estado.momento });
  if (estado.origen) { p.set("lat", estado.origen[0]); p.set("lon", estado.origen[1]); }
  return p;
}

export function consulta() {
  const f = estado.filtros, p = consultaBase();
  if (f.q) p.set("q", f.q);
  for (const [clave, param] of [["municipios", "municipio"], ["zonas", "zona"], ["cocinas", "cocina"], ["niveles", "nivel"]])
    f[clave].forEach((v) => p.append(param, v));
  if (f.precioMin) p.set("precio_min", f.precioMin);
  if (f.precioMax) p.set("precio_max", f.precioMax);
  if (f.califMin) p.set("calif_min", f.califMin);
  if (estado.origen && f.distMax < 20) p.set("dist_max", f.distMax);
  if (f.soloFavoritos) p.set("ids", [...estado.favoritos].join(","));
  if (f.areaVisible && estado.bbox) p.set("bbox", estado.bbox.join(","));
  p.set("perfil", estado.perfil);
  if (estado.perfil === "propio") for (const [k, v] of Object.entries(estado.pesos)) p.set("peso_" + k, v);
  if (estado.cocinaPreferida) p.set("cocina_preferida", estado.cocinaPreferida);
  return p;
}
