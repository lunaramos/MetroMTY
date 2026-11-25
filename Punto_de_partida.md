# MetroMTY: punto de partida

Red de Metrorrey representada en un grafo y dibujada en un mapa, con búsqueda A\* del trayecto óptimo según la hora de salida.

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

Para buscar una ruta desde la terminal: `python busqueda.py Sendero "Hospital Metropolitano" 08:00 [penalización]`.

Ejemplo para la demo: `http://localhost:8000/?origen=Central&destino=Colonia%20Obrera&hora=08:00&penalizacion=10`. Sin penalización, la ruta hace 2 transbordos y llega a las 08:19. Con 10 minutos de penalización, hace 1 transbordo y llega a las 08:26.

## Qué incluye

| Archivo | Qué hace |
|---|---|
| `backend/osm/` | Respuestas originales de OpenStreetMap (estaciones y vías) |
| `backend/generar_datos.py` | Convierte esas respuestas en los CSV de `backend/datos/` |
| `backend/red.py` | Carga los CSV y construye el grafo: un nodo por andén, con aristas de vía (con los trenes que pasan) y de transbordo (con los minutos a pie) |
| `backend/datos/horarios.csv` | Horario de cada tren, estación por estación (aportado por Pabloba24) |
| `backend/datos/tiempos_transbordo.csv` | Minutos para cambiar de andén en cada estación de transbordo |
| `backend/busqueda.py` | Búsqueda A\*: g(n), h(n), lista abierta, lista cerrada y direccionadores |
| `backend/comprobar_red.py` | Compara la red con el plano del enunciado, transcrito a mano, y comprueba que el grafo es conexo. Comprueba también que la heurística es consistente y que A\* da el mismo coste que Dijkstra en todos los pares de estaciones |
| `backend/api.py` | Sirve la red, la búsqueda (`/ruta`) y la interfaz |
| `frontend/` | Plano esquemático propio en SVG (`plano.js` tiene la posición de cada estación), buscador con hora de salida y penalización por transbordo, ruta resaltada en el plano, itinerario como línea temporal y traza de A\* |

## Cómo es la búsqueda

- **Estado:** (andén, transbordos hechos). Una estación de transbordo tiene un andén por línea.
- **g(n):** los minutos reales desde la salida (espera al próximo tren según el horario, viaje y transbordo a pie), más la penalización elegida por cada transbordo. La penalización cambia qué ruta es la óptima, pero no la hora real de llegada.
- **h(n):** la distancia en línea recta hasta la estación de destino, dividida entre la velocidad del tramo más rápido de la red (54,3 km/h). Es admisible y consistente.
- El número de transbordos forma parte del estado porque, con penalización, llegar antes con más transbordos no siempre es mejor que llegar después con menos.
- En las pruebas, A\* expande 20,3 estados de media frente a los 27,3 de Dijkstra, con el mismo resultado.

## Qué falta

1. **Datos con fuente.** Los horarios y los tiempos de transbordo no tienen fuente: todos los tramos duran 1 o 2 minutos, y pasa un tren cada 10 o 15 minutos de 05:00 a 23:55. Hay que sustituirlos por datos de Metrorrey o justificarlos como suposición en el apartado 7.
2. **Día de la semana.** El horario es el mismo todos los días. La versión anterior distinguía entre laborable y fin de semana.
3. **Otros factores opcionales del enunciado:** accesibilidad, clima, etc.
4. **Interfaz.** Decidir con Jose si se presenta esta web o su aplicación PySide6. `busqueda.py` solo usa Python estándar y se puede llamar desde cualquiera de las dos.
5. **Repositorio o enlace de descarga** para la memoria.
6. **Declarar el uso de IA (apartado 8).** La búsqueda A\*, la API y la interfaz se han hecho con Claude Code. Hay que declararlo, y todo el grupo debe entender el código para responder las preguntas del profesor.

| Fecha (2026) | Entrega |
|---|---|
| 2 de diciembre | Memoria en PDF (apartados 1 a 8) con enlace al código |
| 9 de diciembre | Archivo de la presentación, sin diseño e implementación ni código fuente |
| 10 a 22 de diciembre | Presentación por Zoom, menos de 15 minutos, con demo en directo e intervención de todos |

## Fuentes de los datos (para apartado 7)

Estaciones y trazado: © colaboradores de OpenStreetMap, licencia ODbL, consultados con la API Overpass (relaciones 7890221, 7890220 y 12380644). Los nombres que no coincidían se ajustaron al plano del enunciado; por ejemplo, "Arena Monterrey" pasa a "Parque Fundidora".

El plano del enunciado escribe "Lerdo de Tejeda", pero OpenStreetMap usa "Lerdo de Tejada". En esta aplicación se usa "Lerdo de Tejada".

