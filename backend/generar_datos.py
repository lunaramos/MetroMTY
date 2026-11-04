"""
Genera los datos de la red de Metrorrey (líneas 1, 2 y 3) a partir de OpenStreetMap.

Uso:
    python generar_datos.py               # usa las respuestas de OSM guardadas en osm/
    python generar_datos.py --descargar   # vuelve a descargarlas de la API Overpass

Salida (carpeta datos/):
    lineas.csv       Líneas: identificador, nombre, recorrido y color
    estaciones.csv   Un andén por línea, en orden, con coordenadas y km sobre la vía
    trazados.csv     Puntos del trazado real de cada línea
    transbordos.csv  Pares de andenes conectados en cada estación de transbordo
"""
import csv
import json
import math
import os
import sys

import requests

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
CARPETA_OSM = "osm"
CARPETA_DATOS = "datos"

# Relación de OSM de cada línea y estación por la que empieza, según el enunciado
LINEAS = {
    "L1": {"osm_id": 7890221, "nombre": "1", "recorrido": "Talleres - Exposición",
           "color": "F2A900", "primera": "Talleres"},
    "L2": {"osm_id": 7890220, "nombre": "2", "recorrido": "Sendero - General I. Zaragoza",
           "color": "4CAF50", "primera": "Sendero"},
    "L3": {"osm_id": 12380644, "nombre": "3", "recorrido": "General I. Zaragoza - Hospital Metropolitano",
           "color": "E8461E", "primera": "General I. Zaragoza"},
}

# Nombres de OSM que difieren del plano del enunciado
RENOMBRAR = {
    "Arena Monterrey": "Parque Fundidora",
    "Félix U. Gomez": "Félix U. Gómez",
    "Niños Heroes": "Niños Héroes",
    "Ruiz Cortinez": "Ruiz Cortines",
    "Moderna": "Colonia Moderna",
}

ESTACIONES_TRANSBORDO = ["Cuauhtémoc", "Félix U. Gómez", "General I. Zaragoza"]


def haversine(lat1, lon1, lat2, lon2):
    """Distancia en metros entre dos coordenadas geográficas."""
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def consulta_overpass(query):
    """Ejecuta una consulta en la API Overpass y devuelve los elementos."""
    for url in OVERPASS_URLS:
        try:
            respuesta = requests.post(url, data={"data": query}, timeout=120,
                                      headers={"User-Agent": "MetroMTY-practica-IA/1.0"})
            respuesta.raise_for_status()
            return respuesta.json()["elements"]
        except requests.RequestException as error:
            print(f"  {url} no disponible ({error}), probando el siguiente...")
    raise RuntimeError("Ningún servidor de Overpass respondió")


def datos_osm(nombre, query, descargar):
    """Devuelve los elementos guardados en osm/<nombre>, descargándolos si hace falta."""
    ruta = os.path.join(CARPETA_OSM, nombre)
    if descargar or not os.path.exists(ruta):
        print(f"Descargando {nombre} de OpenStreetMap...")
        elementos = consulta_overpass(query)
        os.makedirs(CARPETA_OSM, exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump({"elements": elementos}, f, ensure_ascii=False)
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)["elements"]


def unir_vias(vias):
    """
    Une los tramos (ways) de una relación de OSM en una única polilínea continua.
    Los tramos pueden venir desordenados y dibujados al revés, así que se encadenan
    por los nodos que comparten sus extremos.
    """
    tramos = [[(p["lat"], p["lon"]) for p in via] for via in vias]

    # Los extremos de la línea completa aparecen en un único tramo
    apariciones = {}
    for tramo in tramos:
        for punto in (tramo[0], tramo[-1]):
            apariciones[punto] = apariciones.get(punto, 0) + 1
    primero = next(t for t in tramos if apariciones[t[0]] == 1 or apariciones[t[-1]] == 1)
    tramos.remove(primero)
    puntos = primero if apariciones[primero[0]] == 1 else primero[::-1]

    while tramos:
        siguiente = next((t for t in tramos if puntos[-1] in (t[0], t[-1])), None)
        if siguiente is None:
            print(f"  Aviso: {len(tramos)} tramo(s) sin conectar ignorados")
            break
        tramos.remove(siguiente)
        puntos += (siguiente if siguiente[0] == puntos[-1] else siguiente[::-1])[1:]
    return puntos


def distancias_acumuladas(puntos):
    """Distancia recorrida (m) desde el inicio de la polilínea hasta cada punto."""
    acumulada = [0.0]
    for (lat1, lon1), (lat2, lon2) in zip(puntos, puntos[1:]):
        acumulada.append(acumulada[-1] + haversine(lat1, lon1, lat2, lon2))
    return acumulada


def proyectar(lat, lon, puntos, acumulada):
    """Distancia recorrida sobre la vía hasta el punto más cercano a una estación."""
    mejor = (float("inf"), 0.0)
    for i in range(len(puntos) - 1):
        (y1, x1), (y2, x2) = puntos[i], puntos[i + 1]
        dx, dy = x2 - x1, y2 - y1
        largo2 = dx * dx + dy * dy
        t = 0 if largo2 == 0 else max(0, min(1, ((lon - x1) * dx + (lat - y1) * dy) / largo2))
        py, px = y1 + t * dy, x1 + t * dx
        d = haversine(lat, lon, py, px)
        if d < mejor[0]:
            mejor = (d, acumulada[i] + t * (acumulada[i + 1] - acumulada[i]))
    return mejor[1]


def escribir_csv(nombre, cabecera, filas):
    with open(os.path.join(CARPETA_DATOS, nombre), "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        escritor.writerow(cabecera)
        escritor.writerows(filas)


def main():
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    ids = ",".join(str(l["osm_id"]) for l in LINEAS.values())
    descargar = "--descargar" in sys.argv

    relaciones = {r["id"]: r for r in datos_osm(
        "relaciones.json", f"[out:json][timeout:90];relation(id:{ids});out geom;", descargar)}
    nodos = {n["id"]: n for n in datos_osm(
        "estaciones.json", f'[out:json][timeout:90];relation(id:{ids});node(r:"stop");out body;', descargar)}

    filas_lineas, filas_estaciones, filas_trazados = [], [], []
    andenes = {}

    for id_linea, linea in LINEAS.items():
        relacion = relaciones[linea["osm_id"]]

        # Estaciones en orden de recorrido
        estaciones = []
        for miembro in relacion["members"]:
            if miembro["type"] == "node" and miembro["role"] == "stop":
                nodo = nodos[miembro["ref"]]
                nombre = nodo["tags"]["name"]
                estaciones.append({"nombre": RENOMBRAR.get(nombre, nombre),
                                   "lat": nodo["lat"], "lon": nodo["lon"]})
        if estaciones[0]["nombre"] != linea["primera"]:
            estaciones.reverse()

        # Trazado de la vía, orientado igual que las estaciones
        trazado = unir_vias([m["geometry"] for m in relacion["members"] if m["type"] == "way"])
        if haversine(*trazado[0], estaciones[0]["lat"], estaciones[0]["lon"]) > \
           haversine(*trazado[-1], estaciones[0]["lat"], estaciones[0]["lon"]):
            trazado.reverse()
        acumulada = distancias_acumuladas(trazado)

        # Recortar la vía sobrante más allá de las cabeceras (cocheras, vías de maniobra)
        inicio = proyectar(estaciones[0]["lat"], estaciones[0]["lon"], trazado, acumulada)
        fin = proyectar(estaciones[-1]["lat"], estaciones[-1]["lon"], trazado, acumulada)
        trazado = ([(estaciones[0]["lat"], estaciones[0]["lon"])]
                   + [p for p, d in zip(trazado, acumulada) if inicio < d < fin]
                   + [(estaciones[-1]["lat"], estaciones[-1]["lon"])])
        acumulada = distancias_acumuladas(trazado)

        filas_lineas.append([id_linea, linea["nombre"], linea["recorrido"], linea["color"]])
        for j, (lat, lon) in enumerate(trazado):
            filas_trazados.append([id_linea, j + 1, round(lat, 7), round(lon, 7)])
        for i, est in enumerate(estaciones):
            id_anden = f"{id_linea}_{i + 1:02d}"
            metros = proyectar(est["lat"], est["lon"], trazado, acumulada)
            filas_estaciones.append([id_anden, est["nombre"], id_linea, i + 1,
                                     round(est["lat"], 7), round(est["lon"], 7), round(metros / 1000, 3)])
            andenes.setdefault(est["nombre"], []).append(id_anden)

        print(f"Línea {linea['nombre']}: {len(estaciones)} estaciones, {acumulada[-1] / 1000:.1f} km de vía")

    filas_transbordos = [[nombre, *andenes[nombre]] for nombre in ESTACIONES_TRANSBORDO]

    escribir_csv("lineas.csv", ["linea", "nombre", "recorrido", "color"], filas_lineas)
    escribir_csv("estaciones.csv", ["anden", "estacion", "linea", "orden", "lat", "lon", "km_en_linea"],
                 filas_estaciones)
    escribir_csv("trazados.csv", ["linea", "orden", "lat", "lon"], filas_trazados)
    escribir_csv("transbordos.csv", ["estacion", "anden_a", "anden_b"], filas_transbordos)

    print(f"Datos generados en {CARPETA_DATOS}/: {len(filas_estaciones)} andenes, "
          f"{len(filas_transbordos)} transbordos")


if __name__ == "__main__":
    main()
