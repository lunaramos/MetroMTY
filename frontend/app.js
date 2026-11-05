let map;
const stationMarkers = {};  // nombre de estación -> marcador del mapa y su estilo base

document.addEventListener('DOMContentLoaded', async () => {
    map = L.map('map').setView([25.705, -100.315], 13);

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 19
    }).addTo(map);

    await Promise.all([loadStations(), loadLines(), loadMetroMap()]);

    document.getElementById('start-station').addEventListener('change', updateSelection);
    document.getElementById('end-station').addEventListener('change', updateSelection);
    document.getElementById('swap-btn').addEventListener('click', swapStations);
});

// Elegir una estación como origen o destino desde el mapa
function pickStation(selectId, name) {
    document.getElementById(selectId).value = name;
    map.closePopup();
    updateSelection();
}

function swapStations() {
    const start = document.getElementById('start-station');
    const end = document.getElementById('end-station');
    [start.value, end.value] = [end.value, start.value];
    updateSelection();
}

// Resaltar el origen y el destino en el mapa y avisar si son la misma estación
function updateSelection() {
    const start = document.getElementById('start-station').value;
    const end = document.getElementById('end-station').value;

    Object.values(stationMarkers).forEach(({ marker, style }) => marker.setStyle(style));
    if (start) {
        stationMarkers[start].marker.setStyle({ fillColor: '#0B2C6B', color: '#ffffff', radius: 10 });
    }
    if (end) {
        stationMarkers[end].marker.setStyle({ fillColor: '#D7262E', color: '#ffffff', radius: 10 });
    }

    const message = document.getElementById('selection-message');
    message.hidden = !(start && start === end);
    message.textContent = 'El origen y el destino deben ser estaciones diferentes.';
}

// Ventana de una estación con los botones para elegirla
function stationPopup(props) {
    const popup = document.createElement('div');
    popup.className = 'station-popup';

    const title = document.createElement('strong');
    title.textContent = props.name;
    const lines = document.createElement('div');
    lines.textContent = `Línea ${props.lines.join(' y ')}`;
    popup.append(title, lines);

    [['Salir de aquí', 'start-station'], ['Ir aquí', 'end-station']].forEach(([label, selectId]) => {
        const button = document.createElement('button');
        button.textContent = label;
        button.addEventListener('click', () => pickStation(selectId, props.name));
        popup.append(button);
    });
    return popup;
}

// Llenar los desplegables de origen y destino
async function loadStations() {
    const response = await fetch('/stations');
    const data = await response.json();

    const options = data.stations.map(station => {
        const lines = station.lines.map(line => `L${line}`).join(' · ');
        return `<option value="${station.name}">${station.name} (${lines})</option>`;
    }).join('');

    document.getElementById('start-station').innerHTML = '<option value="">Selecciona origen...</option>' + options;
    document.getElementById('end-station').innerHTML = '<option value="">Selecciona destino...</option>' + options;
}

// Mostrar la leyenda de líneas
async function loadLines() {
    const response = await fetch('/lines');
    const data = await response.json();

    document.getElementById('legend').innerHTML = data.lines.map(line => `
        <div class="legend-item">
            <span class="legend-swatch" style="background:#${line.color}"></span>
            <span>Línea ${line.nombre}: ${line.recorrido}</span>
        </div>
    `).join('');
}

// Dibujar las líneas y, encima, las estaciones
async function loadMetroMap() {
    const response = await fetch('/metro-map');
    const geojson = await response.json();
    const bounds = [];

    geojson.features.filter(f => f.geometry.type === 'LineString').forEach(feature => {
        const coords = feature.geometry.coordinates.map(c => [c[1], c[0]]);
        coords.forEach(c => bounds.push(c));

        L.polyline(coords, { color: feature.properties.color, weight: 6 })
            .bindPopup(`<strong>Línea ${feature.properties.name}</strong><br>${feature.properties.route}`)
            .addTo(map);
    });

    geojson.features.filter(f => f.geometry.type === 'Point').forEach(feature => {
        const [lon, lat] = feature.geometry.coordinates;
        const props = feature.properties;

        const style = {
            radius: props.is_transfer ? 8 : 5,
            fillColor: '#ffffff',
            fillOpacity: 1,
            color: props.is_transfer ? '#222222' : props.color,
            weight: 3
        };

        const marker = L.circleMarker([lat, lon], style)
            .bindTooltip(props.name)
            .bindPopup(stationPopup(props))
            .addTo(map);
        stationMarkers[props.name] = { marker, style };
    });

    map.fitBounds(bounds, { padding: [30, 30] });
}
