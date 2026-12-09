# Bixie en Wokwi con MicroPython

Esta carpeta contiene la versión actual de Bixie para el simulador web: Pico W, pantalla OLED I2C de 128 × 64, tres botones y buzzer. No necesita microSD. Los archivos de texto y Python se copian a la memoria virtual de la Pico al iniciar, según la [guía de MicroPython de Wokwi](https://docs.wokwi.com/guides/micropython).

## Copiar el proyecto

1. Abre [Wokwi y elige Raspberry Pi Pico W → MicroPython](https://wokwi.com/projects/new/choose-board/pi-pico-w). La pestaña `sketch.ino` pertenece a Arduino; este proyecto usa `main.py`.
2. Copia el contenido de `diagram.json` de esta carpeta en la pestaña `diagram.json` de Wokwi.
3. Copia el contenido de `main.py` de esta carpeta en la pestaña `main.py` de Wokwi.
4. Con el botón **+** del editor de archivos, crea los archivos siguientes con los nombres exactos y pega en cada uno el contenido del archivo correspondiente de esta carpeta:
   - `mascota.py`
   - `oled.py`
   - `sprites.py`
   - `acciones.py`
   - `cuentos.py`
   - `curiosidades.py`
   - `notas.py`
   - `historias.txt`
   - `geologia.txt`
   - `notas_zaid.txt`

5. Inicia la simulación. En el OLED establece primero día, mes y año y después hora y minuto: **A sube, C baja y B confirma**. Al terminar comienza la partida.

Es necesario copiar todos los archivos: `main.py` usa los módulos y los archivos de texto contienen los cuentos, la geología y las notas. Si ya tienes el proyecto anterior, reemplaza el contenido de los archivos que se llaman igual y crea los nuevos. Los antiguos `respuestas.py`, `respuestas.txt` y `sdcard.py` ya no se utilizan.

## Controles y juego

- Con el diagrama enfocado, puedes pulsar los botones o usar las teclas **A**, **B** y **C**. Durante el juego, A cambia la opción, B confirma y C vuelve.
- También puedes enviar A, B y C por la consola USB de MicroPython; los botones físicos no son necesarios para usar la interfaz.
- El menú principal incluye **Jugar**, **Cuidar**, **Conversar**, **Estado** y **Config.** En Config. puedes cambiar la fecha o la hora con los mismos botones.
- **Conversar** contiene **Cuento**, **Dato** y **Nota Zaid**. Las notas están en su propio archivo y no se mezclan con los datos de geología.
- En los diálogos, A o B avanza entre páginas; al pulsar A o B en la última página, el diálogo se cierra. C permite salir antes. La última página también se cierra sola después de 8 segundos sin pulsar botones.
- La aventura tiene elección de destino y de cómo explorar. En entrenamiento, responde **DEFENSA** a **GOLPE** y **ATAQUE** a **CUBRE** durante tres rondas.
- Desde larva, cada etapa activa necesita **20 comidas**, **30 siestas completas** y **40 juegos terminados**. Los contadores se ven en Estado. La disciplina y las faltas determinan la ruta. En el capullo, pulsa B para obtener la forma adulta.
- Si Bixie no tiene pedidos, el OLED se apaga tras 15 segundos sin interacción. Al dormir se apaga al cerrar el mensaje. La primera pulsación muestra la hora y fecha y la segunda vuelve al inicio. Una necesidad enciende el aviso cuando está despierta.

Los tiempos son los mismos que en Windows: eclosión en **5 minutos**, eclosionada durante **3 días**, y cada siesta dura **3 horas**. El tiempo es el de la **simulación**, que puede avanzar más lento que el reloj real. El ajuste de fecha y hora visible no adelanta la evolución ni los cuidados.

Wokwi puede reconstruir la memoria virtual y el reloj al detener o reiniciar la simulación. No dependas de esta partida como respaldo ni de que calcule el tiempo transcurrido mientras el simulador está detenido. Si el RTC virtual arranca sin una fecha válida, se usa una fecha base para el tiempo interno; la fecha que introduces se usa para el reloj mostrado. La versión para una Pico física requiere resolver por separado la conservación del reloj y de la partida.

## Evoluciones

- **Gema → eclosionada:** 5 minutos desde el inicio de la partida.
- **Eclosionada → larva:** 3 días después de la eclosión.
- **Larva → juvenil:** completa las tres metas de cuidados. La ruta es clara con hasta 2 faltas y al menos 1 punto de disciplina; de otro modo es sombra.
- **Juvenil → capullo:** completa de nuevo las tres metas. La forma será nocturna si la ruta es sombra o hay 3 o más faltas; si no, será luminosa con al menos 2 puntos de disciplina, o serena con menos disciplina.
- **Capullo → polilla:** pulsa B para abrirlo; la forma se decidió al entrar al capullo.

Cada siesta debe terminar sus 3 horas para contar. Las metas no se completan simplemente esperando; los cuidados se registran durante la etapa correspondiente. Las duraciones usan el reloj interno mientras la simulación o la placa está funcionando, con las limitaciones del reloj mencionadas arriba.

## Medir memoria en la Pico física

Con los archivos copiados, abre la consola de MicroPython de la Pico y ejecuta:

```python
import os, gc
v = os.statvfs('/')
print('Almacenamiento total:', v[0] * v[2], 'bytes')
print('Almacenamiento libre:', v[0] * v[3], 'bytes')
gc.collect()
print('RAM libre ahora:', gc.mem_free(), 'bytes')
```

El almacenamiento libre depende del firmware, el sistema de archivos y las partidas existentes. La RAM libre cambia mientras se ejecuta Bixie; medirla desde la consola no sustituye probar el programa completo en la placa.

Los dibujos originales de gema, eclosionada, larva y polilla serena se convirtieron a texto en `sprites.py`; las polillas luminosa y nocturna están convertidas en `oled.py`. El dibujo luminoso procede de `bixita_PolillaSerena.png`, cuyo nombre original se conservó. No es necesario subir imágenes binarias. Las notas de Zaid se pueden editar en `notas_zaid.txt`; las frases de las acciones están en `acciones.py`.

## Probar la Pico con controles por USB

Instala MicroPython para Pico W y copia a la raíz de la placa `main.py` y los diez archivos indicados en «Copiar el proyecto». Usa los archivos de esta carpeta `wokwi`, no el `bixie.py` de la versión de tarjeta SD. Conecta el OLED y el buzzer como indica la tabla inferior; los pines de los botones pueden quedar sin conectar.

Para usar la terminal `mpremote` incluida en el entorno de este proyecto, abre PowerShell en la carpeta principal y ejecuta:

```powershell
.\.venv\Scripts\python.exe -m mpremote connect list
.\.venv\Scripts\python.exe -m mpremote connect COM5 repl
```

Sustituye `COM5` por el puerto USB de la Pico. Si aparece `>>>` y Bixie no está en marcha, pulsa Ctrl+D en la terminal para reiniciar MicroPython y ejecutar `main.py`. Con Bixie en marcha, escribe **A**, **B** o **C** en la terminal; cada letra equivale a pulsar el botón correspondiente. Si la terminal envía la entrada por líneas, pulsa Enter después de cada letra. Mayúsculas y minúsculas funcionan. Para volver al intérprete, pulsa Ctrl+C; para salir de `mpremote`, pulsa Ctrl+] o Ctrl+X. No abras al mismo tiempo otra aplicación que use el mismo puerto serie.

## Conexiones

El `diagram.json` incluye todos los cables:

| Componente               | Conexiones a la Pico W                     |
| ------------------------ | ------------------------------------------ |
| OLED I2C, dirección 0x3c | SDA → GP0, SCL → GP1, VCC → 3V3, GND → GND |
| Botón A                  | Un contacto → GP2, el otro → GND           |
| Botón B                  | Un contacto → GP3, el otro → GND           |
| Botón C                  | Un contacto → GP4, el otro → GND           |
| Buzzer                   | Positivo (2) → GP15, negativo (1) → GND    |

Los botones usan resistencias pull-up internas y tienen antirrebote en el programa. En el diagrama se desactiva el rebote simulado para que las pulsaciones sean más fáciles de probar. El OLED simulado es SSD1306, una aproximación para ensayar la interfaz del SSD1315 del proyecto.
