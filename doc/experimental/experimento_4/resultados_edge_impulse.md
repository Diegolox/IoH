# Resultados de Edge Impulse: experimento 4

Clasificación de cinco gestos (manejo, pase, recepción, reposo y tiro) con ventanas de 2 s. Pruebas del 27 y 28/12/2026.

## Resumen

| Prueba | Train | Test | Acierto en test | Pases acertados |
| --- | --- | --- | ---: | ---: |
| A. `todos`, primer resultado válido | Carlos y Luismi, 950 ventanas | César, 170 | **78,8 %** (134/170) | 11 de 40 |
| B. `todos` con Auto-weight classes | Carlos y Luismi, 950 ventanas | César, 170 | **83,5 %** (142/170) | 19 de 40 |
| C. `mezclado` | Los tres jugadores, 720 ventanas | Los tres jugadores, 105 | **95,2 %** (100/105) | 19 de 19 |
| D. `todos` equilibrado | Carlos y Luismi, 300 ventanas | César, 170 | Pendiente | Pendiente |

- Con un jugador que no ha visto, el modelo reconoce bien todos los gestos menos el pase.
- Con jugadores que ya conoce, acierta también los pases.
- **El 95,2 % no es comparable con el 83,5 %.** El test es distinto y sus jugadores también están en train.

## Configuración

- Entrada: 6 ejes, 2 s a 100 Hz. Bloque Spectral Analysis, 78 features normalizadas con StandardScaler.
- Clasificador de Edge Impulse, con 30 ciclos indicados para cada entrenamiento.
- La muestra 3 de Luismi queda fuera de todas las pruebas porque el sensor se soltaba.
- En B se activó **Auto-weight classes**, que da más peso a las clases con menos ventanas (confirmado por Diego).
- C se identifica como `mezclado` por el número de ventanas de validación y test.
- No consta si en cada prueba se subieron los CSV originales o los normalizados.

La carpeta `todos` contiene ahora la versión equilibrada de la prueba D. Las 950 ventanas de A y B se conservan en `doc/pre-dataset/paquetes_edge_impulse/edge_impulse_2s/edge_impulse_2s_para_subir.zip`.

## Pruebas A y B: César como jugador nuevo

Cada fila es el gesto real y cada columna, lo que responde el modelo.

**Prueba A: 78,8 %**

| Real | Manejo | Pase | Recepción | Reposo | Tiro | Acierto |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Manejo | **27** | 0 | 0 | 0 | 0 | 100 % |
| Pase | 23 | **11** | 0 | 3 | 3 | 27,5 % |
| Recepción | 3 | 2 | **54** | 2 | 0 | 88,5 % |
| Reposo | 0 | 0 | 0 | **12** | 0 | 100 % |
| Tiro | 0 | 0 | 0 | 0 | **30** | 100 % |

**Prueba B: 83,5 %**

| Real | Manejo | Pase | Recepción | Reposo | Tiro | Acierto |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Manejo | **27** | 0 | 0 | 0 | 0 | 100 % |
| Pase | 17 | **19** | 0 | 2 | 2 | 47,5 % |
| Recepción | 3 | 2 | **54** | 2 | 0 | 88,5 % |
| Reposo | 0 | 0 | 0 | **12** | 0 | 100 % |
| Tiro | 0 | 0 | 0 | 0 | **30** | 100 % |

- **El pase concentra los fallos:** 29 de 36 en A y 21 de 28 en B. La mayoría se toman por manejo.
- **De A a B solo cambia el pase:** se aciertan 8 más y el resto queda igual.
- Sin contar los pases, el acierto es del 94,6 % en las dos pruebas (123 de 130).
- El train de `todos` tenía solo 76 ventanas de pase, frente a 253 de reposo.

## Prueba C: los tres jugadores en train y test

El train está equilibrado: 144 ventanas por gesto, 48 de cada jugador. Ningún pase, recepción o tiro está a la vez en train y en test. Los tramos de manejo y reposo sí se reparten entre ambos, en momentos distintos y sin compartir tiempo.

| Real | Manejo | Pase | Recepción | Reposo | Tiro | Acierto |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Manejo | **16** | 0 | 0 | 0 | 0 | 100 % |
| Pase | 0 | **19** | 0 | 0 | 0 | 100 % |
| Recepción | 0 | 3 | **28** | 1 | 0 | 87,5 % |
| Reposo | 0 | 0 | 0 | **11** | 0 | 100 % |
| Tiro | 0 | 1 | 0 | 0 | **26** | 96,3 % |

- Acierta los 19 pases: 11 de César, 5 de Carlos y 3 de Luismi.
- El error cambia de sentido: 4 de las 23 veces que responde «pase», el gesto era otro.

## Validación

| Prueba | Acierto en validación | Acierto en test |
| --- | ---: | ---: |
| A | 99,5 % (189/190) | 78,8 % |
| B | 100 % (190/190) | 83,5 % |
| C | 99,3 % (143/144) | 95,2 % |

La validación sale demasiado alta porque contiene ventanas casi iguales a otras de train: varios recortes del mismo gesto o tramo. **El resultado que hay que citar es el de test.**

## Qué se puede concluir

1. **El pase es el punto débil con un jugador nuevo.** Los demás gestos se reconocen bien en César.
2. **Los datos apuntan a falta de variedad de jugadores.** Cuando César entra en train, se aciertan sus 11 pases de test. No lo demuestra, porque en C también se equilibraron las clases.
3. **El desequilibrio parece influir, pero no lo explica todo.** Al compensarlo con Auto-weight, los pases acertados suben de 11 a 19 de 40, y aun así falla más de la mitad. Es un solo entrenamiento de cada tipo, así que parte de la diferencia puede ser azar.
4. **No hay prueba de que C funcione con alguien nuevo.** Solo mide a jugadores conocidos, en las mismas sesiones de grabación.

Los tests son pequeños. En C, un fallo más en pase bajaría su acierto del 100 % al 94,7 %.

## Resultado descartado

Un primer test de `todos` dio alrededor del 49 %. No se tiene en cuenta: los porcentajes cuadraban con 340 ventanas, el doble de las 170 reales, así que probablemente se habían subido dos versiones de los datos de César. Se borraron los datos, se subieron de nuevo y se repitió la prueba, que es la A.

## En el dispositivo

Edge Impulse estima para el clasificador 1 ms por inferencia, 1,5 KB de RAM y 15,9 KB de flash, sin contar el cálculo de las features. En la prueba C, la versión int8 acierta lo mismo que la float32 en validación. Los resultados de test son de la versión float32. No se ha probado en la placa.

## Siguiente paso

1. Probar D, `todos` equilibrado: 60 ventanas por gesto y el mismo test de César. Se compara con A (27,5 % en pase), con **Auto-weight classes** desactivado. Si el pase mejora claramente, el desequilibrio influía. Si no mejora, no queda descartado, porque D entrena con un tercio de los datos.
2. Grabar más pases y más jugadores, y reservar a Diego solo para el test final. El plan está en el [experimento 5](../experimento_5/README.md).

## Fuentes

Métricas exportadas de Edge Impulse (Download metrics), no incluidas en el repositorio.

Más información: [normalización](normalizacion.md) y [análisis de features](features/README.md).
