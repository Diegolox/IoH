# Comparación del dataset reetiquetado

[Vista superpuesta](gestos_por_jugador.png) · [SVG](gestos_por_jugador.svg)

Se analizaron 15 CSV y 177,485 muestras, con 346 tramos de gesto/reposo; `undefined` no se representa. Se dibujan 345 tramos y se conserva todo en [tramos.csv](tramos.csv).

| Gesto | Carlos · iniciado | César · avanzado | Luismi · avanzado |
| --- | ---: | ---: | ---: |
| [Pase](pase_segundos.png) | 17 tramos · 0.647 s | 40 tramos · 1.300 s | 19 tramos · 0.639 s |
| [Recepción](recepcion_segundos.png) | 44 tramos · 0.549 s | 61 tramos · 0.788 s | 33 tramos · 0.582 s |
| [Tiro de muñeca](tiro_segundos.png) | 28 tramos · 0.783 s | 30 tramos · 0.868 s | 52 tramos · 0.609 s |
| [Manejo](manejo_segundos.png) | 2 tramos · 14.754 s | 4 tramos · 11.288 s | 3 tramos · 8.811 s |
| [Reposo](reposo_segundos.png) | 5 tramos · 9.907 s | 5 tramos · 3.697 s | 3 tramos · 9.664 s |

Las duraciones de la tabla son medianas de los tramos con al menos dos muestras, desde la primera hasta la última muestra.

## Cómo leer las figuras

La vista conjunta conserva amplitudes físicas y superpone todos los tramos con líneas finas. El tiempo de cada tramo se transforma a 0–100 % para comparar la forma. Las líneas gruesas son medianas punto a punto tras interpolar cada tramo a 301 puntos; no son una captura real ni una estimación del efecto de la experiencia. Cada tramo pesa igual. La figura SVG permite ampliar. Las cinco vistas en segundos conservan la duración original y usan escalas comunes entre jugadores.

## Alcance y cautelas

- La unidad es un tramo contiguo etiquetado, no una repetición identificada mediante vídeo. Un tramo de manejo contiene múltiples acciones.
- Hay una recepción de Luismi de una sola muestra: figura en el inventario pero no puede interpolarse ni dibujarse como curva.
- La aceleración incluye gravedad. Se representan normas de tres ejes, no velocidad lineal; no se filtra ni se normaliza la amplitud.
- Se confirma Carlos iniciado y César/Luismi avanzados según Diego el 11/12/2026. `CARLOS.txt` dice LUISMI en el nombre: se conserva el original y no se usan sus otros metadatos personales.
- Luismi figura como LEFT y los otros como RIGHT. Su nota de campo también registra que soltó el sensor varias veces entre 01 y 03. No se pueden separar estos factores de la experiencia.
- Solo hay un iniciado y dos avanzados, con distinta cantidad de capturas y tramos. No se agrupan como si fueran réplicas independientes de cada nivel.
- Se incluyen todas las capturas reetiquetadas; las anotaciones subjetivas de calidad de César 01/02 no se usan como filtro.
- Los CSV y las copias originales no se modifican. `fuentes.json` guarda sus hashes SHA-256 y `tramos.csv` identifica archivo y filas de cada curva.

## Reproducir

Desde la raíz del repositorio:

```powershell
python code/herramientas/graficar/comparar_jugadores.py --dataset doc/dataset --salida doc/dataset/comparacion_jugadores
```
