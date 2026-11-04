let map;

document.addEventListener('DOMContentLoaded', async () => {
    map = L.map('map').setView([25.705, -100.315], 13);

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 19
    }).addTo(map);

    await Promise.all([loadStations(), loadLines(), loadMetroMap()]);
});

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

        L.circleMarker([lat, lon], {
            radius: props.is_transfer ? 8 : 5,
            fillColor: '#ffffff',
            fillOpacity: 1,
            color: props.is_transfer ? '#222222' : props.color,
            weight: 3
        })
            .bindTooltip(props.name)
            .bindPopup(`<strong>${props.name}</strong><br>Línea ${props.lines.join(' y ')}`)
            .addTo(map);
    });

    map.fitBounds(bounds, { padding: [30, 30] });
}
