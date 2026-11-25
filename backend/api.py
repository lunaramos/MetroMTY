"""
Servidor web de MetroMTY: expone la red de Metrorrey y sirve la interfaz.
"""
import os

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles

from busqueda import buscar_ruta
from red import cargar_red, hora_a_minutos, minutos_a_hora

app = FastAPI(title="MetroMTY")
red = cargar_red()


@app.get("/estaciones")
def obtener_estaciones():
    """Estaciones con las líneas que pasan por cada una"""
    resultado = []
    for nombre in sorted(red["estaciones"]):
        lineas = sorted(red["lineas"][red["andenes"][a]["linea"]]["nombre"] for a in red["estaciones"][nombre])
        resultado.append({"nombre": nombre, "lineas": lineas})
    return {"estaciones": resultado}


@app.get("/lineas")
def obtener_lineas():
    """Líneas de la red, con su recorrido, color y estaciones en orden"""
    resultado = []
    for linea in red["lineas"].values():
        andenes = sorted((a for a in red["andenes"].values() if a["linea"] == linea["linea"]),
                         key=lambda a: a["orden"])
        resultado.append({**linea, "estaciones": [a["estacion"] for a in andenes]})
    return {"lineas": resultado}


@app.get("/mapa")
def obtener_mapa():
    """Mapa completo de la red en formato GeoJSON"""
    features = []

    for id_linea, puntos in red["trazados"].items():
        linea = red["lineas"][id_linea]
        features.append({
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": [[lon, lat] for lat, lon in puntos]},
            "properties": {"nombre": linea["nombre"], "recorrido": linea["recorrido"], "color": "#" + linea["color"]},
        })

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


@app.get("/ruta")
def obtener_ruta(origen: str, destino: str, hora: str, penalizacion: int = Query(0, ge=0, le=30)):
    """
    Trayecto óptimo de origen a destino saliendo a la hora indicada (HH:MM).
    penalizacion: minutos de coste extra por transbordo, para preferir menos cambios de línea.
    """
    for nombre in (origen, destino):
        if nombre not in red["estaciones"]:
            raise HTTPException(404, f"No existe la estación {nombre}")
    if origen == destino:
        raise HTTPException(400, "El origen y el destino deben ser estaciones diferentes")
    try:
        minuto = hora_a_minutos(hora)
    except ValueError:
        raise HTTPException(400, "La hora debe tener el formato HH:MM")

    resultado = buscar_ruta(red, origen, destino, minuto, penalizacion)
    if resultado is None:
        raise HTTPException(404, f"A las {hora} ya no quedan trenes para completar ese trayecto")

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
        "penalizacion": penalizacion,
        "coste": round(resultado["coste"], 1),
        "tramos": resultado["tramos"],
        "traza": [{
            **paso,
            "estacion": red["andenes"][paso["anden"]]["estacion"],
            "linea": red["lineas"][red["andenes"][paso["anden"]]["linea"]]["nombre"],
        } for paso in resultado["traza"]],
        "nodos_expandidos": resultado["nodos_expandidos"],
        "nodos_generados": resultado["nodos_generados"],
    }


app.mount("/", StaticFiles(directory=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend"),
                           html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    print("Interfaz disponible en: http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
