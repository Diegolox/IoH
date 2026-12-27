# Análisis de features por jugador

Experimento 4 de IoH: qué features describen cada gesto de hockey, en qué se parecen y se
diferencian César, Carlos y Luismi, y qué cambia al normalizar.

## Resumen

- **Las features que mejor distinguen los gestos** son la potencia por bandas de frecuencia y el RMS.
- **Tiro y manejo cambian mucho según el jugador.** Recepción y reposo se parecen entre los tres.
- **La lateralidad se nota:** en pase, tiro y recepción, la asimetría del giro en X de Luismi,
  que juega en sentido `LEFT`, tiene el signo contrario a la de los otros dos.
- **Normalizar ayuda con jugadores nuevos.** El acierto medio de una red neuronal pequeña pasa del
  69 al 83 % en César, del 58 al 85 % en Carlos y del 82 al 91 % en Luismi.
- **Normalizar no basta:** siguen fallando los pases de César y los tiros de Carlos.

**Recomendación:** usar los CSV originales, activar **Normalize features** en Edge Impulse y grabar a
más jugadores, sobre todo pase y tiro.

## 1. Datos

| | César | Carlos | Luismi | Total |
| --- | ---: | ---: | ---: | ---: |
| Ventanas de 2 s | 520 | 395 | 340 | 1.255 |

Cada ventana tiene 200 puntos (100 Hz) de seis ejes: aceleración (`ax`, `ay`, `az`, en g) y giro
(`gx`, `gy`, `gz`, en °/s). Hay cinco gestos: manejo, pase, recepción, reposo y tiro. La muestra
`LUISMI_03` queda fuera porque el sensor se soltaba.

De un mismo gesto puede haber hasta tres ventanas con distinto contexto. En los cálculos de las secciones 3 y
4.3 se promedian primero las ventanas de cada gesto o tramo, para que cuente una sola vez.

## 2. Cómo se calculan las features

De cada eje salen 13 números. Con seis ejes son **78 features por ventana**. El cálculo sigue
el bloque Spectral Analysis de Edge Impulse.

Como ejemplo se usa el eje `gx` de un tiro de Carlos (`exp4_CARLOS_01_b00_e0059_centrada`).

### Paso 1. Quitar la media

```math
x_i = v_i - \bar{v}
```

Donde $v_i$ es cada uno de los $N = 200$ valores del eje. En el acelerómetro, esto elimina casi toda la gravedad.
En el ejemplo, la media es 14,2 °/s.

### Paso 2. Describir la señal (3 features)

```math
\text{RMS} = \sqrt{\frac{1}{N}\sum x_i^2}
\qquad
\text{asimetría} = \frac{\frac{1}{N}\sum x_i^3}{\text{RMS}^3}
\qquad
\text{curtosis} = \frac{\frac{1}{N}\sum x_i^4}{\text{RMS}^4} - 3
```

| Feature | Qué mide | Ejemplo |
| --- | --- | ---: |
| RMS | Intensidad del movimiento. | 140,2 °/s |
| Asimetría | Si los picos van más hacia un lado (positiva) o hacia el otro (negativa). | 3,30 |
| Curtosis | Si hay pocos picos muy marcados (alta) o un movimiento repartido (baja). | 14,5 |

### Paso 3. Pasar a frecuencias (8 features)

1. La señal se corta en 24 tramos de 16 puntos (0,16 s), que se solapan a la mitad.
2. En cada tramo se calcula la potencia de cada frecuencia con la transformada de Fourier (FFT):

```math
P_k = \frac{|\text{FFT}(x)_k|^2}{16}
```

3. Para cada frecuencia se guarda el **máximo** de los 24 tramos. Así, un golpe breve no se diluye.
4. Se aplica $\log_{10}$, porque las potencias abarcan varios órdenes de magnitud.

La separación entre frecuencias es 100 / 16 = 6,25 Hz. Se descarta la de 0 Hz y quedan ocho:
6,25, 12,5, 18,75, 25, 31,25, 37,5, 43,75 y 50 Hz. En el ejemplo, la potencia máxima a 6,25 Hz es 613.319, y su
logaritmo, 5,79.

### Paso 4. Describir el espectro (2 features)

Se calculan la asimetría y la curtosis del paso 2, pero sobre los nueve valores de potencia (con el de 0 Hz y
antes del logaritmo). Indican si la energía se concentra en pocas frecuencias. En el
ejemplo valen 1,99 y 2,52.

## 3. Qué features distinguen los gestos

Para cada feature se reparte su variación en tres partes que suman el 100 %:

```math
\underbrace{\text{Var}_g(\bar{m}_g)}_{\text{gesto}}
+ \underbrace{\text{media}_g\,[\text{Var}_j(m_{gj})]}_{\text{jugador}}
+ \underbrace{\text{media}_{gj}\,[\text{Var}(\text{repeticiones})]}_{\text{resto}}
```

$m_{gj}$ es la media de la feature en el gesto $g$ y el jugador $j$, y $\bar{m}_g$ la media de los tres
jugadores en ese gesto. Todas las combinaciones de gesto y jugador pesan igual. Interesa que la parte
del gesto sea grande y la del jugador, pequeña.

![Reparto de la variación por tipo de feature](8_variacion_por_tipo.png)

| Feature | Gesto | Jugador | Resto |
| --- | ---: | ---: | ---: |
| `gy RMS` (la que más depende del gesto) | 88 % | 3 % | 10 % |
| `az 6.2 Hz` | 85 % | 4 % | 11 % |
| `gx RMS` | 61 % | 31 % | 8 % |
| `gx asimetría` (la que más depende del jugador) | 9 % | 47 % | 44 % |

Los porcentajes están redondeados. Los de las 78 features están en [variacion_por_feature.csv](variacion_por_feature.csv).

**La asimetría de `gx` refleja la lateralidad.** Estas son sus medianas por ventana:

| Gesto | César (`RIGHT`) | Carlos (`RIGHT`) | Luismi (`LEFT`) |
| --- | ---: | ---: | ---: |
| Pase | 0,09 | 2,66 | −1,07 |
| Tiro | 2,51 | 3,18 | −1,47 |
| Recepción | −1,49 | −1,56 | 1,78 |

La gravedad media en `ay` también es positiva en todas las ventanas de César y Carlos y negativa en todas las de Luismi.

**Aun así, conviene mantener las 78.** Con solo RMS y bandas (54 features, normalizadas), la red neuronal de la
sección 6 queda igual en César (83 %), pero baja del 85 al 67 % en Carlos y del 91 al 85 % en Luismi.

## 4. Comparación entre jugadores

### 4.1 Cómo se hacen los mapas

Cada ventana es un punto con 78 coordenadas. **UMAP** las reduce a dos procurando que las ventanas
parecidas queden juntas (15 vecinos, distancia mínima 0,1, distancia euclídea). Los ejes no tienen
unidades: importa qué grupos se tocan o se separan, no la distancia exacta entre ellos.

Los mapas de esta sección usan features normalizadas con todas las ventanas representadas.

### 4.2 Mapas

**Por separado,** los gestos de cada jugador se distinguen bastante bien. Cada panel es un mapa distinto.

![Mapa propio de cada jugador](1_por_jugador.png)

**Superpuestos,** se ve qué gestos hacen parecido y cuáles no.

![Mapa común de los tres jugadores, con color por gesto y por jugador](2_superpuestos.png)

![El mapa común, gesto a gesto](3_por_gesto.png)

| Gesto | Comparación |
| --- | --- |
| Tiro | Tres grupos, uno por jugador. El de Carlos queda junto a los pases. |
| Manejo | César va aparte; Carlos y Luismi quedan cerca. |
| Pase | César y Luismi coinciden; Carlos queda al lado, junto a sus tiros. |
| Recepción | Los tres mezclados, con algunas ventanas cerca de los pases. |
| Reposo | Los tres mezclados. |

### 4.3 Intensidad

Se combinan los tres ejes de cada sensor en un solo valor:

```math
\text{intensidad} = \sqrt{\text{RMS}_x^2 + \text{RMS}_y^2 + \text{RMS}_z^2}
```

En el tiro de ejemplo: √(0,553² + 0,746² + 0,875²) = 1,28 g.

![Aceleración y giro RMS de cada gesto por jugador](4_intensidad.png)

Medianas de aceleración (g) y giro (°/s):

| Gesto | César | Carlos | Luismi |
| --- | ---: | ---: | ---: |
| Manejo | 0,83 g · 347 °/s | 1,30 g · 148 °/s | 1,35 g · 209 °/s |
| Pase | 0,82 g · 181 °/s | 0,66 g · 150 °/s | 0,63 g · 137 °/s |
| Recepción | 0,58 g · 112 °/s | 0,45 g · 61 °/s | 0,60 g · 102 °/s |
| Reposo | 0,22 g · 58 °/s | 0,14 g · 30 °/s | 0,16 g · 33 °/s |
| Tiro | 2,36 g · 378 °/s | 1,28 g · 221 °/s | 2,84 g · 355 °/s |

Carlos tira con cerca de la mitad de aceleración que los otros dos, lo que ayuda a entender que sus tiros se
confundan con pases. En manejo, César gira más y acelera menos.

## 5. Normalización

### 5.1 Cálculo

Las escalas son muy distintas: el RMS de giro va en cientos y el de aceleración, en unidades. Para
igualarlas, cada feature se transforma con su media $\mu$ y su desviación típica $\sigma$:

```math
z = \frac{f - \mu}{\sigma}
```

$\mu$ y $\sigma$ se calculan **solo con training** y se aplican igual a testing. En
`features_normalizadas.csv` salen de las 950 ventanas de training del dataset `todos` (Carlos y Luismi).

Con el tiro de ejemplo:

| Feature | Valor | $\mu$ | $\sigma$ | Normalizado |
| --- | ---: | ---: | ---: | ---: |
| `gx RMS` | 140,24 | 124,31 | 102,75 | 0,16 |
| `gx 6.2 Hz` | 5,79 | 4,89 | 1,43 | 0,62 |
| `gx asimetría` | 3,30 | 0,04 | 2,06 | 1,59 |

Un 1,59 significa 1,59 desviaciones por encima de la media.

### 5.2 Qué cambia en los mapas

![Mapa común sin normalizar y normalizado](6_superpuestos_normalizacion.png)

| | Sin normalizar | Normalizado |
| --- | --- | --- |
| Pase y manejo | Mezclados | Separados, salvo alguna ventana suelta |
| Reposo y recepción | Se tocan y en parte se mezclan | Separados, salvo alguna ventana suelta |
| Tiro | Dos grupos: César con Luismi, y Carlos aparte | Tres grupos, uno por jugador |

En los mapas individuales, cada jugador se normaliza con su propio training:

![Mapa de cada jugador sin normalizar y normalizado](5_por_jugador_normalizacion.png)

## 6. Acierto con un jugador nuevo

### 6.1 Cálculo

Se entrena con dos jugadores y se prueba con el tercero, y se repite para los tres. La normalización
sale solo de los dos de entrenamiento. Se usan dos modelos:

- **Red neuronal:** capas de 20 y 10 neuronas y 30 ciclos. Se da la media de 10 entrenamientos, porque cada uno empieza al azar.
- **SVM:** núcleo RBF, C = 3 y clases compensadas según su número de ventanas.

```math
\text{acierto de un gesto} = \frac{\text{ventanas de ese gesto bien clasificadas}}{\text{ventanas de ese gesto}}
```

El **acierto medio** es la media de los cinco gestos, para que los que tienen más ventanas no pesen más.

Ejemplo, SVM normalizado con Carlos en test:

| | Manejo | Pase | Recepción | Reposo | Tiro | Media |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bien clasificadas | 61 de 75 | 37 de 37 | 96 de 97 | 123 de 123 | 27 de 63 | |
| Acierto | 81 % | 100 % | 99 % | 100 % | 43 % | **85 %** |

Los 36 tiros que fallan se clasifican como pase.

### 6.2 Resultados

![Acierto medio con y sin normalizar, por jugador y modelo](7_acierto_normalizacion.png)

Acierto por gesto con la red neuronal, sin normalizar → normalizado (%):

| Jugador en test | Manejo | Pase | Recepción | Reposo | Tiro | Media |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| César | 74 → 100 | 22 → 31 | 70 → 87 | 98 → 100 | 82 → 99 | 69 → 83 |
| Carlos | 18 → 90 | 79 → 89 | 83 → 89 | 100 → 100 | 11 → 54 | 58 → 85 |
| Luismi | 96 → 100 | 68 → 81 | 89 → 87 | 79 → 91 | 78 → 99 | 82 → 91 |

- **Dataset `todos`** (Carlos y Luismi en training, César en testing): el porcentaje total de ventanas acertadas
  pasa del 68 al 80 % con la red y del 71 al 82 % con SVM.
- **Con 200 ciclos** en vez de 30, la ventaja se reduce, pero se mantiene: 84 → 88 % en César, 72 → 87 % en
  Carlos y 88 → 93 % en Luismi.
- **No hace falta normalizar dos veces.** Con las features normalizadas, partir de los CSV originales o de
  unos normalizados con una única escala por eje da el mismo resultado.

La normalización de los propios datasets se explica en [normalizacion.md](../normalizacion.md).

## 7. Límites

- **No es Edge Impulse.** El cálculo reproduce su bloque a partir de la
  [documentación](https://docs.edgeimpulse.com/studio/projects/processing-blocks/blocks/spectral-analysis) y de
  [este análisis](https://www.hackster.io/mjrobot/tinyml-under-the-hood-spectral-analysis-94676c). No se ha
  contrastado con una exportación suya, y los modelos tampoco son los suyos. Falta confirmarlo en **Model testing**.
- **Solo hay tres jugadores.** No se puede separar la técnica de la lateralidad, la experiencia o el palo.
- **Hay pocos datos independientes:** de 2 a 4 tramos de manejo por jugador y 10 pases de Luismi. Muchas ventanas son
  recortes del mismo gesto o tramo.

## 8. Archivos de datos

| Archivo | Contenido |
| --- | --- |
| [features.csv](features.csv) | Una fila por ventana: jugador, gesto, muestra, evento, variante, partición y 78 features sin normalizar. |
| [features_normalizadas.csv](features_normalizadas.csv) | Las mismas filas y columnas, normalizadas. |
| [parametros_normalizacion.csv](parametros_normalizacion.csv) | Media y desviación de cada feature. |
| [variacion_por_feature.csv](variacion_por_feature.csv) | Reparto de la variación de cada feature entre gesto, jugador y resto, en %. |

Las bandas se llaman por su frecuencia redondeada a un decimal: `gx 6.2 Hz` es la de 6,25 Hz.
