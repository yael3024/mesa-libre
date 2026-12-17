"""API JSON que alimenta el dashboard."""
from __future__ import annotations

import math

import pandas as pd
from flask import Blueprint, current_app, jsonify, request, send_file

from . import config as c
from .estadistica import analisis, indicadores
from .filtros import Filtros, aplicar, preparar
from .recomendador import VARIABLES, recomendar, similares
from .saturacion import clasificar, estado_apertura

bp = Blueprint("api", __name__, url_prefix="/api")


class ParametroInvalido(ValueError):
    pass


def _num(nombre: str, lo: float, hi: float) -> float | None:
    crudo = request.args.get(nombre, "").strip()
    if not crudo:
        return None
    try:
        v = float(crudo)
    except ValueError:
        v = math.nan
    if not math.isfinite(v) or not lo <= v <= hi:
        raise ParametroInvalido(f"El parámetro '{nombre}' debe ser un número entre {lo:g} y {hi:g}")
    return v


def _lista(nombre: str) -> list[str]:
    return [x for x in request.args.getlist(nombre) if x]


def _origen():
    lat, lon = _num("lat", -90, 90), _num("lon", -180, 180)
    if (lat is None) != (lon is None):
        raise ParametroInvalido("Envía 'lat' y 'lon' juntos")
    return None if lat is None else (lat, lon)


def _leer_filtros() -> Filtros:
    momento = request.args.get("momento", "comida")
    if momento not in c.MOMENTOS:
        raise ParametroInvalido(f"Momento no válido. Usa: {', '.join(c.MOMENTOS)}")
    niveles = _lista("nivel")
    if set(niveles) - set(c.NIVELES):
        raise ParametroInvalido(f"Nivel no válido. Usa: {', '.join(c.NIVELES)}")
    bbox = ids = None
    try:
        if request.args.get("bbox"):
            bbox = tuple(float(x) for x in request.args["bbox"].split(","))
            if len(bbox) != 4 or not all(map(math.isfinite, bbox)):
                raise ValueError
        if "ids" in request.args:
            ids = [int(x) for x in request.args["ids"].split(",") if x]
    except ValueError as e:
        raise ParametroInvalido("'bbox' o 'ids' no tienen el formato esperado") from e
    return Filtros(momento=momento, q=request.args.get("q", "")[:80], municipios=_lista("municipio"),
                   zonas=_lista("zona"), cocinas=_lista("cocina"), niveles=niveles,
                   precio_min=_num("precio_min", 0, 1e6), precio_max=_num("precio_max", 0, 1e6),
                   calif_min=_num("calif_min", 0, 5), origen=_origen(), dist_max=_num("dist_max", 0, 1000),
                   bbox=bbox, ids=ids)


def _pesos() -> dict:
    perfil = request.args.get("perfil", "equilibrado")
    if perfil == "propio":
        pesos = {k: _num(f"peso_{k}", 0, 100) or 0 for k in VARIABLES}
        if sum(pesos.values()) <= 0:
            raise ParametroInvalido("Asigna al menos un peso mayor que cero")
        return pesos
    if perfil not in c.PERFILES:
        raise ParametroInvalido(f"Perfil no válido. Usa: {', '.join(c.PERFILES)} o propio")
    return c.PERFILES[perfil]["pesos"]


def _limpio(v):
    """Convierte NaN en null y quita decimales sobrantes."""
    if v is None or pd.isna(v):
        return None
    v = v.item() if hasattr(v, "item") else v
    if isinstance(v, float):
        return int(v) if v.is_integer() else round(v, 6)
    return v


CAMPOS = ["id", "nombre", "zona", "municipio", "latitud", "longitud", "calificacion", "resenas", "tipo_cocina",
          "categoria_cocina", "precio_promedio_mxn", "direccion", "foto_url", "foto_credito", "ocupacion", "nivel",
          "apertura", "distancia_km"]


def _json_fila(f: dict) -> dict:
    sal = {k: _limpio(f[k]) for k in CAMPOS}
    sal["horarios"] = {m: {"pct": _limpio(f[f"ocupacion_{m}"]), "nivel": clasificar(f[f"ocupacion_{m}"]),
                           "apertura": estado_apertura(f[f"ocupacion_{m}"], f[f"abierto_{m}"])} for m in c.MOMENTOS}
    return sal


def _repo():
    return current_app.extensions["repositorio"]


@bp.get("/opciones")
def opciones():
    df = _repo().datos()
    centros = df.dropna(subset=["latitud"]).groupby("zona")[["latitud", "longitud"]].mean()
    return jsonify({
        "momentos": c.MOMENTOS, "niveles": c.NIVELES, "perfiles": c.PERFILES,
        "limites": {"baja": c.LIMITE_BAJA, "media": c.LIMITE_MEDIA},
        "cocinas": sorted(df["categoria_cocina"].unique().tolist()),
        "precio": [_limpio(df["precio_promedio_mxn"].min()), _limpio(df["precio_promedio_mxn"].max())],
        "zonas": [{"nombre": z, "lat": round(f["latitud"], 5), "lon": round(f["longitud"], 5)} for z, f in centros.iterrows()],
        "umbral_cierre": c.UMBRAL_POSIBLE_CIERRE, "origen_datos": c.ORIGEN_DATOS,
        "carga": {**_repo().info, "error": _repo().error},
        "cobertura": {"con_datos": sorted(set(df["municipio"]) - {"Sin dato"}), "total_municipios": 18}})


@bp.get("/panel")
def panel():
    f, pesos = _leer_filtros(), _pesos()
    base = preparar(_repo().datos(), f)
    filtrado, facetas = aplicar(base, f)
    rec = recomendar(filtrado, base, pesos, request.args.get("cocina_preferida") or None)
    return jsonify({"restaurantes": [_json_fila(r) for r in filtrado.to_dict("records")], "facetas": facetas,
                    "kpis": indicadores(filtrado, len(base)), "analisis": analisis(filtrado), "recomendaciones": rec})


@bp.get("/restaurantes/<int:rid>")
def detalle(rid: int):
    df = preparar(_repo().datos(), _leer_filtros())
    yo = df[df["id"] == rid]
    if yo.empty:
        return jsonify({"error": "No existe ese restaurante"}), 404
    r = _json_fila(yo.iloc[0].to_dict())
    utiles = {m: h["pct"] for m, h in r["horarios"].items()
              if h["pct"] is not None and h["apertura"] not in ("cerrado", "dudoso")}
    menor = min(utiles, key=utiles.get) if utiles else None
    r["menor_ocupacion"] = {"momento": menor, "pct": utiles[menor]} if menor else None
    r["similares"] = [_json_fila(x) for x in similares(df, rid).to_dict("records")]
    return jsonify(r)


@bp.get("/municipios.geojson")
def municipios():
    return send_file(c.MUNICIPIOS, mimetype="application/geo+json", max_age=86400)


@bp.get("/salud")
def salud():
    n = len(_repo().datos())
    return jsonify({"estado": "ok" if not _repo().error else "datos_anteriores", "restaurantes": n, "error": _repo().error})
