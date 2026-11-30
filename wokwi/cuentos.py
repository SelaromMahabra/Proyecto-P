"""Combina piezas de la SD sin cargar todo el archivo en RAM."""

import os
import random


PIEZAS = {
    "inicio": "Una mañana Tilo se subió a mi mochila y salimos a pasear",
    "lugar": "un barranco de capas claras y oscuras",
    "hallazgo": "un canto redondo lleno de motas brillantes",
    "reto": "Tilo hizo como si la lupa fuera un espejo. Me dio tanta risa que tuve que sentarme",
    "final": "Al volver guardé un poquito de galleta para Tilo",
    "juntos": "Me encantó descubrirlo contigo",
}

CAMINOS = (
    (
        ("cueva", "la entrada de una cueva", (
            ("una estalactita sobre un charco", "Las gotas van dejando minerales. Así puede crecer poco a poco."),
            ("una grieta en la roca caliza", "El agua puede disolver parte de la caliza y ensanchar grietas como esa."),
        )),
        ("río", "la orilla del río", (
            ("varios cantos redondeados", "Al moverse por el río, las piedras pueden chocar y desgastar sus bordes."),
            ("un banco de arena junto a la grava", "Cuando la corriente pierde fuerza, deja parte de lo que llevaba."),
        )),
    ),
    (
        ("barranco", "un barranco de capas rojas", (
            ("una pared con franjas de distinto grosor", "Cada capa marca una etapa en la acumulación de sedimentos."),
            ("una huella de concha en la roca", "Una concha fósil puede ser una pista de un ambiente marino antiguo."),
        )),
        ("ladera", "una ladera de roca oscura", (
            ("una roca negra llena de agujeritos", "Podrían ser huecos de burbujas de gas atrapadas al enfriarse la lava."),
            ("un fragmento con brillo de vidrio", "Algunas lavas se enfrían tan deprisa que casi no da tiempo a formar cristales."),
        )),
    ),
    (
        ("playa", "una playa al pie de un acantilado", (
            ("una capa de arena gruesa bajo otra más fina", "El tamaño de los granos da pistas sobre cómo se depositaron."),
            ("un guijarro pulido por las olas", "Las olas lo mueven de un lado a otro. Eso puede ir redondeándolo."),
        )),
        ("cerro", "un cerro con vetas claras", (
            ("una veta blanca que atravesaba la roca", "Una veta puede formarse cuando un fluido deja minerales en una grieta."),
            ("una roca con cristales claros y oscuros", "Con la lupa se nota que una roca puede reunir varios minerales."),
        )),
    ),
)


def seleccionar(ruta):
    elegidas = PIEZAS.copy()
    vistos = {}
    try:
        if os.stat(ruta)[6] > 16 * 1024:
            return elegidas
        with open(ruta, "rb") as archivo:
            for linea in archivo:
                partes = linea.decode("utf-8").strip().split("|", 1)
                if len(partes) != 2:
                    continue
                clave, texto = partes
                if clave not in PIEZAS or not 0 < len(texto) <= 120:
                    continue
                cantidad = vistos.get(clave, 0) + 1
                vistos[clave] = cantidad
                if random.randint(1, cantidad) == 1:
                    elegidas[clave] = texto
    except (OSError, ValueError):
        # La mascota puede contar un cuento con las piezas incluidas en el código.
        pass
    return elegidas


def contar(ruta):
    datos = seleccionar(ruta)
    historia = "{}. Llegamos a {} y encontré {}. {}. {}.".format(
        datos["inicio"], datos["lugar"], datos["hallazgo"], datos["reto"], datos["final"])
    return historia, datos["hallazgo"]


def explorar(ruta, camino):
    _, lugar, pistas = camino
    hallazgo, lectura = random.choice(pistas)
    datos = seleccionar(ruta)
    recuerdo = "Fuimos a {} y encontramos {}.".format(lugar, hallazgo)
    return recuerdo, "¡Mira lo que vimos! {} {}.".format(recuerdo, datos["juntos"]), lectura
