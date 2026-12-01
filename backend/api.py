# Archivo api
# Grupo 204:
# Alicia Guerrero Rodríguez,
# Nadia Roldán Valtueña,
# Jose Luis Aguilera Hurtado,
# Pablo Buisán Asensio,
# Santiago García de Soria Herranz,
# Luna Ramos Mendoza

# Servidor web de la aplicación (con FastAPI)
# Da al navegador los datos de la red y la ruta calculada con A*, y sirve los archivos del frontend
# Para ejecutarlo: python api.py y abrir http://localhost:8000

import os

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from busqueda import buscar_ruta
from red import cargar_red, hora_a_minutos, minutos_a_hora

# La red se carga una sola vez al arrancar el servidor
app = FastAPI(title="MetroMTY")
red = cargar_red()


# GET /estaciones
# Devuelve todas las estaciones ordenadas por nombre, con las líneas que pasan por cada una
# Se usa para rellenar los desplegables de origen y destino
@app.get("/estaciones")
def obtener_estaciones():
    resultado = []
    for nombre in sorted(red["estaciones"]):
        lineas = sorted(red["lineas"][red["andenes"][a]["linea"]]["nombre"] for a in red["estaciones"][nombre])
        resultado.append({"nombre": nombre, "lineas": lineas})
    return {"estaciones": resultado}


# GET /lineas
# Devuelve las líneas con su recorrido, su color y sus estaciones en orden
# Se usa para dibujar el plano y la leyenda
@app.get("/lineas")
def obtener_lineas():
    resultado = []
    for linea in red["lineas"].values():
        andenes = sorted((a for a in red["andenes"].values() if a["linea"] == linea["linea"]),
                         key=lambda a: a["orden"])
        resultado.append({**linea, "estaciones": [a["estacion"] for a in andenes]})
    return {"lineas": resultado}


# GET /mapa
# Devuelve la red completa en formato GeoJSON: la vía de cada línea y un punto por estación
# (el frontend actual no lo usa, pero sirve para ver la red sobre un mapa real)
@app.get("/mapa")
def obtener_mapa():
    features = []

    # Bucle 1: una línea (LineString) por cada línea de metro, con los puntos de su vía
    for id_linea, puntos in red["trazados"].items():
        linea = red["lineas"][id_linea]
        features.append({
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": [[lon, lat] for lat, lon in puntos]},
            "properties": {"nombre": linea["nombre"], "recorrido": linea["recorrido"], "color": "#" + linea["color"]},
        })

    # Bucle 2: un punto (Point) por cada estación; las de transbordo solo una vez
    for nombre, lista in red["estaciones"].items():
        primero = red["andenes"][lista[0]]
        lineas = [red["lineas"][red["andenes"][a]["linea"]] for a in lista]
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [primero["lon"], primero["lat"]]},
            "properties": {
                "nombre": nombre,
                "es_transbordo": len(lista) > 1,
                "lineas": [l["nombre"] for l in lineas],
                "color": "#" + lineas[0]["color"],
            },
        })

    return {"type": "FeatureCollection", "features": features}


# GET /ruta?origen=...&destino=...&hora=HH:MM
# Calcula con A* el trayecto más rápido de origen a destino saliendo a esa hora
# Devuelve la hora de llegada, los tramos del viaje y la traza de la búsqueda
# Errores: 404 si una estación no existe o ya no quedan trenes, 400 si los datos no son válidos
@app.get("/ruta")
def obtener_ruta(origen: str, destino: str, hora: str):
    # Comprobamos que los datos que llegan son correctos
    for nombre in (origen, destino):
        if nombre not in red["estaciones"]:
            raise HTTPException(404, f"No existe la estación {nombre}")
    if origen == destino:
        raise HTTPException(400, "El origen y el destino deben ser estaciones diferentes")
    try:
        minuto = hora_a_minutos(hora)
    except ValueError:
        raise HTTPException(400, "La hora debe tener el formato HH:MM")

    resultado = buscar_ruta(red, origen, destino, minuto)
    if resultado is None:
        raise HTTPException(404, f"A las {hora} ya no quedan trenes para completar ese trayecto")

    # Quitamos de los tramos los datos internos que el frontend no necesita
    for tramo in resultado["tramos"]:
        if tramo["tipo"] == "tren":
            del tramo["andenes"], tramo["minuto_salida"], tramo["minuto_llegada"]

    return {
        "origen": origen,
        "destino": destino,
        "hora_salida": hora,
        "hora_llegada": minutos_a_hora(resultado["llegada"]),
        "duracion_minutos": resultado["llegada"] - minuto,
        "transbordos": sum(t["tipo"] == "transbordo" for t in resultado["tramos"]),
        "tramos": resultado["tramos"],
        # en la traza añadimos el nombre de la estación y la línea de cada andén expandido
        "traza": [{
            **paso,
            "estacion": red["andenes"][paso["anden"]]["estacion"],
            "linea": red["lineas"][red["andenes"][paso["anden"]]["linea"]]["nombre"],
        } for paso in resultado["traza"]],
        "nodos_expandidos": resultado["nodos_expandidos"],
        "nodos_generados": resultado["nodos_generados"],
    }


# Sirve la carpeta frontend/ (index.html, app.js, ...) en la dirección raíz
app.mount("/", StaticFiles(directory=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend"),
                           html=True), name="static")

# Arranca el servidor en el puerto 8000
if __name__ == "__main__":
    import uvicorn
    print("Interfaz disponible en: http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
