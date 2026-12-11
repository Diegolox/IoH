# Dataset de 2 s para Edge Impulse

**Entrenamiento: Carlos y Luismi. Prueba: César**, según la separación acordada. Cinco clases: pase, recepción, tiro, manejo y reposo.

| Archivo | Contenido |
| --- | --- |
| [todos_los_datos_etiquetados.csv](todos_los_datos_etiquetados.csv) | Los **177.485 registros originales**, sin remuestrear, con `jugador`, `experimento`, `muestra` (01/02…), archivo, categoría y fila de procedencia. Conserva también `undefined`. |
| [ventanas_2s.csv](ventanas_2s.csv) | CSV conjunto de las ventanas; añade ID de ventana/evento, variante, etiqueta de ventana y etiqueta original por punto. Para análisis y trazabilidad. |
| [edge_impulse_2s.zip](edge_impulse_2s.zip) | Paquete para descomprimir: **un CSV numérico por ventana** y `info.labels` con etiquetas, metadatos y separación entrenamiento/prueba. También disponible en [para_subir](para_subir/). |
| [indice_ventanas.csv](indice_ventanas.csv) · [manifiesto.json](manifiesto.json) | Contexto antes/después, tiempos de origen, hashes, parámetros y exclusiones. |

## Ventanas y contexto

Cada ventana tiene **2 s, 100 Hz y 200 puntos**, con tiempo relativo de 0 a 1990 ms. Se interpola linealmente usando el reloj del sensor; no se estira el gesto, no se rellena con ceros y no se normalizan los seis ejes (`g` y `°/s`). No se aplica un filtro antialias adicional; se conserva el CSV original para revisar otro preprocesado.

- **Pase/recepción/tiro en entrenamiento:** hasta tres variantes, con el 20 %, 50 % y 80 % del contexto sobrante antes del gesto. Por ejemplo, para un gesto de 0,6 s: 0,28/1,12 s, 0,70/0,70 s y 1,12/0,28 s de contexto antes/después. Se ajustan a los límites y se eliminan variantes repetidas.
- **Prueba:** una ventana alrededor de cada gesto, sin aumentos. Manejo/reposo usan ventanas puras con avance de 2 s en prueba y 250 ms en entrenamiento.
- Se conserva el gesto puntual completo, con al menos 50 ms a cada lado, sin cruzar otro gesto puntual, archivo ni hueco. La etiqueta corresponde al **gesto contenido**, no a una mayoría del 80 %. El contexto puede contener manejo/reposo o `undefined`.

| Clase | Entrenamiento | Prueba |
| --- | ---: | ---: |
| Pase | 103 | 40 |
| Recepción | 219 | 61 |
| Tiro | 238 | 30 |
| Manejo | 237 | 27 |
| Reposo | 253 | 12 |
| **Total** | **1.050** | **170** |

Solo se excluye de las ventanas una recepción de Luismi de una muestra; permanece en el maestro. Hay 192 gestos originales de entrenamiento y 131 de prueba: las variantes **no son gestos independientes**. `undefined` no se convierte automáticamente en una clase negativa.

## Subir a Edge Impulse

1. Descomprime el ZIP. En **Data acquisition → CSV Wizard**, utiliza uno de los CSV de `training/` como ejemplo: separador coma, cabecera, serie temporal con una lectura por fila, `timestamp` en **milisegundos**, 100 Hz y los seis ejes como valores. Una muestra por archivo; si pide un límite, 2000 ms. Etiqueta desde nombre/`info.labels`.
2. En **Upload data → Select a folder**, selecciona `para_subir/` (o la raíz descomprimida), incluido `info.labels`. Conserva las categorías indicadas: `training` y `testing`; **no hagas una división aleatoria automática**. No subas los dos CSV maestros con esta configuración.
3. En **Create impulse**, configura **Window size = 2000 ms**, **Window increase = 250 ms** y **Frequency = 100 Hz**. El avance es para el análisis deslizante posterior; los recortes de gestos ya llevan sus variantes de contexto.

Para ajustar el modelo, separa también la validación por jugador o toma completa dentro de entrenamiento: no mezcles variantes del mismo evento entre entrenamiento y validación. César queda reservado para la evaluación. Este test por recortes mide clasificación; los falsos positivos por minuto requieren además evaluación continua.

Formato contrastado con la documentación oficial de [CSV Wizard](https://docs.edgeimpulse.com/studio/projects/data-acquisition/csv-wizard) e [info.labels](https://docs.edgeimpulse.com/tools/specifications/data-annotation/ei-labels). **Verificación local; todavía no se ha probado la importación en un proyecto de Edge Impulse.**
