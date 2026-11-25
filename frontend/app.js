// Estado de la aplicación
let mapa;
let capaRed;        // líneas y estaciones de toda la red
let capaRuta;       // trazado de la ruta encontrada
let capaParadas;    // marcadores de la ruta encontrada
const coloresLinea = {};  // nombre de línea -> color
const marcadoresEstaciones = [];

document.addEventListener('DOMContentLoaded', async () => {
    iniciarMapa();
    ponerHoraActual();
    await cargarLineas();
    await cargarEstaciones();
    await cargarMapa();
    prepararEventos();
    buscarDesdeUrl();
});

// Permite abrir una ruta directamente, útil para la demo:
// ?origen=Central&destino=Colonia%20Obrera&hora=08:00&penalizacion=10
function buscarDesdeUrl() {
    const parametros = new URLSearchParams(window.location.search);
    if (!parametros.get('origen') || !parametros.get('destino')) return;

    document.getElementById('estacion-origen').value = parametros.get('origen');
    document.getElementById('estacion-destino').value = parametros.get('destino');
    if (parametros.get('hora')) {
        document.getElementById('hora-salida').value = parametros.get('hora');
    }
    if (parametros.get('penalizacion')) {
        document.getElementById('penalizacion').value = parametros.get('penalizacion');
        mostrarPenalizacion();
    }
    buscarRuta();
}

function iniciarMapa() {
    mapa = L.map('mapa', { zoomControl: false }).setView([25.705, -100.315], 13);
    L.control.zoom({ position: 'topright' }).addTo(mapa);

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 19,
        className: 'teselas-base'
    }).addTo(mapa);

    capaRed = L.layerGroup().addTo(mapa);
    capaRuta = L.layerGroup().addTo(mapa);
    capaParadas = L.layerGroup().addTo(mapa);
}

// Escapar texto antes de meterlo en HTML
function escapar(texto) {
    const div = document.createElement('div');
    div.textContent = texto;
    return div.innerHTML;
}

// Pastilla de color con el número de línea
function pastillaLinea(nombre, pequena = false) {
    const color = coloresLinea[nombre] || '#666';
    return `<span class="pastilla-linea ${pequena ? 'pequena' : ''}" style="background:${color}">${nombre}</span>`;
}

async function cargarLineas() {
    const datos = await (await fetch('/lineas')).json();
    datos.lineas.forEach(linea => { coloresLinea[linea.nombre] = '#' + linea.color; });

    document.getElementById('cabecera-lineas').innerHTML =
        datos.lineas.map(linea => pastillaLinea(linea.nombre)).join('');

    document.getElementById('leyenda-mapa').innerHTML = datos.lineas.map(linea => `
        <div class="leyenda-elemento">
            <span class="leyenda-color" style="background:#${linea.color}"></span>
            <span>Línea ${linea.nombre} · ${escapar(linea.recorrido)}</span>
        </div>
    `).join('') + `
        <div class="leyenda-elemento">
            <span class="leyenda-transbordo"></span>
            <span>Estación de transbordo</span>
        </div>
    `;
}

async function cargarEstaciones() {
    try {
        const datos = await (await fetch('/estaciones')).json();
        const opciones = datos.estaciones.map(estacion => {
            const lineas = estacion.lineas.map(l => `L${l}`).join(' · ');
            return `<option value="${escapar(estacion.nombre)}">${escapar(estacion.nombre)}  (${lineas})</option>`;
        }).join('');

        document.getElementById('estacion-origen').innerHTML = '<option value="">Estación de origen...</option>' + opciones;
        document.getElementById('estacion-destino').innerHTML = '<option value="">Estación de destino...</option>' + opciones;
    } catch (error) {
        mostrarError('No se pudo conectar con el servidor. Comprueba que api.py está en marcha.');
    }
}

// Dibujar todas las líneas y, encima, las estaciones
async function cargarMapa() {
    const geojson = await (await fetch('/mapa')).json();
    const limites = [];

    geojson.features.filter(e => e.geometry.type === 'LineString').forEach(elemento => {
        const coordenadas = elemento.geometry.coordinates.map(c => [c[1], c[0]]);
        coordenadas.forEach(c => limites.push(c));
        const p = elemento.properties;

        L.polyline(coordenadas, { color: '#ffffff', weight: 10, opacity: 0.9 }).addTo(capaRed);
        L.polyline(coordenadas, { color: p.color, weight: 6, opacity: 1 })
            .bindPopup(`<strong>Línea ${p.nombre}</strong><br><small>${escapar(p.recorrido)}</small>`)
            .addTo(capaRed);
    });

    geojson.features.filter(e => e.geometry.type === 'Point').forEach(elemento => {
        const [lon, lat] = elemento.geometry.coordinates;
        const p = elemento.properties;

        const marcador = L.circleMarker([lat, lon], {
            radius: p.es_transbordo ? 8 : 5,
            fillColor: '#ffffff',
            color: p.es_transbordo ? '#222' : p.color,
            weight: p.es_transbordo ? 3.5 : 3,
            fillOpacity: 1
        });
        marcador.nombreEstacion = p.nombre;
        marcador.bindPopup(ventanaEstacion(p.nombre, p.lineas));
        marcador.addTo(capaRed);
        marcadoresEstaciones.push(marcador);
    });

    mapa.invalidateSize();
    mapa.fitBounds(limites, { padding: [30, 30] });

    // Nombres fijos solo con zoom suficiente para que no se amontonen
    const actualizarNombres = () => {
        const fijos = mapa.getZoom() >= 14;
        marcadoresEstaciones.forEach(marcador => {
            marcador.unbindTooltip();
            marcador.bindTooltip(marcador.nombreEstacion, {
                permanent: fijos, direction: 'right', offset: [8, 0], className: 'etiqueta-estacion'
            });
        });
    };
    mapa.on('zoomend', actualizarNombres);
    actualizarNombres();
}

// Ventana de una estación con botones para usarla como origen o destino
function ventanaEstacion(nombre, lineas) {
    const ventana = document.createElement('div');
    ventana.className = 'ventana-estacion';
    ventana.innerHTML = `
        <strong>${escapar(nombre)}</strong>
        <div class="lineas-ventana">${lineas.map(l => pastillaLinea(l, true)).join('')}</div>
        <div class="acciones-ventana"></div>
    `;
    [['Salir de aquí', 'estacion-origen', 'boton-desde'], ['Ir aquí', 'estacion-destino', 'boton-hasta']]
        .forEach(([etiqueta, idSelector, clase]) => {
            const boton = document.createElement('button');
            boton.className = clase;
            boton.textContent = etiqueta;
            boton.addEventListener('click', () => elegirEstacion(idSelector, nombre));
            ventana.querySelector('.acciones-ventana').append(boton);
        });
    return ventana;
}

function elegirEstacion(idSelector, nombre) {
    document.getElementById(idSelector).value = nombre;
    mapa.closePopup();
    mostrarFormulario();
    const origen = document.getElementById('estacion-origen').value;
    const destino = document.getElementById('estacion-destino').value;
    if (origen && destino && origen !== destino) {
        buscarRuta();
    }
}

function ponerHoraActual() {
    const ahora = new Date();
    const dosCifras = n => String(n).padStart(2, '0');
    document.getElementById('hora-salida').value = `${dosCifras(ahora.getHours())}:${dosCifras(ahora.getMinutes())}`;
}

function mostrarPenalizacion() {
    document.getElementById('valor-penalizacion').textContent = `${document.getElementById('penalizacion').value} min`;
}

function prepararEventos() {
    document.getElementById('boton-buscar').addEventListener('click', buscarRuta);
    document.getElementById('boton-ahora').addEventListener('click', ponerHoraActual);
    document.getElementById('penalizacion').addEventListener('input', mostrarPenalizacion);
    document.getElementById('boton-intercambiar').addEventListener('click', () => {
        const origen = document.getElementById('estacion-origen');
        const destino = document.getElementById('estacion-destino');
        [origen.value, destino.value] = [destino.value, origen.value];
    });
}

async function buscarRuta() {
    const origen = document.getElementById('estacion-origen').value;
    const destino = document.getElementById('estacion-destino').value;
    const hora = document.getElementById('hora-salida').value;
    const penalizacion = document.getElementById('penalizacion').value;

    if (!origen || !destino) {
        mostrarError('Selecciona una estación de origen y otra de destino.');
        return;
    }
    if (origen === destino) {
        mostrarError('El origen y el destino deben ser estaciones diferentes.');
        return;
    }
    if (!hora) {
        mostrarError('Indica la hora de salida.');
        return;
    }

    mostrarCargando(true);
    ocultarError();
    try {
        const parametros = new URLSearchParams({ origen, destino, hora, penalizacion });
        const respuesta = await fetch(`/ruta?${parametros}`);
        const datos = await respuesta.json();
        if (respuesta.ok) {
            mostrarRuta(datos);
        } else {
            mostrarError(typeof datos.detail === 'string' ? datos.detail : 'Los datos de la búsqueda no son válidos.');
        }
    } catch (error) {
        mostrarError('Error al buscar la ruta. Comprueba que el servidor está en marcha.');
    } finally {
        mostrarCargando(false);
    }
}

function mostrarRuta(datos) {
    mapa.removeLayer(capaRed);
    capaRuta.clearLayers();
    capaParadas.clearLayers();

    mostrarItinerario(datos);
    dibujarRuta(datos);
}

function paradas(n) {
    return `${n} parada${n !== 1 ? 's' : ''}`;
}

function mostrarItinerario(datos) {
    const trenes = datos.tramos.filter(t => t.tipo === 'tren');
    const estaciones = trenes.reduce((total, t) => total + t.paradas.length, 0) - (trenes.length - 1);

    let html = `
        <div class="ruta-cabecera">
            <button class="boton-volver" type="button" id="boton-volver">
                <span>←</span><span>Nueva búsqueda</span>
            </button>
            <div class="ruta-titulo">${escapar(datos.origen)} → ${escapar(datos.destino)}</div>
            ${datos.penalizacion ? `<div class="ruta-subtitulo">Penalización de ${datos.penalizacion} min por transbordo</div>` : ''}
        </div>
        <div class="ruta-resumen">
            <div>
                <div class="grande">${datos.duracion_minutos} min</div>
                <div class="etiqueta">Duración</div>
            </div>
            <div class="horas">
                ${datos.hora_salida} → ${datos.hora_llegada}
                <div class="etiqueta">Salida · Llegada</div>
            </div>
        </div>
        <div class="ruta-cifras">
            <div class="cifra"><div class="etiqueta">Estaciones</div><div class="valor">${estaciones}</div></div>
            <div class="cifra"><div class="etiqueta">Transbordos</div><div class="valor">${datos.transbordos}</div></div>
            <div class="cifra"><div class="etiqueta">Nodos A*</div><div class="valor">${datos.nodos_expandidos}</div></div>
        </div>
        <div class="ruta-itinerario">
            <h4>Itinerario</h4>
    `;

    datos.tramos.forEach((tramo, i) => {
        if (tramo.tipo === 'transbordo') {
            html += `
                <div class="transbordo">
                    <div class="transbordo-icono">
                        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 17l5-5-5-5M8 7l-5 5 5 5M21 12H3"/></svg>
                    </div>
                    <div class="transbordo-info">
                        <strong>Transbordo en ${escapar(tramo.estacion)}</strong>
                        <div class="transbordo-detalles">
                            ${pastillaLinea(tramo.de_linea, true)} → ${pastillaLinea(tramo.a_linea, true)}
                            <span class="transbordo-tiempo">${tramo.minutos} min caminando</span>
                        </div>
                    </div>
                </div>
            `;
            return;
        }

        if (tramo.espera > 0) {
            html += `
                <div class="tarjeta-espera">
                    <span>⏱</span>
                    <span>Espera ${tramo.espera} min en el andén de la Línea ${tramo.linea} (el tren sale a las ${tramo.salida})</span>
                </div>
            `;
        }

        const id = `tramo-${i}`;
        const n = tramo.paradas.length - 1;
        html += `
            <div class="tramo">
                <div class="tramo-cabecera" data-tramo="${id}">
                    <div class="tramo-indicador" style="background-color: ${tramo.color};"></div>
                    <div class="tramo-info">
                        <div class="tramo-titulo">
                            <span class="insignia-linea" style="background-color: ${tramo.color};">Línea ${tramo.linea}</span>
                            <span class="tramo-paradas">${paradas(n)}</span>
                        </div>
                        <div class="tramo-direccion">Dirección ${escapar(tramo.direccion)}</div>
                        <div class="tramo-resumen">
                            <span>${escapar(tramo.paradas[0])}</span>
                            <span class="tramo-flecha">→</span>
                            <span>${escapar(tramo.paradas[n])}</span>
                        </div>
                        <div class="tramo-meta">${tramo.salida} – ${tramo.llegada}</div>
                    </div>
                    <div class="tramo-desplegar"><span class="icono-desplegar">▼</span></div>
                </div>
                <div class="tramo-contenido" id="${id}" style="--color-linea: ${tramo.color}">
                    ${tramo.paradas.map((parada, k) => `
                        <div class="parada">
                            <div class="parada-punto" style="background-color: ${tramo.color};"></div>
                            <div class="parada-contenido">
                                <div class="parada-nombre">${escapar(parada)}</div>
                                <div class="parada-hora">${tramo.horas_paso[k]}</div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    });

    html += '</div>' + panelAEstrella(datos);

    document.getElementById('formulario-busqueda').hidden = true;
    const info = document.getElementById('info-ruta');
    info.innerHTML = html;
    info.hidden = false;

    document.getElementById('boton-volver').addEventListener('click', mostrarFormulario);
    info.querySelectorAll('.tramo-cabecera').forEach(cabecera =>
        cabecera.addEventListener('click', () => desplegarTramo(cabecera.dataset.tramo)));

    const primero = info.querySelector('.tramo-cabecera');
    if (primero) desplegarTramo(primero.dataset.tramo);
}

// Panel con la traza de A*: los estados en el orden en que se expandieron
function panelAEstrella(datos) {
    const filas = datos.traza.map((paso, i) => `
        <tr class="${i === datos.traza.length - 1 ? 'meta' : ''}">
            <td>${i + 1}</td>
            <td>${escapar(paso.estacion)} ${pastillaLinea(paso.linea, true)}${paso.transbordos ? ` <small>(${paso.transbordos} tr.)</small>` : ''}</td>
            <td>${paso.g}</td>
            <td>${paso.h}</td>
            <td>${paso.f}</td>
        </tr>
    `).join('');

    return `
        <div class="panel-aestrella">
            <h4>Cómo se ha calculado (A*)</h4>
            <p>
                A* expande primero el estado con menor <code>f(n) = g(n) + h(n)</code>.
                <code>g(n)</code> son los minutos desde la salida (esperas según el horario, viaje y transbordos)
                más la penalización por transbordo;
                <code>h(n)</code> es la distancia en línea recta al destino dividida entre la velocidad máxima de la red,
                así que nunca sobreestima.
                Coste óptimo: <strong>${datos.coste} min</strong>.
            </p>
            <details>
                <summary>Ver los ${datos.nodos_expandidos} estados expandidos (minutos)</summary>
                <table class="tabla-traza">
                    <thead><tr><th>#</th><th>Andén</th><th>g</th><th>h</th><th>f</th></tr></thead>
                    <tbody>${filas}</tbody>
                </table>
            </details>
        </div>
    `;
}

function mostrarFormulario() {
    document.getElementById('formulario-busqueda').hidden = false;
    document.getElementById('info-ruta').hidden = true;
    capaRuta.clearLayers();
    capaParadas.clearLayers();
    if (!mapa.hasLayer(capaRed)) mapa.addLayer(capaRed);
}

function desplegarTramo(id) {
    const contenido = document.getElementById(id);
    if (!contenido) return;
    contenido.classList.toggle('abierta');
    contenido.previousElementSibling.querySelector('.icono-desplegar').classList.toggle('abierta');
}

// Dibujar la ruta sobre el trazado real y marcar sus estaciones
function dibujarRuta(datos) {
    const limites = [];
    const trenes = datos.tramos.filter(t => t.tipo === 'tren');

    trenes.forEach((tramo, i) => {
        L.polyline(tramo.trazado, { color: '#ffffff', weight: 12, opacity: 1 }).addTo(capaRuta);
        L.polyline(tramo.trazado, { color: tramo.color, weight: 7, opacity: 1 })
            .bindPopup(`Línea ${tramo.linea} · dirección ${escapar(tramo.direccion)}`)
            .addTo(capaRuta);

        // Línea punteada entre los andenes de un transbordo
        if (i > 0) {
            const anterior = trenes[i - 1].coordenadas;
            L.polyline([anterior[anterior.length - 1], tramo.coordenadas[0]],
                { color: '#333', weight: 4, dashArray: '4, 8', opacity: 0.8 })
                .bindPopup('Transbordo a pie')
                .addTo(capaRuta);
        }

        tramo.coordenadas.forEach((punto, k) => {
            limites.push(punto);
            const primera = i === 0 && k === 0;
            const ultima = i === trenes.length - 1 && k === tramo.coordenadas.length - 1;
            const extremo = primera || ultima;
            const cambio = !extremo && (k === 0 || k === tramo.coordenadas.length - 1);

            L.circleMarker(punto, {
                radius: extremo ? 10 : (cambio ? 8 : 5),
                fillColor: extremo ? (primera ? '#0B2C6B' : '#D7262E') : '#ffffff',
                color: extremo ? '#ffffff' : (cambio ? '#222' : tramo.color),
                weight: 3,
                fillOpacity: 1
            })
                .bindTooltip(`${escapar(tramo.paradas[k])} · ${tramo.horas_paso[k]}`, {
                    permanent: extremo || cambio, direction: 'right', offset: [10, 0], className: 'etiqueta-estacion'
                })
                .addTo(capaParadas);
        });
    });

    mapa.invalidateSize();
    mapa.fitBounds(limites, { padding: [60, 60] });
}

function mostrarCargando(activo) {
    document.getElementById('cargando').hidden = !activo;
    document.getElementById('boton-buscar').disabled = activo;
}

function mostrarError(mensaje) {
    const error = document.getElementById('error');
    error.textContent = mensaje;
    error.hidden = false;
}

function ocultarError() {
    document.getElementById('error').hidden = true;
}
