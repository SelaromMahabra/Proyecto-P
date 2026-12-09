"""Bixie en Wokwi: Pico W, OLED, tres botones y buzzer, sin microSD."""
import time
import select
import sys
from machine import Pin, I2C, PWM, RTC
import mascota
import oled
import sprites

# La fecha del RTC es solo la base del tiempo de la simulación. La hora que
# ajustas con los botones se guarda por separado y no modifica el progreso.
memoria_reloj = mascota.Memoria("/" + mascota.ARCHIVO_MEMORIA)
PRIMERA_PARTIDA = memoria_reloj.vida is None
ahora_reloj = int(time.time())
if time.gmtime(ahora_reloj)[0] < 2024:
    if memoria_reloj.actividad:
        fecha = time.localtime(memoria_reloj.actividad)
        RTC().datetime((fecha[0], fecha[1], fecha[2], fecha[6],
                        fecha[3], fecha[4], fecha[5], 0))
    else:
        RTC().datetime((2026, 1, 1, 3, 0, 0, 0, 0))
elif memoria_reloj.actividad > ahora_reloj:
    fecha = time.localtime(memoria_reloj.actividad)
    RTC().datetime((fecha[0], fecha[1], fecha[2], fecha[6],
                    fecha[3], fecha[4], fecha[5], 0))

TONOS = {
    "comer": ((880, 125),),
    "jugar": ((1050, 75), (1320, 90)),
    "dormir": ((1175, 85), (988, 90), (825, 100)),
    "limpiar": ((1260, 70), (1260, 70)),
    "medicina": ((1560, 80), (1175, 80), (1560, 100)),
    "llamada": ((1660, 95),),
}
TONOS_EVOLUCION = ((880, 65), (1100, 65), (1390, 90))
INACTIVIDAD_MS = 15_000
RELOJ_MS = 15_000
RECORDATORIO_MS = 3_600_000
PARPADEO_MS = 8_000
PAUSA_NOTAS_MS = 240
PAUSA_AVISOS_MS = 2_000
LECTURA_FINAL_MS = 8_000
MAX_TECLAS_POR_CICLO = 8


def dias_mes(ano, mes):
    if mes == 2:
        bisiesto = ano % 4 == 0 and (ano % 100 != 0 or ano % 400 == 0)
        return 29 if bisiesto else 28
    return 30 if mes in (4, 6, 9, 11) else 31


def sincronizar_rtc(marca):
    fecha = time.localtime(marca)
    RTC().datetime((fecha[0], fecha[1], fecha[2], fecha[6],
                    fecha[3], fecha[4], fecha[5], 0))


class EditorReloj:
    def __init__(self, fecha, modos):
        self.fecha = list(fecha)
        self.modos = modos
        self.indice = 0
        self.campo = 0
        self.finalizado = False

    def modo(self):
        return self.modos[self.indice]

    def pulsar(self, boton):
        if boton == "b":
            self.campo += 1
            if self.campo >= (3 if self.modo() == "fecha" else 2):
                self.campo = 0
                self.indice += 1
                self.finalizado = self.indice == len(self.modos)
            return
        if boton not in ("a", "c"):
            return
        paso = 1 if boton == "a" else -1
        f = self.fecha
        if self.modo() == "hora":
            indice = 3 if self.campo == 0 else 4
            f[indice] = (f[indice] + paso) % (24 if indice == 3 else 60)
        elif self.campo == 0:
            f[2] = (f[2] - 1 + paso) % dias_mes(f[0], f[1]) + 1
        else:
            if self.campo == 1:
                f[1] = (f[1] - 1 + paso) % 12 + 1
            else:
                f[0] = 2024 + (f[0] - 2024 + paso) % 76
            f[2] = min(f[2], dias_mes(f[0], f[1]))

    def marca(self, segundo):
        f = self.fecha
        # El orden de time.mktime en MicroPython es año, mes, día, hora,
        # minuto, segundo, día de la semana y día del año.
        return time.mktime((f[0], f[1], f[2], f[3], f[4], segundo, 0, 0))


def paginas_de(texto):
    palabras = oled.texto_oled(texto).split()
    lineas = []
    linea = ""
    for palabra in palabras:
        while len(palabra) > oled.CARACTERES_POR_LINEA:
            if linea:
                lineas.append(linea)
                linea = ""
            lineas.append(palabra[:oled.CARACTERES_POR_LINEA])
            palabra = palabra[oled.CARACTERES_POR_LINEA:]
        if linea and len(linea) + 1 + len(palabra) > oled.CARACTERES_POR_LINEA:
            lineas.append(linea)
            linea = palabra
        else:
            linea = linea + " " + palabra if linea else palabra
    if linea:
        lineas.append(linea)
    return [lineas[i:i + oled.LINEAS_POR_PAGINA]
            for i in range(0, len(lineas), oled.LINEAS_POR_PAGINA)]


def recuperar_bixie():
    if PRIMERA_PARTIDA:
        return None
    bixie = mascota.iniciar(ruta="/" + mascota.ARCHIVO_MEMORIA, carpeta_sd="")
    bixie.actualizar()
    return bixie


class Simulador:
    def __init__(self):
        self.i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=400_000)
        if 0x3c not in self.i2c.scan():
            raise RuntimeError("No se detecta el OLED en 0x3c. Revisa SDA y SCL.")
        for valor in (0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40,
                      0x8D, 0x14, 0x20, 0x00, 0xA1, 0xC8, 0xDA, 0x12,
                      0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF):
            self.comando(valor)
        self.pantalla_encendida = True
        self.transferencia = bytearray(1025)
        self.transferencia[0] = 0x40
        self.bits_previos = None

        self.botones = [(letra, Pin(pin, Pin.IN, Pin.PULL_UP))
                        for letra, pin in (("a", 2), ("b", 3), ("c", 4))]
        self.estados = {letra: [False, None] for letra, _ in self.botones}
        self.consola = select.poll()
        self.consola.register(sys.stdin, select.POLLIN)
        self.buffer_consola = ""
        self.buzzer = PWM(Pin(15))
        self.buzzer.duty_u16(0)
        self.sonido = ()
        self.indice_nota = 0
        self.fin_nota = None
        self.inicio_nota = None

        self.bixie = None
        self.editor = EditorReloj(time.localtime(), ("fecha", "hora")) if PRIMERA_PARTIDA else None
        self.error_inicio = None
        self.paginas = []
        self.pagina = 0
        self.vista_estado = None
        self.estado_pantalla = "normal"
        self.ultima_actividad = time.ticks_ms()
        self.apagar_tras_dialogo = False
        self.fase = 0
        self.etapa_vista = 0
        self.pedidos_vistos = []
        self.cola_alertas = []
        self.siguiente_aviso = None
        self.aviso_disponible = None
        self.parpadeo_hasta = None
        self.ultimo_dibujo = time.ticks_ms()
        if not PRIMERA_PARTIDA:
            try:
                self.bixie = recuperar_bixie()
                self.etapa_vista = self.bixie.etapa
            except (ValueError, OSError, OverflowError) as error:
                self.error_inicio = str(error)
        self.actualizar_pantalla()
        print("Consola USB o botones: A subir/mover, B confirmar, C bajar/volver.")

    def comando(self, valor):
        self.i2c.writeto(0x3c, bytes((0x80, valor)))

    def iniciar_tono(self, notas):
        if self.sonido:
            return False
        self.sonido = notas
        self.indice_nota = 0
        self.inicio_nota = time.ticks_ms()
        self.fin_nota = None
        return True

    def actualizar_tono(self, ahora):
        if not self.sonido:
            return
        if self.fin_nota is not None and time.ticks_diff(ahora, self.fin_nota) >= 0:
            self.buzzer.duty_u16(0)
            self.fin_nota = None
            self.indice_nota += 1
            if self.indice_nota >= len(self.sonido):
                self.sonido = ()
                self.inicio_nota = None
            else:
                self.inicio_nota = time.ticks_add(ahora, PAUSA_NOTAS_MS)
        if self.sonido and self.fin_nota is None and self.inicio_nota is not None:
            if time.ticks_diff(ahora, self.inicio_nota) >= 0:
                frecuencia, duracion = self.sonido[self.indice_nota]
                self.buzzer.freq(frecuencia)
                self.buzzer.duty_u16(16000)
                self.fin_nota = time.ticks_add(ahora, duracion)
                self.inicio_nota = None

    def cerrar_dialogo(self):
        self.paginas, self.pagina = [], 0
        self.bixie.turno("c")
        if self.apagar_tras_dialogo:
            self.apagar_tras_dialogo = False
            if self.bixie.durmiendo:
                self.estado_pantalla = "apagada"

    def actualizar_dialogo(self, ahora):
        if (self.paginas and self.pagina == len(self.paginas) - 1
                and not self.bixie.muerta
                and time.ticks_diff(ahora, self.ultima_actividad) >= LECTURA_FINAL_MS):
            self.cerrar_dialogo()
            self.ultima_actividad = ahora

    def pulsar(self, boton):
        self.ultima_actividad = time.ticks_ms()
        if self.bixie is not None and self.estado_pantalla == "apagada":
            self.estado_pantalla = "reloj"
            self.actualizar_pantalla()
            return
        if self.bixie is not None and self.estado_pantalla == "reloj":
            self.estado_pantalla = "normal"
            self.paginas, self.pagina, self.vista_estado = [], 0, None
            self.bixie.turno("c")
            self.actualizar_pantalla()
            return
        if self.error_inicio:
            if boton == "b":
                self.error_inicio = None
                self.editor = EditorReloj(time.localtime(), ("fecha", "hora"))
            self.actualizar_pantalla()
            return
        if self.editor is not None:
            self.editor.pulsar(boton)
            if self.editor.finalizado:
                try:
                    segundo = (time.localtime(self.bixie.hora_reloj())[5]
                               if self.bixie is not None else time.localtime()[5])
                    nuevo = self.editor.marca(segundo)
                    if self.bixie is None:
                        if PRIMERA_PARTIDA:
                            sincronizar_rtc(nuevo)
                        self.bixie = mascota.iniciar(ruta="/" + mascota.ARCHIVO_MEMORIA,
                                                     carpeta_sd="", hora_manual=nuevo)
                        self.bixie.actualizar()
                        self.etapa_vista = self.bixie.etapa
                        if self.bixie.durmiendo:
                            self.estado_pantalla = "apagada"
                    else:
                        self.bixie.ajustar_reloj(nuevo)
                        self.bixie.turno("c")
                    self.editor = None
                except (ValueError, OSError, OverflowError) as error:
                    print("No se pudo iniciar Bixie:", error)
                    self.editor = None
                    self.error_inicio = str(error)
            self.actualizar_pantalla()
            return

        estaba_muerta = self.bixie.muerta
        self.bixie.actualizar()
        if self.bixie.muerta:
            if estaba_muerta and boton == "b":
                self.bixie.turno("b")
                self.etapa_vista = self.bixie.etapa
                self.paginas, self.pagina, self.vista_estado = [], 0, None
                self.pedidos_vistos, self.cola_alertas = [], []
                self.siguiente_aviso = None
                self.aviso_disponible = None
                self.parpadeo_hasta = None
            self.actualizar_pantalla()
            return
        if self.bixie.segundos_eclosion() > 0:
            return
        etapa = self.bixie.etapa
        submenu = self.bixie.submenu
        estaba_durmiendo = self.bixie.durmiendo
        if self.paginas:
            if boton in ("a", "b") and self.pagina + 1 < len(self.paginas):
                self.pagina += 1
            else:
                self.cerrar_dialogo()
        elif self.vista_estado is not None:
            if boton == "a":
                self.vista_estado = (self.vista_estado + 1) % 11
            else:
                self.vista_estado = None
                self.bixie.turno("c")
        elif boton == "b" and etapa == 4 and submenu is None and self.bixie.juego is None:
            self.paginas = paginas_de(self.bixie.turno("b"))
            self.pagina = 0
        elif (boton == "b" and submenu is None and self.bixie.juego is None
              and mascota.ACCIONES[self.bixie.opcion_menu][1] == "/estado"):
            self.vista_estado = 0
        elif boton == "b" and submenu == "/config":
            seleccion = mascota.SUBMENUS[submenu][self.bixie.opcion_submenu][1]
            modo = "fecha" if seleccion == "/fecha" else "hora"
            self.editor = EditorReloj(time.localtime(self.bixie.hora_reloj()), (modo,))
        else:
            respuesta = self.bixie.turno(boton)
            if not estaba_durmiendo and self.bixie.durmiendo:
                self.apagar_tras_dialogo = True
            if boton == "b" and self.bixie.juego is None and self.bixie.submenu == submenu:
                self.paginas = paginas_de(respuesta)
                self.pagina = 0
        if self.apagar_tras_dialogo and not self.paginas:
            self.apagar_tras_dialogo = False
            if self.bixie.durmiendo:
                self.estado_pantalla = "apagada"
        if self.bixie.etapa == etapa:
            self.iniciar_tono(((1100 if boton == "b" else 960, 30),))
        self.actualizar_pantalla()

    def pedido_visible(self):
        pedidos = self.bixie.pedidos
        return pedidos[(self.fase // 14) % len(pedidos)] if pedidos else None

    def revisar_pedidos(self, ahora):
        pedidos = self.bixie.pedidos
        nuevos = [p for p in pedidos if p not in self.pedidos_vistos]
        self.pedidos_vistos = pedidos[:]
        if nuevos:
            self.fase = 0
            self.parpadeo_hasta = time.ticks_add(ahora, PARPADEO_MS)
        self.cola_alertas = [p for p in self.cola_alertas if p in pedidos]
        self.cola_alertas.extend(nuevos)
        disponible = self.aviso_disponible is None or time.ticks_diff(ahora, self.aviso_disponible) >= 0
        if not disponible:
            return
        if self.cola_alertas:
            if self.iniciar_tono(TONOS[self.cola_alertas[0]]):
                self.cola_alertas.pop(0)
                self.aviso_disponible = time.ticks_add(ahora, PAUSA_AVISOS_MS)
                self.siguiente_aviso = time.ticks_add(ahora, RECORDATORIO_MS)
        elif pedidos and (self.siguiente_aviso is None or time.ticks_diff(ahora, self.siguiente_aviso) >= 0):
            if self.iniciar_tono(TONOS[self.pedido_visible()]):
                self.aviso_disponible = time.ticks_add(ahora, PAUSA_AVISOS_MS)
                self.siguiente_aviso = time.ticks_add(ahora, RECORDATORIO_MS)
                self.parpadeo_hasta = time.ticks_add(ahora, PARPADEO_MS)

    def cuadro(self):
        if self.estado_pantalla == "reloj":
            return oled.reloj(time.localtime(self.bixie.hora_reloj()))
        if self.error_inicio:
            return oled.mensaje(["ERROR", "RELOJ", "B REINTENTA"], 0, 1)
        if self.editor is not None:
            return oled.ajustar_reloj(self.editor.modo(), self.editor.fecha,
                                      self.editor.campo, self.fase)
        if self.bixie.muerta:
            return oled.despedida()
        restantes = self.bixie.segundos_eclosion()
        if restantes > 0:
            return oled.incubacion(restantes, self.fase, mascota.SEGUNDOS_INCUBACION, sprites.GEMA)
        if self.paginas:
            return oled.mensaje(self.paginas[self.pagina], self.pagina, len(self.paginas))
        if self.vista_estado is not None and self.vista_estado < 4:
            return oled.estado(self.bixie.memoria.estado, self.vista_estado)
        if self.vista_estado is not None and 5 <= self.vista_estado < 8:
            nombres = ("FALTAS", "DISCIPLINA", "VICTORIAS")
            valores = (self.bixie.faltas, self.bixie.disciplina, self.bixie.entrenamientos)
            indice = self.vista_estado - 5
            return oled.registro(nombres[indice], valores[indice], self.vista_estado)
        if self.vista_estado is not None and self.vista_estado >= 8:
            indice = self.vista_estado - 8
            nombre = ("COMIDAS", "SIESTAS", "JUEGOS")[indice]
            accion, meta = mascota.METAS_CUIDADO[indice]
            valor = "{}/{}".format(self.bixie.progreso_cuidados[accion], meta)
            return oled.registro(nombre, valor, self.vista_estado)
        etapa = self.bixie.etapa
        if self.vista_estado == 4:
            if etapa == 4:
                return oled.mensaje(["CAPULLO", "LISTA", "B SALIR"], 0, 1)
            tiene_metas = etapa in mascota.ETAPAS_CON_METAS
            meta = len(mascota.METAS_CUIDADO) if tiene_metas else (1 if 0 < etapa < 5 else 0)
            cuidados = (sum(self.bixie.progreso_cuidados[a] >= m for a, m in mascota.METAS_CUIDADO)
                        if tiene_metas else 0)
            segundos = 0
            if meta and not tiene_metas:
                limite = self.bixie.etapa_desde + mascota.DURACION_ETAPA[etapa]
                segundos = max(1, limite - self.bixie.ahora())
            etiqueta = ("JUV CLARA" if self.bixie.ruta == "clara" else "JUV SOMBRA") if etapa == 3 else None
            return oled.crecimiento(etapa, cuidados, meta, segundos, etiqueta,
                                    self.bixie.forma if etapa == 5 else "")

        acciones, seleccion = self.bixie.opciones_actuales()
        nombre = acciones[seleccion][0]
        figuras = (sprites.GEMA, sprites.ECLOSIONADA, sprites.LARVA,
                   oled.JUVENIL_CLARA, oled.CAPULLO_NUEVO, oled.POLILLA_LUMINOSA)
        figura = figuras[etapa]
        if etapa == 3 and self.bixie.ruta == "sombra":
            figura = oled.JUVENIL_SOMBRA
        elif etapa == 5 and self.bixie.forma == "serena":
            figura = sprites.POLILLA
        elif etapa == 5 and self.bixie.forma == "nocturna":
            figura = oled.POLILLA_NOCTURNA
        if self.bixie.juego:
            if self.bixie.tipo_juego == "entrenamiento":
                return oled.entrenamiento(nombre, self.bixie.objetivo,
                                          self.bixie.ronda, self.bixie.aciertos)
            return oled.campo(nombre, figura)
        if self.bixie.submenu:
            titulo = "Conversar" if self.bixie.submenu == "/charla" else self.bixie.submenu[1:]
            return oled.submenu(titulo, nombre)
        pedido = self.pedido_visible()
        ahora = time.ticks_ms()
        destaca = (pedido and self.fase % 6 < 2 and self.parpadeo_hasta is not None
                   and time.ticks_diff(self.parpadeo_hasta, ahora) > 0)
        if etapa == 4:
            nombre = "B SALIR"
        return oled.casa(nombre, self.fase, figura, pedido or "", destaca)

    def actualizar_pantalla(self):
        if self.estado_pantalla == "apagada":
            if self.pantalla_encendida:
                self.comando(0xAE)
                self.pantalla_encendida = False
            return
        if not self.pantalla_encendida:
            self.comando(0xAF)
            self.pantalla_encendida = True
            self.bits_previos = None
        pantalla = self.cuadro()
        if pantalla.bits == self.bits_previos:
            return
        for valor in (0x21, 0, 127, 0x22, 0, 7):
            self.comando(valor)
        self.transferencia[1:] = pantalla.bits
        self.i2c.writeto(0x3c, self.transferencia)
        self.bits_previos = pantalla.bits

    def procesar_comando_consola(self, texto):
        texto = texto.strip()
        if not texto:
            return
        if texto.lower() in ("a", "b", "c"):
            self.pulsar(texto.lower())
            return
        if self.bixie is None:
            print("Bixie todavía no está lista; termina primero el ajuste de fecha y hora.")
            return
        respuesta = self.bixie.turno(texto)
        print("Bixie:", respuesta)
        self.paginas = paginas_de(respuesta)
        self.pagina = 0
        self.vista_estado = None
        self.estado_pantalla = "normal"
        self.apagar_tras_dialogo = False
        self.ultima_actividad = time.ticks_ms()
        self.actualizar_pantalla()

    def leer_consola(self):
        # Leer por líneas permite enviar comandos sin bloquear la animación.
        for _ in range(MAX_TECLAS_POR_CICLO):
            eventos = self.consola.poll(0)
            if not eventos or not eventos[0][1] & select.POLLIN:
                return
            tecla = sys.stdin.read(1)
            if tecla in ("\r", "\n"):
                self.procesar_comando_consola(self.buffer_consola)
                self.buffer_consola = ""
            elif tecla in ("\b", "\x7f"):
                self.buffer_consola = self.buffer_consola[:-1]
            elif tecla >= " " and len(self.buffer_consola) < mascota.MAX_TEXTO:
                self.buffer_consola += tecla

    def ciclo(self):
        ahora = time.ticks_ms()
        self.actualizar_tono(ahora)
        self.leer_consola()
        for letra, pin in self.botones:
            estado = self.estados[letra]
            lectura = pin.value()
            if lectura == 0:
                estado[1] = None
                if not estado[0]:
                    estado[0] = True
                    self.pulsar(letra)
            elif estado[0]:
                if estado[1] is None:
                    estado[1] = ahora
                elif time.ticks_diff(ahora, estado[1]) >= 30:
                    estado[0], estado[1] = False, None
        if time.ticks_diff(ahora, self.ultimo_dibujo) < 220:
            return
        self.ultimo_dibujo = ahora
        if self.bixie is not None:
            estaba_muerta = self.bixie.muerta
            self.bixie.actualizar()
            self.actualizar_dialogo(ahora)
            if (self.estado_pantalla == "apagada" and not self.bixie.durmiendo
                    and (self.bixie.pedidos or (not estaba_muerta and self.bixie.muerta))):
                self.estado_pantalla = "normal"
                self.paginas, self.pagina, self.vista_estado = [], 0, None
                self.bixie.turno("c")
            inactivo = time.ticks_diff(ahora, self.ultima_actividad)
            if self.estado_pantalla == "reloj":
                if inactivo >= RELOJ_MS:
                    self.estado_pantalla = "apagada"
            elif (self.estado_pantalla == "normal" and self.editor is None
                  and not self.error_inicio and not self.bixie.muerta and not self.paginas
                  and not self.bixie.juego and (self.bixie.durmiendo or not self.bixie.pedidos)
                  and inactivo >= INACTIVIDAD_MS):
                self.estado_pantalla = "apagada"
            if self.etapa_vista != self.bixie.etapa:
                self.etapa_vista = self.bixie.etapa
                if not self.bixie.muerta:
                    self.iniciar_tono(TONOS_EVOLUCION)
            self.revisar_pedidos(ahora)
        self.actualizar_pantalla()
        self.fase = (self.fase + 1) % 210


if __name__ in ("__main__", "main"):
    simulador = Simulador()
    while True:
        simulador.ciclo()
        time.sleep_ms(10)
