# Archivo red
# Grupo 204:
# Alicia Guerrero Rodríguez, 
# Nadia Roldán Valtueña, 
# Jose Luis Aguilera Hurtado, 
# Pablo Buisán Asensio, 
# Santiago García de Soria Herranz, 
# Luna Ramos Mendoza

# Construcción del grafo de la red de metros


import csv
import os

CARPETA_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")

def leer_csv(nombre):
    with open(os.path.join(CARPETA_DATOS, nombre), encoding="utf-8") as f:
        return list(csv.DictReader(f))

# funcion que pasa una hora "hh:mm" a minutos
# el recuento de minutos se reinicia a las 03:00    cambiamos hora???????
def hora_a_minutos(hora):
    horas = hora.split(":") 
    h = int(horas[0])
    m = int(horas[1])
    tiempo = h * 60 + m
    if h<3:
        tiempo = tiempo + 24*60
    return tiempo

# Funcion inversa a hora_a_minutos, pasa minutos a una hora concreta "hh:mm"    
# Se calcula el resto de dividir entre 1440 para ver si los misnutos que se pasan superan 1 día
def minutos_a_hora(minutos):
    mins = int(minutos) % (24*60)
    h = mins//60
    m = mins % 60
    tiempo = f"{h:02d}:{m:02d}"
    return tiempo


# Funcion que devuelve lista ordenada de trenes y sus horarios
# Lista devuelta: contiene tuplas (minuto_salida, minuto_llegada) ordenadas de la más temprana a la más tardía
# Argumento pasado andenes: diccionario/lista con todos los andenes de la red, obtenidos de la tabla estaciones.csv gracias a cargar_red()
# linea,direccion(estación_origen -> estación_destino),id_viaje,orden_estacion,estacion,hora_salida,minutos_siguiente_estacion
def cargar_horarios(andenes):

    # Recorre andenes para construir lista anden que contiene como clave (linea, estacion) y guarda como valor su id
    anden = {}
    for a in andenes.values():
        anden[(a["linea"], a["estacion"])] = a["anden"]

    # Bucle 1: Agrupa filas de tabla por cada tren
    # Lee las filas de horarios.csv, cada una es una parada de un tren concreto  
    # Agrupa los tramos de cada tren: para cada clave (linea, direccion, id tren) tendremos todos sus posibles tramos juntos
    tramos_tren = {}
    for tramo in leer_csv("horarios.csv"):
        clave = (tramo["linea"], tramo["direccion"], tramo["id_viaje"])
        tiempo = hora_a_minutos(tramo["hora_salida"])
        valores = (int(tramo["orden_estacion"]), anden[(tramo["linea"], tramo["estacion"])], tiempo)
        if clave not in tramos_tren:
            tramos_tren[clave] = []
        tramos_tren[clave].append(valores)

    # Bucle 2: Crear tramos de andenes consecutivos
    # Ordenamos tramos de cada tren segun el orden de estacion (numero de estacion del recorrido de la línea)
    # orden_estacion es le primer elemento de los valores de cada clave de tramos_tren
    tiempos = {}
    for tramo in tramos_tren.values():
        tramo.sort()

        # Recorremos todos los andenes y guardamos de dos en dos sus horas de salida y llegada
        # Guardamos clave(anden1, anden2) y valor(tiempo1, tiempo2)
        for i in range(len(tramo) -1):
            # cogemos id anden salida y su hora de salida
            anden_origen = tramo[i][1]
            tiempo_origen = tramo[i][2]
            anden_destino =  tramo[i+1][1]
            tiempo_destino = tramo[i+1][2]
            if (anden_origen, anden_destino) not in tiempos:
                tiempos[(anden_origen, anden_destino)] = []
                
            tiempos[(anden_origen, anden_destino)].append((tiempo_origen, tiempo_destino))

    # Bucle 3: Ordenamos tramos según horario
    # Ordenamos los tiempos según la hora de salida
    for t in tiempos.values():
        t.sort()

    return tiempos

# Argumentos entrada: arista(destino, tipo_via, distancia, trenes), minuto(hora a la que cliente está en andén en minutos)
def proximo_tren(arista, minuto):
    for t in arista["trenes"]:
        # como trenes está ordenado, el tren más proximo es el primero de la lista
        prox = t[0]
        if prox >= minuto:
            return t
    return None
        
# Devuelve lista/diccionario con toda la red formada por:
# lineas: (id_linea , [linea, nombre, recorrido, color] )
# andenes: (id_anden, [anden, estacion, linea, orden, lat, lon, km])
# estaciones: (nombre, andenes)
# puntos: (id_linea, [puntos(lat,lon)])
# grafo: (id_anden, [aristas salientes de anden])

def cargar_red():
    # lineas: guardamos cada linea de la tabla en una lista 
    lineas = {}
    for l in leer_csv("lineas.csv"):
        lineas[l["linea"]] = l

    # andenes, estaciones y andenes por cada linea:
    andenes = {}
    estaciones = {}
    andenes_linea = {}
    for e in leer_csv("estaciones.csv"):
        # rellenamos valores de cada anden
        e["orden"] = int(e["orden"])
        e["lat"] = float(e["lat"])
        e["lon"] = float(e["lon"])
        e["km_en_linea"] = float(e["km_en_linea"])
        # metemos anden en lista de andenes
        andenes[e["anden"]] = e

        if e["estacion"] not in estaciones:
            estaciones[e["estacion"]] = []
        estaciones[e["estacion"]].append(e["anden"])

        if e["linea"] not in andenes_linea:
            andenes_linea[e["linea"]] = []
        andenes_linea[e["linea"]].append(e)

    # puntos de cada linea para dibujar el mapa
    puntos = {}
    for p in leer_csv("trazados.csv"):
        if p["linea"] not in puntos:
            puntos[p["linea"]] = []
        puntos[p["linea"]].append((float(p["lat"]), float(p["lon"])))    

    # grafo: se crean primero los andenes sin ninguna que los conecte
    grafo = {}
    for anden in andenes:
        grafo[anden] = []

    horarios = cargar_horarios(andenes)

    # Aristas de vía: aristas entre andenes de estaciones consecutivas distintas (agrega arista para ambos sentidos)
    for f in andenes_linea.values():
        f.sort(key=ordenar_anden)

        for i in range(len(f)-1):
            origen = f[i]
            destino = f[i+1]
            # guardamos distancia en metros
            distancia = round(abs(destino["km_en_linea"] - origen["km_en_linea"])*1000)

            # Arista sentido origen -> destino
            grafo[origen["anden"]].append({"destino": destino["anden"], "tipo": "via", "metros" : distancia, 
                                      "trenes": horarios.get((origen["anden"], destino["anden"]), [])})
            # Arista sentido destino -> origen
            grafo[destino["anden"]].append({"destino": origen["anden"], "tipo": "via", "metros" : distancia, 
                                                  "trenes": horarios.get((destino["anden"], origen["anden"]), [])})

    # Aristas trasbordo: aristas entre andenes de una misma estacion (aristas para cambiar de linea de metro)
    # Guarda para cada estacion un tiempo de transbordo (tiempo que se tarda en ir de un anden a otro en la misma estacion)
    tiempo_transbordo= {}
    for f in leer_csv("tiempos_transbordo.csv"):
        tiempo_transbordo[f["estacion"]] = int(f["minutos"])

    for f in leer_csv("transbordos.csv"):
        origen = f["anden_a"]
        destino = f["anden_b"]
        t = tiempo_transbordo[f["estacion"]]
        # Transbordo sentido origen -> destino
        grafo[origen].append({"destino": destino, "tipo": "transbordo", "metros": None, "minutos": t})
        # Transbordo sentido destino -> origen
        grafo[destino].append({"destino": origen, "tipo": "transbordo", "metros": None, "minutos": t})

    return {
        "lineas": lineas,
        "andenes": andenes,
        "estaciones": estaciones,
        "trazados": puntos,
        "grafo": grafo,
    }

# funcion auxiliar para ordenar andenes de cada linea
def ordenar_anden(anden):
    return anden["orden"]
