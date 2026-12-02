# Archivo busqueda
# Grupo 204:
# Alicia Guerrero Rodríguez,
# Nadia Roldán Valtueña,
# Jose Luis Aguilera Hurtado,
# Pablo Buisán Asensio,
# Santiago García de Soria Herranz,
# Luna Ramos Mendoza

# Búsqueda con el algoritmo del A* del trayecto óptimo entre dos estaciones, a partir de una hora de salida.
# Un estado es una dupla andén, transbordos hechos. Su coste (g(n)) se refiere a los minutos desde la
# salida (espera en el andén, viaje en tren y transbordos a pie) más una penalización opcional
# por cada transbordo, que el usuario puede elegir para evitar transbordos.
# La heurística (h(n)) es la distancia recta hasta la estación de destino entre la velocidad más alta de cualquier tramo. 
# Lo hacemos así porque se consideran los tramos siempre rectos.
# Para un mismo número de transbordos, la red es FIFO (salir más tarde de un andén nunca hace
# llegar antes al siguiente), por lo que basta con quedarse con la llegada más temprana a cada
# estado. Por eso el número de transbordos forma parte del estado: con penalización, llegar
# antes con más transbordos no siempre es mejor que llegar después con menos.

import heapq
import math
from red import minutos_a_hora, proximo_tren
from generar_datos import dist_real

# distancia real entre dos puntos (con latitud y longitud) con la fórmula de Haversine
def distancia_metros(a, b):
    return dist_real(a["lat"], a["lon"], b["lat"], b["lon"])

# Funcion que devuelve la velocidad en metros por minuto del tramo más rápido de toda la red.
# La usamos en la heurística: así h nunca puede ser mayor que el tiempo real
def velocidad_maxima(red):
    return max(arista["metros"] / (llegada - salida)
                for aristas in red["grafo"].values()
                    for arista in aristas if arista["tipo"] == "via"
                        for salida, llegada in arista["trenes"])

# Funcion heurística h(n): minutos mínimos que faltan para llegar al destino desde un andén.
# Si la estación de destino tiene varios andenes (es de transbordo), cogemos el más cercano
# Recibe por parámetros la red, el andén (id del andén actual), los destinos (andenes de la estación destino)
# y la velocidad (velocidad máxima de la red en metros por minuto)
def heuristica(red, anden, destinos, velocidad):
    return min(distancia_metros(red["andenes"][anden], red["andenes"][d]) for d in destinos) / velocidad

# Función principal que emplea el  algoritmo A*
# Recibe como parámetros la red proveniente de cargar_red, la estacion de origen, la estacion de destino, , minuto_inicio y
# usar_heuristica. Si esta última es false, h = 0 y el algoritmo es Dijkstra (lo usamos para comprobar)
# Devuelve un diccionario con la hora de llegada, los tramos del viaje y los nodos que se han ido expandiendo
# Devuelve None si a esa hora ya no quedan trenes para hacer el trayecto
def buscar_ruta(red, estacion_origen, estacion_destino, minuto_inicio, *, usar_heuristica=True):
    origenes = red["estaciones"][estacion_origen]
    destinos = set(red["estaciones"][estacion_destino])

    # La velocidad máxima se calcula la primera vez y ya se guarda en la red
    if "velocidad_maxima" not in red:
        red["velocidad_maxima"] = velocidad_maxima(red)
    velocidad = red["velocidad_maxima"]

    # Calculamos h de todos los andenes al principio para evitar repetirlo
    valores_h = {anden: heuristica(red, anden, destinos, velocidad) if usar_heuristica else 0
                 for anden in red["andenes"]}

    # llegada: el mejor tiempo que hemos encontrado hasta el momento para llegar a cada uno de los andenes
    # direccionador: guarda de qué andén venimos, por qué arista y sus tiempos para cada andénp
    # cerrados: lista de los andenes ya expandidos
    # abiertos: lista de los andenes descubiertos pero no expandidos
    llegada = {}
    direccionador = {}
    cerrados = set()
    abiertos = []

    # Paso 1: metemos en abiertos los andenes de la estación de origen (si es de transbordo son varios)
    for anden in origenes:
        llegada[anden] = minuto_inicio
        heapq.heappush(abiertos, (valores_h[anden], minuto_inicio, anden))

    traza = []
    while abiertos:
        # Paso 2: sacamos el andén con menor f
        f, minuto, anden = heapq.heappop(abiertos)
        # si ya estaba en cerrados es una entrada antigua (se metió antes con un f peor), la saltamos
        if anden in cerrados:
            continue
        cerrados.add(anden)
        g = minuto - minuto_inicio
        traza.append({"anden": anden, "g": g, "h": round(valores_h[anden], 1), "f": round(f, 1)})

        # Paso 3: si es un andén de la estación destino, hemos terminado
        if anden in destinos:
            return {
                "llegada": minuto,
                "tramos": reconstruir(red, direccionador, anden, minuto_inicio),
                "nodos_expandidos": len(cerrados),
                "nodos_generados": len(llegada),
                "traza": traza,
            }

        # Paso 4: generamos los sucesores, uno por cada arista que sale del andén
        for arista in red["grafo"][anden]:
            if arista["tipo"] == "transbordo":
                # transbordo: llegamos al otro andén después de andar los minutos del transbordo
                salida, nueva = minuto, minuto + arista["minutos"]
            else:
                # vía: cogemos el próximo tren que sale a partir de ahora (incluye la espera)
                tren = proximo_tren(arista, minuto)
                if tren is None:
                    continue  # ya no hay más trenes en este tramo
                salida, nueva = tren

            # Si llegamos antes que la mejor vez conocida, actualizamos su direccionador y lo metemos en abiertos
            destino = arista["destino"]
            if destino not in cerrados and nueva < llegada.get(destino, math.inf):
                llegada[destino] = nueva
                direccionador[destino] = (anden, arista, salida, nueva)
                f_destino = (nueva - minuto_inicio) + valores_h[destino]
                heapq.heappush(abiertos, (f_destino, nueva, destino))

    # Paso 5: si abiertos se queda vacía, no hay forma de llegar
    return None

# La función reconstruye el camino desde el destino hsta el origen siguiendo los direccionadores y
# junta los pasos en tramos. Es un tramo por cada tren que se coge y uno por cada transbordo.
# La función recibe como parámetros la red, el direccionador proveniente de buscar_ruta, el final (andén al que hemos llegado) y minuto_inicio
# Devuelve la lista de los tramos con las paradas, las horas y la espera antes de cada tren
def reconstruir(red, direccionador, final, minuto_inicio):
    # Bucle 1: vamos hacia atrás desde el destino y luego le damos la vuelta a la lista
    pasos = []
    anden = final
    while anden in direccionador:
        previo, arista, salida, llegada = direccionador[anden]
        pasos.append((previo, anden, arista, salida, llegada))
        anden = previo
    pasos.reverse()

    # Bucle 2: juntamos los pasos en tramos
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

        # Si el tren sale justo cuando llegó el anterior y es la misma línea, seguimos en el mismo tren
        ultimo = tramos[-1] if tramos else None
        if ultimo and ultimo["tipo"] == "tren" and ultimo["linea"] == lineas[a["linea"]]["nombre"] \
                and ultimo["minuto_llegada"] == salida:
            ultimo["paradas"].append(b["estacion"])
            ultimo["andenes"].append(anden)
            ultimo["minutos_paso"].append(llegada)
            ultimo["minuto_llegada"] = llegada
            continue

        # Si no, empieza un tramo nuevo; la dirección es la cabecera hacia la que va el tren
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

    # Bucle 3: calculamos cuánto se espera en el andén antes de cada tren
    reloj = minuto_inicio
    for tramo in tramos:
        if tramo["tipo"] == "tren":
            tramo["espera"] = tramo["minuto_salida"] - reloj
            reloj = tramo["minuto_llegada"]
        else:
            reloj += tramo["minutos"]

    # Bucle 4: pasamos los minutos a horas "hh:mm" para mostrarlas
    for tramo in tramos:
        if tramo["tipo"] == "tren":
            tramo["salida"] = minutos_a_hora(tramo["minuto_salida"])
            tramo["llegada"] = minutos_a_hora(tramo["minuto_llegada"])
            tramo["horas_paso"] = [minutos_a_hora(m) for m in tramo.pop("minutos_paso")]
    return tramos


# Para probar la búsqueda desde la terminal, sin arrancar el servidor:
# python busqueda.py ORIGEN DESTINO HH:MM
if __name__ == "__main__":
    import sys
    from red import cargar_red, hora_a_minutos

    origen, destino, hora = (sys.argv[1:4] if len(sys.argv) >= 4
                             else ("Unidad Modelo", "Hospital Metropolitano", "08:00"))
    red = cargar_red()
    resultado = buscar_ruta(red, origen, destino, hora_a_minutos(hora))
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