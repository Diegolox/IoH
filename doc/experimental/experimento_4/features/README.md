# Features por jugador

Comparación del 27/12/2026 entre César, Carlos y Luismi: primero cada jugador por
separado y después los tres superpuestos en el mismo espacio de features.

## Qué se ha analizado

- **Datos:** las 1.255 ventanas de 2 s a 100 Hz de los tres datasets por jugador
  (train y test juntos): César 520, Carlos 395 y Luismi 340. Sin `LUISMI_03`.
- **Features:** 78 por ventana, 13 por cada eje de acelerómetro y giróscopo. Tras restar la
  media: RMS, asimetría y curtosis; asimetría y curtosis del espectro; y potencia
  en 8 bandas de 6,25 a 50 Hz (FFT de 16 puntos, tramos solapados al 50 %, máximo
  entre tramos y log10).
- **Mapas:** UMAP sobre las features normalizadas, uno por jugador y otro común.
- **Prueba entre jugadores:** dos clasificadores (SVM y Random Forest) entrenados
  con dos jugadores y probados con el tercero.

El cálculo reproduce el bloque Spectral Analysis de Edge Impulse a partir de su
[documentación](https://docs.edgeimpulse.com/studio/projects/processing-blocks/blocks/spectral-analysis)
y de [este análisis](https://www.hackster.io/mjrobot/tinyml-under-the-hood-spectral-analysis-94676c).
No es una exportación de Edge Impulse ni se ha contrastado con ella.

## Archivos

| Archivo | Contenido |
| --- | --- |
| [features.csv](features.csv) | Una fila por ventana: jugador, gesto, muestra, evento, variante, partición y las 78 features. |
| [1_por_jugador.png](1_por_jugador.png) | Mapa propio de cada jugador. Las posiciones no son comparables entre paneles. |
| [2_superpuestos.png](2_superpuestos.png) | Los tres en un mapa común, con color por gesto y por jugador. |
| [3_por_gesto.png](3_por_gesto.png) | El mapa común, gesto a gesto. |
| [4_intensidad.png](4_intensidad.png) | Aceleración y giro RMS de cada gesto por jugador. |

## Resultados

Por separado, los gestos de cada jugador se distinguen bastante bien. Al superponerlos:

| Gesto | Resultado |
| --- | --- |
| Tiro | Tres grupos, uno por jugador. El de Carlos es más suave (mediana de 1,3 g, frente a 2,4 de César y 2,8 de Luismi) y queda junto a los pases. |
| Manejo | César va aparte: más giro (unos 350 °/s, frente a 150 de Carlos y 210 de Luismi) y menos aceleración. |
| Pase | César y Luismi coinciden; Carlos queda al lado, junto a sus tiros. |
| Recepción | Los tres mezclados, con algunas ventanas cerca de los pases. |
| Reposo | Los tres mezclados. |

Porcentaje de ventanas reconocidas de un jugador que no estaba en el entrenamiento
(SVM / Random Forest):

| Jugador en test | Manejo | Pase | Recepción | Reposo | Tiro |
| --- | ---: | ---: | ---: | ---: | ---: |
| César | 100 / 74 | 47 / 70 | 92 / 98 | 100 / 100 | 97 / 100 |
| Carlos | 81 / 100 | 100 / 100 | 99 / 87 | 100 / 100 | 43 / 8 |
| Luismi | 100 / 100 | 83 / 88 | 97 / 81 | 93 / 87 | 92 / 100 |

Los tiros de Carlos que fallan se clasifican como pase. Los pases de César que
fallan van sobre todo a manejo con SVM y a recepción con Random Forest.

## Límites

- Con tres jugadores no se puede separar la técnica de otras causas, como la
  lateralidad o el montaje del sensor.
- Hay pocos datos independientes: de 2 a 4 tramos de manejo por jugador y 10 pases
  de Luismi. Muchas ventanas son recortes del mismo gesto o tramo.
- En UMAP importa qué grupos se tocan o se separan; la distancia exacta no es una medida.
- Los clasificadores son una prueba exploratoria, no el modelo final.
