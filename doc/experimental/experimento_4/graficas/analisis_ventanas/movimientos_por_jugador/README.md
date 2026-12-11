# Movimientos y duraciones por jugador

Cada figura agrupa todas las capturas de cada jugador. Los originales se conservan. Se distingue la forma temporal del movimiento de su espectro en frecuencias.

| Movimiento | Señal alineada y espectro | Duraciones por jugador |
| --- | --- | --- |
| Pase | [PNG](pase_alineado_espectro.png) · [SVG](pase_alineado_espectro.svg) | [Distribución](pase_duraciones.png) |
| Recepción | [PNG](recepcion_alineado_espectro.png) · [SVG](recepcion_alineado_espectro.svg) | [Distribución](recepcion_duraciones.png) |
| Tiro | [PNG](tiro_alineado_espectro.png) · [SVG](tiro_alineado_espectro.svg) | [Distribución](tiro_duraciones.png) |
| Manejo | [PNG](manejo_alineado_espectro.png) · [SVG](manejo_alineado_espectro.svg) | [Distribución](manejo_duraciones.png) |
| Reposo | [PNG](reposo_alineado_espectro.png) · [SVG](reposo_alineado_espectro.svg) | [Distribución](reposo_duraciones.png) |

## Todas las duraciones de cada jugador

- [Carlos · pase, recepción, tiro, manejo y reposo](carlos_ventanas_tiempo.png)
- [César · pase, recepción, tiro, manejo y reposo](cesar_ventanas_tiempo.png)
- [Luismi · pase, recepción, tiro, manejo y reposo](luismi_ventanas_tiempo.png)

## Lectura

- Pase/recepción/tiro: pico de giro en t=0, tiempo real en segundos. Línea mediana y banda P25–P75; se dibujan donde al menos la mitad de los tramos del jugador tienen datos. No se estiran ni normalizan las amplitudes.
- Manejo/reposo: ejemplo temporal representativo de 2 s; son actividades continuas, sin un impacto común que permita alinear sus ciclos.
- Espectros: mediana/P25/P75 de PSD de los tres ejes con media restada. Los gestos puntuales usan recortes iguales de 0,30 s que incluyen el máximo de giro; resolución real aproximada de 3,23 Hz. Manejo/reposo usan recortes iguales de 2 s, resolución 0,50 Hz. No son tamaños recomendados para un clasificador.
- Se interpola a 100 Hz para comparar en una rejilla uniforme y se muestra 0–40 Hz. El análisis espectral es exploratorio: no se atribuye más resolución a la interpolación. No se unen finales e inicios de CSV.
- Las duraciones agrupan los tramos originales por jugador, incluyendo el caso de una sola muestra señalado en la tabla. El máximo no se usa como regla automática para decidir ventanas.
- Cada tramo puntual pesa igual en su mediana; para manejo/reposo cada recorte de 2 s pesa igual. La aceleración temporal incluye gravedad; restar una media por eje no elimina toda la gravedad debida a cambios de orientación.
- Carlos iniciado y César/Luismi avanzados según Diego. Con tres jugadores no se aísla la experiencia de la lateralidad o de la sujeción del sensor.

Método: [periodograma de SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.periodogram.html). Detalle y hashes en `metodo_y_fuentes.json`; trazabilidad en `tramos_agrupados.csv` y `recortes_espectrales.csv`.
