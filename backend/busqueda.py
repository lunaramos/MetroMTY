"""
Búsqueda A* del trayecto óptimo entre dos estaciones, a partir de una hora de salida.

Un estado es un par (andén, transbordos hechos). Su coste g(n) son los minutos reales desde la
salida (espera en el andén, viaje en tren y transbordos a pie) más una penalización opcional
por cada transbordo, que el usuario elige para evitar cambios de línea aunque tarde algo más.
Con penalización 0, el óptimo es simplemente el trayecto más rápido.

La heurística h(n) es la distancia en línea recta hasta la estación de destino dividida
entre la velocidad más alta de cualquier tramo de la red. Es admisible porque ningún tren
recorre la vía más deprisa que esa velocidad, la vía nunca es más corta que la línea recta y
las esperas y penalizaciones solo suman. También es consistente, así que cada estado se
expande como mucho una vez.

Para un mismo número de transbordos, la red es FIFO (salir más tarde de un andén nunca hace
llegar antes al siguiente), por lo que basta con quedarse con la llegada más temprana a cada
estado. Por eso el número de transbordos forma parte del estado: con penalización, llegar
antes con más transbordos no siempre es mejor que llegar después con menos.
"""
import heapq
import math

from red import minutos_a_hora, proximo_tren


def distancia_metros(a, b):
    """Distancia haversine entre dos andenes"""
    radio = 6371000
    lat1, lat2 = math.radians(a["lat"]), math.radians(b["lat"])
    dlat, dlon = lat2 - lat1, math.radians(b["lon"] - a["lon"])
    x = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * radio * math.asin(math.sqrt(x))


def velocidad_maxima(red):
    """Metros por minuto del tramo más rápido según los horarios"""
    return max(arista["metros"] / (llegada - salida)
               for aristas in red["grafo"].values()
               for arista in aristas if arista["tipo"] == "via"
               for salida, llegada in arista["trenes"])


def heuristica(red, anden, destinos, velocidad):
    """Minutos mínimos para llegar a la estación de destino desde un andén"""
    return min(distancia_metros(red["andenes"][anden], red["andenes"][d]) for d in destinos) / velocidad


MAXIMO_TRANSBORDOS = 3  # la red solo tiene 3 estaciones de transbordo


def buscar_ruta(red, estacion_origen, estacion_destino, minuto_inicio, penalizacion=0,
                usar_heuristica=True):
    """
    penalizacion: minutos de coste extra por transbordo (no cambian la hora real de llegada).
    Con usar_heuristica=False, h(n) = 0 y la búsqueda equivale a Dijkstra.

    Devuelve un diccionario con la hora de llegada, el coste, el itinerario por tramos y la
    traza de la búsqueda, o None si ese día ya no hay trenes para completar el trayecto.
    """
    origenes = red["estaciones"][estacion_origen]
    destinos = set(red["estaciones"][estacion_destino])
    if "velocidad_maxima" not in red:
        red["velocidad_maxima"] = velocidad_maxima(red)
    velocidad = red["velocidad_maxima"]
    valores_h = {anden: heuristica(red, anden, destinos, velocidad) if usar_heuristica else 0
                 for anden in red["andenes"]}

    # Cada estado es (andén, transbordos). Lista abierta: (f, g, minuto, estado)
    llegada = {}        # estado -> mejor minuto de llegada conocido
    direccionador = {}  # estado -> (estado previo, arista usada, minuto de salida, minuto de llegada)
    cerrados = set()
    abiertos = []
    for anden in origenes:
        estado = (anden, 0)
        llegada[estado] = minuto_inicio
        heapq.heappush(abiertos, (valores_h[anden], 0, minuto_inicio, estado))

    traza = []
    while abiertos:
        f, g, minuto, estado = heapq.heappop(abiertos)
        if estado in cerrados:
            continue  # entrada obsoleta: el estado ya se expandió con un coste menor
        cerrados.add(estado)
        anden, transbordos = estado
        traza.append({"anden": anden, "transbordos": transbordos,
                      "g": round(g, 1), "h": round(f - g, 1), "f": round(f, 1)})

        if anden in destinos:
            return {
                "llegada": minuto,
                "coste": g,
                "tramos": reconstruir(red, direccionador, estado, minuto_inicio),
                "nodos_expandidos": len(cerrados),
                "nodos_generados": len(llegada),
                "traza": traza,
            }

        for arista in red["grafo"][anden]:
            if arista["tipo"] == "transbordo":
                if transbordos == MAXIMO_TRANSBORDOS:
                    continue
                salida, nueva = minuto, minuto + arista["minutos"]
                siguiente = (arista["destino"], transbordos + 1)
            else:
                tren = proximo_tren(arista, minuto)
                if tren is None:
                    continue
                salida, nueva = tren
                siguiente = (arista["destino"], transbordos)

            if siguiente not in cerrados and nueva < llegada.get(siguiente, math.inf):
                llegada[siguiente] = nueva
                direccionador[siguiente] = (estado, arista, salida, nueva)
                coste = nueva - minuto_inicio + penalizacion * siguiente[1]
                heapq.heappush(abiertos, (coste + valores_h[siguiente[0]], coste, nueva, siguiente))
    return None


def reconstruir(red, direccionador, final, minuto_inicio):
    """Agrupa los pasos de la ruta en tramos: un tramo por tren y uno por transbordo"""
    pasos = []
    estado = final
    while estado in direccionador:
        previo, arista, salida, llegada = direccionador[estado]
        pasos.append((previo[0], estado[0], arista, salida, llegada))
        estado = previo
    pasos.reverse()

    andenes, lineas = red["andenes"], red["lineas"]
    tramos = []
    for previo, anden, arista, salida, llegada in pasos:
        a, b = andenes[previo], andenes[anden]
        if arista["tipo"] == "transbordo":
            tramos.append({
                "tipo": "transbordo",
                "estacion": a["estacion"],
                "de_linea": lineas[a["linea"]]["nombre"],
                "a_linea": lineas[b["linea"]]["nombre"],
                "minutos": arista["minutos"],
            })
            continue

        ultimo = tramos[-1] if tramos else None
        if ultimo and ultimo["tipo"] == "tren" and ultimo["linea"] == lineas[a["linea"]]["nombre"] \
                and ultimo["minuto_llegada"] == salida:
            # Sigue en el mismo tren
            ultimo["paradas"].append(b["estacion"])
            ultimo["andenes"].append(anden)
            ultimo["minutos_paso"].append(llegada)
            ultimo["minuto_llegada"] = llegada
            continue

        misma_linea = [x for x in andenes.values() if x["linea"] == a["linea"]]
        terminal = (max if b["orden"] > a["orden"] else min)(misma_linea, key=lambda x: x["orden"])
        tramos.append({
            "tipo": "tren",
            "linea": lineas[a["linea"]]["nombre"],
            "color": "#" + lineas[a["linea"]]["color"],
            "direccion": terminal["estacion"],
            "paradas": [a["estacion"], b["estacion"]],
            "andenes": [previo, anden],
            "minutos_paso": [salida, llegada],
            "minuto_salida": salida,
            "minuto_llegada": llegada,
        })

    # Espera en el andén antes de cada tren
    reloj = minuto_inicio
    for tramo in tramos:
        if tramo["tipo"] == "tren":
            tramo["espera"] = tramo["minuto_salida"] - reloj
            reloj = tramo["minuto_llegada"]
        else:
            reloj += tramo["minutos"]

    for tramo in tramos:
        if tramo["tipo"] == "tren":
            tramo["salida"] = minutos_a_hora(tramo["minuto_salida"])
            tramo["llegada"] = minutos_a_hora(tramo["minuto_llegada"])
            tramo["horas_paso"] = [minutos_a_hora(m) for m in tramo.pop("minutos_paso")]
    return tramos


if __name__ == "__main__":
    import sys
    from red import cargar_red, hora_a_minutos

    # Uso: python busqueda.py ORIGEN DESTINO HH:MM [PENALIZACION]
    origen, destino, hora = (sys.argv[1:4] if len(sys.argv) >= 4
                             else ("Unidad Modelo", "Hospital Metropolitano", "08:00"))
    penalizacion = int(sys.argv[4]) if len(sys.argv) >= 5 else 0
    red = cargar_red()
    resultado = buscar_ruta(red, origen, destino, hora_a_minutos(hora), penalizacion)
    if resultado is None:
        print(f"No hay servicio a las {hora} para ir de {origen} a {destino}.")
        sys.exit(1)
    print(f"{origen} -> {destino}, saliendo a las {hora}")
    for tramo in resultado["tramos"]:
        if tramo["tipo"] == "tren":
            if tramo["espera"]:
                print(f"  Espera {tramo['espera']} min")
            print(f"  Línea {tramo['linea']} dirección {tramo['direccion']}: {tramo['paradas'][0]} "
                  f"{tramo['salida']} -> {tramo['paradas'][-1]} {tramo['llegada']} "
                  f"({len(tramo['paradas']) - 1} paradas)")
        else:
            print(f"  Transbordo en {tramo['estacion']} a la línea {tramo['a_linea']} ({tramo['minutos']} min)")
    print(f"Llegada: {minutos_a_hora(resultado['llegada'])} "
          f"({resultado['llegada'] - hora_a_minutos(hora)} min). "
          f"Nodos expandidos: {resultado['nodos_expandidos']}")
