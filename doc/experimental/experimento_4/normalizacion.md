# Normalización de los datos del experimento 4

Se ha creado una versión normalizada de los cinco datasets de 2 s para Edge Impulse. Los datasets originales no cambian.

## Por qué

La aceleración está en g, con valores de unidades, y el giro en °/s, con valores de cientos. Sin normalizar, los ejes de giro pueden pesar más en el modelo solo por su escala.

## Cómo se han normalizado los datasets

Cada eje se normaliza por separado (z-score):

`valor normalizado = (valor − media) / desviación`

1. Se juntan todos los puntos de las ventanas de `training` de un dataset, incluidas las variantes de contexto de cada gesto.
2. Se calculan la media y la desviación típica poblacional de cada uno de los seis ejes, redondeadas a 6 decimales.
3. Se aplican esos mismos valores a `training` y a `testing`.

Los valores salen solo de `training` para que los datos de prueba no influyan en la preparación. La columna `timestamp`, los nombres y el reparto no cambian.

Ejemplo con el dataset `todos`: un giro `gx_dps` de 500 °/s pasa a ser (500 − (−0,022)) / 161,969 = 3,09. Es decir, está 3,09 desviaciones por encima de la media.

No se normaliza cada ventana por separado: se perdería la intensidad del gesto, que ayuda a distinguir un tiro de un pase.

### Valores usados

Media:

| Dataset | `ax_g` | `ay_g` | `az_g` | `gx_dps` | `gy_dps` | `gz_dps` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Carlos | 0,509 | 0,798 | −0,140 | 1,680 | 0,602 | 1,097 |
| César | 0,606 | 0,767 | −0,298 | 3,731 | −1,409 | −6,631 |
| Luismi | 0,607 | −0,764 | −0,426 | −3,129 | 0,153 | 0,821 |
| Todos | 0,552 | 0,095 | −0,278 | −0,022 | 0,679 | −0,010 |
| Mezclado | 0,583 | 0,275 | −0,283 | 1,740 | −0,112 | −2,511 |

Desviación:

| Dataset | `ax_g` | `ay_g` | `az_g` | `gx_dps` | `gy_dps` | `gz_dps` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Carlos | 0,606 | 0,417 | 0,549 | 89,340 | 86,097 | 38,759 |
| César | 0,540 | 0,722 | 0,706 | 237,134 | 79,273 | 60,879 |
| Luismi | 0,923 | 1,016 | 1,120 | 216,757 | 103,978 | 63,612 |
| Todos | 0,771 | 1,081 | 0,869 | 161,969 | 94,482 | 52,885 |
| Mezclado | 0,655 | 1,042 | 0,808 | 184,173 | 92,506 | 54,538 |

Las tablas están redondeadas. Los valores exactos están en [normalizacion_datasets.json](normalizacion_datasets.json).

## Qué no corrige

- **La orientación del sensor.** La media de `ay_g` es positiva en Carlos y César y negativa en Luismi, que juega con la lateralidad contraria. En `todos` hay una sola media, así que esa diferencia permanece.
- **Las diferencias entre jugadores.** Los datasets individuales usan cada uno su propia escala: un 1 en Carlos y un 1 en César no son la misma intensidad. Para comparar la fuerza entre jugadores hay que usar los datos originales.

## Normalización de las features

Es otro proceso: no se normaliza la señal, sino las características calculadas a partir de cada ventana. La fórmula es la misma, (valor − media) / desviación, aplicada a cada una de las 78 features calculadas con la señal sin normalizar.

- En `features_normalizadas.csv`, la media y la desviación salen de las 950 ventanas de `training` de `todos` (Carlos y Luismi). César no interviene.
- En las pruebas de acierto salen solo de los dos jugadores con los que se entrena.

Resultado con un jugador que el modelo no ha visto (media del acierto de los cinco gestos):

| Jugador de prueba | Sin normalizar | Con features normalizadas |
| --- | ---: | ---: |
| César | 69 % | 83 % |
| Carlos | 58 % | 85 % |
| Luismi | 82 % | 91 % |

En `todos`, las ventanas acertadas pasan del 68 % al 80 %. Persisten los fallos en los pases de César y los tiros de Carlos. Es una prueba hecha fuera de Edge Impulse, con una red pequeña (20 + 10 neuronas, 30 ciclos).

Los archivos y la comparación completa están en [features/README.md](features/README.md), y los valores usados en [parametros_normalizacion.csv](features/parametros_normalizacion.csv).

En Edge Impulse corresponde a la opción **Normalize features** del bloque [Spectral features](https://docs.edgeimpulse.com/studio/projects/processing-blocks/blocks/spectral-analysis).

## Cómo usarlo

- **Recomendación:** empezar con los datasets originales y activar **Normalize features**. Así la normalización forma parte del modelo.
- **Con los CSV normalizados:** antes de clasificar datos nuevos hay que aplicarles la media y la desviación del dataset con el que se entrenó.
- No mezclar versiones: `training` y `testing` deben salir de la misma carpeta.
- Los CSV normalizados no sustituyen a **Normalize features**: conviene activarla también con ellos. Con esa opción activa, partir de unos CSV u otros debería dar resultados casi iguales.

Normalizar las features mejora los resultados en la prueba local. Falta comprobarlo en Edge Impulse, entrenando con y sin **Normalize features** y comparando **Model testing**.

## Archivos y reproducción

- Originales: [dataset-experimento 4](<../../dataset/dataset-experimento 4/>)
- Normalizados: [dataset-experimento 4 normalizado](<../../dataset/dataset-experimento 4 normalizado/>)
- Script: [normalizar_datasets.py](../../../code/herramientas/preparar_edge_impulse/normalizar_datasets.py)

Desde la raíz del repositorio, con una carpeta de salida y un JSON que no existan todavía:

```powershell
python code/herramientas/preparar_edge_impulse/normalizar_datasets.py --entrada "doc/dataset/dataset-experimento 4" --salida "ruta/nueva" --parametros "ruta/valores.json"
```

Comprobado: cada CSV normalizado conserva sus 200 puntos y sus tiempos, y al deshacer la operación se recuperan los valores originales salvo el redondeo (error máximo de 0,00012).
