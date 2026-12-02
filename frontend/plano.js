//Plano esquemático de la red, dibujado a mano sobre una cuadrícula a partir del plano del
//enunciado. Cada estación tiene su posición (x, y) en unidades de cuadrícula y el lado
//donde va su nombre: r (derecha), l (izquierda), b (debajo), t (encima) o tl (arriba a la izquierda).
//Los tramos solo van en horizontal, en vertical o a 45 grados.
const PLANO = {
    //Línea 1: diagonal desde Talleres, bajada hasta Hospital y recta hasta Exposición
    'Talleres':               [0, 0, 'r'],
    'San Bernabé':            [1, 1, 'r'],
    'Unidad Modelo':          [2, 2, 'r'],
    'Aztlán':                 [3, 3, 'r'],
    'Penitenciaría':          [4, 4, 'r'],
    'Alfonso Reyes':          [4, 5.25, 'l'],
    'Mitras':                 [4, 6.5, 'l'],
    'Simón Bolívar':          [4, 7.75, 'l'],
    'Hospital':               [4, 9, 'l'],
    'Edison':                 [6, 9, 'b'],
    'Central':                [8, 9, 'b'],
    'Cuauhtémoc':             [10, 9, 'tl'],
    'Del Golfo':              [12, 9, 'b'],
    'Félix U. Gómez':         [14, 9, 'tl'],
    'Parque Fundidora':       [16, 9, 'b'],
    'Y Griega':               [18, 9, 't'],
    'Eloy Cavazos':           [20, 9, 'b'],
    'Lerdo de Tejada':        [22, 9, 't'],
    'Exposición':             [24, 9, 'b'],

    //Línea 2: de oeste a este por el centro
    'Sendero':                [10, -1, 'r'],
    'Santiago Tapia':         [10, 0.25, 'r'],
    'San Nicolás':            [10, 1.5, 'r'],
    'Anáhuac':                [10, 2.75, 'r'],
    'Universidad':            [10, 4, 'r'],
    'Niños Héroes':           [10, 5.25, 'r'],
    'Regina':                 [10, 6.5, 'r'],
    'General Anaya':          [10, 7.75, 'r'],
    'Alameda':                [10, 10.5, 'l'],
    'Fundadores':             [10, 12, 'l'],
    'Padre Mier':             [10, 13.5, 'l'],
    'General I. Zaragoza':    [12, 13.5, 'b'],

    //Línea 3: de General I. Zaragoza sube en diagonal, cruza la Línea 1 y sigue hacia el noreste
    'Santa Lucía':            [13, 12.5, 'r'],
    'Colonia Obrera':         [14, 11.5, 'r'],
    'Metalúrgicos':           [14, 7.5, 'r'],
    'Colonia Moderna':        [14, 6, 'r'],
    'Ruiz Cortines':          [15.5, 4.5, 'r'],
    'Los Ángeles':            [17, 3, 'r'],
    'Hospital Metropolitano': [18.5, 1.5, 'r'],
};
