# Archivo plano_transcrito
# Grupo 204:
# Alicia Guerrero Rodríguez,
# Nadia Roldán Valtueña,
# Jose Luis Aguilera Hurtado,
# Pablo Buisán Asensio,
# Santiago García de Soria Herranz,
# Luna Ramos Mendoza

# Transcripción a mano del plano de la práctica para comprobar los datos de OpenStreetMap
# Cómo se hace:
#   1. Con el plano delante, sin mirar comprobar_red.py ni los CSV, se escribe cada estación
#      en su posición, en el orden de cada línea
#   2. Se usan los nombres completos: "Col." es "Colonia" y "Gral." es "General"
#      La estación de transbordo L2-L3 se escribe "General I. Zaragoza"
#   3. Se ejecuta: python plano_transcrito.py
#   4. Si alguna posición no coincide, se mira en el plano dónde está el error

from red import cargar_red

# Estaciones de cada línea en el orden del plano (el número es la posición)
PLANO = {
    # Línea 1 (amarillo): de Talleres a Exposición
    "L1": [
        "Talleres",  # 1
        "San Bernabé",  # 2
        "Unidad Modelo",  # 3
        "Aztlán",  # 4
        "Penitenciaría",  # 5
        "Alfonso Reyes",  # 6
        "Mitras",  # 7
        "Simón Bolívar",  # 8
        "Hospital",  # 9
        "Edison",  # 10
        "Central",  # 11
        "Cuauhtémoc",  # 12
        "Del Golfo",  # 13
        "Félix U. Gómez",  # 14
        "Parque Fundidora",  # 15
        "Y Griega",  # 16
        "Eloy Cavazos",  # 17
        "Lerdo de Tejada",  # 18
        "Exposición",  # 19
    ],
    # Línea 2 (verde): de Sendero a General I. Zaragoza
    "L2": [
        "Sendero",  # 1
        "Santiago Tapia",  # 2
        "San Nicolás",  # 3
        "Anáhuac",  # 4
        "Universidad",  # 5
        "Niños Héroes",  # 6
        "Regina",  # 7
        "General Anaya",  # 8
        "Cuauhtémoc",  # 9
        "Alameda",  # 10
        "Fundadores",  # 11
        "Padre Mier",  # 12
        "General I. Zaragoza",  # 13
    ],
    # Línea 3 (rojo): de General I. Zaragoza a Hospital Metropolitano
    "L3": [
        "General I. Zaragoza",  # 1
        "Santa Lucía",  # 2
        "Colonia Obrera",  # 3
        "Félix U. Gómez",  # 4
        "Metalúrgicos",  # 5
        "Colonia Moderna",  # 6
        "Ruiz Cortines",  # 7
        "Los Ángeles",  # 8
        "Hospital Metropolitano",  # 9
    ],
}


# Funcion principal: compara la transcripción con los datos de estaciones.csv
# Devuelve 0 si todo coincide y 1 si hay diferencias o faltan estaciones
def main():
    # Comprobamos primero que no quede ninguna estación sin escribir
    pendientes = sum(nombre.strip() == "" for lista in PLANO.values() for nombre in lista)
    if pendientes:
        print(f"Faltan {pendientes} de {sum(len(l) for l in PLANO.values())} estaciones por transcribir")
        return 1

    # Comparamos posición por posición cada línea con los datos
    andenes = cargar_red()["andenes"]
    errores = 0
    for linea, transcritas in PLANO.items():
        datos = sorted((a for a in andenes.values() if a["linea"] == linea), key=lambda a: a["orden"])
        for posicion, (transcrita, anden) in enumerate(zip(transcritas, datos), start=1):
            if transcrita != anden["estacion"]:
                errores += 1
                print(f"{linea}, posición {posicion}: plano '{transcrita}', datos '{anden['estacion']}'")

    if errores:
        print(f"{errores} diferencias con los datos")
        return 1
    print("OK: la transcripción coincide con los datos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
