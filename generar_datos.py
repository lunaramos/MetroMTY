# Archivo generar_datos
# Grupo 204:
# Alicia Guerrero Rodríguez,
# Nadia Roldán Valtueña,
# Jose Luis Aguilera Hurtado,
# Pablo Buisán Asensio,
# Santiago García de Soria Herranz,
# Luna Ramos Mendoza

# Genera los datos de las líneas 1, 2 y 3 red de Metrorrey utilizando los datos de OpenStreetMap.

# Ejecución:
#     python generar_datos.py               # usa los datos de OpenStreetMap guardadas en osm/
#     python generar_datos.py --descargar   # vuelve a descargarlo de la API Overpass

# Archivos generados en la carpeta datos/:
#     lineas.csv       Líneas: identificador, nombre, recorrido y color
#     estaciones.csv   Estaciones de cada línea, ordenadas, con coordenadas y distancia
#     trazados.csv     Coordenadas de los recorridos
#     transbordos.csv  Conexiones entre andenes para transbordos

import csv
import json
import math
import os
import sys
import requests

# Varias urls por si alguna falla
URLS = ["https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://overpass.private.coffee/api/interpreter"]

# Datos de cada línea
LINEAS = {"L1": {"osm_id": 7890221, "nombre": "1", "recorrido": "Talleres - Exposición",
            "color": "F2A900", "primera": "Talleres"},
          "L2": {"osm_id": 7890220, "nombre": "2", "recorrido": "Sendero - General I. Zaragoza",
            "color": "4CAF50", "primera": "Sendero"},
          "L3": {"osm_id": 12380644, "nombre": "3", "recorrido": "General I. Zaragoza - Hospital Metropolitano",
            "color": "E8461E", "primera": "General I. Zaragoza"}}

# Nombres de OSM que son distintos que las de la imagen
RENOMBRAR = {"Arena Monterrey": "Parque Fundidora",
             "Félix U. Gomez": "Félix U. Gómez",
             "Niños Heroes": "Niños Héroes",
             "Ruiz Cortinez": "Ruiz Cortines",
             "Moderna": "Colonia Moderna"}

# Estaciones que pertenecen a dos líneas
ESTACIONES_TRANSBORDO = ["Cuauhtémoc", "Félix U. Gómez", "General I. Zaragoza"]

# Transformar las coordenadas de dos puntos para obtener la distancia real entre ellos en metros
def dist_real(lat1, lon1, lat2, lon2):
    # Radio de La Tierra
    R = 6371000

    fi1 = math.radians(lat1)
    fi2 = math.radians(lat2)
    dfi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    
    a = (math.sin(dfi / 2) ** 2) + (math.cos(fi1) * math.cos(fi2) * (math.sin(dlambda / 2) ** 2))
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

# Consulta las urls hasta que una responda correctamente y devuelve los elementos
def conectar_url(query):
    for url in URLS:
        try:
            respuesta = requests.post(url, data={"data": query}, timeout=120, headers={"User-Agent": "MetroMTY-practica-IA/1.0"})
            respuesta.raise_for_status()
            return respuesta.json()["elements"]
        except requests.RequestException as error:
            print(f"  {url} no disponible ({error}), probando el siguiente")
    raise RuntimeError("Ningún servidor de Overpass respondió")

# Devuelve los elementos guardados en osm/nombre
# Si hace falta los descarga primero
def datos_osm(nombre, query, descargar):
    ruta = os.path.join("osm", nombre)
    if descargar or not os.path.exists(ruta):
        print(f"Descargando {nombre} de OpenStreetMap")
        elementos = conectar_url(query)
        os.makedirs("osm", exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump({"elements": elementos}, f, ensure_ascii=False)
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)["elements"]

# Une los tramos (estación a estación) en una única línea.
# Como los tramos pueden venir desordenados o al revés, se ordenan 
# encadenándolos por los nodos en los que coinciden sus extremos.
def crear_via(vias):

    tramos = [[(p["lat"], p["lon"]) for p in via] for via in vias]

    # Los extremos de la línea completa aparecen una única vez, 
    # pero los intermedios aparecerán más veces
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

# Va generando las distancias edsde el origen hasta cada una de las estaciones 
# de la lista puntos que devolvería la función anterior
def distancias_acumuladas(puntos):
    acumulada = [0.0]

    # zip junta en una lista por pares la lista puntos y la lista puntos + 1 (sin contar el primero)
    # para representar los tramos
    for (lat1, lon1), (lat2, lon2) in zip(puntos, puntos[1:]):
        acumulada.append(acumulada[-1] + dist_real(lat1, lon1, lat2, lon2))
    return acumulada

# Sirve para saber qué punto de la vía está más cerca de la estación pasada por coordenadas
def min_estacion(lat, lon, puntos, acumulada):
    mejor = (float("inf"), 0.0)
    for i in range(len(puntos) - 1):
        (y1, x1)= puntos[i]
        (y2, x2) = puntos[i + 1]
        dx = x2 - x1
        dy = y2 - y1
        largo2 = (dx ** 2) + (dy ** 2)
        t = 0 if largo2 == 0 else max(0, min(1, ((lon - x1) * dx + (lat - y1) * dy) / largo2))
        py, px = y1 + t * dy, x1 + t * dx
        d = dist_real(lat, lon, py, px)
        if d < mejor[0]:
            mejor = (d, acumulada[i] + (t * (acumulada[i + 1] - acumulada[i])))
    return mejor[1]


def escribir_csv(nombre, cabecera, filas):
    with open(os.path.join("datos", nombre), "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        escritor.writerow(cabecera)
        escritor.writerows(filas)

# Funcion principal: descarga o lee los datos de OpenStreetMap y crea los CSV
def main():
    os.makedirs("datos", exist_ok=True)
    ids = ",".join(str(l["osm_id"]) for l in LINEAS.values())
    descargar = "--descargar" in sys.argv

    relaciones = {r["id"]: r for r in datos_osm("relaciones.json", 
                    f"[out:json][timeout:90];relation(id:{ids});out geom;", descargar)}
    nodos = {n["id"]: n for n in datos_osm("estaciones.json", 
                f'[out:json][timeout:90];relation(id:{ids});node(r:"stop");out body;', descargar)}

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
        trazado = crear_via([m["geometry"] for m in relacion["members"] if m["type"] == "way"])
        if dist_real(*trazado[0], estaciones[0]["lat"], estaciones[0]["lon"]) > \
           dist_real(*trazado[-1], estaciones[0]["lat"], estaciones[0]["lon"]):
            trazado.reverse()
        acumulada = distancias_acumuladas(trazado)

        # Recortar la vía sobrante más allá de las cabeceras (cocheras, vías de maniobra)
        inicio = min_estacion(estaciones[0]["lat"], estaciones[0]["lon"], trazado, acumulada)
        fin = min_estacion(estaciones[-1]["lat"], estaciones[-1]["lon"], trazado, acumulada)
        trazado = ([(estaciones[0]["lat"], estaciones[0]["lon"])]
                   + [p for p, d in zip(trazado, acumulada) if inicio < d < fin]
                   + [(estaciones[-1]["lat"], estaciones[-1]["lon"])])
        acumulada = distancias_acumuladas(trazado)

        filas_lineas.append([id_linea, linea["nombre"], linea["recorrido"], linea["color"]])
        for j, (lat, lon) in enumerate(trazado):
            filas_trazados.append([id_linea, j + 1, round(lat, 7), round(lon, 7)])
        for i, est in enumerate(estaciones):
            id_anden = f"{id_linea}_{i + 1:02d}"
            metros = min_estacion(est["lat"], est["lon"], trazado, acumulada)
            filas_estaciones.append([id_anden, est["nombre"], id_linea, i + 1,
                                     round(est["lat"], 7), round(est["lon"], 7), round(metros / 1000, 3)])
            andenes.setdefault(est["nombre"], []).append(id_anden)

        print(f"Línea {linea['nombre']}: {len(estaciones)} estaciones, {acumulada[-1] / 1000:.1f} km de vía")

    filas_transbordos = [[nombre, *andenes[nombre]] for nombre in ESTACIONES_TRANSBORDO]

    # Escribe los datos en sus correspondientes csvs
    escribir_csv("lineas.csv", ["linea", "nombre", "recorrido", "color"], filas_lineas)
    escribir_csv("estaciones.csv", ["anden", "estacion", "linea", "orden", "lat", "lon", "km_en_linea"], filas_estaciones)
    escribir_csv("trazados.csv", ["linea", "orden", "lat", "lon"], filas_trazados)
    escribir_csv("transbordos.csv", ["estacion", "anden_a", "anden_b"], filas_transbordos)

    print(f"Datos generados en datos/: {len(filas_estaciones)} andenes, "
          f"{len(filas_transbordos)} transbordos")


if __name__ == "__main__":
    main()
