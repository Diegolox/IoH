# Paquetes y trazabilidad de los datasets para Edge Impulse

**Para subir a Edge Impulse, usa [doc/dataset/dataset-experimento 4](<../../dataset/dataset-experimento 4/>)**: `carlos`, `cesar`,
`luismi` y `todos`, solo con los CSV de `training` y `testing`. Aquí se conservan los ZIP de los que se extrajeron,
con sus índices, manifiestos y hashes.

Ventanas de 2 s a 100 Hz (200 puntos, seis ejes). Las capturas de origen están en `../`.
`LUISMI_03` queda fuera de todos por decisión de Diego.

| Carpeta | Entrenamiento | Prueba | Qué mide la prueba |
| --- | --- | --- | --- |
| [edge_impulse_2s](edge_impulse_2s/README.md) | Carlos y Luismi (950 ventanas) | César (170) | Generalización a una persona no vista |
| [edge_impulse_2s_carlos](edge_impulse_2s_carlos/) | Carlos (362) | Carlos (33) | El mismo jugador, en las mismas tomas |
| [edge_impulse_2s_luismi](edge_impulse_2s_luismi/) | Luismi (314) | Luismi (26) | El mismo jugador, en las mismas tomas |
| [edge_impulse_2s_cesar](edge_impulse_2s_cesar/) | César (474) | César (46) | El mismo jugador, en las mismas tomas |

## Datasets por jugador

- Pase, recepción y tiro: en cada toma y clase, el último 25 % de los gestos va a prueba, con una ventana por gesto.
- Manejo y reposo: va a prueba el último 25 % de cada tramo, sin solape entre sus ventanas.
- Se descartan las ventanas de entrenamiento que comparten tiempo con alguna de prueba.

Su prueba no mide la generalización a otra persona. Además tiene pocas ventanas por clase:
un solo acierto o fallo cambia mucho el porcentaje.

Ventanas y, entre paréntesis, gestos o tramos originales:

| Clase | Carlos, entrenamiento | Carlos, prueba | Luismi, entrenamiento | Luismi, prueba | César, entrenamiento | César, prueba |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pase | 32 (12) | 5 (5) | 21 (7) | 3 (3) | 87 (29) | 11 (11) |
| Recepción | 86 (32) | 11 (11) | 32 (11) | 5 (5) | 128 (45) | 16 (16) |
| Tiro | 56 (20) | 7 (7) | 95 (32) | 11 (11) | 61 (21) | 9 (9) |
| Manejo | 71 (2) | 4 (2) | 102 (3) | 4 (2) | 135 (4) | 8 (4) |
| Reposo | 117 (5) | 6 (5) | 64 (3) | 3 (3) | 63 (5) | 2 (2) |
| **Total** | **362** | **33** | **314** | **26** | **474** | **46** |

Un tramo de manejo o reposo puede aportar ventanas a entrenamiento y a prueba, en momentos distintos.

## Subida

Usa un proyecto de Edge Impulse distinto para cada dataset. Sube la carpeta `training` a la categoría de entrenamiento y
`testing` a la de prueba, sin reparto automático. La etiqueta es el comienzo del nombre del archivo, hasta el primer punto.
Procedencia y hashes en el `manifiesto.json` y el `indice_ventanas.csv` de cada carpeta.
