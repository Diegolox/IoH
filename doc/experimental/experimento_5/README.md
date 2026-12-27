# Experimento 5: muestras por jugador

Propuesta de cuántas muestras **nuevas** grabar. Una muestra de pase, recepción o tiro es un gesto completo.

| Jugador | Uso | Pase | Recepción | Tiro | Manejo | Reposo |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Carlos | Train | 25 | 0 | 0 | 3 × 30 s | 0 |
| Luismi | Train | 30 | 5 | 0 | 3 × 30 s | 30 s |
| César | Train | 0 | 0 | 0 | 0 | 0 |
| Jugador nuevo 1 | Train | 40 | 20 | 20 | 4 × 30 s | 60 s |
| Jugador nuevo 2 | Train | 40 | 20 | 20 | 4 × 30 s | 60 s |
| Diego | **Test** | 40 | 20 | 20 | 4 × 30 s | 60 s |
| **Total** | | **175** | **65** | **60** | **9 min** | **3 min 30 s** |

Carlos y Luismi solo completan lo que les falta para llegar a unas cifras parecidas a las de un jugador nuevo.
César no graba más: sus datos del experimento 4 pasan a train y ya tiene 40 pases.
Diego se queda solo en test: sus datos no se usan para entrenar ni para ajustar el modelo.
Las cifras son orientativas. Si hay poco tiempo, la prioridad es el pase.

## Lo que ya hay (experimento 4)

| Jugador | Pase | Recepción | Tiro | Manejo | Reposo |
| --- | ---: | ---: | ---: | ---: | ---: |
| Carlos | 17 | 44 | 28 | 30 s | 52 s |
| Luismi | 10 | 16 | 43 | 40 s | 28 s |
| César | 40 | 61 | 30 | 59 s | 30 s |

Son gestos reales, no ventanas. No se cuenta la muestra 3 de Luismi, excluida porque su señal es compatible con el sensor suelto.
