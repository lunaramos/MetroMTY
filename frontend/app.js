//Tamaño en píxeles de una unidad de la cuadrícula del plano (la cuadrícula se usa para plano.js)
const UNIDAD = 46;
const SVG = 'http://www.w3.org/2000/svg';

let lineas = [];                 //líneas con su color y estaciones en orden
const elementosEstacion = {};    //nombre de estación -> grupo <g> del plano
//Aquí se empieza a ejecutar nada más cargarse el árbol de objetos
document.addEventListener('DOMContentLoaded', async () => {
    prepararHora();
    await Promise.all([cargarLineas(), cargarEstaciones()]);
    dibujarPlano();
    prepararEventos();
});

//Cargamos las líneas

async function cargarLineas() {
    lineas = (await (await fetch('/lineas')).json()).lineas;

    document.getElementById('leyenda').innerHTML = lineas.map(l => `
        <span><i style="background:#${l.color}"></i>Línea ${l.nombre}</span>
    `).join('') + '<span><i class="leyenda-transbordo"></i>Transbordo</span>';
}
//Cargamos las estaciones
async function cargarEstaciones() {
    const { estaciones } = await (await fetch('/estaciones')).json();
    const opciones = estaciones.map(e => `<option value="${escapar(e.nombre)}">${escapar(e.nombre)}</option>`).join('');
    document.getElementById('estacion-origen').innerHTML = '<option value="">Origen</option>' + opciones;
    document.getElementById('estacion-destino').innerHTML = '<option value="">Destino</option>' + opciones;
}

//Funciones para dibujar el plano

function crear(etiqueta, atributos = {}, padre = null) {
    const elemento = document.createElementNS(SVG, etiqueta);
    Object.entries(atributos).forEach(([k, v]) => elemento.setAttribute(k, v));
    if (padre) padre.append(elemento);
    return elemento;
}

function punto(nombre) {
    const [x, y] = PLANO[nombre];
    return [x * UNIDAD, y * UNIDAD];
}

function trazo(nombres) {
    return nombres.map((n, i) => `${i ? 'L' : 'M'}${punto(n).join(' ')}`).join(' ');
}

function dibujarPlano() {
    const plano = document.getElementById('plano');
    const xs = Object.values(PLANO).map(p => p[0] * UNIDAD);
    const ys = Object.values(PLANO).map(p => p[1] * UNIDAD);
    const margen = UNIDAD * 1.6;
    const minX = Math.min(...xs) - margen, minY = Math.min(...ys) - margen;
    plano.setAttribute('viewBox', `${minX} ${minY} ${Math.max(...xs) - minX + margen * 2.2} ${Math.max(...ys) - minY + margen}`);

    const capaLineas = crear('g', { class: 'capa-lineas' }, plano);
    crear('g', { id: 'capa-ruta' }, plano);
    const capaEstaciones = crear('g', { class: 'capa-estaciones' }, plano);

    lineas.forEach(linea => {
        crear('path', { d: trazo(linea.estaciones), stroke: '#' + linea.color, class: 'linea' }, capaLineas);
    });

    const lineasDe = {};
    lineas.forEach(l => l.estaciones.forEach(e => (lineasDe[e] ||= []).push(l)));

    Object.entries(PLANO).forEach(([nombre, [, , lado]]) => {
        const [x, y] = punto(nombre);
        const transbordo = lineasDe[nombre].length > 1;
        const grupo = crear('g', { class: 'estacion' + (transbordo ? ' es-transbordo' : '')}, capaEstaciones);
        grupo.dataset.nombre = nombre;

        crear('circle', {
            cx: x, cy: y, r: transbordo ? 9 : 6,
            stroke: transbordo ? '#1b2235' : '#' + lineasDe[nombre][0].color,
            class: 'marca'
        }, grupo);

        const desplazamiento = { r: [13, 4, 'start'], l: [-13, 4, 'end'], b: [0, 24, 'middle'], t: [0, -15, 'middle'], tl: [-10, -12, 'end'] }[lado];
        const texto = crear('text', { x: x + desplazamiento[0], y: y + desplazamiento[1], 'text-anchor': desplazamiento[2], class: 'nombre' }, grupo);
        texto.textContent = nombre;
        crear('title', {}, grupo).textContent = `${nombre} · Línea ${lineasDe[nombre].map(l => l.nombre).join(' y ')}`;

        grupo.addEventListener('click', () => pulsarEstacion(nombre)); //Aquí establecemos que se pueda pulsar directamente en el mapa para seleccionar una estación
        elementosEstacion[nombre] = grupo;
    });
}

//Primera pulsación: origen. Segunda: destino y búsqueda. Tercera: empieza otra vez.
function pulsarEstacion(nombre) {
    const origen = document.getElementById('estacion-origen');
    const destino = document.getElementById('estacion-destino');
    if (!origen.value || (origen.value && destino.value)) {
        origen.value = nombre;
        destino.value = '';
        limpiarRuta();
    } else if (nombre !== origen.value) {
        destino.value = nombre;
        buscarRuta();
    }
    marcarSeleccion();
}
//Se marca en el mapa la estación elegida
function marcarSeleccion() {
    const origen = document.getElementById('estacion-origen').value;
    const destino = document.getElementById('estacion-destino').value;
    Object.entries(elementosEstacion).forEach(([nombre, grupo]) => {
        grupo.classList.toggle('es-origen', nombre === origen);
        grupo.classList.toggle('es-destino', nombre === destino);
    });
    const aviso = document.getElementById('aviso');
    aviso.textContent = !origen ? 'Pulsa una estación para salir de ella y otra para llegar.'
        : !destino ? `Saliendo de ${origen}. Ahora pulsa la estación de llegada.` : '';
}

//Se fija la hora actual de forma predeterminada, y se añaden las listas para hacer la hora seleccionable

function prepararHora() {
    const dos = n => String(n).padStart(2, '0');
    const horas = document.getElementById('hora-h');
    const minutos = document.getElementById('hora-m');

    for (let h = 0; h < 24; h++) horas.innerHTML += `<option>${dos(h)}</option>`;
    for (let m = 0; m < 60; m++) minutos.innerHTML += `<option>${dos(m)}</option>`;

    const ahora = new Date();
    horas.value = dos(ahora.getHours());
    minutos.value = dos(Math.floor(ahora.getMinutes() / 5) * 5);
}
// Se establecen la mayoría de interacciones posibles del usuario con la web
function prepararEventos() {
    document.getElementById('hora-h').addEventListener('change', buscarSiCompleto);
    document.getElementById('hora-m').addEventListener('change', buscarSiCompleto);
    ['estacion-origen', 'estacion-destino'].forEach(id =>
        document.getElementById(id).addEventListener('change', () => { limpiarRuta(); marcarSeleccion();buscarSiCompleto() }));
    document.getElementById('boton-intercambiar').addEventListener('click', () => {
        const o = document.getElementById('estacion-origen'), d = document.getElementById('estacion-destino');
        [o.value, d.value] = [d.value, o.value];
        marcarSeleccion();
        if (o.value && d.value) buscarRuta();
    });
}
// Función más importante. Envía origen y destino y el backend le devuelve la mejor ruta. 
async function buscarRuta() {
    const origen = document.getElementById('estacion-origen').value;
    const destino = document.getElementById('estacion-destino').value;
    const hora = document.getElementById('hora-h').value + ':' + document.getElementById('hora-m').value;
    const aviso = document.getElementById('aviso');

    if (!origen || !destino) return avisar('Elige la estación de origen y la de destino.');
    if (origen === destino) return avisar('El origen y el destino deben ser estaciones diferentes.');
    if (!hora) return avisar('Indica la hora de salida.');

    marcarSeleccion();
    try {
        const respuesta = await fetch('/ruta?' + new URLSearchParams({ origen, destino, hora }));
        const datos = await respuesta.json();
        if (!respuesta.ok) {
            limpiarRuta();
            return avisar(typeof datos.detail === 'string' ? datos.detail : 'Los datos de la búsqueda no son válidos.');
        }
        aviso.textContent = '';
        mostrarRuta(datos);
    } catch {
        avisar('No se puede conectar con el servidor. Comprueba que api.py está en marcha.');
    }
}

// Busca solo si ya están elegidos origen y destino
function buscarSiCompleto() {
    const origen = document.getElementById('estacion-origen').value;
    const destino = document.getElementById('estacion-destino').value;
    if (origen && destino) buscarRuta();
}
// Para mensajes que aparecen en pantalla
function avisar(mensaje) {
    const aviso = document.getElementById('aviso');
    aviso.textContent = mensaje;
    aviso.classList.add('es-error');
    setTimeout(() => aviso.classList.remove('es-error'), 2500);
}

//Resultado
//Se elimina ruta anterior y se esconde la sección inferior
function limpiarRuta() {
    document.getElementById('capa-ruta').replaceChildren();
    document.getElementById('plano').classList.remove('con-ruta');
    Object.values(elementosEstacion).forEach(g => g.classList.remove('en-ruta'));
    document.getElementById('resultado').hidden = true;
}
//Se muestra ruta en el mapa y sección inferior
function mostrarRuta(datos) {
    limpiarRuta();
    const capa = document.getElementById('capa-ruta');
    const trenes = datos.tramos.filter(t => t.tipo === 'tren');

    // La ruta se dibuja encima de las líneas, que quedan atenuadas
    trenes.forEach(tramo => {
        crear('path', { d: trazo(tramo.paradas), class: 'ruta-borde' }, capa);
        crear('path', { d: trazo(tramo.paradas), stroke: tramo.color, class: 'ruta' }, capa);
        tramo.paradas.forEach(p => elementosEstacion[p].classList.add('en-ruta'));
    });

    // Hora junto a la salida, cada transbordo y la llegada, en el lado contrario al nombre
    const hitos = [[trenes[0].paradas[0], trenes[0].salida]];
    trenes.forEach(t => hitos.push([t.paradas[t.paradas.length - 1], t.llegada]));
    const ladoContrario = { r: [-50, 0], l: [50, 0], b: [0, -32], t: [0, 32], tl: [-34, 30] };
    hitos.forEach(([nombre, hora]) => {
        const [x, y] = punto(nombre);
        const [dx, dy] = ladoContrario[PLANO[nombre][2]];
        const grupo = crear('g', { class: 'hora-hito' }, capa);
        const ANCHO = 56, ALTO = 26;
        crear('rect', { x: x + dx - ANCHO / 2, y: y + dy - ALTO / 2, width: ANCHO, height: ALTO, rx: ALTO / 2 }, grupo);
        crear('text', { x: x + dx, y: y + dy + 5, 'text-anchor': 'middle' }, grupo).textContent = hora;
    });

    document.getElementById('plano').classList.add('con-ruta');
    mostrarLineaTemporal(datos);
    document.getElementById('resultado').hidden = false;
}
//Rellena la sección inferior con información
function mostrarLineaTemporal(datos) {
    document.getElementById('r-salida').textContent = datos.hora_salida;
    document.getElementById('r-llegada').textContent = datos.hora_llegada;
    const transbordos = datos.transbordos === 1 ? '1 transbordo' : `${datos.transbordos} transbordos`;
    document.getElementById('r-datos').textContent =
        `${datos.duracion_minutos} min · ${transbordos}`;

    const pasos = [];
    datos.tramos.forEach(tramo => {
        if (tramo.tipo === 'transbordo') {
            pasos.push(`
                <li class="paso paso-transbordo">
                    <span class="paso-icono">↔</span>
                    <div><b>Cambia a la Línea ${tramo.a_linea}</b><small>${tramo.minutos} min a pie en ${escapar(tramo.estacion)}</small></div>
                </li>`);
            return;
        }
        if (tramo.espera > 0) {
            pasos.push(`
                <li class="paso paso-espera">
                    <span class="paso-icono">⏱</span>
                    <div><b>Espera ${tramo.espera} min</b><small>en el andén de la Línea ${tramo.linea}</small></div>
                </li>`);
        }
        const n = tramo.paradas.length - 1;
        pasos.push(`
            <li class="paso paso-tren" style="--color:${tramo.color}">
                <span class="paso-linea">${tramo.linea}</span>
                <div>
                    <b>${escapar(tramo.paradas[0])} → ${escapar(tramo.paradas[n])}</b>
                    <small>${tramo.salida}–${tramo.llegada} · ${n} ${n === 1 ? 'parada' : 'paradas'} · hacia ${escapar(tramo.direccion)}</small>
                    <details><summary>Paradas</summary>
                        <ul>${tramo.paradas.map((p, k) => `<li><span>${tramo.horas_paso[k]}</span>${escapar(p)}</li>`).join('')}</ul>
                    </details>
                </div>
            </li>`);
    });
    document.getElementById('linea-temporal').innerHTML = pasos.join('');
}
// Sirve para insertar texto de forma segura
function escapar(texto) {
    const div = document.createElement('div');
    div.textContent = texto;
    return div.innerHTML;
}
