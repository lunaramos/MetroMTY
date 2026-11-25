"""
Carga los datos de la red de Metrorrey y construye el grafo.

Cada nodo es un ANDÉN: una estación en una línea concreta. Una estación de transbordo,
como Cuauhtémoc, tiene un nodo por línea, unidos por una arista de transbordo.

Cada arista de vía guarda los trenes que la recorren (hora de salida y de llegada), sacados
de horarios.csv. Cada arista de transbordo guarda los minutos que se tarda en cambiar de andén.
"""
import bisect
import csv
import os

CARPETA_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")


def leer_csv(nombre):
    with open(os.path.join(CARPETA_DATOS, nombre), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def hora_a_minutos(hora):
    """'HH:MM' -> minutos desde las 00:00. De 00:00 a 02:59 cuenta como el final del día anterior."""
    h, m = map(int, hora.split(":"))
    return h * 60 + m + (24 * 60 if h < 3 else 0)


def minutos_a_hora(minutos):
    minutos = int(minutos) % (24 * 60)
    return f"{minutos // 60:02d}:{minutos % 60:02d}"


def cargar_horarios(andenes):
    """
    Devuelve (anden_salida, anden_llegada) -> lista ordenada de (minuto_salida, minuto_llegada),
    un elemento por cada tren que recorre ese tramo.
    """
    anden_de = {(a["linea"], a["estacion"]): a["anden"] for a in andenes.values()}
    viajes = {}
    for fila in leer_csv("horarios.csv"):
        clave = (fila["linea"], fila["direccion"], fila["id_viaje"])
        viajes.setdefault(clave, []).append(
            (int(fila["orden_estacion"]), anden_de[(fila["linea"], fila["estacion"])],
             hora_a_minutos(fila["hora_salida"])))

    horarios = {}
    for paradas in viajes.values():
        paradas.sort()
        for (_, a, salida), (_, b, llegada) in zip(paradas, paradas[1:]):
            horarios.setdefault((a, b), []).append((salida, llegada))
    for trenes in horarios.values():
        trenes.sort()
    return horarios


def proximo_tren(arista, minuto):
    """Primer tren de una arista de vía que sale a partir de 'minuto', o None si ya no hay."""
    i = bisect.bisect_left(arista["trenes"], (minuto, -1))
    return arista["trenes"][i] if i < len(arista["trenes"]) else None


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
        trenes: solo en "via", lista ordenada de (minuto_salida, minuto_llegada)
        minutos: solo en "transbordo", tiempo a pie para cambiar de andén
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
    horarios = cargar_horarios(andenes)

    # Tramos en tren entre estaciones consecutivas, en ambos sentidos
    for filas in por_linea.values():
        filas.sort(key=lambda f: f["orden"])
        for a, b in zip(filas, filas[1:]):
            metros = round(abs(b["km_en_linea"] - a["km_en_linea"]) * 1000)
            for x, y in ((a["anden"], b["anden"]), (b["anden"], a["anden"])):
                grafo[x].append({"destino": y, "tipo": "via", "metros": metros,
                                 "trenes": horarios.get((x, y), [])})

    # Cambios de andén en las estaciones de transbordo
    minutos_transbordo = {f["estacion"]: int(f["minutos"]) for f in leer_csv("tiempos_transbordo.csv")}
    for fila in leer_csv("transbordos.csv"):
        a, b = fila["anden_a"], fila["anden_b"]
        minutos = minutos_transbordo[fila["estacion"]]
        grafo[a].append({"destino": b, "tipo": "transbordo", "metros": None, "minutos": minutos})
        grafo[b].append({"destino": a, "tipo": "transbordo", "metros": None, "minutos": minutos})

    return {
        "lineas": lineas,
        "andenes": andenes,
        "estaciones": estaciones,
        "trazados": trazados,
        "grafo": grafo,
    }
