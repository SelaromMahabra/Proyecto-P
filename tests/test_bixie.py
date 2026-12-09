"""Pruebas de regresión ejecutables en Python, sin placa conectada."""

import random
import importlib.util
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "wokwi"))
import mascota
import oled
import sprites


class PantallaTests(unittest.TestCase):
    def test_rectangulos_rellenos_equivalen_a_pixeles(self):
        azar = random.Random(42)
        for _ in range(2000):
            x, y = azar.randrange(-30, 150), azar.randrange(-25, 80)
            ancho, alto = azar.randrange(-2, 45), azar.randrange(-2, 35)
            color = bool(azar.randrange(2))
            inicial = bytes(azar.randrange(256) for _ in range(1024))
            real, esperado = oled.Pantalla(), oled.Pantalla()
            real.bits[:] = esperado.bits[:] = inicial
            real.rect(x, y, ancho, alto, relleno=True, encendido=color)
            for fila in range(y, y + max(0, alto)):
                for columna in range(x, x + max(0, ancho)):
                    esperado.pixel(columna, fila, color)
            self.assertEqual(real.bits, esperado.bits, (x, y, ancho, alto, color))

    def test_formas_adultas_muestran_el_dibujo_correspondiente(self):
        raiz = Path(__file__).resolve().parents[1]
        machine = types.ModuleType("machine")
        for nombre in ("Pin", "I2C", "PWM"):
            setattr(machine, nombre, object)
        machine.RTC = mock.Mock(return_value=mock.Mock())
        with mock.patch.dict(sys.modules, {"machine": machine}):
            for archivo in (raiz / "wokwi" / "main.py", raiz / "sd" / "simulador.py"):
                spec = importlib.util.spec_from_file_location("prueba_formas", archivo)
                modulo = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(modulo)
                vista = modulo.Simulador.__new__(modulo.Simulador)
                vista.estado_pantalla = "normal"
                vista.error_inicio = vista.editor = vista.editor_reloj = None
                vista.paginas, vista.vista_estado = [], None
                vista.fase, vista.parpadeo_hasta = 0, None
                vista.pedido_visible = lambda: None
                vista.figuras = (None, None, None, None, None, oled.POLILLA_LUMINOSA)
                vista.polilla_serena = sprites.POLILLA
                vista.polilla_nocturna = oled.POLILLA_NOCTURNA
                vista.bixie = types.SimpleNamespace(
                    muerta=False, etapa=5, forma="", juego=None, submenu=None,
                    segundos_eclosion=lambda: 0,
                    opciones_actuales=lambda: ([('Jugar', '/jugar')], 0),
                )
                with mock.patch.object(modulo.oled, "casa") as casa, \
                        mock.patch.object(modulo.time, "ticks_ms", return_value=0, create=True):
                    for forma, dibujo in (("luminosa", oled.POLILLA_LUMINOSA),
                                          ("serena", sprites.POLILLA),
                                          ("nocturna", oled.POLILLA_NOCTURNA)):
                        vista.bixie.forma = forma
                        vista.cuadro()
                        self.assertIs(casa.call_args.args[2], dibujo)


class DialogoTests(unittest.TestCase):
    def test_a_avanza_y_cierra_el_dialogo_en_la_ultima_pagina(self):
        machine = types.ModuleType("machine")
        for nombre in ("Pin", "I2C", "PWM", "RTC"):
            setattr(machine, nombre, object)
        archivo = Path(__file__).resolve().parents[1] / "wokwi" / "main.py"
        with mock.patch.dict(sys.modules, {"machine": machine}):
            spec = importlib.util.spec_from_file_location("prueba_cierre_dialogo", archivo)
            modulo = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(modulo)

        simulador = modulo.Simulador.__new__(modulo.Simulador)
        simulador.bixie = types.SimpleNamespace(
            muerta=False, durmiendo=False, etapa=2, submenu=None,
            juego=None, actualizar=mock.Mock(),
            segundos_eclosion=mock.Mock(return_value=0), turno=mock.Mock(),
        )
        simulador.estado_pantalla = "normal"
        simulador.error_inicio = simulador.editor = None
        simulador.paginas = [["PRIMERA"], ["ULTIMA"]]
        simulador.pagina = 0
        simulador.vista_estado = None
        simulador.apagar_tras_dialogo = False
        simulador.ultima_actividad = 0
        simulador.iniciar_tono = mock.Mock()
        simulador.actualizar_pantalla = mock.Mock()

        with mock.patch.object(modulo.time, "ticks_ms", return_value=1, create=True):
            simulador.pulsar("a")
            self.assertEqual(simulador.pagina, 1)
            self.assertTrue(simulador.paginas)
            simulador.pulsar("a")

        self.assertEqual(simulador.paginas, [])
        self.assertEqual(simulador.pagina, 0)
        simulador.bixie.turno.assert_called_once_with("c")

    def test_cierre_automatico_en_ambas_versiones(self):
        raiz = Path(__file__).resolve().parents[1]
        machine = types.ModuleType("machine")
        for nombre in ("Pin", "I2C", "PWM", "RTC"):
            setattr(machine, nombre, object)
        with mock.patch.dict(sys.modules, {"machine": machine}):
            for archivo, unidad in ((raiz / "wokwi" / "main.py", 1000),
                                    (raiz / "sd" / "simulador.py", 1)):
                spec = importlib.util.spec_from_file_location("prueba_dialogos", archivo)
                modulo = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(modulo)
                simulador = modulo.Simulador.__new__(modulo.Simulador)
                simulador.bixie = types.SimpleNamespace(muerta=False, durmiendo=False,
                                                        turno=mock.Mock())
                simulador.paginas = [["PRIMERA"], ["ULTIMA"]]
                simulador.pagina = 0
                simulador.ultima_actividad = 0
                simulador.apagar_tras_dialogo = False
                simulador.estado_pantalla = "normal"
                with mock.patch.object(modulo.time, "ticks_diff", lambda a, b: a - b, create=True):
                    simulador.actualizar_dialogo(20 * unidad)
                    self.assertEqual(len(simulador.paginas), 2)
                    simulador.pagina = 1
                    simulador.ultima_actividad = 20 * unidad
                    simulador.actualizar_dialogo(27 * unidad)
                    self.assertEqual(len(simulador.paginas), 2)
                    simulador.actualizar_dialogo(28 * unidad)
                    self.assertEqual(simulador.paginas, [])
                    simulador.bixie.turno.assert_called_once_with("c")
                    self.assertEqual(simulador.ultima_actividad, 28 * unidad)

                    simulador.paginas = [["A DORMIR"]]
                    simulador.apagar_tras_dialogo = True
                    simulador.bixie.durmiendo = True
                    simulador.actualizar_dialogo(36 * unidad)
                    self.assertEqual(simulador.paginas, [])
                    self.assertEqual(simulador.estado_pantalla, "apagada")
                    self.assertFalse(simulador.apagar_tras_dialogo)


class ConsolaTests(unittest.TestCase):
    def test_teclas_sin_bloquear_y_limite_por_ciclo(self):
        machine = types.ModuleType("machine")
        for nombre in ("Pin", "I2C", "PWM", "RTC"):
            setattr(machine, nombre, object)
        archivo = Path(__file__).resolve().parents[1] / "wokwi" / "main.py"
        with mock.patch.dict(sys.modules, {"machine": machine}):
            spec = importlib.util.spec_from_file_location("prueba_consola", archivo)
            modulo = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(modulo)

        entrada = list("A\nb\nC\n/estado\n")
        flujo = mock.Mock()
        flujo.read.side_effect = lambda _: entrada.pop(0)
        sondeo = mock.Mock()
        sondeo.poll.side_effect = lambda _: [(flujo, modulo.select.POLLIN)] if entrada else []
        simulador = modulo.Simulador.__new__(modulo.Simulador)
        simulador.consola = sondeo
        simulador.buffer_consola = ""
        simulador.pulsar = mock.Mock()
        simulador.bixie = types.SimpleNamespace(turno=mock.Mock(return_value="Estado de Bixie"))
        simulador.paginas = []
        simulador.pagina = 0
        simulador.vista_estado = None
        simulador.estado_pantalla = "normal"
        simulador.apagar_tras_dialogo = False
        simulador.ultima_actividad = 0
        simulador.actualizar_pantalla = mock.Mock()
        with mock.patch.object(modulo.sys, "stdin", flujo), \
            mock.patch.object(modulo.select, "POLLIN", 1, create=True), \
            mock.patch.object(modulo.time, "ticks_ms", return_value=123, create=True):
            simulador.leer_consola()
            self.assertEqual(flujo.read.call_count, modulo.MAX_TECLAS_POR_CICLO)
            self.assertEqual([llamada.args[0] for llamada in simulador.pulsar.call_args_list],
                     ["a", "b", "c"])
            simulador.leer_consola()
            self.assertEqual(entrada, [])
            simulador.bixie.turno.assert_called_once_with("/estado")
            self.assertTrue(simulador.paginas)
            self.assertEqual(simulador.ultima_actividad, 123)
            lecturas = flujo.read.call_count
            simulador.leer_consola()
            self.assertEqual(flujo.read.call_count, lecturas)


class RelojTests(unittest.TestCase):
    def test_partida_guardada_se_recupera_sin_configurar_hora(self):
        machine = types.ModuleType("machine")
        for nombre in ("Pin", "I2C", "PWM"):
            setattr(machine, nombre, object)
        machine.RTC = mock.Mock(return_value=mock.Mock())
        memoria = types.SimpleNamespace(vida={"etapa": 0}, actividad=1_800_000_000)
        with mock.patch.dict(sys.modules, {"machine": machine}), \
                mock.patch.object(mascota, "Memoria", return_value=memoria):
            archivo = Path(__file__).resolve().parents[1] / "wokwi" / "main.py"
            spec = importlib.util.spec_from_file_location("prueba_inicio_guardado", archivo)
            modulo = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(modulo)

        self.assertFalse(modulo.PRIMERA_PARTIDA)
        bixie = types.SimpleNamespace(etapa=0, actualizar=mock.Mock())
        with mock.patch.object(modulo.mascota, "iniciar", return_value=bixie) as iniciar:
            recuperada = modulo.recuperar_bixie()
        with mock.patch.object(modulo, "PRIMERA_PARTIDA", True), \
                mock.patch.object(modulo.mascota, "iniciar") as no_iniciar:
            self.assertIsNone(modulo.recuperar_bixie())
            no_iniciar.assert_not_called()
        self.assertIs(recuperada, bixie)
        iniciar.assert_called_once_with(ruta="/bixie_memoria", carpeta_sd="")
        bixie.actualizar.assert_called_once_with()

    def test_ajustar_reloj_solo_cambia_el_desfase_visible(self):
        memoria = mascota.Memoria(None)
        memoria.ajustar_reloj(1_800_000_000, sistema=1_700_000_000)
        self.assertEqual(memoria.desfase_reloj, 100_000_000)
        self.assertEqual(memoria.actividad, 0)

    def test_archivos_de_memoria_vacios_inician_partida_nueva_escribible(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as carpeta:
            ruta = str(Path(carpeta) / "partida")
            Path(ruta + ".a.json").touch()
            Path(ruta + ".b.json").touch()
            memoria = mascota.Memoria(ruta)
            bixie = mascota.Mascota(memoria, ahora=1_800_000_000)
            self.assertTrue(memoria.escribible)
            self.assertIsNone(memoria.vida)
            self.assertFalse(bixie.muerta)

    def test_partida_nueva_no_se_guarda_hasta_eclosionar(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as carpeta:
            ruta = str(Path(carpeta) / "partida")
            ahora = 1_800_000_000
            fecha_valida = (2027, 1, 1, 0, 0, 0, 0, 1)
            with mock.patch.object(mascota.time, "time", return_value=ahora), \
                    mock.patch.object(mascota.time, "gmtime", return_value=fecha_valida):
                bixie = mascota.iniciar(ruta, hora_manual=ahora)
                self.assertFalse(Path(ruta + ".a.json").exists())
                self.assertFalse(Path(ruta + ".b.json").exists())
                bixie.actualizar(ahora + mascota.SEGUNDOS_INCUBACION)
                self.assertTrue(Path(ruta + ".a.json").exists())
                self.assertEqual(bixie.memoria.vida["etapa"], 1)

    def test_guardar_actualiza_la_marca_sin_hacerla_retroceder(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as carpeta:
            memoria = mascota.Memoria(str(Path(carpeta) / "partida"))
            memoria.actividad = 1_700_000_000
            with mock.patch.object(mascota.time, "time", return_value=1_800_000_000), \
                    mock.patch.object(mascota.time, "gmtime", return_value=(2027, 1, 1, 0, 0, 0, 0, 1)):
                memoria.guardar()
            self.assertEqual(memoria.actividad, 1_800_000_000)


class PartidaTests(unittest.TestCase):
    def test_tiempos_y_evoluciones(self):
        self.assertFalse(mascota.PRUEBA_WINDOWS)
        self.assertEqual(mascota.SEGUNDOS_INCUBACION, 300)
        self.assertEqual(mascota.DURACION_ETAPA[1], 3 * 24 * 60 * 60)
        self.assertEqual(mascota.DURACION_SUENO, 10800)
        for faltas, disciplina, ruta, forma in (
            (0, 2, "clara", "luminosa"),
            (0, 1, "clara", "serena"),
            (3, 2, "sombra", "nocturna"),
            (0, 0, "sombra", "nocturna"),
        ):
            bixie = mascota.Mascota(mascota.Memoria(None), ahora=1_700_000_000)
            bixie.actualizar(bixie.nace_en - 1)
            self.assertEqual(bixie.etapa, 0)
            bixie.actualizar(bixie.nace_en)
            self.assertEqual(bixie.etapa, 1)
            fin_eclosionada = bixie.nace_en + mascota.DURACION_ETAPA[1]
            bixie.avanzar(fin_eclosionada - 1)
            self.assertEqual(bixie.etapa, 1)
            bixie.avanzar(fin_eclosionada)
            self.assertEqual(bixie.etapa, 2)
            bixie.faltas, bixie.disciplina = faltas, disciplina
            for accion, meta in mascota.METAS_CUIDADO:
                for i in range(meta):
                    bixie.registrar_cuidado(accion, fin_eclosionada + 1 + i)
            bixie.avanzar(bixie.ultimo_cuidado)
            self.assertEqual((bixie.etapa, bixie.ruta), (3, ruta))
            for accion, meta in mascota.METAS_CUIDADO:
                for i in range(meta):
                    bixie.registrar_cuidado(accion, fin_eclosionada + 100 + i)
            bixie.avanzar(bixie.ultimo_cuidado)
            self.assertEqual((bixie.etapa, bixie.forma), (4, forma))
            bixie.avanzar(bixie.etapa_desde, abrir_capullo=True)
            self.assertEqual(bixie.etapa, 5)

    def test_partida_se_recupera_y_conserva_dos_copias(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as carpeta:
            ruta = str(Path(carpeta) / "partida")
            memoria = mascota.Memoria(ruta)
            bixie = mascota.Mascota(memoria, ahora=1_700_000_000)
            bixie.etapa = 2
            bixie.progreso_cuidados["comer"] = 7
            bixie.guardar()
            bixie.progreso_cuidados["comer"] = 8
            bixie.guardar()
            recuperada = mascota.Memoria(ruta)
            self.assertEqual(recuperada.vida["progreso_cuidados"]["comer"], 8)
            self.assertTrue(Path(ruta + ".a.json").is_file())
            self.assertTrue(Path(ruta + ".b.json").is_file())
            Path(ruta + ".b.json").write_text("incompleto", encoding="utf-8")
            recuperada = mascota.Memoria(ruta)
            self.assertEqual(recuperada.vida["progreso_cuidados"]["comer"], 7)


if __name__ == "__main__":
    unittest.main()
