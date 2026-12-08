# Bixie en Windows y Raspberry Pi Pico W

La carpeta `sd` contiene el programa de Windows, los sprites, la libreta geológica y la partida. Puedes mover la carpeta completa y abrir Bixie desde ella. En la Pico W, MicroPython carga el núcleo de Bixie desde la microSD y lo ejecuta en RAM. El PC funciona como terminal USB y sincroniza el reloj de la placa.

## Abrir el simulador en Windows

```cmd
cd /d "C:\Users\siniestros\Desktop\Proyecto P\sd"
python bixie.py
```

Se abre una carcasa virtual con una pantalla monocromática de **128 × 64 píxeles**. El área visible simula una diagonal de **0,96″ (24,38 mm)**, aproximadamente **21,8 × 10,9 mm**. [Módulo SSD1315 de referencia](https://www.waveshare.com/wiki/0.96inch_OLED_Module)

El simulador usa la densidad que informa el monitor. Si el tamaño físico difiere, pulsa **Calibrar tamaño**, mide con una regla la distancia entre las marcas e introduce el resultado en milímetros. La calibración se aplica al monitor durante la sesión.

Puedes hacer clic en A, B y C o usar esas teclas. Pulsa **M** para silenciar los pitidos del buzzer simulado.

La pantalla se apaga tras **15 segundos sin pulsar botones** si Bixie no tiene pedidos pendientes. Si eliges **Dormir**, descansa durante **3 horas** y la pantalla se apaga al cerrar el mensaje; la energía se recupera al despertar. Mientras lees un mensaje, juegas o ajustas el reloj, no se apaga por inactividad. Los cuidados y la evolución siguen contando mientras la pantalla está apagada.

Con la pantalla apagada, la **primera pulsación** de cualquier botón muestra la hora y la fecha. La **segunda pulsación** desbloquea y vuelve al menú principal, sin ejecutar la acción del botón. Si no pulsas de nuevo, el reloj se apaga después de 15 segundos. Una nueva necesidad enciende la pantalla con su aviso cuando Bixie está despierta; durante el sueño las necesidades siguen sonando, y las pendientes se muestran al despertar.

Esto simula el comportamiento del OLED en Windows; por sí solo no reduce el consumo de la pantalla o del ordenador físicos.

El simulador usa Tkinter, incluido en la instalación estándar de Python para Windows. El comando `python bixie.py --cmd` permite controlar el menú por texto; escribe `a`, `b`, `c` o `/ayuda` y usa `salir` para cerrar. Tanto la ventana como `--cmd` usan los tiempos reales descritos abajo.

Al arrancar, la fecha y la hora se ajustan en la pantalla del tamagotchi, sin caja de texto. Para cada campo pulsa **A para subir**, **C para bajar** y **B para confirmar**: primero día, mes y año; después hora y minuto en formato de 24 horas. Para cambiarlas más tarde, entra en **Config. → Fecha** o **Config. → Hora** y usa los mismos botones. En el modo de texto `--cmd`, usa `/reloj` para modificarlas.

El reloj mostrado y el reloj del progreso son independientes: cambiar la fecha o la hora de Bixie **no acelera, retrasa ni reinicia** la evolución, los cuidados o los recuerdos. El progreso sigue el tiempo del equipo y continúa mientras el programa está cerrado. Por eso, si el reloj de Windows pierde la fecha durante un corte de energía, es necesario corregir también el reloj del equipo para que el tiempo transcurrido sea fiable; ajustar solo el reloj de Bixie no cambia el progreso.

## Jugar con tres botones

El menú principal tiene **Jugar, Cuidar, Conversar, Estado y Config.**, en ese orden, y el OLED muestra una opción a la vez. Las leyendas **A MOVER**, **B OK** y **C VOLVER** van en la carcasa. Si Bixie necesita algo, aparece un símbolo a su lado en el inicio y **Cuidar** sugiere la acción correspondiente.

En **Estado**, pulsa **A** para recorrer hambre, energía, sueño, ánimo, crecimiento, faltas, disciplina, victorias y los contadores de comidas, siestas y juegos. Los primeros cuatro se muestran de 0 a 100. El sueño se calcula como **100 menos la energía**: cuanto mayor es el número, más sueño tiene. En hambre, un número mayor significa más hambre. Pulsa **B** o **C** para volver al menú principal. En **Conversar** están los cuentos, los datos geológicos y las notas de Zaid, cada uno en su propia opción. Escuchar un cuento sube 12 puntos su felicidad y escuchar un dato de piedras sube 8. Los textos se muestran por páginas. **A** o **B** avanza, y **C** sale de la lectura. La última página se cierra sola después de 8 segundos sin pulsar botones; **B** también permite cerrarla antes. Al cerrar el mensaje de una acción terminada, Bixie vuelve al menú principal.

En **Jugar → Aventura**, elige primero el destino y después si prefieres observar con la lupa o buscar pistas. En **Jugar → Entrenar**, hay tres rondas: cuando el rival muestra **GOLPE**, elige **DEFENSA**; cuando muestra **CUBRE**, elige **ATAQUE**. Usa A para elegir, B para confirmar y C para cancelar. Dos o tres aciertos cuentan como una victoria. En CMD, `/menú` muestra las opciones entre corchetes.

El modo USB usa las mismas entradas. Más adelante, los botones físicos pueden enviar `a`, `b` y `c` a `turno`.

`simulador.py` y `oled.py` dibujan la vista de Windows. La sección de la Pico W indica qué archivos copiar a la tarjeta física.

## Evolución y necesidades

Bixie conserva sus diseños de **gema**, **eclosionada** y **larva con forma de capullo**. Después pasa por una etapa juvenil, un nuevo capullo y una forma adulta. Solo la gema y la eclosionada evolucionan por tiempo.

| Etapa | Requisito | Resultado |
| --- | --- | --- |
| Gema | 5 minutos | Eclosionada |
| Eclosionada | 3 días | Larva con el capullo original |
| Larva | Las tres metas de cuidado | Juvenil clara o sombra según disciplina y faltas |
| Juvenil | Las tres metas de cuidado de esa etapa | Nuevo capullo; aquí se fija la forma adulta |
| Capullo | Pulsa B | Polilla adulta, sin esperar un plazo |

La rama depende de **disciplina y faltas**. Al salir de larva, con 0–2 faltas y al menos un punto de disciplina aparece la juvenil clara; en los demás casos aparece la juvenil sombra. Al entrar al capullo, la ruta clara con 0–2 faltas y al menos dos puntos de disciplina produce la **polilla luminosa**; con un punto produce la polilla serena. La ruta sombra o tres faltas o más producen la polilla nocturna. Las victorias de entrenamiento no determinan la rama. La forma queda fijada al entrar al capullo. El dibujo luminoso usa `bixita_PolillaSerena.png` y el sereno usa `bixita_polilla.png`; se conservaron los nombres originales de los archivos.

Una falta se registra una sola vez por cada necesidad pendiente que pasa **3 horas** sin atenderse, incluyendo el espacio sucio. Al atenderla vuelve a poder contarse si aparece otra vez. Las faltas, la disciplina y las victorias se consultan en Estado. Las partidas antiguas conservan su etapa y el valor que antes se llamaba justicia pasa a llamarse disciplina; los nuevos contadores de cuidados comienzan en cero.

En **cada una de las etapas larva y juvenil** hay que completar **20 comidas, 30 siestas y 40 juegos**, sin una espera adicional para evolucionar. Los contadores empiezan de nuevo al llegar a la siguiente etapa. El capullo permanece visible hasta pulsar **B** para abrirlo; no exige esperar. Una comida cuenta si Bixie tiene algo de hambre; una siesta cuenta al terminar sus tres horas; una aventura o entrenamiento cuenta al finalizar, incluso si no se gana. Cancelar un juego no suma. Los contadores no necesitan coincidir con una solicitud pendiente y se pueden consultar en Estado.

Con las siestas actuales de tres horas, completar 30 siestas requiere al menos **90 horas reales por etapa**, aunque no haya un temporizador de evolución adicional.

Los primeros pedidos de comida, juego y descanso aparecen respectivamente a las **4, 8 y 16 horas** después de eclosionar. El primer popó aparece a las **8 horas**. Dejar el espacio sucio durante **12 horas** causa enfermedad y permanecer enferma durante **36 horas** causa la muerte.

| Pedido | Primer aviso | Intervalo tras atender | Pitido |
| --- | ---: | ---: | --- |
| Comer | 4 h | 4 h | Un tono breve |
| Jugar | 8 h | 8 h | Dos tonos ascendentes |
| Dormir | 16 h | 24 h | Tres tonos descendentes |

El primer popó aparece a las **8 horas** de eclosionar. Después de limpiar, el siguiente se programa a las **8 horas**. Darle de comer puede adelantarlo a **6 horas** después de la comida. Si pasan **12 horas** con el espacio sucio, se enferma. Limpia el espacio y luego elige **Medicina** para curarla.

Si Bixie pasa **36 horas enferma**, muere. Una pantalla de despedida sustituye los avisos. Pulsa **B** en el simulador o escribe `b` en `--cmd` para empezar con otro huevo y memoria nueva.

Cuando ves **Te llama**, puedes elegir **Corregir** para ganar un punto de disciplina. Las tres primeras llamadas se intentan cada dos horas; si hay una necesidad real pendiente, la llamada espera. Después se intentan cada 24 horas.

Los símbolos son: **plato y tenedor** para hambre, **pelota** para juego, **Z** para sueño, **popó** para limpieza, **cruz** para medicina y **!** cuando llama. Cada necesidad tiene su propio patrón de pitidos. El símbolo invierte sus colores unos segundos al aparecer; si hay varios pedidos pendientes, se alternan en la pantalla de inicio. En Windows, el buzzer vuelve a sonar **una hora** después si queda algún pedido. En `--cmd`, escribe `/estado` para consultar el espacio y la salud.

## Cuentos, geología y notas de Zaid

El menú **Conversar** reúne tres opciones independientes:

- **Cuento** combina fragmentos de `historias.txt`. Bixie y su amigo Tilo imaginan una salida, un hallazgo y una pequeña aventura.
- **Dato** elige uno de los 73 datos de `geologia.txt` y muestra tanto el dato como su explicación. El archivo conserva los enlaces a las fuentes para poder consultarlas.
- **Nota Zaid** muestra una de las notas de cariño de `notas_zaid.txt`. No se mezclan con los datos geológicos ni aparecen al elegir **Dato**.

Puedes editar `historias.txt` con las piezas que ya admite el archivo. En `notas_zaid.txt`, escribe una nota por línea, en UTF-8; cada nota admite hasta 240 caracteres y puede llevar tu firma. Las frases de comer, dormir, limpiar, medicina, corrección, aventura y entrenamiento están en `acciones.py`; conserva `{aciertos}` en las frases de entrenamiento para mostrar el resultado. El programa funciona con textos de respaldo si no puede abrir los archivos de contenido.

Los hallazgos de las aventuras son imaginarios. Los datos geológicos se apoyan en fuentes como el [USGS sobre minerales y rocas](https://www.usgs.gov/educational-resources/whats-new-weeks-9-12), la [escala de Mohs](https://pubs.usgs.gov/gip/gemstones/mineral.html) y el [NPS sobre fósiles](https://www.nps.gov/subjects/fossils/what-is-a-fossil.htm); las referencias específicas figuran en `geologia.txt`.

## Partida y recuerdos

Bixie guarda la partida en `bixie_memoria.a.json` y `bixie_memoria.b.json`, que usa de forma alterna. Al abrir de nuevo retoma la fase, los cuidados y los plazos a partir del tiempo transcurrido. Puedes cerrar el simulador entre cuidados. La ventana y CMD usan la misma partida, una sesión a la vez.

El guardado conserva las etapas, el reloj, las necesidades y los contadores de cuidados. Los campos de conversaciones de partidas anteriores se conservan para no borrar datos, pero ya no se usan para generar nuevas respuestas.

## Pasar a la Pico W cuando tengas el equipo

1. Instala el [firmware oficial de MicroPython para Pico W](https://micropython.org/download/RPI_PICO_W/). El modo USB está preparado para MicroPython 1.29.
2. Usa una microSD con FAT32. Copia `mascota.py`, `acciones.py`, `cuentos.py`, `curiosidades.py`, `notas.py`, `historias.txt`, `geologia.txt` y `notas_zaid.txt` **a la raíz de la tarjeta**. Si quieres llevarte tu partida, copia también los archivos `bixie_memoria.*.json` que existan.
3. Con la placa apagada, conecta un lector microSD SPI con señales de **3,3 V**. Para un lector cuya alimentación admite 3,3 V, usa esta asignación. Verifica el voltaje del módulo y consulta el [pinout oficial](https://datasheets.raspberrypi.com/picow/PicoW-A4-Pinout.pdf).

   | Lector SPI | Pico W | Pin físico |
   | --- | --- | --- |
   | MISO / DO | GP16 | 21 |
   | CS | GP17 | 22 |
   | GND | GND | 23 |
   | SCK / CLK | GP18 | 24 |
   | MOSI / DI | GP19 | 25 |
   | VCC de 3,3 V | 3V3(OUT) | 36 |

4. En el PC, abre CMD en `sd` con el entorno virtual activado si lo usas, e instala las herramientas USB. `bixie.py` carga en RAM el controlador SPI incluido en esta carpeta. [Controlador oficial de MicroPython](https://github.com/micropython/micropython-lib/blob/master/micropython/drivers/storage/sdcard/sdcard.py)

   ```cmd
   python -m pip install -r requirements.txt
   ```

5. Conecta la Pico W por USB y ejecuta `python bixie.py --pico`. Para indicar el puerto manualmente, identifica el puerto con `python -m mpremote connect list` y usa, por ejemplo, `python bixie.py --pico --puerto COM5`.

La placa usa la hora de Windows enviada por USB y guarda su partida en la microSD. El lector y el control por texto funcionan sin Wi-Fi. Escribe `salir` antes de quitar la tarjeta para que el programa pueda desmontarla.
