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
- El menú principal incluye **Jugar**, **Cuidar**, **Conversar**, **Estado** y **Config.** En Config. puedes cambiar la fecha o la hora con los mismos botones.
- **Conversar** contiene **Cuento**, **Dato** y **Nota Zaid**. Las notas están en su propio archivo y no se mezclan con los datos de geología.
- La aventura tiene elección de destino y de cómo explorar. En entrenamiento, responde **DEFENSA** a **GOLPE** y **ATAQUE** a **CUBRE** durante tres rondas.
- Desde larva, cada etapa activa necesita **20 comidas**, **30 siestas completas** y **40 juegos terminados**. Los contadores se ven en Estado. La disciplina y las faltas determinan la ruta. En el capullo, pulsa B para obtener la forma adulta.
- Si Bixie no tiene pedidos, el OLED se apaga tras 15 segundos sin interacción. Al dormir se apaga al cerrar el mensaje. La primera pulsación muestra la hora y fecha y la segunda vuelve al inicio. Una necesidad enciende el aviso cuando está despierta.

Los tiempos son los mismos que en Windows: eclosión en **5 minutos**, eclosionada durante **1 hora y 40 minutos**, y cada siesta dura **3 horas**. El tiempo es el de la **simulación**, que puede avanzar más lento que el reloj real. El ajuste de fecha y hora visible no adelanta la evolución ni los cuidados.

Wokwi puede reconstruir la memoria virtual y el reloj al detener o reiniciar la simulación. No dependas de esta partida como respaldo ni de que calcule el tiempo transcurrido mientras el simulador está detenido. Si el RTC virtual arranca sin una fecha válida, se usa una fecha base para el tiempo interno; la fecha que introduces se usa para el reloj mostrado. La versión para una Pico física requiere resolver por separado la conservación del reloj y de la partida.

Los dibujos originales de gema, eclosionada, larva y polilla se convirtieron a texto en `sprites.py`, así que no es necesario subir imágenes binarias. Las notas de Zaid se pueden editar en `notas_zaid.txt`; las frases de las acciones están en `acciones.py`.

## Conexiones

El `diagram.json` incluye todos los cables:

| Componente | Conexiones a la Pico W |
| --- | --- |
| OLED I2C, dirección 0x3c | SDA → GP0, SCL → GP1, VCC → 3V3, GND → GND |
| Botón A | Un contacto → GP2, el otro → GND |
| Botón B | Un contacto → GP3, el otro → GND |
| Botón C | Un contacto → GP4, el otro → GND |
| Buzzer | Positivo (2) → GP15, negativo (1) → GND |

Los botones usan resistencias pull-up internas y tienen antirrebote en el programa. En el diagrama se desactiva el rebote simulado para que las pulsaciones sean más fáciles de probar. El OLED simulado es SSD1306, una aproximación para ensayar la interfaz del SSD1315 del proyecto.
