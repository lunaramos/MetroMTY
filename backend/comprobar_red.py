"""
Comprueba que los datos coinciden con el enunciado y con su plano.

Las listas de abajo están transcritas a mano del plano de la práctica, de forma
independiente de OpenStreetMap, para detectar errores en los datos generados.

Uso:
    python comprobar_red.py
"""
from busqueda import buscar_ruta, distancia_metros, velocidad_maxima
from red import cargar_red, hora_a_minutos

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

TRANSBORDOS = {
    "Cuauhtémoc": {"L1", "L2"},
    "Félix U. Gómez": {"L1", "L3"},
    "General I. Zaragoza": {"L2", "L3"},
}


def alcanzables(grafo, inicio):
    visitados = {inicio}
    pendientes = [inicio]
    while pendientes:
        for arista in grafo[pendientes.pop()]:
            if arista["destino"] not in visitados:
                visitados.add(arista["destino"])
                pendientes.append(arista["destino"])
    return visitados


def main():
    red = cargar_red()
    andenes, estaciones, grafo = red["andenes"], red["estaciones"], red["grafo"]

    for linea, esperadas in PLANO.items():
        filas = sorted((a for a in andenes.values() if a["linea"] == linea), key=lambda a: a["orden"])
        reales = [a["estacion"] for a in filas]
        assert reales == esperadas, f"{linea}: {reales} != {esperadas}"
        assert all(a["km_en_linea"] < b["km_en_linea"] for a, b in zip(filas, filas[1:])), \
            f"{linea}: los km no crecen de forma continua"
        print(f"OK {linea}: {len(reales)} estaciones, de {reales[0]} a {reales[-1]}")

    compartidas = {nombre: {andenes[a]["linea"] for a in lista}
                   for nombre, lista in estaciones.items() if len(lista) > 1}
    assert compartidas == TRANSBORDOS, f"Transbordos: {compartidas}"
    print(f"OK transbordos: {', '.join(TRANSBORDOS)}")

    for origen, aristas in grafo.items():
        for arista in aristas:
            assert any(v["destino"] == origen and v["tipo"] == arista["tipo"]
                       for v in grafo[arista["destino"]]), f"Arista sin vuelta: {origen}"

    assert alcanzables(grafo, next(iter(grafo))) == set(grafo), "La red no es conexa"
    print(f"OK grafo: {len(grafo)} andenes conexos, {len(estaciones)} estaciones")

    for origen, aristas in grafo.items():
        for arista in aristas:
            if arista["tipo"] == "via":
                assert arista["trenes"], f"Tramo sin trenes: {origen} -> {arista['destino']}"
                assert all(s < l for s, l in arista["trenes"]), f"Tren que no avanza: {origen}"
    print("OK horarios: todos los tramos tienen trenes")

    # La heurística es consistente si nunca baja más de lo que cuesta cruzar una arista.
    # En las de vía se cumple por construcción; en los transbordos hay que comprobarlo,
    # porque los dos andenes de una misma estación tienen coordenadas algo distintas.
    velocidad = velocidad_maxima(red)
    for origen, aristas in grafo.items():
        for arista in aristas:
            if arista["tipo"] == "transbordo":
                minimo = distancia_metros(andenes[origen], andenes[arista["destino"]]) / velocidad
                assert minimo <= arista["minutos"], f"Heurística no consistente en {origen}"
    print(f"OK heurística: velocidad máxima {velocidad * 60 / 1000:.1f} km/h")

    # A* debe dar el mismo coste que Dijkstra (h = 0) en todos los casos, con y sin
    # penalización por transbordo
    nombres = sorted(estaciones)
    casos = expandidos_a = expandidos_d = 0
    for hora in ("04:30", "08:00", "14:42", "23:30", "23:59"):
        minuto = hora_a_minutos(hora)
        for o in nombres:
            for d in nombres:
                if o == d:
                    continue
                rapida = None
                for penalizacion in (0, 5, 15):
                    a = buscar_ruta(red, o, d, minuto, penalizacion)
                    b = buscar_ruta(red, o, d, minuto, penalizacion, usar_heuristica=False)
                    assert (a and a["coste"]) == (b and b["coste"]), f"{o} -> {d} a las {hora}"
                    if not a:
                        break
                    casos += 1
                    expandidos_a += a["nodos_expandidos"]
                    expandidos_d += b["nodos_expandidos"]
                    n = sum(t["tipo"] == "transbordo" for t in a["tramos"])
                    if penalizacion == 0:
                        rapida = (a["llegada"], n)
                    else:
                        # Con penalización no se llega antes que por la ruta más rápida, y el
                        # coste no supera al de seguir la ruta más rápida pagando sus transbordos
                        assert a["llegada"] >= rapida[0], f"{o} -> {d}: llega antes con penalización"
                        assert a["coste"] <= rapida[0] - minuto + penalizacion * rapida[1], \
                            f"{o} -> {d}: penalización mal aplicada"
    print(f"OK A*: mismo coste que Dijkstra en {casos} búsquedas; expande {expandidos_a / casos:.1f} "
          f"estados de media frente a {expandidos_d / casos:.1f}")

if __name__ == "__main__":
    main()
