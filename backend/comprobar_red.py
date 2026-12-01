# Archivo comprobar_red
# Grupo 204:
# Alicia Guerrero Rodríguez,
# Nadia Roldán Valtueña,
# Jose Luis Aguilera Hurtado,
# Pablo Buisán Asensio,
# Santiago García de Soria Herranz,
# Luna Ramos Mendoza

# Comprobaciones de los datos de la red y del algoritmo A*
# Para ejecutarlo: python comprobar_red.py
# Si algo está mal, se para con un AssertionError que dice qué ha fallado

from busqueda import buscar_ruta, distancia_metros, velocidad_maxima
from red import cargar_red, hora_a_minutos

# Estaciones de cada línea en orden, copiadas a mano del plano del enunciado
# (sin mirar OpenStreetMap, para poder detectar errores en los datos descargados)
PLANO = {
    "L1": ["Talleres", "San Bernabé", "Unidad Modelo", "Aztlán", "Penitenciaría", "Alfonso Reyes",
           "Mitras", "Simón Bolívar", "Hospital", "Edison", "Central", "Cuauhtémoc", "Del Golfo",
           "Félix U. Gómez", "Parque Fundidora", "Y Griega", "Eloy Cavazos", "Lerdo de Tejada",
           "Exposición"],
    "L2": ["Sendero", "Santiago Tapia", "San Nicolás", "Anáhuac", "Universidad", "Niños Héroes",
           "Regina", "General Anaya", "Cuauhtémoc", "Alameda", "Fundadores", "Padre Mier", 
           "General I. Zaragoza"],
    "L3": ["General I. Zaragoza", "Santa Lucía", "Colonia Obrera", "Félix U. Gómez", "Metalúrgicos",
           "Colonia Moderna", "Ruiz Cortines", "Los Ángeles", "Hospital Metropolitano"],
}

# Estaciones de transbordo que salen en el plano y las líneas que se cruzan en cada una
TRANSBORDOS = {
    "Cuauhtémoc": {"L1", "L2"},
    "Félix U. Gómez": {"L1", "L3"},
    "General I. Zaragoza": {"L2", "L3"},
}


# Funcion que devuelve todos los andenes a los que se puede llegar desde uno (recorrido en profundidad)
# La usamos para comprobar que el grafo es conexo
# Argumentos entrada: grafo (de cargar_red()), inicio (id del andén desde el que empezamos)
def alcanzables(grafo, inicio):
    visitados = {inicio}
    pendientes = [inicio]
    while pendientes:
        for arista in grafo[pendientes.pop()]:
            if arista["destino"] not in visitados:
                visitados.add(arista["destino"])
                pendientes.append(arista["destino"])
    return visitados


# Funcion principal: hace todas las comprobaciones en orden y escribe OK en cada una
def main():
    red = cargar_red()
    andenes, estaciones, grafo = red["andenes"], red["estaciones"], red["grafo"]

    # Comprobación 1: las estaciones de cada línea son las del plano, en el mismo orden,
    # y los km sobre la vía van aumentando
    for linea, esperadas in PLANO.items():
        filas = sorted((a for a in andenes.values() if a["linea"] == linea), key=lambda a: a["orden"])
        reales = [a["estacion"] for a in filas]
        assert reales == esperadas, f"{linea}: {reales} != {esperadas}"
        assert all(a["km_en_linea"] < b["km_en_linea"] for a, b in zip(filas, filas[1:])), \
            f"{linea}: los km no crecen de forma continua"
        print(f"OK {linea}: {len(reales)} estaciones, de {reales[0]} a {reales[-1]}")

    # Comprobación 2: las estaciones de transbordo son exactamente las del plano
    compartidas = {nombre: {andenes[a]["linea"] for a in lista}
                   for nombre, lista in estaciones.items() if len(lista) > 1}
    assert compartidas == TRANSBORDOS, f"Transbordos: {compartidas}"
    print(f"OK transbordos: {', '.join(TRANSBORDOS)}")

    # Comprobación 3: toda arista tiene su vuelta y desde cualquier andén se llega a todos (grafo conexo)
    for origen, aristas in grafo.items():
        for arista in aristas:
            assert any(v["destino"] == origen and v["tipo"] == arista["tipo"]
                       for v in grafo[arista["destino"]]), f"Arista sin vuelta: {origen}"

    assert alcanzables(grafo, next(iter(grafo))) == set(grafo), "La red no es conexa"
    print(f"OK grafo: {len(grafo)} andenes conexos, {len(estaciones)} estaciones")

    # Comprobación 4: todos los tramos de vía tienen trenes y ningún tren llega antes de salir
    for origen, aristas in grafo.items():
        for arista in aristas:
            if arista["tipo"] == "via":
                assert arista["trenes"], f"Tramo sin trenes: {origen} -> {arista['destino']}"
                assert all(s < l for s, l in arista["trenes"]), f"Tren que no avanza: {origen}"
    print("OK horarios: todos los tramos tienen trenes")

    # Comprobación 5: la heurística es consistente (al cruzar una arista, h no baja más de lo que cuesta la arista)
    # En las aristas de vía se cumple siempre por cómo calculamos la velocidad máxima
    # En los transbordos hay que comprobarlo, porque los dos andenes de una estación tienen coordenadas algo distintas
    velocidad = velocidad_maxima(red)
    for origen, aristas in grafo.items():
        for arista in aristas:
            if arista["tipo"] == "transbordo":
                minimo = distancia_metros(andenes[origen], andenes[arista["destino"]]) / velocidad
                assert minimo <= arista["minutos"], f"Heurística no consistente en {origen}"
    print(f"OK heurística: velocidad máxima {velocidad * 60 / 1000:.1f} km/h")

    # Comprobación 6: A* tiene que dar la misma hora de llegada que Dijkstra (A* con h = 0, que siempre es óptimo)
    # Probamos todos los pares de estaciones a varias horas y contamos cuántos nodos expande cada uno
    nombres = sorted(estaciones)
    casos = expandidos_a = expandidos_d = 0
    for hora in ("04:30", "08:00", "14:42", "23:30", "23:59"):
        minuto = hora_a_minutos(hora)
        for o in nombres:
            for d in nombres:
                if o == d:
                    continue
                a = buscar_ruta(red, o, d, minuto)
                b = buscar_ruta(red, o, d, minuto, usar_heuristica=False)
                assert (a and a["llegada"]) == (b and b["llegada"]), f"{o} -> {d} a las {hora}"
                if a:
                    casos += 1
                    expandidos_a += a["nodos_expandidos"]
                    expandidos_d += b["nodos_expandidos"]
    print(f"OK A*: misma llegada que Dijkstra en {casos} búsquedas; expande {expandidos_a / casos:.1f} "
          f"andenes de media frente a {expandidos_d / casos:.1f}")


if __name__ == "__main__":
    main()
