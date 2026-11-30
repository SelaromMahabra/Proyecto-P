"""Datos geológicos seleccionados de la libreta de la SD."""

import os
import random


MAX_ARCHIVO = 32 * 1024
MAX_RECIENTES = 24


class Libreta:
    def __init__(self, ruta):
        self.ruta = ruta
        self.recientes = []

    def filas(self):
        try:
            if os.stat(self.ruta)[6] > MAX_ARCHIVO:
                return
            with open(self.ruta, "rb") as archivo:
                for linea in archivo:
                    if linea.startswith(b"d|"):
                        partes = linea[2:].decode("utf-8").strip().split("|", 3)
                        if len(partes) == 4 and all(partes):
                            yield partes
        except (OSError, ValueError):
            return

    def elegir(self):
        elegida = None
        prioridad_mejor = 3
        cantidad = 0
        anterior = self.recientes[-1] if self.recientes else None
        for indice, (temas, dato, detalle, fuente) in enumerate(self.filas()):
            prioridad = 0 if indice not in self.recientes else (2 if indice == anterior else 1)
            if prioridad > prioridad_mejor:
                continue
            if prioridad < prioridad_mejor:
                prioridad_mejor = prioridad
                cantidad = 0
            cantidad += 1
            if random.randint(1, cantidad) == 1:
                elegida = (indice, temas.split(",")[0], dato, detalle, fuente)
        if elegida is None:
            return None
        indice, tema, dato, detalle, fuente = elegida
        if indice in self.recientes:
            self.recientes.remove(indice)
        self.recientes.append(indice)
        if len(self.recientes) > MAX_RECIENTES:
            self.recientes.pop(0)
        return tema, dato, detalle, fuente
