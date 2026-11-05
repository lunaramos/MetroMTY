let mapa;
const marcadoresEstaciones = {};  // nombre de estación -> marcador del mapa y su estilo base

document.addEventListener('DOMContentLoaded', async () => {
    mapa = L.map('mapa').setView([25.705, -100.315], 13);

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 19
    }).addTo(mapa);

    await Promise.all([cargarEstaciones(), cargarLineas(), cargarMapa()]);

    document.getElementById('estacion-origen').addEventListener('change', actualizarSeleccion);
    document.getElementById('estacion-destino').addEventListener('change', actualizarSeleccion);
    document.getElementById('boton-intercambiar').addEventListener('click', intercambiarEstaciones);
});

// Elegir una estación como origen o destino desde el mapa
function elegirEstacion(idDesplegable, nombre) {
    document.getElementById(idDesplegable).value = nombre;
    mapa.closePopup();
    actualizarSeleccion();
}

function intercambiarEstaciones() {
    const origen = document.getElementById('estacion-origen');
    const destino = document.getElementById('estacion-destino');
    [origen.value, destino.value] = [destino.value, origen.value];
    actualizarSeleccion();
}

// Resaltar el origen y el destino en el mapa y avisar si son la misma estación
function actualizarSeleccion() {
    const origen = document.getElementById('estacion-origen').value;
    const destino = document.getElementById('estacion-destino').value;

    Object.values(marcadoresEstaciones).forEach(({ marcador, estilo }) => marcador.setStyle(estilo));
    if (origen) {
        marcadoresEstaciones[origen].marcador.setStyle({ fillColor: '#0B2C6B', color: '#ffffff', radius: 10 });
    }
    if (destino) {
        marcadoresEstaciones[destino].marcador.setStyle({ fillColor: '#D7262E', color: '#ffffff', radius: 10 });
    }

    const mensaje = document.getElementById('mensaje-seleccion');
    mensaje.hidden = !(origen && origen === destino);
    mensaje.textContent = 'El origen y el destino deben ser estaciones diferentes.';
}

// Ventana de una estación con los botones para elegirla
function ventanaEstacion(propiedades) {
    const ventana = document.createElement('div');
    ventana.className = 'ventana-estacion';

    const titulo = document.createElement('strong');
    titulo.textContent = propiedades.nombre;
    const lineas = document.createElement('div');
    lineas.textContent = `Línea ${propiedades.lineas.join(' y ')}`;
    ventana.append(titulo, lineas);

    [['Salir de aquí', 'estacion-origen'], ['Ir aquí', 'estacion-destino']].forEach(([etiqueta, idDesplegable]) => {
        const boton = document.createElement('button');
        boton.textContent = etiqueta;
        boton.addEventListener('click', () => elegirEstacion(idDesplegable, propiedades.nombre));
        ventana.append(boton);
    });
    return ventana;
}

// Llenar los desplegables de origen y destino
async function cargarEstaciones() {
    const respuesta = await fetch('/estaciones');
    const datos = await respuesta.json();

    const opciones = datos.estaciones.map(estacion => {
        const lineas = estacion.lineas.map(linea => `L${linea}`).join(' · ');
        return `<option value="${estacion.nombre}">${estacion.nombre} (${lineas})</option>`;
    }).join('');

    document.getElementById('estacion-origen').innerHTML = '<option value="">Selecciona origen...</option>' + opciones;
    document.getElementById('estacion-destino').innerHTML = '<option value="">Selecciona destino...</option>' + opciones;
}

// Mostrar la leyenda de líneas
async function cargarLineas() {
    const respuesta = await fetch('/lineas');
    const datos = await respuesta.json();

    document.getElementById('leyenda').innerHTML = datos.lineas.map(linea => `
        <div class="leyenda-elemento">
            <span class="leyenda-color" style="background:#${linea.color}"></span>
            <span>Línea ${linea.nombre}: ${linea.recorrido}</span>
        </div>
    `).join('');
}

// Dibujar las líneas y, encima, las estaciones
async function cargarMapa() {
    const respuesta = await fetch('/mapa');
    const geojson = await respuesta.json();
    const limites = [];

    geojson.features.filter(elemento => elemento.geometry.type === 'LineString').forEach(elemento => {
        const coordenadas = elemento.geometry.coordinates.map(c => [c[1], c[0]]);
        coordenadas.forEach(c => limites.push(c));

        L.polyline(coordenadas, { color: elemento.properties.color, weight: 6 })
            .bindPopup(`<strong>Línea ${elemento.properties.nombre}</strong><br>${elemento.properties.recorrido}`)
            .addTo(mapa);
    });

    geojson.features.filter(elemento => elemento.geometry.type === 'Point').forEach(elemento => {
        const [lon, lat] = elemento.geometry.coordinates;
        const propiedades = elemento.properties;

        const estilo = {
            radius: propiedades.es_transbordo ? 8 : 5,
            fillColor: '#ffffff',
            fillOpacity: 1,
            color: propiedades.es_transbordo ? '#222222' : propiedades.color,
            weight: 3
        };

        const marcador = L.circleMarker([lat, lon], estilo)
            .bindTooltip(propiedades.nombre)
            .bindPopup(ventanaEstacion(propiedades))
            .addTo(mapa);
        marcadoresEstaciones[propiedades.nombre] = { marcador, estilo };
    });

    mapa.fitBounds(limites, { padding: [30, 30] });
}
