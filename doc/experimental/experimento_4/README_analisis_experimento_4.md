# Análisis experimento 4

15 capturas reetiquetadas de Carlos (iniciado), César y Luismi (avanzados), agrupadas por jugador. El análisis describe las etiquetas y señales registradas; todavía no evalúa un clasificador.

## Qué muestran las medidas

![Duración de los pases por jugador](graficas/comparacion_jugadores/pase_duraciones.png)

**Los pases de César condicionan la ventana:** P95 = **1,66 s** y máximo = **1,67 s**, frente a P95 de 0,99 s en Carlos y 1,07 s en Luismi. La media no basta para cubrir los gestos largos.

![Duración de los tiros por jugador](graficas/comparacion_jugadores/tiro_duraciones.png)

**Los tiros son más breves:** P95 entre 0,83 y 1,16 s. Las diferencias entre jugadores no demuestran un efecto de la experiencia: solo hay tres participantes y existen diferencias de lateralidad y montaje. Manejo y reposo se analizan como actividades continuas.

## Comparación con jugadores de alto nivel

| Paper | Participantes y montaje | Entrada utilizada |
| --- | --- | --- |
| [Vleugels et al., 2021](https://www.mdpi.com/1424-8220/21/14/4650), §3.2–3.3 | 5 jugadores de BeNe-league; IMU en el stick | Segmentos de **1,5 s**, procesados a 100 Hz. |
| [Tremblay et al., 2026](https://www.mdpi.com/1424-8220/26/11/3361), §2.1–2.3 | 43 reclutados, 39 analizados; élite universitaria/júnior; IMU corporales/manos | Gestos ajustados a **2,4 s**, añadiendo contexto previo a los más cortos. |

Estas duraciones son decisiones de preparación de datos, no pruebas de una ventana óptima universal. **Alto nivel no equivale automáticamente a profesional:** queda pendiente contrastar el resultado con una cohorte profesional explícitamente documentada; tampoco son equivalentes el hielo y nuestras condiciones de captura.

## Conclusión: ventana establecida para el experimento

**Se establece como configuración inicial una ventana común de 2 s, con avance de 250 ms y 87,5 % de solapamiento.** El P95 más exigente más un avance da 1,66 + 0,25 ≈ 1,91 s, lo que justifica redondear a 2 s.

La [simulación con avance fijo de 250 ms](graficas/analisis_ventanas/comparativa_paso_250ms.csv) contiene completos en alguna ventana el **94,8 %** de los gestos puntuales con 1,5 s y el **100 %** con 2 s. Se consideran los 324 tramos de pase/recepción/tiro, incluida una recepción anómala de una muestra. Es cobertura temporal, **no precisión**; no se cruzan archivos ni huecos.

**No se adopta el umbral del 80 % de ocupación:** con 2 s no produce ventanas de tiro ni recepción. Para entrenar, se propone recortar alrededor del gesto con contexto y revisar ventanas con varios gestos. La elección se validará frente a 1,5 s, separando jugadores antes de generar ventanas y midiendo precisión por evento, sensibilidad y falsos positivos por minuto.

[Datos y trazabilidad](README.md) · [Estadísticas completas](graficas/comparacion_jugadores/resumen_duraciones.csv)

La [exportación para Edge Impulse](edge_impulse_2s/README.md) implementa estos recortes con contexto variable en entrenamiento; Carlos y Luismi entrenan, y César queda para prueba sin aumentos.
