"""
experimentos.py — Batería de experimentos del algoritmo genético.

Parte de una configuración base y cambia UN parámetro cada vez (población,
generaciones, mutación, cruce, elitismo, aptitud de la ruleta). Cada
configuración se ejecuta con varias semillas para que el resultado no dependa
de la suerte. Los resultados se guardan en informe/experimentos.csv, que el
notebook usa para las tablas y gráficas.

Uso (desde la carpeta raíz del repo):   python experimentos.py
Tarda unos minutos: las ejecuciones se reparten entre los núcleos del ordenador.
"""
import csv
import os
import sys
import time
from multiprocessing import Pool

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(RAIZ, "src"))

import datos       # noqa: E402
import seleccion   # noqa: E402
from ag import algoritmo_genetico   # noqa: E402

OPTIMO = 9352
SEMILLAS = [42, 7, 123]
BASE = dict(poblacion=100, cruce=0.8, mutacion=0.2, elite=2, generaciones=2000, aptitud="ventana")

# (grupo, parámetro que se cambia, valores probados)
VARIACIONES = [
    ("Población",    "poblacion",    [50, 100, 200, 400]),
    ("Generaciones", "generaciones", [1000, 2000, 5000, 10000]),
    ("Mutación",     "mutacion",     [0.05, 0.2, 0.5, 0.8]),
    ("Cruce",        "cruce",        [0.6, 0.8, 1.0]),
    ("Elitismo",     "elite",        [0, 2, 10]),
    ("Aptitud",      "aptitud",      ["ventana", "inversa"]),
]

D = None


def _iniciar():
    """Cada proceso carga los datos una vez."""
    global D
    D = datos.matriz_distancias(datos.leer_tsp(os.path.join(RAIZ, "data", "qa194.tsp")))


def _ejecutar(tarea):
    grupo, cfg, semilla = tarea
    seleccion.APTITUD = cfg["aptitud"]
    t = time.time()
    _, hist = algoritmo_genetico(D, cfg["poblacion"], cfg["cruce"], cfg["mutacion"],
                                 cfg["elite"], cfg["generaciones"], semilla=semilla)
    return dict(grupo=grupo, **cfg, semilla=semilla,
                mejor_distancia=round(hist[-1], 2),
                sobre_optimo=round((hist[-1] - OPTIMO) / OPTIMO * 100, 2),
                tiempo_s=round(time.time() - t, 1))


def tareas(final=None):
    lista = []
    for grupo, param, valores in VARIACIONES:
        for v in valores:
            cfg = dict(BASE, **{param: v})
            lista += [(grupo, cfg, s) for s in SEMILLAS]
    if final:
        lista += [("Mejor combinación", final, s) for s in SEMILLAS]
    return lista


if __name__ == "__main__":
    import json
    final = json.loads(sys.argv[1]) if len(sys.argv) > 1 else None
    todas = tareas(final)
    # Las más largas primero para aprovechar mejor los núcleos
    todas.sort(key=lambda t: -t[1]["poblacion"] * t[1]["generaciones"])
    inicio = time.time()
    with Pool(initializer=_iniciar) as pool:
        filas = []
        for i, fila in enumerate(pool.imap_unordered(_ejecutar, todas), 1):
            filas.append(fila)
            print(f"[{i}/{len(todas)}] {fila['grupo']:<17} pob {fila['poblacion']:>3} gen {fila['generaciones']:>5} "
                  f"mut {fila['mutacion']:.2f} cruce {fila['cruce']:.1f} elite {fila['elite']:>2} "
                  f"{fila['aptitud']:<7} s{fila['semilla']:<3} -> {fila['mejor_distancia']:>9.2f}", flush=True)
    orden = {g: i for i, (g, _, _) in enumerate(VARIACIONES)}
    filas.sort(key=lambda f: (orden.get(f["grupo"], 99), str(f), f["semilla"]))
    os.makedirs(os.path.join(RAIZ, "informe"), exist_ok=True)
    with open(os.path.join(RAIZ, "informe", "experimentos.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    print(f"\n{len(filas)} ejecuciones en {time.time() - inicio:.0f} s -> informe/experimentos.csv")
