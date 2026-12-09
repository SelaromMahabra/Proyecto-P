"""Bixie corre en MicroPython y puede probarse con Python en el PC."""

import json
import os
import random
import sys
import time

if sys.implementation.name == "micropython" or not __package__:
    import acciones
    import cuentos
    import curiosidades
    import notas
else:
    from . import acciones, cuentos, curiosidades, notas


HORA = 60 * 60
DIA = 24 * HORA
# Los intervalos del ciclo de vida usan tiempo real en Windows y en la placa.
PRUEBA_WINDOWS = False
HORA_VIDA = 10 if PRUEBA_WINDOWS else HORA
DIA_VIDA = 24 * HORA_VIDA
MAX_CHARLAS = 24
MAX_NOTAS = 24
MAX_NOTA = 120
MAX_TEXTO = 160
ESTADO_INICIAL = (30, 80, 70)  # Hambre, energía, felicidad.
ARCHIVO_MEMORIA = "bixie_memoria"
SEGUNDOS_INCUBACION = 10 if PRUEBA_WINDOWS else 5 * 60
ETAPAS = ("Gema", "Eclosionada", "Larva", "Juvenil", "Capullo", "Polilla")
NECESIDADES = (
    # Acción, primer aviso tras eclosionar, intervalo tras atender, cambio en el estado.
    ("comer", 4 * HORA_VIDA, 4 * HORA_VIDA, 0, 25),
    ("jugar", 8 * HORA_VIDA, 8 * HORA_VIDA, 2, -25),
    ("dormir", 16 * HORA_VIDA, DIA_VIDA, 1, -25),
)
PEDIDOS_PARA_CRECER = (0, 0, 0, 0, 0, 0)
METAS_CUIDADO = (("comer", 20), ("dormir", 30), ("jugar", 40))
ETAPAS_CON_METAS = (2, 3)  # Larva y juvenil; el capullo se abre con B.
# Solo la gema y la eclosionada tienen una espera; las etapas posteriores
# se obtienen por cuidados y el capullo se abre con B.
DURACION_ETAPA = (0, 2 * HORA_VIDA if PRUEBA_WINDOWS else 3 * DIA, 0, 0, 0, 0)
DURACION_SUENO = 3 * HORA_VIDA
TOLERANCIA_CUIDADO = 3 * HORA_VIDA
INTERVALO_POPO = 8 * HORA_VIDA
POPO_TRAS_COMER = 6 * HORA_VIDA
TIEMPO_ENFERMAR = 12 * HORA_VIDA
TIEMPO_MORIR_ENFERMA = 36 * HORA_VIDA
PRIMERA_LLAMADA = 2 * HORA_VIDA
INTERVALO_LLAMADA = DIA_VIDA
ACCIONES_CUIDADO = tuple(datos[0] for datos in NECESIDADES)
CAMPOS_VIDA = (
    "nace_en", "etapa", "etapa_desde", "plazos", "pedidos", "cuidados",
    "popo_en", "sucio_desde", "enferma_desde", "muerta", "llama_en",
    "version_vida", "faltas", "faltas_registradas", "disciplina", "entrenamientos", "ruta", "forma",
    "llamadas_generadas", "duerme_hasta", "progreso_cuidados", "ultimo_cuidado",
)
ALEGRIA_CUENTO = 12
ALEGRIA_DATO = 8
ACCIONES = (("Jugar", "/jugar"), ("Cuidar", "/cuidar"),
            ("Conversar", "/charla"), ("Estado", "/estado"), ("Config.", "/config"))
SUBMENUS = {
    "/jugar": (("Aventura", "/aventura"), ("Entrenar", "/entrenar")),
    "/config": (("Fecha", "/fecha"), ("Hora", "/hora")),
    "/cuidar": (
        ("Comer", "/comer"), ("Dormir", "/dormir"), ("Limpiar", "/limpiar"),
        ("Medicina", "/medicina"), ("Corregir", "/corregir"),
    ),
    "/charla": (("Cuento", "/historia"), ("Dato", "/dato"), ("Nota Zaid", "/nota")),
}
def normalizar(texto):
    # Los comandos y los nombres de las opciones no requieren conversación libre.
    for original, base in zip("áéíóúüÁÉÍÓÚÜÑ", "aeiouuaeiouuñ"):
        texto = texto.replace(original, base)
    return " ".join(texto.lower().split())


def abrir_utf8(ruta, modo):
    if sys.implementation.name == "micropython":
        return open(ruta, modo)
    return open(ruta, modo, encoding="utf-8")


def tiempo_breve(segundos):
    minutos, resto = divmod(segundos, 60)
    return "{}:{:02d}".format(minutos, resto) if minutos else "{} s".format(resto)


class Memoria:
    def __init__(self, ruta=ARCHIVO_MEMORIA):
        self.rutas = (ruta + ".a.json", ruta + ".b.json") if ruta is not None else ()
        self.activo = None
        self.revision = 0
        self.estado = list(ESTADO_INICIAL)
        self.actividad = 0
        self.desfase_reloj = 0
        self.perfil = {}
        self.charlas = []
        self.notas = []
        self.vida = None
        self.escribible = ruta is not None
        errores = False
        for indice, ruta in enumerate(self.rutas):
            try:
                datos = self.leer(ruta)
            except OSError as error:
                if not error.args or error.args[0] != 2:  # ENOENT: copia inexistente.
                    errores = True
            except (ValueError, KeyError, TypeError):
                errores = True
            else:
                if datos["revision"] > self.revision:
                    self.activo = indice
                    self.revision = datos["revision"]
                    self.actividad = datos["actividad"]
                    self.desfase_reloj = datos.get("desfase_reloj", 0)
                    self.estado = datos["estado"]
                    self.perfil = datos["perfil"]
                    self.charlas = datos["charlas"]
                    self.notas = datos["notas"]
                    self.vida = datos.get("vida")
            # Evita retener una segunda copia completa al cargar la siguiente.
            datos = None
        if self.activo is None and errores:
            self.escribible = False
            print("No pude leer la memoria. Los cambios de esta sesión serán temporales.")

    @staticmethod
    def leer(ruta):
        # Dos copias pequeñas, sin cargar un fichero arbitrariamente grande.
        tamano = os.stat(ruta)[6]
        if tamano == 0:
            raise OSError(2)
        if tamano > 64 * 1024:
            raise ValueError("archivo de memoria demasiado grande")
        with abrir_utf8(ruta, "r") as archivo:
            datos = json.load(archivo)
        estado = datos["estado"]
        notas = datos.get("notas")
        if notas is None:
            hechos = datos.get("hechos", [])
            if not isinstance(hechos, list) or len(hechos) > MAX_NOTAS:
                raise ValueError("formato de memoria inválido")
            notas = [
                [r[0], "{} es {}".format(r[1], r[2])[:MAX_NOTA]]
                for r in hechos if Memoria.vigente(r, 0, 3)
            ]
        if (
            not isinstance(estado, list) or len(estado) != 3
            or any(type(n) is not int or not 0 <= n <= 100 for n in estado)
            or type(datos["revision"]) is not int or datos["revision"] < 1
            or type(datos["actividad"]) is not int or datos["actividad"] < 0
            or type(datos.get("desfase_reloj", 0)) is not int
            or not isinstance(datos["perfil"], dict) or not isinstance(datos["charlas"], list)
            or len(datos["charlas"]) > MAX_CHARLAS
            or not isinstance(notas, list) or len(notas) > MAX_NOTAS
        ):
            raise ValueError("formato de memoria inválido")
        datos["notas"] = notas
        vida = datos.get("vida")
        if vida is not None:
            if "version_vida" not in vida:
                # Las partidas anteriores tenían gema, bebé, larva y adulta.
                vida["etapa"] = (0, 1, 2, 5)[vida["etapa"]] if vida.get("etapa") in (0, 1, 2, 3) else vida.get("etapa")
                vida.update({"version_vida": 2, "faltas": 0, "faltas_registradas": [],
                             "disciplina": 0, "entrenamientos": 0, "ruta": "", "forma": ""})
            vida.setdefault("disciplina", vida.get("justicia", 0))
            vida.setdefault("llamadas_generadas", 0)
            vida.setdefault("duerme_hasta", None)
            vida.setdefault("progreso_cuidados", {accion: 0 for accion, _ in METAS_CUIDADO})
            vida.setdefault("ultimo_cuidado", 0)
            Memoria.validar_vida(vida)
        if not datos.get("reloj_independiente", False):
            # Las versiones anteriores guardaban los plazos desplazados junto
            # con el reloj visible. Los devolvemos al reloj de progreso.
            desfase = datos.get("desfase_reloj", 0)
            marcas = []
            if vida:
                for campo in ("nace_en", "etapa_desde", "popo_en", "sucio_desde", "enferma_desde", "llama_en", "duerme_hasta"):
                    if vida[campo] is not None:
                        marcas.append((vida, campo))
                marcas.extend((vida["plazos"], i) for i in range(len(vida["plazos"])))
            for registro in datos["charlas"] + datos["notas"] + list(datos["perfil"].values()):
                if isinstance(registro, list) and registro and type(registro[0]) is int:
                    marcas.append((registro, 0))
            if any(obj[clave] - desfase < 0 for obj, clave in marcas):
                raise ValueError("reloj de partida inválido")
            if datos["actividad"]:
                if datos["actividad"] - desfase < 0:
                    raise ValueError("reloj de partida inválido")
                datos["actividad"] -= desfase
            for obj, clave in marcas:
                obj[clave] -= desfase
        return datos

    @staticmethod
    def validar_vida(vida):
        if not isinstance(vida, dict) or any(campo not in vida for campo in CAMPOS_VIDA):
            raise ValueError("formato de partida inválido")
        for campo in ("nace_en", "etapa_desde", "etapa", "popo_en", "llama_en"):
            if type(vida[campo]) is not int or vida[campo] < 0:
                raise ValueError("plazo de partida inválido")
        for campo in ("sucio_desde", "enferma_desde", "duerme_hasta"):
            marca = vida[campo]
            if marca is not None and (type(marca) is not int or marca < 0):
                raise ValueError("plazo de partida inválido")
        plazos = vida["plazos"]
        if (
            vida["etapa"] >= len(ETAPAS) or type(vida["muerta"]) is not bool
            or not isinstance(plazos, list) or len(plazos) != len(NECESIDADES)
            or any(type(marca) is not int or marca < 0 for marca in plazos)
        ):
            raise ValueError("estado de partida inválido")
        for campo, opciones in (("cuidados", ACCIONES_CUIDADO),
                                 ("pedidos", ACCIONES_CUIDADO + ("limpiar", "medicina", "llamada"))):
            lista = vida[campo]
            if not isinstance(lista, list) or len(lista) > len(opciones) or any(
                opcion not in opciones for opcion in lista
            ) or len(set(lista)) != len(lista):
                raise ValueError("cuidados de partida inválidos")
        if (vida["version_vida"] != 2 or any(type(vida[c]) is not int or vida[c] < 0
                for c in ("faltas", "disciplina", "entrenamientos", "llamadas_generadas", "ultimo_cuidado"))
                or not isinstance(vida["faltas_registradas"], list)
                or any(c not in ("comer", "jugar", "dormir", "limpiar") for c in vida["faltas_registradas"])
                or vida["ruta"] not in ("", "clara", "sombra")
                or vida["forma"] not in ("", "luminosa", "serena", "nocturna")):
            raise ValueError("evolución de partida inválida")
        progreso = vida["progreso_cuidados"]
        if (not isinstance(progreso, dict) or set(progreso) != {accion for accion, _ in METAS_CUIDADO}
                or any(type(progreso[accion]) is not int or not 0 <= progreso[accion] <= meta
                       for accion, meta in METAS_CUIDADO)):
            raise ValueError("progreso de cuidados inválido")

    @staticmethod
    def vigente(recuerdo, corte, campos):
        return (
            isinstance(recuerdo, list) and len(recuerdo) == campos
            and type(recuerdo[0]) is int and recuerdo[0] > corte
            and all(isinstance(texto, str) for texto in recuerdo[1:])
        )

    def guardar(self, depurar=False):
        if not self.escribible:
            return
        ahora = int(time.time())
        if time.gmtime(ahora)[0] >= 2024:
            self.actividad = max(self.actividad, ahora)
        anterior = self.activo
        indice = 0 if anterior != 0 else 1
        datos = {
            "revision": self.revision + 1,
            "actividad": self.actividad, "desfase_reloj": self.desfase_reloj,
            "reloj_independiente": True, "estado": self.estado,
            "perfil": self.perfil, "charlas": self.charlas,
            "notas": self.notas,
            "vida": self.vida,
        }
        try:
            with abrir_utf8(self.rutas[indice], "w") as archivo:
                if sys.implementation.name == "micropython":
                    json.dump(datos, archivo)
                else:
                    json.dump(datos, archivo, ensure_ascii=False)
        except OSError:
            print("No pude guardar la memoria en el dispositivo.")
            return
        self.activo = indice
        self.revision = datos["revision"]
        if depurar and anterior is not None:
            try:
                os.remove(self.rutas[anterior])
            except OSError:
                print("No pude eliminar la copia anterior de la partida.")

    def ajustar_reloj(self, nuevo, sistema=None):
        """Ajusta solo la hora mostrada, sin alterar las marcas de progreso."""
        sistema = int(time.time()) if sistema is None else int(sistema)
        self.desfase_reloj = int(nuevo) - sistema


class Mascota:
    def __init__(self, memoria, carpeta_sd="", ahora=None):
        self.carpeta_sd = carpeta_sd
        self.memoria = memoria
        if memoria.vida is None:
            self._iniciar_vida(self.ahora() if ahora is None else ahora)
        else:
            for campo in CAMPOS_VIDA:
                setattr(self, campo, memoria.vida[campo])
            self.cuidados = set(self.cuidados)
            self._iniciar_sesion()

    def _iniciar_vida(self, ahora):
        self.nace_en = ahora + SEGUNDOS_INCUBACION
        self.etapa = 0
        self.etapa_desde = self.nace_en
        self.plazos = [self.nace_en + datos[1] for datos in NECESIDADES]
        self.pedidos = []
        self.cuidados = set()
        self.popo_en = self.nace_en + INTERVALO_POPO
        self.sucio_desde = None
        self.enferma_desde = None
        self.muerta = False
        self.llama_en = self.nace_en + PRIMERA_LLAMADA
        self.version_vida = 2
        self.faltas = 0
        self.faltas_registradas = []
        self.disciplina = 0
        self.entrenamientos = 0
        self.ruta = ""
        self.forma = ""
        self.llamadas_generadas = 0
        self.duerme_hasta = None
        self.progreso_cuidados = {accion: 0 for accion, _ in METAS_CUIDADO}
        self.ultimo_cuidado = 0
        self._iniciar_sesion()

    def _iniciar_sesion(self):
        self.indice_salida = (self.nace_en // DIA) % len(cuentos.CAMINOS)
        prefijo = self.carpeta_sd + "/" if self.carpeta_sd else ""
        self.banco = acciones.Banco()
        self.curiosidades = curiosidades.Libreta(prefijo + "geologia.txt")
        self.historias = prefijo + "historias.txt"
        self.notas_zaid = notas.Notas(prefijo + "notas_zaid.txt")
        self.juego = None
        self.tipo_juego = None
        self.aventura_paso = 0
        self.destino = None
        self.ronda = 0
        self.aciertos = 0
        self.objetivo = ""
        self.opcion_menu = 0
        self.opcion_campo = 0
        self.submenu = None
        self.opcion_submenu = 0
        self.ultima_historia = None

    def guardar(self, depurar=False):
        if self.memoria.escribible:
            vida = {campo: getattr(self, campo) for campo in CAMPOS_VIDA}
            vida["cuidados"] = sorted(self.cuidados)
            self.memoria.vida = vida
            self.memoria.guardar(depurar=depurar)

    def ahora(self):
        return int(time.time())

    def hora_reloj(self):
        return self.ahora() + self.memoria.desfase_reloj

    def ajustar_reloj(self, nuevo):
        self.memoria.ajustar_reloj(nuevo)
        self.guardar()

    def reiniciar(self, ahora):
        self.memoria.estado = list(ESTADO_INICIAL)
        self.memoria.actividad = 0
        self.memoria.perfil.clear()
        self.memoria.charlas.clear()
        self.memoria.notas.clear()
        self._iniciar_vida(ahora)
        self.guardar(depurar=True)

    @property
    def enferma(self):
        return self.enferma_desde is not None

    @property
    def durmiendo(self):
        return self.duerme_hasta is not None and self.ahora() < self.duerme_hasta

    def segundos_eclosion(self, ahora=None):
        instante = self.ahora() if ahora is None else ahora
        return max(0, self.nace_en - instante) if self.etapa == 0 else 0

    def actualizar(self, ahora=None):
        instante = self.ahora() if ahora is None else ahora
        if self.muerta or self.segundos_eclosion(instante):
            return
        cambio = self.etapa == 0
        if cambio:
            self.etapa = 1
        if self.duerme_hasta is not None and instante >= self.duerme_hasta:
            fin_sueno = self.duerme_hasta
            self.duerme_hasta = None
            hambre, energia, felicidad = self.memoria.estado
            self.memoria.estado = [min(100, hambre + 10), min(100, energia + 35), felicidad]
            self.registrar_cuidado("dormir", fin_sueno)
            cambio = True
        estado = self.memoria.estado
        urgentes = (estado[0] >= 75, estado[2] <= 15, estado[1] <= 25)
        for i, (accion, _, _, estadistica, ajuste) in enumerate(NECESIDADES):
            if (instante >= self.plazos[i] or urgentes[i]) and accion not in self.pedidos:
                self.pedidos.append(accion)
                estado[estadistica] = max(0, min(100, estado[estadistica] + ajuste))
                cambio = True
        if self.sucio_desde is None and instante >= self.popo_en:
            self.sucio_desde = self.popo_en
            self.pedidos.append("limpiar")
            cambio = True
        if self.sucio_desde is not None and instante >= self.sucio_desde + TIEMPO_ENFERMAR and not self.enferma:
            self.enferma_desde = self.sucio_desde + TIEMPO_ENFERMAR
            self.pedidos.append("medicina")
            estado[1] = max(0, estado[1] - 15)
            estado[2] = max(0, estado[2] - 10)
            cambio = True
        if self.enferma and instante >= self.enferma_desde + TIEMPO_MORIR_ENFERMA:
            self.muerta = True
            self.duerme_hasta = None
            self.pedidos.clear()
            self.juego = None
            self.submenu = None
            self.guardar()
            return
        for i, (accion, _, _, _, _) in enumerate(NECESIDADES):
            if (accion in self.pedidos and accion not in self.faltas_registradas
                    and instante >= self.plazos[i] + TOLERANCIA_CUIDADO):
                self.faltas += 1
                self.faltas_registradas.append(accion)
                cambio = True
        if (self.sucio_desde is not None and "limpiar" not in self.faltas_registradas
                and instante >= self.sucio_desde + TOLERANCIA_CUIDADO):
            self.faltas += 1
            self.faltas_registradas.append("limpiar")
            cambio = True
        if "llamada" in self.pedidos and len(self.pedidos) > 1:
            self.quitar_pedido("llamada")
            cambio = True
        if instante >= self.llama_en:
            if not self.pedidos:
                self.pedidos.append("llamada")
                self.llamadas_generadas += 1
                self.llama_en = instante + (2 * HORA_VIDA if self.llamadas_generadas < 3 else INTERVALO_LLAMADA)
            else:
                self.llama_en = instante + HORA_VIDA
            cambio = True
        while 0 < self.etapa < 5:
            if self.etapa == 4:
                break
            if self.etapa in ETAPAS_CON_METAS:
                if not self.cuidados_completos():
                    break
                momento = self.ultimo_cuidado or instante
            else:
                momento = self.etapa_desde + DURACION_ETAPA[self.etapa]
            anterior = self.etapa
            if momento > instante:
                break
            self.avanzar(momento)
            if self.etapa == anterior:
                break
            cambio = True
        if cambio:
            self.guardar()

    def quitar_pedido(self, accion):
        if accion in self.pedidos:
            self.pedidos.remove(accion)
        if accion in self.faltas_registradas:
            self.faltas_registradas.remove(accion)

    def alegrar(self, cantidad):
        self.memoria.estado[2] = min(100, self.memoria.estado[2] + cantidad)

    def limpiar(self, ahora):
        if self.sucio_desde is None:
            return self.banco.generar("limpiar_ya"), False
        self.sucio_desde = None
        self.popo_en = ahora + INTERVALO_POPO
        self.quitar_pedido("limpiar")
        if self.enferma:
            return self.banco.generar("limpiar_enferma"), True
        return self.banco.generar("limpiar"), True

    def dar_medicina(self):
        if not self.enferma:
            return self.banco.generar("medicina_sana"), False
        if self.sucio_desde is not None:
            return self.banco.generar("medicina_sucio"), False
        self.enferma_desde = None
        self.quitar_pedido("medicina")
        return self.banco.generar("medicina"), True

    def corregir(self, ahora):
        if self.pedidos == ["llamada"]:
            self.pedidos.remove("llamada")
            self.disciplina += 1
            self.llama_en = ahora + (2 * HORA_VIDA if self.llamadas_generadas < 3 else INTERVALO_LLAMADA)
            return self.banco.generar("corregir"), True
        if self.pedidos:
            return self.banco.generar("corregir_necesidad"), False
        return self.banco.generar("corregir_sin_llamada"), False

    def atender(self, accion, ahora):
        for i, (nombre, _, intervalo, _, _) in enumerate(NECESIDADES):
            if accion == nombre:
                self.plazos[i] = ahora + intervalo
                break
        if accion not in self.pedidos:
            return self.avanzar(ahora)
        self.quitar_pedido(accion)
        if PEDIDOS_PARA_CRECER[self.etapa]:
            self.cuidados.add(accion)
        return self.avanzar(ahora)

    def registrar_cuidado(self, accion, ahora):
        if self.etapa not in ETAPAS_CON_METAS:
            return
        for nombre, meta in METAS_CUIDADO:
            if nombre == accion and self.progreso_cuidados[nombre] < meta:
                self.progreso_cuidados[nombre] += 1
                self.ultimo_cuidado = ahora
                return

    def cuidados_completos(self):
        return all(self.progreso_cuidados[accion] >= meta for accion, meta in METAS_CUIDADO)

    def avanzar(self, ahora, abrir_capullo=False):
        if not 0 < self.etapa < 5:
            return ""
        if self.etapa == 4 and not abrir_capullo:
            return ""
        if self.etapa not in ETAPAS_CON_METAS and ahora < self.etapa_desde + DURACION_ETAPA[self.etapa]:
            return ""
        if self.etapa in ETAPAS_CON_METAS and not self.cuidados_completos():
            return ""
        self.etapa += 1
        self.etapa_desde = ahora
        self.cuidados.clear()
        self.progreso_cuidados = {accion: 0 for accion, _ in METAS_CUIDADO}
        self.ultimo_cuidado = 0
        if self.etapa == 2:
            return " ¡Crecí! Ahora soy larva."
        if self.etapa == 3:
            self.ruta = "clara" if self.faltas <= 2 and self.disciplina >= 1 else "sombra"
            return " ¡Crecí! Soy juvenil de ruta {}.".format(self.ruta)
        if self.etapa == 4:
            self.forma = ("nocturna" if self.ruta == "sombra" or self.faltas >= 3 else
                          "luminosa" if self.disciplina >= 2 else "serena")
            return " Entro al capullo. Mi forma ya está decidida."
        return " ¡Ya tengo alas! Soy polilla {}.".format(self.forma)

    def contar_dato(self):
        ficha = self.curiosidades.elegir()
        if ficha is None:
            return "Hoy no pude abrir mi libreta de geología."
        self.alegrar(ALEGRIA_DATO)
        return ficha[1] + " " + ficha[2]

    def contar_historia(self):
        historia, _hallazgo = cuentos.contar(self.historias)
        if historia == self.ultima_historia:
            historia, _hallazgo = cuentos.contar(self.historias)
        self.ultima_historia = historia
        self.alegrar(ALEGRIA_CUENTO)
        return historia

    def estado(self):
        puntos = "Hambre: {}/100 | Energía: {}/100 | Felicidad: {}/100".format(*self.memoria.estado)
        pedidos = ", ".join(self.pedidos) if self.pedidos else "ninguno"
        higiene = "hay popó" if self.sucio_desde is not None else "limpio"
        salud = "enferma" if self.enferma else "bien"
        etapa = ETAPAS[self.etapa]
        if self.etapa == 3 and self.ruta:
            etapa += " " + self.ruta
        if self.etapa == 5 and self.forma and self.forma != "luminosa":
            etapa += " " + self.forma
        progreso = ", ".join("{} {}/{}".format(accion, self.progreso_cuidados[accion], meta)
                             for accion, meta in METAS_CUIDADO)
        return "{} · Pedidos: {}. {} · Espacio: {} · Salud: {}. Faltas: {} · Disciplina: {} · Victorias: {}. Cuidados: {}.".format(
            etapa, pedidos, puntos, higiene, salud, self.faltas, self.disciplina, self.entrenamientos, progreso,
        )

    def comando(self, mensaje, ahora):
        hambre, energia, felicidad = self.memoria.estado
        if mensaje == "/menu":
            return self.mostrar_menu(), False
        if mensaje in SUBMENUS:
            self.juego = None
            self.tipo_juego = None
            self.submenu = mensaje
            seleccion = ("/historia" if mensaje == "/charla" else "/fecha" if mensaje == "/config" else
                         "/aventura" if mensaje == "/jugar" else self.cuidado_sugerido())
            self.opcion_submenu = next(i for i, (_, accion) in enumerate(SUBMENUS[mensaje]) if accion == seleccion)
            return self.mostrar_menu(), False
        if mensaje == "/estado":
            return self.estado(), False
        if mensaje in ("/fecha", "/hora"):
            return "En Windows usa los botones del tamagotchi para ajustar el reloj.", False
        if mensaje == "/ayuda":
            return "Usa A para mover, B para elegir y C para volver. En Conversar hay cuentos, datos y notas de Zaid.", False
        if mensaje == "/historia":
            return self.contar_historia(), True
        if mensaje == "/dato":
            return self.contar_dato(), True
        if mensaje == "/nota":
            return self.notas_zaid.elegir(), False
        if mensaje == "/limpiar":
            return self.limpiar(ahora)
        if mensaje == "/medicina":
            return self.dar_medicina()
        if mensaje == "/corregir":
            return self.corregir(ahora)
        if mensaje == "/comer":
            if hambre > 0:
                self.registrar_cuidado("comer", ahora)
            hambre = max(0, hambre - 30)
            if self.sucio_desde is None:
                self.popo_en = min(self.popo_en, ahora + POPO_TRAS_COMER)
            respuesta = self.banco.generar("comer")
        elif mensaje == "/dormir":
            if self.duerme_hasta is not None and ahora < self.duerme_hasta:
                return self.banco.generar("dormir_ya"), False
            self.duerme_hasta = ahora + DURACION_SUENO
            respuesta = self.banco.generar("dormir")
        elif mensaje in ("/aventura", "/entrenar"):
            if self.juego:
                return self.invitar_a_elegir(), False
            if energia < 15:
                return self.banco.generar("sueno"), False
            self.submenu = None
            self.tipo_juego = "aventura" if mensaje == "/aventura" else "entrenamiento"
            self.aventura_paso = 0
            self.destino = None
            self.ronda = 1
            self.aciertos = 0
            self.objetivo = random.choice(("golpe", "cubre"))
            self.juego = (cuentos.CAMINOS[self.indice_salida] if self.tipo_juego == "aventura" else
                          (("ataque",), ("defensa",)))
            self.opcion_campo = 0
            return self.invitar_a_elegir(), False
        else:
            return "Usa A, B o C para elegir una opción.", False
        self.memoria.estado = [hambre, energia, felicidad]
        return respuesta + self.atender(mensaje[1:], ahora), True

    def cuidado_sugerido(self):
        for pedido in ("limpiar", "medicina", "comer", "dormir", "llamada"):
            if pedido in self.pedidos:
                return "/corregir" if pedido == "llamada" else "/" + pedido
        return "/comer"

    def opciones_actuales(self):
        if self.juego:
            return [(camino[0][:1].upper() + camino[0][1:], camino[0]) for camino in self.juego], self.opcion_campo
        if self.submenu:
            return SUBMENUS[self.submenu], self.opcion_submenu
        return ACCIONES, self.opcion_menu

    def mostrar_menu(self):
        acciones, seleccion = self.opciones_actuales()
        opciones = [nombre for nombre, _ in acciones]
        opciones[seleccion] = "[" + opciones[seleccion] + "]"
        return "  ".join(opciones) + "\nA Cambiar · B Elegir · C Volver"

    def cambiar_opcion(self):
        if self.juego:
            self.opcion_campo = (self.opcion_campo + 1) % len(self.juego)
        elif self.submenu:
            self.opcion_submenu = (self.opcion_submenu + 1) % len(SUBMENUS[self.submenu])
        else:
            self.opcion_menu = (self.opcion_menu + 1) % len(ACCIONES)

    def invitar_a_elegir(self):
        if self.tipo_juego == "entrenamiento":
            return "Ronda {} de 3: el rival {}. Elige cómo responder.\n".format(
                self.ronda, "ataca" if self.objetivo == "golpe" else "se cubre") + self.mostrar_menu()
        if self.tipo_juego == "aventura" and self.aventura_paso:
            return "¿Cómo investigamos el hallazgo?\n" + self.mostrar_menu()
        return "¡Vamos juntos! Tú eliges por dónde ir.\n" + self.mostrar_menu()

    def resolver_juego(self, mensaje, ahora):
        if not self.juego:
            return "Usa A, B o C para elegir una opción.", False
        for camino in self.juego:
            opcion = camino[0]
            if mensaje != normalizar(opcion):
                continue
            if self.tipo_juego == "entrenamiento":
                if (self.objetivo, opcion) in (("golpe", "defensa"), ("cubre", "ataque")):
                    self.aciertos += 1
                if self.ronda < 3:
                    self.ronda += 1
                    self.objetivo = random.choice(("golpe", "cubre"))
                    self.opcion_campo = 0
                    return self.invitar_a_elegir(), False
                aciertos = self.aciertos
                if aciertos >= 2:
                    self.entrenamientos += 1
                hambre, energia, felicidad = self.memoria.estado
                self.memoria.estado = [min(100, hambre + 5), max(0, energia - 10),
                                       min(100, felicidad + 5 + aciertos * 3)]
                self.juego = None
                self.tipo_juego = None
                self.registrar_cuidado("jugar", ahora)
                tipo = "entrenar_ganar" if aciertos >= 2 else "entrenar_perder"
                mensaje = self.banco.generar(tipo).replace("{aciertos}", str(aciertos))
                return mensaje + self.atender("jugar", ahora), True
            if self.aventura_paso == 0:
                self.destino = camino
                self.aventura_paso = 1
                self.opcion_campo = 0
                self.juego = (("observar",), ("buscar",))
                return self.invitar_a_elegir(), False
            _recuerdo, historia, lectura = cuentos.explorar(self.historias, self.destino)
            tipo = "aventura_observar" if opcion == "observar" else "aventura_buscar"
            historia = self.banco.generar(tipo) + " " + historia + " " + lectura
            hambre, energia, felicidad = self.memoria.estado
            self.memoria.estado = [min(100, hambre + 10), max(0, energia - 15), min(100, felicidad + 20)]
            self.juego = None
            self.tipo_juego = None
            self.indice_salida = (self.indice_salida + 1) % len(cuentos.CAMINOS)
            self.registrar_cuidado("jugar", ahora)
            return historia + self.atender("jugar", ahora), True
        return "Usa A para mover y B para elegir.", False

    def responder(self, texto, ahora):
        estaba_muerta = self.muerta
        self.actualizar(ahora)
        if self.muerta:
            if estaba_muerta and normalizar(texto) in ("b", "2"):
                self.reiniciar(ahora)
                return "Apareció un huevo nuevo. Eclosiona en {}.".format(tiempo_breve(SEGUNDOS_INCUBACION))
            return "Bixie murió. Pulsa B para empezar con un huevo nuevo."
        restantes = self.segundos_eclosion(ahora)
        if restantes:
            return "Sigo en la gema. Eclosiono en {}.".format(tiempo_breve(restantes))
        mensaje = normalizar(texto.strip()[:MAX_TEXTO])
        if self.etapa == 4 and mensaje in ("b", "2", "/eclosionar"):
            respuesta = self.avanzar(ahora, abrir_capullo=True)
            self.guardar()
            return respuesta
        if mensaje in ("b", "2"):
            opciones, seleccion = self.opciones_actuales()
            mensaje = normalizar(opciones[seleccion][1])
        if mensaje in ("a", "1"):
            self.cambiar_opcion()
            respuesta, interaccion = self.mostrar_menu(), False
        elif mensaje == "c":
            self.juego = None
            self.tipo_juego = None
            self.submenu = None
            self.opcion_menu = 0
            respuesta, interaccion = self.mostrar_menu(), False
        elif mensaje == "menu":
            respuesta, interaccion = self.mostrar_menu(), False
        elif mensaje.startswith("/"):
            respuesta, interaccion = self.comando(mensaje, ahora)
        else:
            respuesta, interaccion = self.resolver_juego(mensaje, ahora)
        if interaccion:
            self.memoria.actividad = ahora
        if interaccion:
            self.guardar()
        return respuesta

    def turno(self, texto):
        ahora = self.ahora()
        if not reloj_valido(ahora, self.memoria):
            return "Cambió el reloj. Vuelve a abrir Bixie para sincronizarlo."
        return self.responder(texto, ahora)


def reloj_valido(ahora, memoria):
    return time.gmtime(ahora)[0] >= 2024 and ahora >= memoria.actividad


def iniciar(ruta=None, carpeta_sd="", hora_manual=None):
    memoria = Memoria(ruta)
    if hora_manual is not None:
        memoria.ajustar_reloj(hora_manual)
    ahora = int(time.time())
    if time.gmtime(ahora)[0] < 2024:
        raise ValueError("El reloj interno de la Pico no tiene una fecha válida.")
    if ahora < memoria.actividad:
        raise ValueError("El reloj interno de la Pico está antes de la última actividad guardada.")
    bixie = Mascota(memoria, carpeta_sd, ahora)
    if hora_manual is not None and memoria.vida is not None:
        bixie.guardar()
    return bixie
