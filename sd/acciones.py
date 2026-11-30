"""Frases breves para las acciones disponibles con los botones."""

import random


FRASES = {
    "comer": (
        "Ya siento la barriga más tranquila. Gracias por la merienda.",
        "Me sentó bien ese bocado. Voy a sacudirme las migas.",
        "Qué rica merienda. Ya puedo volver a abrir la libreta.",
        "Guardé la servilleta en mi mochila. Gracias por cuidarme.",
        "La barriga está más tranquila y mi lupa me espera.",
        "Me gustó la pausa. Guardaré unas miguitas para después.",
    ),
    "sueno": (
        "Tengo sueño. Necesito descansar antes de jugar.",
        "Me vendría bien una siesta antes de explorar.",
        "Estoy cansada. ¿Me ayudas a descansar primero?",
    ),
    "dormir": (
        "Voy a dormir un rato. Nos vemos al despertar.",
        "Me acomodo para descansar. Gracias por cuidarme.",
        "Cierro los ojitos un rato. Hasta ahora.",
    ),
    "dormir_ya": (
        "Ya estoy durmiendo.",
        "Todavía estoy descansando.",
    ),
    "limpiar": (
        "¡Listo! Ya puedo andar sin pisar el popó.",
        "Mi espacio está limpio otra vez. ¡Gracias!",
        "Qué bien se siente tener todo limpio. Gracias por ayudarme.",
    ),
    "limpiar_ya": (
        "Mi espacio ya está limpio.",
        "Todo está limpio por aquí. ¡Gracias por revisar!",
    ),
    "limpiar_enferma": (
        "Gracias por limpiar. Todavía necesito medicina.",
        "Ya está limpio. Ahora necesito medicina para sentirme mejor.",
    ),
    "medicina": (
        "Ya me siento mejor. Gracias por cuidarme.",
        "La medicina me ayudó. Gracias por estar conmigo.",
        "Me estoy sintiendo mejor. Gracias por la medicina.",
    ),
    "medicina_sana": (
        "Me siento bien. Guarda la medicina para cuando la necesite.",
        "No necesito medicina ahora; me siento bien.",
    ),
    "medicina_sucio": (
        "Primero hay que limpiar mi espacio. Luego tomo la medicina.",
        "¿Limpiamos primero? Después podré tomar la medicina.",
    ),
    "corregir": (
        "Solo quería saludar. La próxima vez espero un ratito.",
        "Te llamé para saludar. La próxima vez esperaré con paciencia.",
    ),
    "corregir_necesidad": (
        "Esta vez sí necesito ayuda. Mira lo que pido en pantalla.",
        "Necesito un cuidado de verdad. Mi aviso te dice cuál.",
    ),
    "corregir_sin_llamada": (
        "Todo está bien. ¿Nos quedamos un ratito aquí?",
        "No te he llamado; todo está tranquilo por ahora.",
    ),
    "aventura_observar": (
        "Miramos con la lupa.",
        "Observamos el hallazgo con mucha atención.",
        "Acercamos la lupa para mirar los detalles.",
    ),
    "aventura_buscar": (
        "Buscamos pistas alrededor.",
        "Exploramos los alrededores en busca de pistas.",
        "Miramos alrededor para encontrar más detalles.",
    ),
    # {aciertos} se sustituye por el resultado de las tres rondas.
    "entrenar_ganar": (
        "Entrenamos: {aciertos}/3 aciertos. ¡Buen trabajo!",
        "Conseguimos {aciertos}/3 aciertos. ¡Entrenamos muy bien!",
        "Resultado: {aciertos}/3. ¡Me gustó entrenar contigo!",
    ),
    "entrenar_perder": (
        "Entrenamos: {aciertos}/3 aciertos. Practiquemos otra vez.",
        "Conseguimos {aciertos}/3 aciertos. Seguiremos practicando.",
        "Resultado: {aciertos}/3. La próxima vez lo intentamos de nuevo.",
    ),
}


class Banco:
    def __init__(self):
        self.anteriores = {}

    def generar(self, accion):
        opciones = FRASES[accion]
        anterior = self.anteriores.get(accion, -1)
        indice = random.randrange(len(opciones))
        if len(opciones) > 1 and indice == anterior:
            indice = (indice + random.randrange(1, len(opciones))) % len(opciones)
        self.anteriores[accion] = indice
        return opciones[indice]
