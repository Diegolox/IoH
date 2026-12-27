# Analizador de ventanas IoH

Abre **`abrir_analizador_ventanas.cmd`** con doble clic. Carga automáticamente
los CSV reetiquetados de `doc/pre-dataset/`. Requiere Python 3 con Tkinter, NumPy y
Matplotlib y SciPy.

```powershell
python -m pip install -r requirements.txt
python analizar_ventanas.py
```

El programa ayuda a comparar tamaños de ventana; no entrena ni decide la
configuración definitiva. Las capturas y sus copias no se modifican.

## Uso

1. Elige un **jugador** o Todos, y el **gesto** cuya distribución quieres ver.
   Se agrupan todos los CSV de cada jugador, conservando los archivos fuente.
   **Movimiento y espectro** muestra una figura de cuatro paneles por gesto:
   aceleración y giro alineados por el máximo de giro, y sus espectros en Hz.
   Las líneas son medianas con bandas P25–P75. Manejo/reposo muestran un
   ejemplo representativo de 2 s y el espectro conjunto de sus recortes.
   La tabla inferior contiene todos los gestos del jugador elegido. Arrastra
   el separador entre gráfica y tabla para darles más espacio.
   En Duraciones, al elegir un jugador concreto se muestran juntos sus cinco
   tipos de movimiento, separando gestos puntuales y actividades continuas.
2. En **Duraciones por jugador**, revisa mediana, P90/P95 y máximo. Las cajas y puntos
   muestran todos los tramos; la curva acumulada indica qué porcentaje tiene
   una duración menor o igual al tiempo del eje X. La raya es la ventana evaluada.
3. En **Probar ventanas**, modifica duración, solapamiento y etiqueta mínima;
   pulsa **Evaluar ventanas**. La comparativa usa el mismo solapamiento y
   umbral para tamaños de 0,5 a 3 s. Doble clic en una fila para evaluar ese tamaño.
4. En **Revisar tramos**, inspecciona los casos largos, los picos de aceleración
   y giro, y el encaje de una ventana de la rejilla. El inventario se filtra
   por jugador y gesto. Los tramos de una muestra se señalan y se conservan.
5. **Exportar análisis** crea `analisis_ventanas/` bajo la carpeta que elijas,
   con tablas CSV, figuras del gesto seleccionado, configuración y SHA-256
   de los archivos fuente. Exporta la última configuración **evaluada**,
   indicada encima de las pestañas. En `movimientos_por_jugador/` genera
   una figura de movimiento/espectro y otra de duración para cada uno de
   los cinco movimientos, según el filtro de jugador evaluado.
   También incluye `carlos_ventanas_tiempo.png`, `cesar_ventanas_tiempo.png` y
   `luismi_ventanas_tiempo.png` cuando el filtro es Todos.

El espectro usa recortes iguales entre jugadores de 0,30 s para gestos
puntuales y 2 s para actividades continuas. Estos tiempos permiten comparar
el espectro; no son una propuesta de ventana para entrenar. La resolución
real de los gestos cortos es gruesa (≈3,23 Hz); en manejo/reposo es ≈0,50 Hz.
Método y trazabilidad se exportan junto a las figuras. La ventana Hann puede
atenuar un pico cercano al borde del recorte; la comparación es exploratoria.

## Qué significan las medidas

| Medida | Para qué sirve |
| --- | --- |
| Media | Referencia central sensible a los tramos largos. |
| Mediana | Centro de la distribución; no garantiza cubrir los gestos largos. |
| P90/P95 | Duración bajo la que queda aproximadamente el 90/95 % de los tramos. |
| Máximo | Localiza extremos para revisar; no fija por sí solo la ventana. |
| Cabe por duración | Porcentaje de tramos cuya duración no supera la ventana. |
| Completo en la rejilla | Porcentaje de tramos completos dentro de al menos una ventana generada. Depende también del salto y de la fase de la rejilla. |
| Completo + su clase | Además, alguna de esas ventanas queda aceptada como la clase del tramo según el umbral. |
| Mixta | Ninguna etiqueta alcanza el umbral o hay empate. `undefined` participa en el cálculo. |
| Ventanas de su clase | Número de ventanas aceptadas como esa clase; las solapadas no son independientes. |

La proporción de cada etiqueta se calcula por **tiempo**, no por número de
muestras. Una ventana de 2 s puede contener un pase completo de 0,6 s y, aun
así, no etiquetarse como pase si se exige una ocupación del 80 %. Esa exigencia
es un escenario editable, no una recomendación ni una métrica de precisión.

Pase, recepción y tiro se tratan como gestos puntuales. Manejo y reposo son
actividades continuas: su tramo completo no tiene que caber en una ventana.
Los picos de señal ayudan a inspeccionar casos; no son duraciones.

## Método y límites

- Usa el reloj de la XIAO y el soporte temporal de cada muestra: hasta la
  siguiente muestra; en el final de archivo/bloque se añade un intervalo
  mediano estimado. Es aproximadamente un intervalo más que `última−primera`
  de las gráficas anteriores; ambas medidas se exportan.
- Los huecos >5 veces la mediana del intervalo separan bloques. Las ventanas
  nunca cruzan archivos ni huecos, ni se rellenan las incompletas.
- Salto = duración × (1−solapamiento); la rejilla comienza en el primer tiempo
  de cada bloque. Percentiles con interpolación lineal; desviación muestral.
- En la comparativa, la cobertura agregada da igual peso a cada grupo
  jugador×pase/recepción/tiro que tenga datos. Se conserva el detalle por grupo.
- El dataset actual tiene un iniciado y dos avanzados. La experiencia fue
  confirmada por Diego; la lateralidad y la sujeción del sensor también varían.
- Para un clasificador de ventana fija, evaluar una longitud común antes de
  conocer la clase. Validar candidatas entrenando con separación por jugador
  y captura. No repartir ventanas solapadas de una misma captura entre train/test.

La pestaña **Cómo decidir** explica el procedimiento dentro de la aplicación.

## Exportación sin interfaz y pruebas

Desde la raíz del repositorio:

```powershell
python code/herramientas/analizar_ventanas/analizar_ventanas.py --exportar doc/pre-dataset/analisis_ventanas --ventana 2 --solapamiento 0.5 --umbral 0.8
python -B -m unittest discover -s code/herramientas/analizar_ventanas -v
```

`--dataset` permite otra carpeta. La exportación comprueba que los CSV no
hayan cambiado desde la carga. Si cambian, hay que recargar antes de exportar.
