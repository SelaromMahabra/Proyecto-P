"""Notas de Zaid, seleccionadas del archivo propio sin cargarlo entero."""

import os
import random


MAX_ARCHIVO = 16 * 1024
MAX_NOTA = 240
RESPALDO = "Te quiero mucho. Gracias por compartir este camino conmigo. - Zaid"


class Notas:
    def __init__(self, ruta):
        self.ruta = ruta
        self.anterior = None

    def elegir(self):
        elegida = None
        cantidad = 0
        try:
            if os.stat(self.ruta)[6] > MAX_ARCHIVO:
                return RESPALDO
            with open(self.ruta, "rb") as archivo:
                for linea in archivo:
                    texto = linea.decode("utf-8").strip()
                    if not texto or texto.startswith("#") or len(texto) > MAX_NOTA or texto == self.anterior:
                        continue
                    cantidad += 1
                    if random.randint(1, cantidad) == 1:
                        elegida = texto
        except (OSError, ValueError):
            return RESPALDO
        if elegida is None:
            return self.anterior or RESPALDO
        self.anterior = elegida
        return elegida
