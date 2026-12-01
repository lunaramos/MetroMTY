# Archivo generar_datos
# Grupo 204:
# Alicia Guerrero Rodríguez,
# Nadia Roldán Valtueña,
# Jose Luis Aguilera Hurtado,
# Pablo Buisán Asensio,
# Santiago García de Soria Herranz,
# Luna Ramos Mendoza

# Generación de los datos de la red (líneas 1, 2 y 3) a partir de OpenStreetMap
# Para ejecutarlo:
#   python generar_datos.py               usa las respuestas de OpenStreetMap guardadas en osm/
#   python generar_datos.py --descargar   las vuelve a descargar de la API Overpass
# Crea en la carpeta datos/:
#   lineas.csv       cada línea con su identificador, nombre, recorrido y color
#   estaciones.csv   un andén por línea, en orden, con coordenadas y km sobre la vía
#   trazados.csv     puntos de la vía real de cada línea (para dibujar el mapa)
#   transbordos.csv  los dos andenes de cada estación de transbordo

import csv
import json
import math
import os
import sys

import requests

# Servidores de la API Overpass (si uno no responde se prueba el siguiente)
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
# Carpetas donde se guardan las respuestas de OpenStreetMap y los CSV
CARPETA_OSM = "osm"
CARPETA_DATOS = "datos"

# Para cada línea: su relación en OpenStreetMap, sus datos y la estación por la que empieza según el enunciado
LINEAS = {
    "L1": {"osm_id": 7890221, "nombre": "1", "recorrido": "Talleres - Exposición",
           "color": "F2A900", "primera": "Talleres"},
    "L2": {"osm_id": 7890220, "nombre": "2", "recorrido": "Sendero - General I. Zaragoza",
           "color": "4CAF50", "primera": "Sendero"},
    "L3": {"osm_id": 12380644, "nombre": "3", "recorrido": "General I. Zaragoza - Hospital Metropolitano",
           "color": "E8461E", "primera": "General I. Zaragoza"},
}

# Nombres de OpenStreetMap que no coinciden con el plano del enunciado y cómo los cambiamos
RENOMBRAR = {
    "Arena Monterrey": "Parque Fundidora",
    "Félix U. Gomez": "Félix U. Gómez",
    "Niños Heroes": "Niños Héroes",
    "Ruiz Cortinez": "Ruiz Cortines",
    "Moderna": "Colonia Moderna",
}

# Estaciones donde se puede cambiar de línea
ESTACIONES_TRANSBORDO = ["Cuauhtémoc", "Félix U. Gómez", "General I. Zaragoza"]


# Funcion que calcula la distancia en metros entre dos coordenadas (latitud, longitud)
# Usamos la fórmula de haversine porque la Tierra es una esfera
def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# Funcion que manda una consulta a la API Overpass y devuelve los elementos de la respuesta
# Argumentos entrada: query (consulta en el lenguaje de Overpass)
# Si un servidor falla, prueba con el siguiente de OVERPASS_URLS
def consulta_overpass(query):
    for url in OVERPASS_URLS:
        try:
            respuesta = requests.post(url, data={"data": query}, timeout=120,
                                      headers={"User-Agent": "MetroMTY-practica-IA/1.0"})
            respuesta.raise_for_status()
            return respuesta.json()["elements"]
        except requests.RequestException as error:
            print(f"  {url} no disponible ({error}), probando el siguiente...")
    raise RuntimeError("Ningún servidor de Overpass respondió")


# Funcion que devuelve los elementos guardados en osm/<nombre>
# Si no existe el archivo, o si descargar es True, primero los descarga y los guarda
# Argumentos entrada: nombre (archivo), query (consulta de Overpass), descargar (True/False)
def datos_osm(nombre, query, descargar):
    ruta = os.path.join(CARPETA_OSM, nombre)
    if descargar or not os.path.exists(ruta):
        print(f"Descargando {nombre} de OpenStreetMap...")
        elementos = consulta_overpass(query)
        os.makedirs(CARPETA_OSM, exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump({"elements": elementos}, f, ensure_ascii=False)
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)["elements"]


# Funcion que une los tramos de vía de una línea en una sola lista de puntos seguida
# En OpenStreetMap los tramos pueden venir desordenados o al revés, así que los vamos
# encadenando por los puntos que comparten en sus extremos
# Argumentos entrada: vias (lista de tramos, cada uno es una lista de puntos con lat y lon)
# Devuelve lista de puntos (lat, lon) de un extremo de la línea al otro
def unir_vias(vias):
    tramos = [[(p["lat"], p["lon"]) for p in via] for via in vias]

    # Bucle 1: buscamos un extremo de la línea, que es un punto que solo aparece en un tramo
    apariciones = {}
    for tramo in tramos:
        for punto in (tramo[0], tramo[-1]):
            apariciones[punto] = apariciones.get(punto, 0) + 1
    primero = next(t for t in tramos if apariciones[t[0]] == 1 or apariciones[t[-1]] == 1)
    tramos.remove(primero)
    puntos = primero if apariciones[primero[0]] == 1 else primero[::-1]

    # Bucle 2: vamos añadiendo el tramo que empieza o acaba donde termina lo que llevamos
    while tramos:
        siguiente = next((t for t in tramos if puntos[-1] in (t[0], t[-1])), None)
        if siguiente is None:
            print(f"  Aviso: {len(tramos)} tramo(s) sin conectar ignorados")
            break
        tramos.remove(siguiente)
        puntos += (siguiente if siguiente[0] == puntos[-1] else siguiente[::-1])[1:]
    return puntos


# Funcion que devuelve, para cada punto de la vía, los metros recorridos desde el principio
def distancias_acumuladas(puntos):
    acumulada = [0.0]
    for (lat1, lon1), (lat2, lon2) in zip(puntos, puntos[1:]):
        acumulada.append(acumulada[-1] + haversine(lat1, lon1, lat2, lon2))
    return acumulada


# Funcion que calcula en qué metro de la vía está una estación
# Busca el punto de la vía más cercano a la estación y devuelve los metros recorridos hasta él
# Argumentos entrada: lat, lon (de la estación), puntos (de la vía), acumulada (de distancias_acumuladas)
def proyectar(lat, lon, puntos, acumulada):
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


# Funcion que escribe un CSV en la carpeta datos/ con su cabecera y sus filas
def escribir_csv(nombre, cabecera, filas):
    with open(os.path.join(CARPETA_DATOS, nombre), "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        escritor.writerow(cabecera)
        escritor.writerows(filas)


# Funcion principal: descarga o lee los datos de OpenStreetMap y crea los CSV
def main():
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    ids = ",".join(str(l["osm_id"]) for l in LINEAS.values())
    descargar = "--descargar" in sys.argv

    # Leemos las 3 líneas (con su vía) y sus paradas
    relaciones = {r["id"]: r for r in datos_osm(
        "relaciones.json", f"[out:json][timeout:90];relation(id:{ids});out geom;", descargar)}
    nodos = {n["id"]: n for n in datos_osm(
        "estaciones.json", f'[out:json][timeout:90];relation(id:{ids});node(r:"stop");out body;', descargar)}

    filas_lineas, filas_estaciones, filas_trazados = [], [], []
    andenes = {}

    # Bucle principal: una vuelta por cada línea
    for id_linea, linea in LINEAS.items():
        relacion = relaciones[linea["osm_id"]]

        # Paso 1: sacamos las estaciones en orden y les damos la vuelta si no empiezan por la cabecera del enunciado
        estaciones = []
        for miembro in relacion["members"]:
            if miembro["type"] == "node" and miembro["role"] == "stop":
                nodo = nodos[miembro["ref"]]
                nombre = nodo["tags"]["name"]
                estaciones.append({"nombre": RENOMBRAR.get(nombre, nombre),
                                   "lat": nodo["lat"], "lon": nodo["lon"]})
        if estaciones[0]["nombre"] != linea["primera"]:
            estaciones.reverse()

        # Paso 2: unimos la vía y la ponemos en el mismo sentido que las estaciones
        trazado = unir_vias([m["geometry"] for m in relacion["members"] if m["type"] == "way"])
        if haversine(*trazado[0], estaciones[0]["lat"], estaciones[0]["lon"]) > \
           haversine(*trazado[-1], estaciones[0]["lat"], estaciones[0]["lon"]):
            trazado.reverse()
        acumulada = distancias_acumuladas(trazado)

        # Paso 3: quitamos la vía que sobra más allá de las cabeceras (cocheras, vías de maniobra)
        inicio = proyectar(estaciones[0]["lat"], estaciones[0]["lon"], trazado, acumulada)
        fin = proyectar(estaciones[-1]["lat"], estaciones[-1]["lon"], trazado, acumulada)
        trazado = ([(estaciones[0]["lat"], estaciones[0]["lon"])]
                   + [p for p, d in zip(trazado, acumulada) if inicio < d < fin]
                   + [(estaciones[-1]["lat"], estaciones[-1]["lon"])])
        acumulada = distancias_acumuladas(trazado)

        # Paso 4: guardamos las filas de los CSV; cada estación es un andén con su km sobre la vía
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

    # Para cada estación de transbordo guardamos sus dos andenes
    filas_transbordos = [[nombre, *andenes[nombre]] for nombre in ESTACIONES_TRANSBORDO]

    # Escribimos los 4 archivos
    escribir_csv("lineas.csv", ["linea", "nombre", "recorrido", "color"], filas_lineas)
    escribir_csv("estaciones.csv", ["anden", "estacion", "linea", "orden", "lat", "lon", "km_en_linea"],
                 filas_estaciones)
    escribir_csv("trazados.csv", ["linea", "orden", "lat", "lon"], filas_trazados)
    escribir_csv("transbordos.csv", ["estacion", "anden_a", "anden_b"], filas_transbordos)

    print(f"Datos generados en {CARPETA_DATOS}/: {len(filas_estaciones)} andenes, "
          f"{len(filas_transbordos)} transbordos")


if __name__ == "__main__":
    main()
