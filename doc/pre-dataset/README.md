# Pre-dataset: las 15 muestras

Datos de partida de Carlos (4), César (7) y Luismi (4), incluida `LUISMI_03`, cuya señal es compatible
con el sensor suelto. Las capturas y los análisis estaban antes en `doc/dataset/`; se trasladaron el 27/12/2026.

- `*.csv`: las 15 capturas reetiquetadas. `*.csv.original.bak`: copias previas a la primera edición.
- `DATASETS_REETIQUETADOS.txt`: lista de muestras reetiquetadas y notas.
- `comparacion_jugadores/` y `analisis_ventanas/`: figuras y análisis de las 15 capturas.
- `fusionado/`: fusión de las 15 muestras, 177.485 registros, generada el 27/12/2026.
  - `dataset_fusionado_15_muestras.zip`: un CSV con todos los registros, jugador, muestra y etiqueta.
  - `edge_impulse_2s_15_muestras.zip`: ventanas de 2 s a 100 Hz, 1.050 de entrenamiento (Carlos y Luismi) y 170 de prueba (César).
  - `indice_ventanas.csv` y `manifiesto.json`: procedencia y hashes.
- [paquetes_edge_impulse/](paquetes_edge_impulse/README.md): ZIP, índices y manifiestos de los datasets que se suben a Edge Impulse.

No guardar otros CSV directamente en esta carpeta: el analizador de ventanas carga todos los que encuentra en ella.

Los datasets a usar están en [doc/dataset/dataset-experimento 4](<../dataset/dataset-experimento 4/>).
