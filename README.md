# MetroMTY

Planificador de rutas para las líneas 1, 2 y 3 del metro de Monterrey (Metrorrey). Eliges una estación de origen, una de destino y una hora de salida, y la aplicación busca con A\* el trayecto más rápido según los horarios de los trenes y lo muestra sobre un plano de la red.

Práctica de Inteligencia Artificial, grupo 204: Alicia Guerrero Rodríguez, Nadia Roldán Valtueña, Jose Luis Aguilera Hurtado, Pablo Buisán Asensio, Santiago García de Soria Herranz y Luna Ramos Mendoza.

## Cómo ejecutarla

Requiere Python 3.12 o superior. Dentro de la carpeta `backend/`:

```bash
python3 -m venv .venv
.venv/bin/pip install "fastapi[standard]" requests
.venv/bin/python api.py
```

Después se abre `http://localhost:8000` en el navegador.

Otros comandos, también dentro de `backend/`:

```bash
.venv/bin/python comprobar_red.py                                # comprueba los datos y el algoritmo
.venv/bin/python busqueda.py Central "Colonia Obrera" 08:00      # busca una ruta desde la terminal
```

## Estructura

| Carpeta o archivo | Contenido |
|---|---|
| `backend/red.py` | Construye el grafo: un nodo por andén, con aristas de vía y de transbordo |
| `backend/busqueda.py` | Algoritmo A\* |
| `backend/api.py` | Servidor web |
| `backend/comprobar_red.py` | Comprobaciones de los datos y del algoritmo |
| `backend/generar_datos.py` | Genera los datos de la red a partir de OpenStreetMap |
| `backend/datos/` | Estaciones, líneas, transbordos y horarios en CSV |
| `frontend/` | Interfaz web con el plano de la red |
| `docs/` | Documentación completa y resumen |

## Documentación

- [`docs/MetroMTY_Documentacion.docx`](docs/MetroMTY_Documentacion.docx): explicación completa, con los datos, el grafo, el algoritmo, la validación y las decisiones de diseño.
- [`docs/MetroMTY_Doc_resumen.docx`](docs/MetroMTY_Doc_resumen.docx): resumen del diseño del grafo, las decisiones de diseño y el origen de los datos.

## Fuentes de los datos

- **Estaciones y trazado:** © colaboradores de OpenStreetMap, datos bajo licencia ODbL, consultados mediante la API Overpass (relaciones [7890221](https://www.openstreetmap.org/relation/7890221), [7890220](https://www.openstreetmap.org/relation/7890220) y [12380644](https://www.openstreetmap.org/relation/12380644)). Los nombres que no coincidían se ajustaron al plano del enunciado; por ejemplo, "Arena Monterrey" pasa a "Parque Fundidora", y se usa "Lerdo de Tejada" en lugar de "Lerdo de Tejeda".
- **Horarios:** tablas de horarios por línea de [metromonterrey.com](https://metromonterrey.com/horario-metro-monterrey/), un sitio informativo independiente (no oficial de Metrorrey), que las presenta como una referencia orientativa de 2022.
- **Tiempos de transbordo:** estimados por el grupo.
