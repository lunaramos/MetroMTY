"""
Comprueba que los datos coinciden con el enunciado y con su plano.

Las listas de abajo están transcritas a mano del plano de la práctica, de forma
independiente de OpenStreetMap, para detectar errores en los datos generados.

Uso:
    python comprobar_red.py
"""
from red import cargar_red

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


if __name__ == "__main__":
    main()
