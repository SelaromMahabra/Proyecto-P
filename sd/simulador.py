"""Ventana de escritorio para ensayar la pantalla y los botones de Bixie."""

import ctypes
import calendar
import math
import sys
import textwrap
import threading
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import simpledialog

if __package__:
    from . import oled
    from . import mascota as nucleo
else:
    import oled
    import mascota as nucleo

try:
    import winsound
except ImportError:
    winsound = None


DIAGONAL_OLED = 0.96
MM_POR_PULGADA = 25.4
FONDO = "#0b1011"
CAJA = "#1b2728"
BORDE = "#415253"
CLARO = "#d8eae0"
SUAVE = "#9bb4ae"
MENTA = "#a9d6bd"
TONOS_PEDIDO = {
    "comer": ((880, 125),),
    "jugar": ((1050, 75), (1320, 90)),
    "dormir": ((1175, 85), (988, 90), (825, 100)),
    "limpiar": ((1260, 70), (1260, 70)),
    "medicina": ((1560, 80), (1175, 80), (1560, 100)),
    "llamada": ((1660, 95),),
}
TONOS_EVOLUCION = ((880, 65), (1100, 65), (1390, 90))
PAUSA_NOTAS = 0.24
PAUSA_AVISOS = 2.0
RECORDATORIO = 3 * nucleo.HORA_VIDA if nucleo.PRUEBA_WINDOWS else 60 * 60
DURACION_PARPADEO = 8
INACTIVIDAD_PANTALLA = 15
TIEMPO_SALVAPANTALLA = 15
LECTURA_FINAL = 8
ARCHIVOS_SPRITES = (
    "bixita_gema.png", "bixita_eclosion.png", "bixita_capullo.png", "bixita_polilla.png",
)


def habilitar_dpi_windows():
    if sys.platform == "win32":
        usuario = ctypes.windll.user32
        try:
            usuario.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # Per-Monitor V2.
        except AttributeError:
            usuario.SetProcessDPIAware()


def detectar_monitor(raiz):
    if sys.platform == "win32":
        buscar_monitor = ctypes.windll.user32.MonitorFromWindow
        buscar_monitor.argtypes = (ctypes.c_void_p, ctypes.c_uint)
        buscar_monitor.restype = ctypes.c_void_p
        return buscar_monitor(raiz.winfo_id(), 2)  # El monitor más cercano a la ventana.
    return None


def densidad_monitor(raiz, monitor):
    if monitor:
        try:
            consultar = ctypes.windll.shcore.GetDpiForMonitor
        except (AttributeError, OSError):
            pass
        else:
            ppp_x, ppp_y = ctypes.c_uint(), ctypes.c_uint()
            resultado = consultar(ctypes.c_void_p(monitor), 2, ctypes.byref(ppp_x), ctypes.byref(ppp_y))
            if resultado == 0 and ppp_x.value and ppp_y.value:
                return ppp_x.value, ppp_y.value
    ppp = raiz.winfo_fpixels("1i")
    return ppp, ppp


def tamano_en_pixeles(ppp_x, ppp_y):
    pulgadas_por_pixel = DIAGONAL_OLED / math.hypot(oled.ANCHO, oled.ALTO)
    return (round(oled.ANCHO * pulgadas_por_pixel * ppp_x),
            round(oled.ALTO * pulgadas_por_pixel * ppp_y))


def interpretar_fecha(texto, hoy=None):
    texto = texto.strip()
    hoy = hoy or datetime.now()
    for formato in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%H:%M:%S", "%H:%M"):
        try:
            fecha = datetime.strptime(texto, formato)
        except ValueError:
            continue
        if formato.startswith("%H"):
            fecha = fecha.replace(year=hoy.year, month=hoy.month, day=hoy.day)
        if not formato.endswith("%S"):
            # Conservar los segundos evita retroceder al comienzo del minuto
            # al reabrir una partida cuya última acción fue hace unos segundos.
            fecha = fecha.replace(second=hoy.second)
        if fecha.year < 2024:
            raise ValueError("La fecha debe ser de 2024 o posterior.")
        return int(fecha.timestamp())
    raise ValueError("Usa HH:MM o DD/MM/AAAA HH:MM; también puedes añadir segundos.")


class EditorReloj:
    """Edita fecha y hora con A (subir), B (confirmar) y C (bajar)."""

    def __init__(self, fecha, modos):
        self.fecha = fecha
        self.modos = tuple(modos)
        self.modo_indice = 0
        self.campo = 0
        self.finalizado = False

    @property
    def modo(self):
        return self.modos[self.modo_indice]

    def pulsar(self, boton):
        if boton == "b":
            self.campo += 1
            if self.campo >= (3 if self.modo == "fecha" else 2):
                self.campo = 0
                self.modo_indice += 1
                self.finalizado = self.modo_indice == len(self.modos)
            return
        if boton not in ("a", "c"):
            return
        paso = 1 if boton == "a" else -1
        f = self.fecha
        if self.modo == "hora":
            if self.campo == 0:
                self.fecha = f.replace(hour=(f.hour + paso) % 24)
            else:
                self.fecha = f.replace(minute=(f.minute + paso) % 60)
            return
        if self.campo == 0:
            maximo = calendar.monthrange(f.year, f.month)[1]
            self.fecha = f.replace(day=(f.day - 1 + paso) % maximo + 1)
        else:
            mes = (f.month - 1 + paso) % 12 + 1 if self.campo == 1 else f.month
            ano = 2024 + (f.year - 2024 + paso) % 76 if self.campo == 2 else f.year
            dia = min(f.day, calendar.monthrange(ano, mes)[1])
            self.fecha = f.replace(year=ano, month=mes, day=dia)

    def marca(self, segundo):
        return int(self.fecha.replace(second=segundo, microsecond=0).timestamp())


class Calibracion(simpledialog.Dialog):
    def __init__(self, raiz, ancho_referencia):
        self.ancho_referencia = ancho_referencia
        super().__init__(raiz, "Calibrar tamaño del OLED")

    def body(self, marco):
        tk.Label(marco, text="Mide con una regla la distancia entre las dos marcas de la línea.",
                 wraplength=300).pack(pady=(6, 2))
        linea = tk.Canvas(marco, width=self.ancho_referencia + 32, height=28, highlightthickness=0)
        linea.pack()
        final = 16 + self.ancho_referencia
        linea.create_line(16, 14, final, 14, width=2)
        for x in (16, final):
            linea.create_line(x, 6, x, 22, width=1)
        tk.Label(marco, text="Distancia medida en milímetros").pack()
        self.entrada = tk.Entry(marco, width=12)
        self.entrada.pack(pady=4)
        self.error = tk.Label(marco)
        self.error.pack()
        return self.entrada

    def validate(self):
        try:
            mm = float(self.entrada.get().replace(",", "."))
        except ValueError:
            mm = 0
        if not 15 <= mm <= 150:
            self.error.configure(text="Introduce una medida entre 15 y 150 mm.")
            return False
        self.result = mm
        return True


def cargar_sprite(raiz, ruta, respaldo, ancho_maximo):
    try:
        imagen = tk.PhotoImage(master=raiz, file=str(ruta))
    except tk.TclError:
        return respaldo

    ancho, alto = imagen.width(), imagen.height()
    if not (0 < ancho <= ancho_maximo and 0 < alto <= 23):
        return respaldo

    filas = []
    for y in range(alto):
        fila = []
        for x in range(ancho):
            encendido = False
            if not imagen.transparency_get(x, y):
                r, g, b = imagen.get(x, y)
                encendido = 299 * r + 587 * g + 114 * b >= 128000
            fila.append("#" if encendido else ".")
        filas.append("".join(fila))
    return tuple(filas) if any("#" in fila for fila in filas) else respaldo


class Simulador:
    def __init__(self, raiz, bixie=None, sonido=True, ruta=None, carpeta_sd=None):
        self.raiz = raiz
        self.bixie = bixie
        self.ruta = ruta
        self.carpeta_sd = carpeta_sd if carpeta_sd is not None else bixie.carpeta_sd
        self.editor_reloj = EditorReloj(datetime.now(), ("fecha", "hora")) if bixie is None else None
        self.error_inicio = None
        carpeta_sprites = Path(self.carpeta_sd) / "sprites"
        figuras_originales = tuple(
            cargar_sprite(raiz, carpeta_sprites / archivo, respaldo, oled.ANCHO - 4 if i == 0 else 34)
            for i, (archivo, respaldo) in enumerate(zip(ARCHIVOS_SPRITES,
                                                       (oled.CAPULLO, oled.ECLOSION, oled.CAPULLO, oled.POLILLA)))
        )
        self.polilla_serena = figuras_originales[3]
        self.polilla_luminosa = cargar_sprite(raiz, carpeta_sprites / "bixita_PolillaSerena.png",
                                              oled.POLILLA_LUMINOSA, 34)
        self.figuras = (figuras_originales[0], figuras_originales[1], figuras_originales[2],
                        oled.JUVENIL_CLARA, oled.CAPULLO_NUEVO, self.polilla_luminosa)
        self.polilla_nocturna = cargar_sprite(raiz, carpeta_sprites / "bixita_PolillaNocturna.png",
                                              oled.POLILLA_NOCTURNA, 34)
        self.sonido_activo = sonido and winsound is not None
        self.hilo_sonido = None
        self.fase = 0
        self.parpadeo_hasta = 0.0
        self.etapa_vista = bixie.etapa if bixie else 0
        self.pedidos_vistos = []
        self.cola_alertas = []
        self.siguiente_pitido = 0.0
        self.aviso_disponible_en = 0.0
        self.paginas = []
        self.pagina = 0
        self.vista_estado = None
        self.estado_pantalla = "normal"
        self.ultima_actividad = time.monotonic()
        self.apagar_tras_dialogo = False
        self.foto = None
        self.bits_previos = None
        self.tamano_oled = None
        self.calibraciones = {}

        raiz.title("Bixie")
        raiz.resizable(False, False)
        self.lienzo = tk.Canvas(raiz, background=FONDO, highlightthickness=0)
        self.lienzo.pack(fill="both", expand=True)
        self.monitor = detectar_monitor(raiz)
        self.densidad = densidad_monitor(raiz, self.monitor)
        self.ajustar_tamano()
        raiz.bind("<Configure>", self.cambio_monitor)
        raiz.bind("<KeyPress>", self.tecla)
        raiz.bind("<Escape>", lambda _evento: self.pulsar("c"))
        self.ciclo()

    def ajustar_tamano(self):
        tamano = tamano_en_pixeles(*self.densidad)
        if tamano != self.tamano_oled:
            self.tamano_oled = tamano
            self.bits_previos = None
            self.dibujar_caja()
            self.redibujar()

    def cambio_monitor(self, evento):
        if evento.widget is self.raiz:
            monitor = detectar_monitor(self.raiz)
            if monitor != self.monitor:
                self.monitor = monitor
                self.densidad = self.calibraciones.get(monitor) or densidad_monitor(self.raiz, monitor)
                self.ajustar_tamano()

    def calibrar(self, _evento=None):
        ppp_x, ppp_y = self.densidad
        ancho = round(50 * ppp_x / MM_POR_PULGADA)
        medida = Calibracion(self.raiz, ancho).result
        if medida is not None:
            factor = ancho * MM_POR_PULGADA / (medida * ppp_x)
            self.densidad = (ppp_x * factor, ppp_y * factor)
            self.calibraciones[self.monitor] = self.densidad
            self.ajustar_tamano()

    def borde_redondo(self, x, y, derecha, abajo, radio, **opciones):
        self.lienzo.create_polygon(
            x+radio, y, derecha-radio, y, derecha, y, derecha, y+radio,
            derecha, abajo-radio, derecha, abajo, derecha-radio, abajo,
            x+radio, abajo, x, abajo, x, abajo-radio, x, y+radio, x, y,
            smooth=True, splinesteps=20, **opciones,
        )

    def dibujar_caja(self):
        c = self.lienzo
        ancho_oled, alto_oled = self.tamano_oled
        ancho = max(300, ancho_oled + 92)
        centro = ancho // 2
        x_oled = (ancho - ancho_oled) // 2
        y_oled = 78
        y_botones = y_oled + alto_oled + 52
        base = y_botones + 50
        self.raiz.geometry("{}x{}".format(ancho, base + 34))
        c.delete("all")
        self.borde_redondo(18, 20, ancho - 18, base + 5, 31, fill="#080c0d", outline="")
        self.borde_redondo(18, 14, ancho - 18, base, 31, fill=CAJA, outline=BORDE, width=2)
        self.borde_redondo(23, 19, ancho - 23, base - 5, 26, fill="", outline="#263638")
        c.create_text(40, 40, text="BIXIE", anchor="w", fill=CLARO, font=("Consolas", -22, "bold"))
        c.create_text(ancho - 40, 41, text="SSD1315", anchor="e", fill=SUAVE, font=("Consolas", -12))

        self.borde_redondo(x_oled - 13, y_oled - 13, x_oled + ancho_oled + 13, y_oled + alto_oled + 13,
                           9, fill="#080b0c", outline="#374747", width=2)
        c.create_rectangle(x_oled - 1, y_oled - 1, x_oled + ancho_oled, y_oled + alto_oled,
                           fill="#000000", outline="#0d1617")
        self.pantalla = c.create_image(x_oled, y_oled, anchor="nw")
        c.create_text(centro, y_oled + alto_oled + 25, text="0,96″ · 128 × 64", fill=SUAVE,
                      font=("Segoe UI", -12))

        botones = (("a", centro - 64, "MOVER"), ("b", centro, "OK"), ("c", centro + 64, "VOLVER"))
        for clave, x, etiqueta in botones:
            marca = "boton_" + clave
            c.create_oval(x - 17, y_botones - 17, x + 17, y_botones + 17,
                          fill="#101819", outline=BORDE, width=2, tags=marca)
            c.create_oval(x - 14, y_botones - 14, x + 14, y_botones + 14, fill="#293b3a", outline="#536c64",
                          activefill="#3a5750", tags=marca)
            c.create_text(x, y_botones, text=clave.upper(), fill=MENTA,
                          font=("Consolas", -16, "bold"), tags=marca)
            c.create_text(x, y_botones + 30, text=etiqueta, fill=SUAVE, font=("Segoe UI", -12),
                          tags=(marca, "leyenda_" + clave))
            c.tag_bind(marca, "<Button-1>", lambda _evento, boton=clave: self.pulsar(boton))
            c.tag_bind(marca, "<Enter>", lambda _evento: c.configure(cursor="hand2"))
            c.tag_bind(marca, "<Leave>", lambda _evento: c.configure(cursor=""))

        c.create_text(24, base + 19, text="Calibrar tamaño", anchor="w", fill=SUAVE,
                      activefill=CLARO, font=("Segoe UI", -12), tags="calibrar")
        c.tag_bind("calibrar", "<Button-1>", self.calibrar)
        c.tag_bind("calibrar", "<Enter>", lambda _evento: c.configure(cursor="hand2"))
        c.tag_bind("calibrar", "<Leave>", lambda _evento: c.configure(cursor=""))
        self.etiqueta_sonido = c.create_text(
            ancho - 24, base + 19, text="", anchor="e", fill=SUAVE, font=("Segoe UI", -12), tags="sonido",
        )
        if winsound is not None:
            self.actualizar_etiqueta_sonido()
            c.tag_bind("sonido", "<Button-1>", self.alternar_sonido)
            c.tag_bind("sonido", "<Enter>", lambda _evento: c.configure(cursor="hand2"))
            c.tag_bind("sonido", "<Leave>", lambda _evento: c.configure(cursor=""))
        self.actualizar_controles()

    def actualizar_controles(self):
        editando = self.editor_reloj is not None
        self.lienzo.itemconfigure("leyenda_a", text="ARRIBA" if editando else "MOVER")
        self.lienzo.itemconfigure("leyenda_c", text="ABAJO" if editando else "VOLVER")


    def actualizar_etiqueta_sonido(self):
        texto = "M · Silenciar" if self.sonido_activo else "M · Activar sonido"
        self.lienzo.itemconfigure(self.etiqueta_sonido, text=texto)

    def alternar_sonido(self, _evento=None):
        if winsound is not None:
            self.sonido_activo = not self.sonido_activo
            self.actualizar_etiqueta_sonido()
            self.tono((990, 35))

    def tono(self, *notas):
        if not self.sonido_activo or (self.hilo_sonido and self.hilo_sonido.is_alive()):
            return False

        def tocar():
            try:
                for i, (frecuencia, duracion) in enumerate(notas):
                    if i:
                        time.sleep(PAUSA_NOTAS)
                    if not self.sonido_activo:
                        break
                    winsound.Beep(frecuencia, duracion)
            except RuntimeError:
                pass

        self.hilo_sonido = threading.Thread(target=tocar, daemon=True)
        self.hilo_sonido.start()
        return True

    def tecla(self, evento):
        letra = evento.char.lower()
        equivalencias = {"1": "a", "2": "b", "3": "c"}
        boton = equivalencias.get(letra, letra)
        if boton in ("a", "b", "c"):
            self.pulsar(boton)
        elif letra == "m":
            self.alternar_sonido()

    def cerrar_dialogo(self):
        self.paginas = []
        self.pagina = 0
        self.bixie.turno("c")
        if self.apagar_tras_dialogo:
            self.apagar_tras_dialogo = False
            if self.bixie.durmiendo:
                self.estado_pantalla = "apagada"

    def actualizar_dialogo(self, instante):
        if (self.paginas and self.pagina == len(self.paginas) - 1
                and not self.bixie.muerta
                and instante - self.ultima_actividad >= LECTURA_FINAL):
            self.cerrar_dialogo()
            self.ultima_actividad = instante

    def pulsar(self, boton):
        self.ultima_actividad = time.monotonic()
        if self.bixie is not None and self.estado_pantalla == "apagada":
            self.estado_pantalla = "reloj"
            self.redibujar()
            return
        if self.bixie is not None and self.estado_pantalla == "reloj":
            self.estado_pantalla = "normal"
            self.paginas = []
            self.pagina = 0
            self.vista_estado = None
            self.bixie.turno("c")
            self.redibujar()
            return
        if self.error_inicio:
            if boton == "b":
                self.error_inicio = None
                self.editor_reloj = EditorReloj(datetime.now(), ("fecha", "hora"))
                self.actualizar_controles()
            self.redibujar()
            return
        if self.editor_reloj is not None:
            self.editor_reloj.pulsar(boton)
            if self.editor_reloj.finalizado:
                try:
                    segundo = (datetime.fromtimestamp(self.bixie.hora_reloj()).second
                               if self.bixie is not None else datetime.now().second)
                    nuevo = self.editor_reloj.marca(segundo)
                    if self.bixie is None:
                        self.bixie = nucleo.iniciar(ruta=self.ruta, carpeta_sd=self.carpeta_sd,
                                                   hora_manual=nuevo)
                        self.etapa_vista = self.bixie.etapa
                        self.bixie.actualizar()
                        if self.bixie.durmiendo:
                            self.estado_pantalla = "apagada"
                    else:
                        self.bixie.ajustar_reloj(nuevo)
                        self.bixie.turno("c")
                    self.editor_reloj = None
                    self.actualizar_controles()
                except (ValueError, OverflowError, OSError) as error:
                    print("No se pudo iniciar el reloj:", error)
                    self.editor_reloj = None
                    self.error_inicio = str(error)
            self.redibujar()
            return
        estaba_muerta = self.bixie.muerta
        self.bixie.actualizar()
        if self.bixie.muerta:
            if estaba_muerta and boton == "b":
                self.bixie.turno(boton)
                self.etapa_vista = self.bixie.etapa
                self.paginas = []
                self.pagina = 0
                self.vista_estado = None
                self.pedidos_vistos = []
                self.cola_alertas.clear()
                self.siguiente_pitido = 0.0
                self.aviso_disponible_en = 0.0
                self.fase = 0
                self.parpadeo_hasta = 0.0
            self.redibujar()
            return
        if self.bixie.segundos_eclosion() > 0:
            return
        etapa = self.bixie.etapa
        submenu = self.bixie.submenu
        estaba_durmiendo = self.bixie.durmiendo
        if self.paginas:
            if boton == "a":
                self.pagina = (self.pagina + 1) % len(self.paginas)
            elif boton == "b" and self.pagina + 1 < len(self.paginas):
                self.pagina += 1
            else:
                self.cerrar_dialogo()
        elif self.vista_estado is not None:
            if boton == "a":
                self.vista_estado = (self.vista_estado + 1) % 11
            else:
                self.vista_estado = None
                self.bixie.turno("c")
        elif (boton == "b" and etapa == 4 and submenu is None and self.bixie.juego is None):
            respuesta = self.bixie.turno("b")
            lineas = textwrap.wrap(oled.texto_oled(respuesta), width=oled.CARACTERES_POR_LINEA)
            alto = oled.LINEAS_POR_PAGINA
            self.paginas = [lineas[i:i + alto] for i in range(0, len(lineas), alto)]
            self.pagina = 0
        elif (boton == "b" and submenu is None and self.bixie.juego is None
              and nucleo.ACCIONES[self.bixie.opcion_menu][1] == "/estado"):
            self.vista_estado = 0
        elif (boton == "b" and submenu == "/config"):
            comando = nucleo.SUBMENUS[submenu][self.bixie.opcion_submenu][1]
            modo = "fecha" if comando == "/fecha" else "hora"
            self.editor_reloj = EditorReloj(datetime.fromtimestamp(self.bixie.hora_reloj()), (modo,))
            self.actualizar_controles()
        else:
            respuesta = self.bixie.turno(boton)
            if not estaba_durmiendo and self.bixie.durmiendo:
                self.apagar_tras_dialogo = True
            if (boton == "b" and self.bixie.juego is None and self.bixie.submenu == submenu):
                lineas = textwrap.wrap(oled.texto_oled(respuesta), width=oled.CARACTERES_POR_LINEA)
                alto = oled.LINEAS_POR_PAGINA
                self.paginas = [lineas[i:i + alto] for i in range(0, len(lineas), alto)]
                self.pagina = 0
        if self.apagar_tras_dialogo and not self.paginas:
            self.apagar_tras_dialogo = False
            if self.bixie.durmiendo:
                self.estado_pantalla = "apagada"
        if self.bixie.etapa == etapa:
            self.tono((1100 if boton == "b" else 960, 30))
        self.redibujar()

    def pedido_visible(self):
        pedidos = self.bixie.pedidos
        if pedidos:
            return pedidos[(self.fase // 14) % len(pedidos)]
        return None

    def revisar_pedidos(self):
        pedidos = self.bixie.pedidos
        nuevos = [pedido for pedido in pedidos if pedido not in self.pedidos_vistos]
        self.pedidos_vistos = pedidos[:]
        instante = time.monotonic()
        if nuevos:
            self.fase = 0
            self.parpadeo_hasta = instante + DURACION_PARPADEO
        if not self.sonido_activo:
            self.cola_alertas.clear()
            self.siguiente_pitido = 0.0
            self.aviso_disponible_en = 0.0
            return
        self.cola_alertas = [pedido for pedido in self.cola_alertas if pedido in pedidos]
        self.cola_alertas.extend(nuevos)
        if instante < self.aviso_disponible_en:
            return
        if self.cola_alertas:
            if self.tono(*TONOS_PEDIDO[self.cola_alertas[0]]):
                self.cola_alertas.pop(0)
                self.aviso_disponible_en = instante + PAUSA_AVISOS
                self.siguiente_pitido = instante + RECORDATORIO
        elif pedidos and instante >= self.siguiente_pitido:
            if self.tono(*TONOS_PEDIDO[self.pedido_visible()]):
                self.aviso_disponible_en = instante + PAUSA_AVISOS
                self.siguiente_pitido = instante + RECORDATORIO
                self.parpadeo_hasta = instante + DURACION_PARPADEO

    def cuadro(self):
        if self.estado_pantalla == "apagada":
            return oled.Pantalla()
        if self.estado_pantalla == "reloj":
            return oled.reloj(datetime.fromtimestamp(self.bixie.hora_reloj()))
        if self.error_inicio:
            return oled.mensaje(["ERROR", "RELOJ", "B REINTENTA"], 0, 1)
        if self.editor_reloj is not None:
            return oled.ajustar_reloj(self.editor_reloj.modo, self.editor_reloj.fecha,
                                      self.editor_reloj.campo, self.fase)
        if self.bixie.muerta:
            return oled.despedida()
        restantes = self.bixie.segundos_eclosion()
        if restantes > 0:
            return oled.incubacion(restantes, self.fase, nucleo.SEGUNDOS_INCUBACION, self.figuras[0])
        if self.paginas:
            return oled.mensaje(self.paginas[self.pagina], self.pagina, len(self.paginas))
        if self.vista_estado is not None and self.vista_estado < 4:
            return oled.estado(self.bixie.memoria.estado, self.vista_estado)
        if self.vista_estado is not None and 5 <= self.vista_estado < 8:
            nombre, valor = (("FALTAS", self.bixie.faltas), ("DISCIPLINA", self.bixie.disciplina),
                             ("VICTORIAS", self.bixie.entrenamientos))[self.vista_estado - 5]
            return oled.registro(nombre, valor, self.vista_estado)
        if self.vista_estado is not None and self.vista_estado >= 8:
            nombre, (accion, meta) = tuple(zip(("COMIDAS", "SIESTAS", "JUEGOS"), nucleo.METAS_CUIDADO))[self.vista_estado - 8]
            valor = "{}/{}".format(self.bixie.progreso_cuidados[accion], meta)
            return oled.registro(nombre, valor, self.vista_estado)
        etapa = self.bixie.etapa
        if self.vista_estado == 4:
            if etapa == 4:
                return oled.mensaje(["CAPULLO", "LISTA", "B SALIR"], 0, 1)
            tiene_metas = etapa in nucleo.ETAPAS_CON_METAS
            meta = len(nucleo.METAS_CUIDADO) if tiene_metas else (1 if 0 < etapa < 5 else 0)
            cuidados = (sum(self.bixie.progreso_cuidados[accion] >= objetivo
                            for accion, objetivo in nucleo.METAS_CUIDADO) if tiene_metas else 0)
            segundos = 0
            if meta and not tiene_metas:
                limite = self.bixie.etapa_desde + nucleo.DURACION_ETAPA[etapa]
                segundos = max(1, limite - self.bixie.ahora())
            etiqueta = ("JUV CLARA" if self.bixie.ruta == "clara" else "JUV SOMBRA") if etapa == 3 else None
            return oled.crecimiento(etapa, cuidados, meta, segundos, etiqueta, self.bixie.forma if etapa == 5 else "")

        acciones, seleccion = self.bixie.opciones_actuales()
        nombre = acciones[seleccion][0]
        figura = self.figuras[etapa]
        if etapa == 3 and self.bixie.ruta == "sombra":
            figura = oled.JUVENIL_SOMBRA
        elif etapa == 5 and self.bixie.forma == "serena":
            figura = self.polilla_serena
        elif etapa == 5 and self.bixie.forma == "nocturna":
            figura = self.polilla_nocturna
        if self.bixie.juego:
            if self.bixie.tipo_juego == "entrenamiento":
                return oled.entrenamiento(nombre, self.bixie.objetivo, self.bixie.ronda, self.bixie.aciertos)
            return oled.campo(nombre, figura)
        if self.bixie.submenu:
            titulo = "Conversar" if self.bixie.submenu == "/charla" else self.bixie.submenu[1:]
            return oled.submenu(titulo, nombre)
        pedido = self.pedido_visible()
        destaca = pedido and self.fase % 6 < 2 and time.monotonic() < self.parpadeo_hasta
        if etapa == 4:
            nombre = "B SALIR"
        return oled.casa(nombre, self.fase, figura, pedido or "", destaca)

    def redibujar(self):
        cuadro = self.cuadro()
        if cuadro.bits == self.bits_previos:
            return
        self.foto = tk.PhotoImage(master=self.raiz, data=cuadro.pgm(*self.tamano_oled), format="PPM")
        self.lienzo.itemconfigure(self.pantalla, image=self.foto)
        self.bits_previos = cuadro.bits

    def ciclo(self):
        if self.bixie is not None:
            estaba_muerta = self.bixie.muerta
            self.bixie.actualizar()
            self.actualizar_dialogo(time.monotonic())
            if (self.estado_pantalla == "apagada" and not self.bixie.durmiendo and
                    (self.bixie.pedidos or (not estaba_muerta and self.bixie.muerta))):
                self.estado_pantalla = "normal"
                self.paginas = []
                self.pagina = 0
                self.vista_estado = None
                self.bixie.turno("c")
            instante = time.monotonic()
            if self.estado_pantalla == "reloj":
                if instante - self.ultima_actividad >= TIEMPO_SALVAPANTALLA:
                    self.estado_pantalla = "apagada"
            elif (self.estado_pantalla == "normal" and self.editor_reloj is None
                  and not self.error_inicio and not self.bixie.muerta and not self.paginas
                  and not self.bixie.juego
                  and (self.bixie.durmiendo or not self.bixie.pedidos)
                  and instante - self.ultima_actividad >= INACTIVIDAD_PANTALLA):
                self.estado_pantalla = "apagada"
            if self.etapa_vista != self.bixie.etapa:
                self.etapa_vista = self.bixie.etapa
                if not self.bixie.muerta:
                    self.tono(*TONOS_EVOLUCION)
            self.revisar_pedidos()
        self.redibujar()
        self.fase = (self.fase + 1) % 210
        self.raiz.after(220, self.ciclo)


def abrir(bixie=None, sonido=True, raiz=None, ruta=None, carpeta_sd=None):
    habilitar_dpi_windows()
    raiz = raiz or tk.Tk()
    raiz.deiconify()
    Simulador(raiz, bixie, sonido=sonido, ruta=ruta, carpeta_sd=carpeta_sd)
    raiz.mainloop()
