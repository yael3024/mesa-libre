"""Valida el CSV y reconstruye la base: python scripts/actualizar_datos.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from mesa_libre.etl import DatosInvalidos, actualizar  # noqa: E402

try:
    r = actualizar()
except DatosInvalidos as e:
    print("CSV RECHAZADO. Se conserva la base anterior.")
    print(*(f"  - {x}" for x in e.errores), sep="\n")
    sys.exit(1)
print(f"Listo: {r['filas']} restaurantes cargados.")
print(*(f"  Aviso: {a}" for a in r["avisos"]), sep="\n")
