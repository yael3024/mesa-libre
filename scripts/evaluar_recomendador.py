"""Evalúa el recomendador: sensibilidad a los pesos, diversidad y cobertura."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from mesa_libre import config as c  # noqa: E402
from mesa_libre.filtros import Filtros, preparar  # noqa: E402
from mesa_libre.recomendador import recomendar  # noqa: E402
from mesa_libre.repositorio import Repositorio  # noqa: E402

datos = Repositorio().datos()
origenes = datos.dropna(subset=["latitud"]).groupby("zona")[["latitud", "longitud"]].mean()
vistos, iguales, pruebas = set(), {p: [] for p in c.PERFILES}, 0
for m in c.MOMENTOS:
    for lat, lon in origenes.itertuples(index=False):
        df = preparar(datos, Filtros(momento=m, origen=(lat, lon)))
        for p, v in c.PERFILES.items():
            top = {x["id"] for x in recomendar(df, df, v["pesos"])["lista"]}
            vistos |= top
            for k in v["pesos"]:
                for d in (-10, 10):
                    w = {**v["pesos"], k: max(0, v["pesos"][k] + d)}
                    otro = {x["id"] for x in recomendar(df, df, w)["lista"]}
                    iguales[p].append(len(top & otro) / max(1, len(top)))
                    pruebas += 1
print(f"Escenarios: {len(c.MOMENTOS)} momentos x {len(origenes)} puntos de partida. Variaciones probadas: {pruebas}")
print("Coincidencia de los 5 recomendados al mover un peso 10 puntos:")
for p, xs in iguales.items():
    print(f"  {c.PERFILES[p]['nombre']:<18}{sum(xs) / len(xs):.0%}")
faltan = datos[~datos["id"].isin(vistos)]["nombre"].tolist()
print(f"Cobertura: {len(vistos)} de {len(datos)} restaurantes aparecen en algún escenario.")
print("Nunca recomendados:", ", ".join(faltan) or "ninguno")
