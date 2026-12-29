# Vídeo y gestos

Muestra la webcam en directo con el último gesto que envía la placa, permite
etiquetar con el teclado y guarda el vídeo y los datos con un mismo reloj.
La placa clasifica; la app solo recibe, muestra y guarda.

## Uso

1. Abre `abrir_video_gestos.cmd` con doble clic. La primera vez instala lo
   necesario (unos 200 MB, hace falta internet) y después abre directamente.
2. Elige la **cámara** y el **sensor**. Recuerda la elección para la próxima vez.
3. Pulsa **Iniciar grabación** o **Espacio**.
4. Mantén pulsada **P** pase, **R** recepción, **T** tiro, **M** manejo o
   **Q** reposo. Con ninguna o con varias a la vez no hay etiqueta.
5. Pulsa **Detener** o **Espacio** y elige la carpeta.

**F11** cambia entre pantalla completa y ventana; **Esc** sale de pantalla
completa. Las teclas funcionan con la ventana activa: si cambias a otra, la
etiqueta se cierra en ese momento.

Para probar sin webcam ni placa, elige **Cámara simulada** y **Modo simulado**.
Sale un aviso amarillo y los archivos llevan `simulado` en el nombre, aunque
solo sea simulada una de las dos cosas.

| Indicador | Verde | Rojo | Amarillo |
| --- | --- | --- | --- |
| Sensor | Conectado | Desconectado, no encontrado o sin gestos | Sin configurar o buscando |
| Cámara | Llegan fotogramas; muestra los fps medidos | Más de 1 s sin fotogramas | Sin configurar o abriendo |

**Recibiendo datos** está en gris y destella en azul claro con cada mensaje. El
sensor no se pone rojo por falta de mensajes, porque no se conoce su cadencia. A los
2 s sin mensajes nuevos, el gesto y su tramo del histórico se atenúan.

En el histórico, los tramos en los que no cabe el nombre llevan la letra de su tecla.

## Qué se guarda

Una carpeta `IoH_AAAAMMDD_HHMMSS` por grabación:

| Archivo | Contenido |
| --- | --- |
| `video.mp4` | Imagen de la webcam, sin paneles ni audio. H.264. |
| `gestos.csv` | Una fila por mensaje recibido: llegada, gesto, confianza, contador, mensajes perdidos, hora de la placa, etiqueta mantenida en ese momento y bytes originales. Los mensajes no válidos se guardan con `valido=0`. |
| `etiquetas.csv` | Inicio, fin y duración de cada etiqueta. Los huecos no tienen etiqueta. |
| `fotogramas.csv` | Hora de cada fotograma y su número en el vídeo, desde 0. |
| `eventos.csv` | Inicio, fin y cortes del sensor o de la cámara. |
| `sesion.json` | Cámara, resolución, fps medios, recuentos y errores. |

Los CSV usan `;` y punto decimal, como los del resto del proyecto. **El instante
0 es el primer fotograma**, y `t_ms` coincide con el tiempo del vídeo. El vídeo
conserva los intervalos reales entre fotogramas, así que sus fps no son constantes.

La hora de cada fotograma es la de llegada al PC. No incluye el retraso de la
propia webcam, que no se ha medido. `pc_time_iso` parte de la hora del PC al
iniciar y avanza con el mismo reloj que `t_ms`.

### Si algo sale mal

Se escribe durante la grabación en
`%LOCALAPPDATA%\IoH\video_gestos\grabaciones_pendientes`. El original solo se
borra después de comprobar el tamaño de cada archivo copiado.

- **Cancelas la carpeta o falla la copia:** la grabación sigue ahí y la pantalla de
  inicio muestra «grabación sin guardar».
- **La app se cierra de golpe:** al volver a abrirla aparece igual. Se puede
  perder alrededor del último segundo de vídeo; `fotogramas.csv` puede tener entonces
  más filas que el vídeo.
- **Falla la escritura de un archivo:** sale un aviso rojo y los demás continúan.
- **El PC no da abasto:** los fotogramas que no entran en el vídeo quedan en
  `fotogramas.csv` con `fotograma_video` vacío y aparece un aviso.

Los errores internos se anotan en `%LOCALAPPDATA%\IoH\video_gestos\app.log`.

## Mensaje que debe enviar la placa

**Propuesta: ningún firmware actual lo envía.** Con el firmware 03, el sensor sale
en rojo con «firmware sin gestos».

- Nombre BLE: `XIAO-IMU`
- Servicio: `ac450001-8c4d-4e82-a36d-2715dca20104`, el de los prototipos
- Característica nueva, con *notify*: `ac450003-8c4d-4e82-a36d-2715dca20104`

Ocho bytes, little-endian (`<IHBB`):

| Byte | Tipo | Campo |
| --- | --- | --- |
| 0–3 | `uint32` | `placa_ms`: `millis()` al acabar la ventana clasificada |
| 4–5 | `uint16` | `contador`: suma 1 por mensaje y vuelve a 0 tras 65535 |
| 6 | `uint8` | `gesto`: 0 sin gesto, 1 pase, 2 recepción, 3 tiro, 4 manejo, 5 reposo |
| 7 | `uint8` | `confianza`: de 0 a 100 |

```cpp
struct __attribute__((packed)) Gesto {
  uint32_t placa_ms;
  uint16_t contador;
  uint8_t gesto;
  uint8_t confianza;
};
```

Los códigos no siguen el orden de las clases de Edge Impulse: el firmware tiene
que traducir por nombre de clase, no copiar el índice. Puede enviar cuando quiera.

Si cambia el formato, solo hay que editar `protocolo.py`.

`placa_ms` y `t_ms` son relojes distintos, sin sincronizar. Sirven para ver cómo
varía el retraso, pero su diferencia no es el retraso total.

## Desarrollo

`app.py` es la ventana, `camara.py` la webcam, `sensor.py` el Bluetooth y la
simulación, `grabacion.py` el guardado y `protocolo.py` el mensaje.

```powershell
& "$env:LOCALAPPDATA\IoH\video_gestos\venv\Scripts\python.exe" -B -m unittest -v
```

**Comprobado el 29/12/2026 en Linux con Python 3.11:** 17 pruebas automáticas
sobre el formato, el reloj común, el guardado, los fallos de disco, el cierre de
golpe, la reconexión con una placa y una cámara imitadas, y la ventana con
teclado simulado. Además, 15 s a 1920 × 1080 y 30 fps con imágenes sintéticas,
sin fotogramas perdidos.

**Sin comprobar:** el lanzador y la app en Windows, la webcam real (nombre,
resolución y fps), el Bluetooth con la placa y el teclado físico.
