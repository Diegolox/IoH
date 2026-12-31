# Extracción de precisión por gesto

30/12/2026. Aclaración de Diego: la Tabla V debe mostrar datos de los estudios, no definiciones.

Tremblay: PDF p. 9, tabla 4, dos IMU en las manos. Precisión (%): pase 88,3; muñeca 94,4; slap 97,2; revés 96,5; one-timer 95,1.

Phillips: PDF p. 62, tabla 6, modelo híbrido manos-esternón. Precisión (%): pase 77,3; manejo 91,2; muñeca 87,6; slap 68,1; revés 97,9; one-timer 69,9.

Vleugels: PDF p. 9, figura 3; matriz publicada de jugadores nuevos. Orden de filas reales y columnas predichas: revés, manejo, slap, postura, snap, muñeca.

```json
[
  [
    115,
    11,
    15,
    0,
    2,
    3
  ],
  [
    6,
    106,
    1,
    4,
    3,
    8
  ],
  [
    13,
    0,
    130,
    0,
    7,
    0
  ],
  [
    0,
    0,
    0,
    98,
    0,
    0
  ],
  [
    8,
    19,
    9,
    0,
    86,
    30
  ],
  [
    5,
    2,
    0,
    0,
    51,
    94
  ]
]
```

Precisión = diagonal / suma de la columna. Porcentajes calculados: [78.2312925170068, 76.81159420289855, 83.87096774193549, 96.07843137254902, 57.718120805369125, 69.62962962962963]. Redondeo a un decimal en Word. Se comprobaron las sensibilidades de esas filas frente a la Tabla IV. No se ejecutó el modelo.

Hardegger, figura 6 de GameTracker. Las filas corresponden a las acciones reales y las columnas a las predicciones. La precision se estima dividiendo la diagonal entre la suma de su columna. Para muñeca (wsh), 6,7 / 6,7 = 100,0 %. Para slap (ssh), 10 / (1,9 + 10 + 2,9 + 0,5) = 65,4 %. Son cocientes de recuentos medios redondeados de diez repeticiones, no medias de precision por repetición. El 0,73 global es otra métrica agregada.

Implementado el 31/12/2026 en el Word original tras cerrarlo Diego. Se sustituyeron únicamente la Tabla V conceptual y su título y se añadió la nota de fuentes y cálculos. Se releyó el original y se verificó la conservación exacta de los demás elementos y de las partes ajenas a document.xml. Sin copia alternativa en la carpeta paper.

La precisión no equivale a FP/(FP+TN) ni a falsas detecciones por minuto. No extrapolar desde segmentos recortados a detección en partido continuo. Paginación pendiente de revisión visual.
