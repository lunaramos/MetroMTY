# MetroMTY: punto de partida

Red de Metrorrey representada en un grafo y dibujada en un mapa. **Todavía no calcula rutas.**

Esta base está generada con ayuda de la IA. Su uso hay que declararlo en el apartado 8 de la memoria.

## Convención de idioma

Funciones, variables, comentarios, commits e interfaz van en español. Solo queda en inglés lo que pertenece al lenguaje o a las librerías, y términos técnicos habituales como A\*, `heap` o `GeoJSON`.

## Cómo ejecutarla

Requiere Python 3.12 o superior. Dentro de `backend/`:

```bash
python3 -m venv ~/.venvs/metromty-base
~/.venvs/metromty-base/bin/pip install "fastapi[standard]" requests
~/.venvs/metromty-base/bin/python comprobar_red.py
~/.venvs/metromty-base/bin/python api.py
```

Después se abre `http://localhost:8000`.

## Qué incluye

| Archivo | Qué hace |
|---|---|
| `backend/osm/` | Respuestas originales de OpenStreetMap (estaciones y vías) |
| `backend/generar_datos.py` | Convierte esas respuestas en los CSV de `backend/datos/` |
| `backend/red.py` | Carga los CSV y construye el grafo: un nodo por andén, con aristas de vía y de transbordo |
| `backend/comprobar_red.py` | Compara la red con el plano del enunciado, transcrito a mano, y comprueba que el grafo es conexo |
| `backend/api.py` | Sirve la red y la interfaz |
| `frontend/` | Mapa con líneas y estaciones, y selección de origen y destino desde los desplegables o el mapa. Todavía no busca rutas |

Las aristas de vía solo tienen la distancia en metros. Las de transbordo no tienen ningún dato. **Ninguna tiene aún un coste.**

## Qué falta

1. Decidir qué factores tendrá en cuenta el trayecto óptimo (el enunciado propone transbordos, dificultad, clima, hora y día, entre otros).
2. Buscar y citar los datos necesarios para ello, como tiempos, frecuencias u horarios.
3. Definir y calcular g(n) y h(n), y programar A\*.
4. Conectar la búsqueda con la interfaz: botón, itinerario y ruta en el mapa.
5. Cuidar la estética, que el enunciado pide expresamente; esta interfaz es muy básica.
6. Crear un repositorio o enlace de descarga para la memoria.

| Fecha (2026) | Entrega |
|---|---|
| 2 de diciembre | Memoria en PDF (apartados 1 a 8) con enlace al código |
| 9 de diciembre | Archivo de la presentación, sin diseño e implementación ni código fuente |
| 10 a 22 de diciembre | Presentación por Zoom, menos de 15 minutos, con demo en directo e intervención de todos |

## Fuentes de los datos (para apartado 7)

Estaciones y trazado: © colaboradores de OpenStreetMap, licencia ODbL, consultados con la API Overpass (relaciones 7890221, 7890220 y 12380644). Los nombres que no coincidían se ajustaron al plano del enunciado; por ejemplo, "Arena Monterrey" pasa a "Parque Fundidora".

El plano del enunciado escribe "Lerdo de Tejeda", pero OpenStreetMap usa "Lerdo de Tejada". En esta aplicación se usa "Lerdo de Tejada".

