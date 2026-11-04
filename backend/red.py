"""
Carga los datos de la red de Metrorrey y construye el grafo.

Cada nodo es un ANDÉN: una estación en una línea concreta. Una estación de transbordo,
como Cuauhtémoc, tiene un nodo por línea, unidos por una arista de transbordo.

Las aristas solo describen la estructura de la red: todavía no tienen coste.
"""
import csv
import os

CARPETA_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")


def leer_csv(nombre):
    with open(os.path.join(CARPETA_DATOS, nombre), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def cargar_red():
    """
    Devuelve un diccionario con:
    - lineas: linea -> {linea, nombre, recorrido, color}
    - andenes: anden -> {anden, estacion, linea, orden, lat, lon, km_en_linea}
    - estaciones: nombre de estación -> lista de andenes
    - trazados: linea -> lista de (lat, lon)
    - grafo: anden -> lista de aristas salientes. Cada arista es un diccionario con:
        destino: andén al que llega
        tipo: "via" (tramo en tren) o "transbordo" (cambio de andén)
        metros: distancia sobre la vía ("via") o None ("transbordo", aún sin medir)
    """
    lineas = {fila["linea"]: fila for fila in leer_csv("lineas.csv")}

    andenes = {}
    estaciones = {}
    por_linea = {}
    for fila in leer_csv("estaciones.csv"):
        fila["orden"] = int(fila["orden"])
        fila["lat"] = float(fila["lat"])
        fila["lon"] = float(fila["lon"])
        fila["km_en_linea"] = float(fila["km_en_linea"])
        andenes[fila["anden"]] = fila
        estaciones.setdefault(fila["estacion"], []).append(fila["anden"])
        por_linea.setdefault(fila["linea"], []).append(fila)

    trazados = {}
    for fila in leer_csv("trazados.csv"):
        trazados.setdefault(fila["linea"], []).append((float(fila["lat"]), float(fila["lon"])))

    grafo = {anden: [] for anden in andenes}

    # Tramos en tren entre estaciones consecutivas, en ambos sentidos
    for filas in por_linea.values():
        filas.sort(key=lambda f: f["orden"])
        for a, b in zip(filas, filas[1:]):
            metros = round(abs(b["km_en_linea"] - a["km_en_linea"]) * 1000)
            grafo[a["anden"]].append({"destino": b["anden"], "tipo": "via", "metros": metros})
            grafo[b["anden"]].append({"destino": a["anden"], "tipo": "via", "metros": metros})

    # Cambios de andén en las estaciones de transbordo
    for fila in leer_csv("transbordos.csv"):
        a, b = fila["anden_a"], fila["anden_b"]
        grafo[a].append({"destino": b, "tipo": "transbordo", "metros": None})
        grafo[b].append({"destino": a, "tipo": "transbordo", "metros": None})

    return {
        "lineas": lineas,
        "andenes": andenes,
        "estaciones": estaciones,
        "trazados": trazados,
        "grafo": grafo,
    }
