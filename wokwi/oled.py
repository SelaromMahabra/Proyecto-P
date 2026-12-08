"""Dibuja las pantallas del prototipo en un búfer monocromo de 128 × 64."""


ANCHO = 128
ALTO = 64
ESCALA_TEXTO = 2
CARACTERES_POR_LINEA = ANCHO // (6 * ESCALA_TEXTO)
LINEAS_POR_PAGINA = 4

# Cada byte contiene una fila de cinco píxeles, de arriba hacia abajo.
LETRAS = {
    "A": "0e11111f111111", "B": "1e11111e11111e", "C": "0f10101010100f",
    "D": "1e11111111111e", "E": "1f10101e10101f", "F": "1f10101e101010",
    "G": "0f10101711110f", "H": "1111111f111111", "I": "0e04040404040e",
    "J": "0702020212120c", "K": "11121418141211", "L": "1010101010101f",
    "M": "111b1515111111", "N": "11191915131311", "O": "0e11111111110e",
    "P": "1e11111e101010", "Q": "0e11111115120d", "R": "1e11111e141211",
    "S": "0f10100e01011e", "T": "1f040404040404", "U": "1111111111110e",
    "V": "11111111110a04", "W": "11111115151b11", "X": "11110a040a1111",
    "Y": "11110a04040404", "Z": "1f01020408101f",
    "0": "0e11131519110e", "1": "040c040404040e", "2": "0e11010204081f",
    "3": "1e01010e01011e", "4": "02060a121f0202", "5": "1f101e0101110e",
    "6": "0e10101e11110e", "7": "1f010204080808", "8": "0e11110e11110e",
    "9": "0e11110f01010e", " ": "00000000000000", ".": "00000000000c0c",
    ",": "00000000060c08", ":": "000c0c000c0c00", "/": "01010204081010",
    "-": "0000001f000000", "?": "0e110102040004", "!": "04040404040004",
    "'": "04040800000000", '"': "0a0a1400000000", "(": "02040808080402",
    ")": "08040202020408", "+": "0004041f040400", ">": "00100804081000",
}
FUENTE = {letra: bytes([int(filas[i:i + 2], 16) for i in range(0, len(filas), 2)])
          for letra, filas in LETRAS.items()}
# La tabla de texto solo se necesita para construir la fuente binaria.
del LETRAS

CAPULLO = (
    ".......#####.......",
    ".....##.....##.....",
    "....#.........#....",
    "...#...........#...",
    "..#.............#..",
    "..#.............#..",
    ".#...............#.",
    ".#.........##....#.",
    "#.........####....#",
    "#.........####....#",
    "#..........##.....#",
    "#....#............#",
    ".#..###..........#.",
    ".#...#...........#.",
    "..#.............#..",
    "...##.........##...",
    ".....#########.....",
)

ECLOSION = (
    ".....#.......#.....",
    "......#.....#......",
    ".......#####.......",
    ".....##.....##.....",
    "....#.........#....",
    "....#.##...##.#....",
    "....#.##...##.#....",
    "....#.........#....",
    ".....#..###..#.....",
    "......#######......",
    "....##.......##....",
    "...#..#.....#..#...",
    "..#....##.##....#..",
    "...#############...",
)

LARVA = (
    "..........................#.....#.",
    "...........................#...#..",
    "............................###...",
    ".........................###...##.",
    ".......................##........#",
    "....####.....####....##....##....#",
    "..##....#####....####......##....#",
    ".#.....#....#....#...#...........#",
    "#.....#....#....#....#.....###..#.",
    "#.....#....#....#.....#........#..",
    ".##....#....#....#.....########...",
    "...#######################........",
    "....##....##....##....##..........",
    "...###...###...###...###..........",
)

ALA = (
    ".............#...",
    "..............#..",
    "...###.........#.",
    "..#...###.......#",
    ".#.......##...###",
    "#..........###..#",
    "#....##....#....#",
    "#...#..#..#...###",
    "#....##...#.....#",
    ".#.........#...##",
    "..##.......###..#",
    "....##.....#...##",
    "...#.......#....#",
    "..#....##..#...##",
    "..#...#....#....#",
    "...#.......#...##",
    "....###.....#..##",
    ".......#####.####",
    "..............##.",
)
POLILLA = tuple(fila + "".join(fila[i] for i in range(len(fila) - 1, -1, -1)) for fila in ALA)
JUVENIL_CLARA = (
    "...#.........#...", "....#.......#....", ".....#######.....", "...##.......##...",
    "..#..##...##..#..", ".#...##...##...#.", "#...............#", "#.....#####.....#",
    "#....#.....#....#", "#.....#####.....#", ".#.............#.", "..##.........##..",
    "....#########....", "...##..#.#..##...", "..##...#.#...##..",
)
JUVENIL_SOMBRA = (
    "#..#.........#..#", ".#..#.......#..#.", "..#..#######..#..", "...##.......##...",
    "..#..##...##..#..", ".#...##...##...#.", "#...............#", "#....#######....#",
    "#...#.......#...#", "#....#######....#", ".#.............#.", "..##.........##..",
    "....#########....", "..##..##.##..##..", ".##...##.##...##.",
)
CAPULLO_NUEVO = (
    ".......###.......", ".....##...##.....", "....#.......#....", "...#..#...#..#...",
    "..#....#.#....#..", ".#......#......#.", ".#.....#.#.....#.", "#.....#...#.....#",
    "#....#.....#....#", "#...#.......#...#", ".#.#.........#.#.", "..#...........#..",
    "...#.........#...", "....##.....##....", "......#####......",
)
# Dibujos convertidos de los PNG de sd/sprites.
POLILLA_LUMINOSA = (
    '..###.......#.....#.....#####.....',
    '..#..###....#.....#...##.....##...',
    '..#.#...##.##.###.##.#.....#...#..',
    '...#..#...##.#####.##...#....##...',
    '...#......##.#####.##..#..#.#.....',
    '....#..##.##.###.#.##....#.##.....',
    '.....##....#.##..#.#.#.#...#.##...',
    '....#....#....###....#...##....##.',
    '...#..#.....##...##...###...#....#',
    '....#...#...#...####...##.#.#..##.',
    '.....#.......#......#.#..#....#...',
    '......##..####..###..#....##.#....',
    '......#.##..#..#.#..#...#...##....',
    '.....#....#..##.#.##.#.....#..#...',
    '.....#.#....#.#..##.#.#..#.....#..',
    '....#........#.##..#...##...###...',
    '.....#######.#.#.##......###......',
)
POLILLA_NOCTURNA = (
    '............###.......###.........',
    '............#####....##.#.........',
    '............###.##.###.##.........',
    '..###........#.##.#...#.#####.....',
    '..#..###......#..##....#....#.....',
    '..#.....###...#####....#....#.....',
    '..#........##.#.###...#.#...#.....',
    '...########..#...#.#..###...#.....',
    '....#.##..##.#...##.#.#.####......',
    '...#...####.##...#.##..#...#......',
    '...#........####..##...#...#......',
    '...###.###.#..###...#.#.###.......',
    '....#.....#.##.##....#.#..#.......',
    '.....#...#..####...##.##.#........',
    '......##.#....##.##.###.#.........',
    '........#.#..##..#.##...#.........',
    '.........#.##..##....###..........',
)
FIGURAS = (CAPULLO, ECLOSION, CAPULLO, JUVENIL_CLARA, CAPULLO_NUEVO, POLILLA)
NOMBRES_ETAPA = ("GEMA", "ECLOSION", "LARVA", "JUVENIL", "CAPULLO", "POLILLA")

# Símbolos de 14 píxeles: se dibujan al doble de escala para distinguirlos
# en el OLED real. Se alternan si hay varios pedidos pendientes.
SIMBOLOS_PEDIDO = {
    "comer": (  # Tenedor y plato.
        "#.#.#.........", "#.#.#.........", "#.#.#.........", ".###..........",
        "..#...........", "..#...#######.", "..#..#.......#", "..#..#.......#",
        "..#..#.......#", "..#..#.......#", "..#...#######.", "..#...........",
        "..............", ".............."),
    "jugar": (  # Pelota.
        "....######....", "..##......##..", ".#....##....#.", "#......##....#",
        "#.......##...#", "#........##..#", "#.........#..#", "#..#......#..#",
        "#..##....##..#", "#...##..##...#", ".#...####...#.", "..##......##..",
        "....######....", ".............."),
    "dormir": (  # Z grande.
        "############..", "###########...", ".........##...", "........##....",
        ".......##.....", "......##......", ".....##.......", "....##........",
        "...##.........", "..##..........", ".###########..", ".###########..",
        "..............", ".............."),
    "limpiar": (  # Popó.
        "......##......", ".....###......", "....####......", ".....###......",
        "...#######....", "..#########...", ".###########..", "....#####.....",
        "..##########..", ".############.", "##############", "##############",
        ".############.", ".............."),
    "medicina": (  # Cruz.
        "....######....", "....######....", "....######....", "....######....",
        "##############", "##############", "##############", "##############",
        "##############", "....######....", "....######....", "....######....",
        "....######....", ".............."),
    "llamada": (  # Signo de exclamación.
        ".....####.....", ".....####.....", ".....####.....", ".....####.....",
        ".....####.....", ".....####.....", ".....####.....", ".....####.....",
        "......##......", "..............", ".....####.....", ".....####.....",
        ".....####.....", ".............."),
}


def texto_oled(texto):
    # MicroPython no incluye la tabla Unicode completa para upper().
    for original, sustituto in (("á", "A"), ("Á", "A"), ("é", "E"), ("É", "E"),
                               ("í", "I"), ("Í", "I"), ("ó", "O"), ("Ó", "O"),
                               ("ú", "U"), ("Ú", "U"), ("ü", "U"), ("Ü", "U"),
                               ("ñ", "N"), ("Ñ", "N"), ("¿", ""), ("¡", "!"),
                               ("«", '"'), ("»", '"'), ("…", "..."), ("·", "-")):
        texto = texto.replace(original, sustituto)
    return texto.upper()


class Pantalla:
    def __init__(self):
        self.bits = bytearray(ANCHO * ALTO // 8)

    def pixel(self, x, y, encendido=True):
        if 0 <= x < ANCHO and 0 <= y < ALTO:
            indice = (y // 8) * ANCHO + x
            mascara = 1 << (y % 8)
            if encendido:
                self.bits[indice] |= mascara
            else:
                self.bits[indice] &= ~mascara

    def linea(self, x1, y1, x2, y2, encendido=True):
        dx, dy = abs(x2 - x1), -abs(y2 - y1)
        paso_x = 1 if x1 < x2 else -1
        paso_y = 1 if y1 < y2 else -1
        error = dx + dy
        while True:
            self.pixel(x1, y1, encendido)
            if (x1, y1) == (x2, y2):
                return
            doble = 2 * error
            if doble >= dy:
                error += dy
                x1 += paso_x
            if doble <= dx:
                error += dx
                y1 += paso_y

    def rect(self, x, y, w, h, relleno=False, encendido=True):
        if w <= 0 or h <= 0:
            return
        if relleno:
            # El OLED almacena ocho píxeles verticales por byte. Modificar
            # cada byte una vez evita dibujar cada píxel por separado.
            izquierda, derecha = max(0, x), min(ANCHO, x + w)
            arriba, abajo = max(0, y), min(ALTO, y + h)
            if izquierda >= derecha or arriba >= abajo:
                return
            pagina = arriba // 8
            ultima = (abajo - 1) // 8
            while pagina <= ultima:
                inicio = max(arriba, pagina * 8) - pagina * 8
                fin = min(abajo, pagina * 8 + 8) - pagina * 8
                mascara = ((1 << (fin - inicio)) - 1) << inicio
                for columna in range(pagina * ANCHO + izquierda, pagina * ANCHO + derecha):
                    if encendido:
                        self.bits[columna] |= mascara
                    else:
                        self.bits[columna] &= ~mascara
                pagina += 1
            return
        for fila in range(y, y + h):
            if fila in (y, y + h - 1):
                self.linea(x, fila, x + w - 1, fila, encendido)
            else:
                self.pixel(x, fila, encendido)
                self.pixel(x + w - 1, fila, encendido)

    def sprite(self, x, y, filas, escala=1, encendido=True):
        for dy, fila in enumerate(filas):
            for dx, punto in enumerate(fila):
                if punto == "#":
                    self.rect(x + dx * escala, y + dy * escala, escala, escala,
                              relleno=True, encendido=encendido)

    def texto(self, x, y, texto, encendido=True):
        for letra in texto_oled(texto):
            for dy, fila in enumerate(FUENTE.get(letra, FUENTE["?"])):
                for dx in range(5):
                    if fila & (16 >> dx):
                        self.rect(x + dx * ESCALA_TEXTO, y + dy * ESCALA_TEXTO,
                                  ESCALA_TEXTO, ESCALA_TEXTO, relleno=True, encendido=encendido)
            x += 6 * ESCALA_TEXTO

    def centrado(self, y, texto, encendido=True):
        self.texto((ANCHO - ancho_texto(texto)) // 2, y, texto, encendido)


def ancho_texto(texto):
    return max(0, 6 * len(texto_oled(texto)) - 1) * ESCALA_TEXTO


def opcion(p, nombre):
    p.rect(2, 41, 124, 21, relleno=True)
    p.centrado(45, nombre, encendido=False)


def incubacion(segundos, animacion, total, figura=CAPULLO):
    p = Pantalla()
    movimiento = 2 if segundos <= 2 else 1
    centro = ANCHO // 2 + (movimiento if animacion % 2 else -movimiento)
    dibujar_bixie(p, figura, centro, 36)
    minutos, resto = divmod(segundos, 60)
    p.centrado(40, "{}:{:02d}".format(minutos, resto))
    p.rect(16, 58, 96, 4)
    avance = (total - segundos) * 92 // max(1, total)
    p.rect(18, 59, max(0, min(92, avance)), 2, relleno=True)
    return p


def despedida():
    p = Pantalla()
    p.centrado(1, "ADIÓS")
    p.sprite(51, 18, (".###.....###.", "#####...#####", "######.######",
                      "#############", ".###########.", "..#########..",
                      "...#######...", "....#####....", ".....###.....", "......#......"), escala=2)
    opcion(p, "OTRO HUEVO")
    return p


def dibujar_bixie(p, figura, centro, base):
    ancho = max(map(len, figura))
    escala = 2 if ancho * 2 <= ANCHO - 4 and len(figura) * 2 <= base else 1
    izquierda = centro - ancho * escala // 2
    p.sprite(izquierda, base - len(figura) * escala, figura, escala=escala)


def casa(nombre, animacion, figura, aviso="", destaca=False):
    p = Pantalla()
    if aviso:
        simbolo = SIMBOLOS_PEDIDO.get(aviso, SIMBOLOS_PEDIDO["llamada"])
        if destaca:
            p.rect(3, 3, 34, 34, relleno=True)
        p.sprite(6, 6, simbolo, escala=2, encendido=not destaca)
        dibujar_bixie(p, figura, 91, 39 - (animacion % 17 == 16))
    else:
        dibujar_bixie(p, figura, ANCHO // 2, 39 - (animacion % 17 == 16))
    opcion(p, nombre)
    return p


def submenu(titulo, nombre):
    p = Pantalla()
    p.centrado(12, titulo)
    opcion(p, nombre)
    return p


def campo(nombre, figura):
    p = Pantalla()
    lugar = texto_oled(nombre)
    dibujar_bixie(p, figura, 36, 38)
    if lugar in ("RIO", "PLAYA"):
        for y in (19, 27, 35):
            for x in (77, 97):
                p.linea(x, y, x + 8, y)
                p.linea(x + 8, y, x + 11, y - 2)
                p.linea(x + 11, y - 2, x + 15, y - 2)
    elif lugar == "CUEVA":
        puntos = ((72, 37), (81, 22), (90, 15), (101, 13), (113, 22), (123, 37))
        for (x1, y1), (x2, y2) in zip(puntos, puntos[1:]):
            p.linea(x1, y1, x2, y2)
        p.rect(89, 25, 18, 13)
    else:
        for desplazamiento in (0, 6, 12):
            delta = desplazamiento // 2
            p.linea(75, 31 + delta, 91, 20 + delta)
            p.linea(91, 20 + delta, 105, 24 + delta)
            p.linea(105, 24 + delta, 121, 17 + delta)
    opcion(p, lugar)
    return p


def entrenamiento(nombre, objetivo, ronda, aciertos):
    p = Pantalla()
    p.centrado(2, objetivo)
    p.centrado(23, "R{} {}/3".format(ronda, aciertos))
    opcion(p, nombre)
    return p


def reloj(fecha):
    p = Pantalla()
    p.centrado(8, "{:02d}:{:02d}".format(fecha[3], fecha[4]))
    p.centrado(37, "{:02d}/{:02d}/{:04d}".format(fecha[2], fecha[1], fecha[0]))
    return p


def ajustar_reloj(modo, fecha, campo, fase=0):
    p = Pantalla()
    p.centrado(1, "FECHA" if modo == "fecha" else "HORA 24H")
    if modo == "fecha":
        texto = "{:02d}/{:02d}/{:04d}".format(fecha[2], fecha[1], fecha[0])
        posiciones = ((0, 2), (3, 2), (6, 4))
    else:
        texto = "{:02d}:{:02d}".format(fecha[3], fecha[4])
        posiciones = ((0, 2), (3, 2))
    izquierda = (ANCHO - ancho_texto(texto)) // 2
    p.texto(izquierda, 23, texto)
    inicio, largo = posiciones[campo]
    x = izquierda + inicio * 6 * ESCALA_TEXTO
    p.rect(x, 39, largo * 6 * ESCALA_TEXTO - ESCALA_TEXTO, 2 if fase % 4 < 2 else 1, relleno=True)
    p.centrado(48, "A+ BOK C-")
    return p


def estado(valores, pagina=0, total=11):
    p = Pantalla()
    hambre, energia, animo = valores
    indicadores = (("HAMBRE", hambre), ("ENERGÍA", energia),
                   ("SUEÑO", 100 - energia), ("ÁNIMO", animo))
    nombre, valor = indicadores[pagina]
    p.centrado(2, nombre)
    p.centrado(24, "{}/100".format(valor))
    p.centrado(46, "{}/{}".format(pagina + 1, total))
    return p


def registro(nombre, valor, pagina, total=11):
    p = Pantalla()
    p.centrado(2, nombre)
    p.centrado(24, str(valor))
    p.centrado(46, "{}/{}".format(pagina + 1, total))
    return p


def crecimiento(etapa, cuidados, meta, segundos, etiqueta=None, forma=""):
    p = Pantalla()
    p.centrado(3, etiqueta or NOMBRES_ETAPA[etapa])
    if meta:
        p.centrado(25, "CRECE EN" if segundos else "CUIDADOS")
        minutos, resto = divmod(segundos, 60)
        p.centrado(46, "{}:{:02d}".format(minutos, resto) if segundos else "{}/{}".format(cuidados, meta))
    else:
        p.centrado(35, forma.upper() if forma and forma != "luminosa" else "ADULTA")
    return p


def mensaje(lineas, pagina, total):
    p = Pantalla()
    for i, linea in enumerate(lineas):
        p.texto(3, 16 * i, linea)
    if total > 1:
        p.linea(0, 63, ANCHO * (pagina + 1) // total - 1, 63)
    return p
