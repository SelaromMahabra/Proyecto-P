"""Simulador de Bixie para Windows y control USB para la Pico W."""

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path


TARJETA_VIRTUAL = Path(__file__).resolve().parent
CONTROLADOR_SD = TARJETA_VIRTUAL / "sdcard.py"
# Límite del texto enviado por USB.
MAX_USB = 160


def terminal(responder):
    try:
        print("Usa A, B y C para navegar; /ayuda muestra los controles.")
        print("Bixie: " + responder("/menu"))
        while True:
            texto = input("Control: ").strip()
            if texto.lower() == "salir":
                break
            if texto:
                print("Bixie: " + responder(texto))
    except (EOFError, KeyboardInterrupt):
        print()
    print("Bixie: ¡Hasta pronto!")


def cargar_en_placa(placa, controlador):
    placa.enter_raw_repl(soft_reset=True)
    placa.exec("import sys; assert sys.platform == 'rp2', 'Se esperaba una Pico con MicroPython'")
    placa.exec(controlador)
    ahora = datetime.now(timezone.utc)
    reloj = (ahora.year, ahora.month, ahora.day, ahora.weekday(),
             ahora.hour, ahora.minute, ahora.second, 0)
    aviso = placa.exec("""
import os, vfs
from machine import Pin, RTC, SPI
RTC().datetime({reloj})
spi = SPI(0, baudrate=100_000, sck=Pin(18), mosi=Pin(19), miso=Pin(16))
tarjeta = SDCard(spi, Pin(17))
vfs.mount(vfs.VfsFat(tarjeta), '/sd')
bixie_sd_montada = True
os.stat('/sd/mascota.py')
sys.path.insert(0, '/sd')
import mascota
bixie = mascota.iniciar(ruta='/sd/' + mascota.ARCHIVO_MEMORIA, carpeta_sd='/sd')
""".format(reloj=reloj))
    if aviso:
        print(aviso.decode("utf-8").strip())


def modo_pico(puerto):
    try:
        from mpremote.transport import TransportError
        from mpremote.transport_serial import SerialTransport
        from serial.tools.list_ports import comports
    except ImportError:
        requisitos = TARJETA_VIRTUAL / "requirements.txt"
        print('Para usar la Pico W, instala las herramientas con python -m pip install -r "{}".'.format(requisitos))
        return 1
    if puerto is None:
        puertos = [p.device for p in comports() if p.vid == 0x2E8A and p.pid == 0x0005]
        if len(puertos) != 1:
            print("Conecta la Pico W con MicroPython o usa --puerto COM5 con el puerto que corresponda.")
            return 1
        puerto = puertos[0]

    placa = None
    try:
        controlador = CONTROLADOR_SD.read_bytes()
        placa = SerialTransport(puerto)
        cargar_en_placa(placa, controlador)

        def responder(texto):
            salida = placa.exec("print(bixie.turno({!r}))".format(texto[:MAX_USB]))
            return salida.decode("utf-8").strip()

        terminal(responder)
    except FileNotFoundError:
        print("Falta sdcard.py en la carpeta del programa. El README enlaza el controlador oficial.")
        return 1
    except (TransportError, OSError) as error:
        print("No se pudo iniciar o comunicar con Bixie en {}.".format(puerto))
        print(str(error).strip())
        return 1
    except KeyboardInterrupt:
        print()
    finally:
        if placa is not None:
            try:
                if placa.in_raw_repl:
                    placa.exec("if 'bixie_sd_montada' in globals(): vfs.umount('/sd')")
                    placa.exit_raw_repl()
            except (TransportError, OSError):
                pass
            finally:
                placa.close()
    return 0


def modo_local(args):
    if __package__:
        from . import mascota, simulador
    else:
        import mascota
        import simulador

    ruta = str(TARJETA_VIRTUAL / mascota.ARCHIVO_MEMORIA)
    if not args.cmd:
        try:
            import tkinter
            simulador.abrir(sonido=not args.sin_sonido, ruta=ruta, carpeta_sd=str(TARJETA_VIRTUAL))
        except tkinter.TclError as error:
            print("No pude abrir la ventana de Bixie. {}".format(error))
            return 1
        return 0

    while True:
        try:
            texto = input("Hora de Bixie (HH:MM o DD/MM/AAAA HH:MM): ")
            hora_manual = simulador.interpretar_fecha(texto)
            break
        except ValueError as error:
            print(error)
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

    try:
        bixie = mascota.iniciar(ruta=ruta, carpeta_sd=str(TARJETA_VIRTUAL), hora_manual=hora_manual)
    except ValueError as error:
        print(error)
        return 1
    def responder(texto):
        if texto.strip().lower() == "/reloj":
            try:
                nuevo = simulador.interpretar_fecha(input("Nueva hora (HH:MM o DD/MM/AAAA HH:MM): "))
                bixie.ajustar_reloj(nuevo)
                return "Hora actualizada."
            except ValueError as error:
                return str(error)
        return bixie.turno(texto)
    terminal(responder)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pico", action="store_true", help="Ejecutar Bixie en la placa por USB")
    parser.add_argument("--puerto", help="Puerto USB de la Pico W, por ejemplo COM5")
    parser.add_argument("--cmd", action="store_true", help="Controlar Bixie por texto en CMD")
    parser.add_argument("--sin-sonido", action="store_true", help="Abrir el simulador en silencio")
    args = parser.parse_args()
    if args.pico or args.puerto:
        return modo_pico(args.puerto)

    try:
        bloqueo = (TARJETA_VIRTUAL / "bixie_memoria.lock").open("a+b")
    except OSError:
        print("No pude abrir el archivo de bloqueo de la partida en la carpeta sd.")
        return 1
    with bloqueo:
        try:
            if sys.platform == "win32":
                import msvcrt
                msvcrt.locking(bloqueo.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(bloqueo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("Ya hay otra sesión de Bixie con la partida abierta.")
            return 1
        return modo_local(args)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    raise SystemExit(main())
