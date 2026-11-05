"""
Servidor web de MetroMTY: expone la red de Metrorrey y sirve la interfaz.
"""
import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from red import cargar_red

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
    """Líneas de la red, con su recorrido y color"""
    return {"lineas": list(red["lineas"].values())}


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


app.mount("/", StaticFiles(directory=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend"),
                           html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    print("Interfaz disponible en: http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
