# Dataset de 2 s para Edge Impulse, sin la muestra 3 de Luismi

Variante de `doc/experimental/experimento_4/edge_impulse_2s/` generada el 27/12/2026 con el mismo exportador y los mismos parámetros:
ventanas de 2 s, 100 Hz, 200 puntos, avance de 250 ms en entrenamiento, Carlos y Luismi para
entrenamiento y César para prueba. Únicas diferencias: no entra `LUISMI_03` y `info.labels` incluye
el campo `name` de los ejemplos de la documentación de Edge Impulse.

| Clase | Entrenamiento: ventanas (tramos originales) | Prueba: ventanas (tramos originales) |
| --- | ---: | ---: |
| Pase | 76 (27) | 40 (40) |
| Recepción | 172 (60) | 61 (61) |
| Tiro | 212 (71) | 30 (30) |
| Manejo | 237 (5) | 27 (4) |
| Reposo | 253 (8) | 12 (5) |
| **Total** | **950** | **170** |

## Motivo de la exclusión

Se midió en cada gesto la vibración del giro en Z por encima de 15 Hz (RMS, señal filtrada por FFT).
Véase `vibracion_por_muestra.png`. En `LUISMI_03` sube de forma sostenida desde el segundo 10 aproximadamente,
lo que es compatible con el sensor suelto; es una inferencia a partir de la señal, no una observación del montaje.
`LUISMI_04` tiene 8 tiros de 35 con más de 100 °/s, y se conserva.

El CSV fusionado con las 15 muestras, incluida `LUISMI_03`, está en `../../fusionado/`.
El de las 14 que se usan aquí es `dataset_fusionado_14_muestras.zip`.

## Subida

Los CSV para subir están ya extraídos en [doc/dataset/dataset-experimento 4/todos](<../../../dataset/dataset-experimento 4/todos/>), en `training` y `testing`.
`edge_impulse_2s_para_subir.zip` es el paquete de origen, que incluye además `info.labels`.
Pendiente: importación real en Edge Impulse y entrenamiento.
