# Estado del arte de la detección de gestos de hockey mediante sensores inerciales

## Resumen

La literatura seleccionada muestra que las señales inerciales permiten clasificar pases, tiros y acciones de manejo del disco o la bola con sensores en manos, muñecas, tronco o palo. Los diez trabajos retenidos aportan evidencia de clasificación y métodos de adquisición, segmentación y evaluación. La aplicación a una sesión continua de hockey línea en estático sobre hormigón sigue requiriendo validación propia, especialmente para recepción, rechazo de movimientos ajenos y control de falsas detecciones.

Este documento sintetiza el planteamiento, la búsqueda, la selección, los resultados y las conclusiones disponibles en el proyecto. La [matriz de evidencia](matriz-de-evidencia-hockey-inercial.xlsx) conserva los datos y niveles de verificación. El [informe de extracción](entregable-paso-3.md) contiene las tablas completas de los siete primeros trabajos (P1 a P7) y el registro de correcciones de NotebookLM. La síntesis y las conclusiones han sido elaboradas por un agente de IA y quedan pendientes de revisión académica por Diego.

## Problema y pregunta de investigación

El proyecto busca registrar automáticamente los gestos de los jugadores para apoyar el análisis de entrenamientos y, como aplicación futura, las estadísticas posteriores a un partido. La primera validación se centrará en jugadores de hockey línea de 15 a 20 años, de nivel intermedio a avanzado, que ejecutarán pase, recepción de pase, tiro de muñeca y regate en estático sobre hormigón.

La pregunta de investigación es qué configuraciones de sensores con acelerómetro se han evaluado para reconocer esos gestos en hockey línea o hielo, y qué aciertos y falsas detecciones reportan frente a una referencia etiquetada. Se compararán la ubicación en palo o muñeca, la resolución de los datos y distintas combinaciones de acelerómetro, giróscopo y magnetómetro. El sistema procesará una grabación continua mediante ventanas deslizantes y una categoría undefined. Se prioriza reducir falsas detecciones, aceptando algunas omisiones. La duración de ventana, el paso y los umbrales aceptables siguen por definir. [Planteamiento PICOS](README.md) y [decisiones del proyecto](notas/preguntas-y-respuestas.md).

| Componente PICOS | Alcance de la revisión |
| --- | --- |
| Población | Jugadores reales de hockey línea o hielo. La revisión personal incorpora cinco trabajos de hockey hierba por su utilidad metodológica. |
| Intervención | Reconocimiento de gestos mediante acelerometría, sola o combinada con señales inerciales. Se incorpora un trabajo de parámetros de tiros y ajuste del palo. |
| Comparador | Vídeo, anotación manual u otra referencia etiquetada. Se registran las configuraciones alternativas que compare cada trabajo. |
| Resultados | Sensibilidad por gesto, precisión, F1 y falsas detecciones cuando estén disponibles. El cribado original exigía sensibilidad superior al 50 % y falsas detecciones cuantificables para al menos un gesto. |
| Diseño | Evaluación experimental con datos reales. Se distingue entre segmentos recortados, clasificación por ventanas y detección de eventos en continuo. |

## Búsqueda y selección documental

La búsqueda documentada combina IEEE Xplore, PubMed y referencias procedentes de Consensus y Elicit. El 28 de diciembre de 2026 se repitieron dos consultas y se amplió la búsqueda. Las cadenas y los motivos de exclusión constan en el [cribado de IA](cribado-de-papers-ia.md), las decisiones personales en el [cribado de Diego](cribado-de-papers.md) y las últimas búsquedas, con todos los recuentos, en [búsquedas y recuentos para PRISMA](busquedas-y-recuentos-prisma.md).

| Fuente o fase | Resultados documentados | Cobertura y pendientes |
| --- | --- | --- |
| IEEE Xplore, consulta 1 | 24 resultados, 20 de congresos y 4 de revistas. Se aportaron 3 PDF. | Repetida el 28 de diciembre con el mismo total. Los 24 registros están cribados. |
| IEEE Xplore, consulta 2 | 12 resultados y 12 PDF, con 4 publicaciones ya presentes en el corpus. | Los 12 registros son del 13 de noviembre y están cribados. Entre las dos consultas hay 36 registros y 30 publicaciones distintas. |
| PubMed | 36 resultados con el filtro Free full text en la consulta amplia de noviembre y 5 en la refinada. El 28 de diciembre, la amplia devolvió 87 sin filtro. | Los 5 de la refinada tienen PDF local y volvieron a aparecer al repetirla. De los 87 solo se revisaron los títulos. |
| Consensus y Elicit | Lista de Consensus con 20 DOI distintos y PDF previamente archivados desde Elicit. | El total mostrado por las interfaces no está registrado. |
| Ampliación del 28 de diciembre | 46 resultados en OpenAlex, además de la consulta amplia de PubMed y búsquedas web. | Se registraron cinco candidatos. Diego descartó cuatro y recuperó Mitchell 2013 el 30 de diciembre. No se consultó Scopus. |
| Corpus cribado | 60 publicaciones y 36 PDF locales. | 76 registros menos 16 duplicados. |
| Cribado original de IA | 4 publicaciones incluidas y 51 excluidas. | Decisiones basadas en el PICOS original. Los cinco candidatos posteriores no forman parte de este recuento. |
| Selección final | 10 publicaciones incluidas y 50 excluidas: 45 por título y resumen (32 WF, 8 NR-1 y 5 SER) y 5 de las 15 evaluadas a texto completo (4 NR-2 y 1 LR-1). | La etapa y el código de cada exclusión son una propuesta de la IA, pendiente de revisión por Diego. Diego revisó 9 decisiones: 5 inclusiones adicionales y 4 candidatos descartados. Las otras 51 no constan como revisadas por él. Entre ellas está Shahar 2024, incluida a partir de su commit c958944 y pendiente de su confirmación. |

La revisión personal incorpora Léger 2022 por los parámetros de los tiros y Shahar 2020 y 2025 por la clasificación, ubicación y frecuencia de muestreo. Después se añadieron, por interés metodológico, Shahar 2025 *Ensemble Fusion* (P8), Shahar 2024 (P9) y Mitchell 2013 (P10). El corpus se cierra en diez publicaciones, el mínimo que pide la guía del profesor para la tabla comparativa. La búsqueda no puede considerarse exhaustiva. P3, P8 y P9 comparten los datos de los mismos 43 jugadores, presentados en P9, por lo que las diez publicaciones aportan como máximo ocho muestras independientes. En P8 el número de jugadores se deduce del origen de los datos, porque el artículo no lo indica. P6 describe otra captación, con 11 jugadores. La independencia de las demás cohortes requiere comprobación.

## Evidencia seleccionada

Los identificadores P1 a P7 siguen la extracción de NotebookLM. P8 y P9 se añadieron el 28 de diciembre de 2026 con datos extraídos por IA de sus PDF, pendientes de verificación. P10 se añadió el 30 de diciembre con datos extraídos por IA de la web de la revista, también sin verificar. Cada porcentaje se interpreta junto al gesto, la configuración y el protocolo de evaluación.

| ID y referencia | Montaje y muestreo | Muestra descrita | Aportación y resultado principal |
| --- | --- | --- | --- |
| P1 · Tremblay et al. (2026) | 17 IMU o 2 manos, aceleración procesada, 240 Hz. | 43 reclutados y 39 analizados. | Clasificación de segmentos de siete acciones. Con dos manos, F1 global ponderado de 93,5 ± 1,6 %. Pase con precisión 88,3 % y sensibilidad 88,5 %. Tiro de muñeca con sensibilidad 97,2 %. PDF p. 9, tablas 3–4. |
| P2 · Phillips (2025) | 17, 3 o 2 IMU, aceleración procesada, 240 Hz. | 51 reclutados y 48 analizados. | Ocho clases en condiciones de juego simulado con datos reales. El híbrido con manos y esternón alcanza F1 global ponderado de 83,7 %. Pase con precisión 77,3 % y sensibilidad 93,5 %. PDF p. 62, tablas 5–6. |
| P3 · Shahar et al. (2025) | 4 IMU corporales, acelerómetro y giróscopo, 128 Hz. | 43 participantes de hockey hierba según extracción. | Selección de 432 a 83 características. K-NN/RNCA con exactitud 92,82 ± 0,92 % y macro F1 86,91 ± 1,67 %. MLP/RNCA con exactitud 94,13 ± 0,70 % y macro F1 89,09 ± 1,70 %. PDF pp. 17–18, tablas 2–3. |
| P4 · Léger et al. (2022) | 2 IMU en guantes, acelerómetro y giróscopo, 200 Hz. | 10 jugadores adultos experimentados. | Tiros estáticos sobre superficie sintética en laboratorio. Clasifica la respuesta al ajuste de palo a partir de tiros identificados. Para tiro de muñeca, exactitud de fitting entre 94,5 y 96,1 %, según parámetro y canal. PDF pp. 9–11. |
| P5 · Hardegger et al. (2015) | Palo con IMU y sensores de flexión y posición. GameTracker con 3 IMU corporales a 100 Hz. | Palo con 19 jugadores. GameTracker con 4 profesionales y 10 rondas. | GameTracker detecta eventos en continuo con F1 global 0,70, precisión 0,73 y sensibilidad aproximada 0,67. El 100 % del módulo de palo corresponde a 100 tiros preseleccionados tras problemas de registro. PDF pp. 4–6. |
| P6 · Shahar et al. (2020) | 4 IMU o sensores individuales en distintas ubicaciones, 200 Hz. | 11 jugadores de hockey hierba. | Seis clases, incluidas pase, recepción y regate. Cubic SVM alcanza exactitud global 96,7 % con cuatro sensores, 89,8 % en cintura y 86,2 % en muñeca izquierda. PDF pp. 7–8, tabla 2. |
| P7 · Vleugels et al. (2021) | 1 IMU en palo, acelerómetro y giróscopo, grabación a 400 Hz y procesamiento a 100 Hz. | 5 jugadores. | CNN con exactitud 76 % para jugadores no vistos y 99 % al repartir datos de los mismos jugadores entre entrenamiento y prueba. En tres repeticiones continuas, 23/24 tiros correctos y un regate clasificado como tiro. PDF pp. 8–11. |
| P8 · Shahar et al. (2025b), *Ensemble Fusion* | 4 IMU corporales, acelerómetro y giróscopo. Frecuencia no indicada, 128 Hz en el estudio de origen. | No indica el número. Se deducen los 43 jugadores de P9. | Seis clases de hockey hierba, validadas dejando un jugador fuera. La fusión de características originales y RNCA alcanza exactitud 86,0 ± 14,6 %, con F1 de pase 78,4 %, regate 89,9 % y recepción 57,1 %. PDF p. 6, tabla II. |
| P9 · Shahar et al. (2024) | 2, 3 o 4 IMU corporales, acelerómetro y giróscopo, 128 Hz. | 43 jugadores de hockey hierba. | Seis clases. Con MRMR y RNCA, exactitud de 93,5 % con dos sensores, 93,7 % con tres y 94,5 % con cuatro. No indica qué posiciones forman las combinaciones de dos y tres, ni da resultados por gesto. PDF p. 11, tabla 1. |
| P10 · Mitchell et al. (2013) | 1 móvil en la parte alta de la espalda, solo acelerómetro, 16 o 25 Hz. | 17 jugadores de hockey hierba de élite en seis partidos reales. | Siete clases, cuatro de desplazamiento y tres con bola. F1 global de 82,3 % con un modelo y 88,8 % combinando varios. En regate, sensibilidad 66,7 % y precisión 62,5 %, calculadas a partir de la matriz de confusión. No separa pase de tiro ni incluye recepción. Tablas 5 y 7 y §5.4. |

### Cobertura de los gestos

![Cobertura de los cuatro gestos objetivo en las publicaciones](figuras/cobertura-gestos.png)

**Figura 1.** Cada fila corresponde a un paper y cada columna a un gesto. Las celdas azules señalan que el gesto se evalúa como una categoría propia. «Sin resultado específico» indica que la extracción no aporta una evaluación separada de ese movimiento. Léger estudia parámetros de tiros ya identificados y Phillips utiliza una categoría más amplia de control del disco. En Vleugels, el regate se evalúa por segmentos y sus picos se filtran en la demostración continua de tiros. La figura muestra qué se estudia, sin representar el porcentaje de acierto. No incluye P8 ni P9, que trabajan con pase, regate y recepción, ni P10, que evalúa el regate.

La recepción presenta el vacío más claro respecto al contexto de hockey línea. Los cuatro estudios de hierba de Shahar la incluyen entre sus clases y P10 no. Los cuatro aportan métodos de adquisición y clasificación. Su rendimiento necesita comprobarse con disco, palo, superficie y población del proyecto. El corpus también deja pendiente la validación conjunta de los cuatro gestos como eventos en una misma sesión continua de hockey línea. [P1–P10](#referencias).

## Síntesis de los métodos y resultados

### Ubicación y número de sensores

La [comparación de resultados según la ubicación de los sensores](comparacion-ubicacion-sensores.md) desarrolla las diferencias entre cuerpo completo, manos, muñecas, esternón y palo, con tablas por estudio y sus límites de interpretación.

![Comparación de F1 con 17 sensores y dos sensores en manos en Tremblay](figuras/tremblay-configuracion-f1.png)

**Figura 2.** Comparación dentro de P1 con el mismo tipo de modelo y protocolo. Las barras muestran media y desviación estándar de diez particiones por jugador. El F1 global es ponderado. Las diferencias entre configuraciones son descriptivas y requieren análisis estadístico para valorar su consistencia. Fuente en P1, PDF p. 9, tablas 3–4.

P1 muestra que un montaje reducido en ambas manos conserva capacidad de clasificación de las acciones evaluadas. El pase presenta mayor variabilidad que el resultado global. P7 aporta un montaje en palo y P6 una comparación de ubicaciones corporales. P9 compara dos, tres y cuatro sensores, pero no dice en qué posiciones van los de dos y tres, así que no permite decidir dónde colocarlos. P10 usa un solo móvil en la parte alta de la espalda y confunde entre sí los gestos con bola. La extracción no contiene una comparación controlada de una sola muñeca frente al palo con los mismos jugadores, gestos y condiciones. Esta comparación constituye una aportación concreta del experimento propuesto. [P1, P6, P7 y P9](#referencias).

![Exactitud por configuración de sensores en Shahar 2020](figuras/shahar-ubicacion-sensores.png)

**Figura 3.** Comparación dentro de P6 con Cubic SVM y seis clases de hockey hierba. Los valores de cintura y muñeca izquierda se han corregido frente a la respuesta original de NotebookLM. El protocolo utiliza validación 10-fold por ventanas y la agrupación por jugador necesita confirmación. Fuente en P6, PDF pp. 7–8, tabla 2.

### Señales, frecuencia y resolución

La [comparación de resolución de datos y número de decimales](comparacion-resolucion-datos.md) reúne las frecuencias, bits y rangos localizados en los papers, distingue el redondeo de la adquisición y propone cómo evaluar estas variables en el prototipo.

Los trabajos seleccionados que indican la frecuencia graban la IMU entre 100 y 400 Hz y procesan la señal entre 100 y 240 Hz, salvo P10, que registra a 16 o 25 Hz según el móvil. La evidencia aporta referencias de adquisición, pero mezcla poblaciones, ubicaciones y algoritmos que impiden atribuir el rendimiento a la frecuencia por sí sola. P7 graba a 400 Hz, reduce la señal a 100 Hz y demuestra clasificación con ese procesamiento. P3 y P9 trabajan a 128 Hz y P4 y P6 a 200 Hz. P8 no indica la frecuencia, aunque reutiliza datos captados a 128 Hz. P1 y P2 usan 240 Hz. Las galgas del palo de P5 se registran a 400 Hz, una frecuencia correspondiente a otra señal del sistema. [P1–P10](#referencias).

La resolución en bits, el rango de medida y la frecuencia de muestreo describen propiedades distintas. La extracción registra 16 bits para AX6 en P7, 8 bits para los móviles de P10 y datos incompletos sobre resolución para los demás montajes. La comparación de resoluciones del prototipo deberá concretar cuál de estas variables se modifica. En P1 y P2, la entrada de aceleración sin gravedad depende del procesamiento Xsens. La retirada de giróscopo o magnetómetro exige comprobar su papel en la generación de esa señal antes de interpretar una ablación de canales. [P1, P2 y P7](#referencias).

### Segmentación y clasificación

| Trabajo | Unidad temporal | Evaluación y alcance |
| --- | --- | --- |
| P1 | Segmentos ajustados a 576 muestras, 2,4 s. | Clasificación de acciones delimitadas mediante vídeo y preparadas antes de entrar al modelo. |
| P2 | Eventos ajustados a 664 muestras, unos 2,77 s. | Clasificación de eventos recortados. Se excluyen segmentos menores de 150 muestras según extracción. |
| P3 | 141 muestras a 128 Hz, unos 1,102 s. Paso de 70 muestras, unos 547 ms. | Clasificación por ventanas con seis clases activas. Hace falta estudiar agrupación temporal para contar eventos. |
| P4 | 199 muestras a 200 Hz, unos 0,995 s. | Registro disparado por umbral de giro. El resultado corresponde a ajuste del palo en tiros identificados. |
| P5 | GameTracker con ventana óptima de 0,6 s. | Detección de eventos en rondas continuas. La interpretación de SS = WS/8 como paso o solapamiento sigue pendiente. |
| P6 | Ventana de 0,64 s y 50 % de solapamiento. | Clasificación de ventanas. La evaluación por gesto y por ejecución necesita mayor detalle. |
| P7 | Entrada de clasificación de 150 muestras a 100 Hz, 1,5 s. | Detección previa de picos y clasificación posterior. El detector declara 16,67 % de solapamiento y el paso de 1,25 s deducido por NotebookLM necesita comprobación. |
| P8 | No indicada en el artículo. 141 muestras, 1,1 s, en el estudio de origen. | Clasificación de muestras ya segmentadas, sin precisar si son ventanas o ejecuciones. |
| P9 | 179, 115 y 141 muestras a 128 Hz con dos, tres y cuatro sensores, unos 1,40, 0,90 y 1,10 s. Solapamiento del 50 %. | Clasificación de ventanas. La ventana cambia con el número de sensores, así que la comparación mezcla ambos efectos. |
| P10 | De 1 a 9 s. En hockey, el mejor modelo único usa 7 s (tabla 5) y la mejor media de modelos es la de 6 s, con un 73,1 % frente al 71,8 % de 7 s (figura 6, leída a ojo). Solapamiento no indicado. | Clasificación de 210 segmentos recortados de partidos reales, 30 por clase. |

Los modelos abarcan CNN, híbridos CNN-Transformer, K-NN, SVM y Random Forest. P3 muestra que la selección de características puede reducir la dimensión de entrada y compara clasificadores sobre esa representación. El proyecto deberá evaluar el conjunto completo de preprocesamiento, segmentación y decisión temporal para determinar su funcionamiento en continuo. Los tiempos de inferencia aislados de P3 todavía requieren aclarar su unidad de medición y dispositivo antes de utilizarlos como evidencia de latencia embebida. [P1–P7](#referencias).

### Validación, omisiones y falsas detecciones

![Efecto del protocolo de evaluación sobre la exactitud en Vleugels](figuras/vleugels-validacion.png)

**Figura 4.** Resultados de P7 bajo condiciones distintas de evaluación. Agrupar wrist y snap modifica el problema de seis a cinco clases. Introducir datos de los mismos jugadores en entrenamiento y prueba modifica la población de generalización. Fuente en P7, PDF pp. 8–9, sección 3.4 y tabla 5.

La evaluación por jugador condiciona la interpretación de las cifras. P1, P2, P7 y P8 describen pruebas con jugadores separados. P5 utiliza rondas y P4 tiros en validación cruzada. P3 y P6 requieren confirmar cómo se agrupan participantes y secuencias en sus particiones. P9 y P10 no documentan separación por jugador. El solapamiento entre ventanas plantea un riesgo de dependencia cuando ventanas próximas se reparten entre entrenamiento y prueba. La descripción disponible permite registrar ese riesgo y deja pendiente comprobar su aparición efectiva. [P1–P10](#referencias).

La prioridad del proyecto requiere observar simultáneamente precisión por gesto, sensibilidad y falsas detecciones por unidad de tiempo. En P2, el pase alcanza sensibilidad del 93,5 % y precisión del 77,3 % con tres sensores. En P1, con dos manos, presenta sensibilidad del 88,5 % y precisión del 88,3 %. Estas cifras corresponden a clasificación de segmentos y describen el equilibrio de errores de cada estudio. El comportamiento en una grabación continua debe medirse con periodos sin gestos objetivo y con transiciones. [P1 y P2](#referencias).

## Limitaciones de la evidencia y cuestiones pendientes

| Aspecto | Consecuencia para la interpretación |
| --- | --- |
| Contexto deportivo | El corpus combina hielo, hierba y laboratorio. Sigue pendiente la transferencia al entrenamiento estático de hockey línea sobre hormigón. |
| Recepción y regate | Las clases y sus límites cambian entre estudios. Puck control, Other y regate deben interpretarse según su definición original. |
| Evaluación continua | Las métricas de segmentos o ventanas no proporcionan directamente número de gestos ni falsas detecciones por minuto. |
| Rechazo y fondo | Rest, Other, No puck y stance cubren estados diferentes. Undefined requiere una definición propia y ejemplos etiquetados. |
| Muestras y generalización | Hay montajes con pocos jugadores y protocolos controlados. P3, P8 y P9 comparten datos y no son muestras independientes. La independencia de las demás cohortes necesita cotejo. |
| Transparencia del método | Algunos detalles de particiones, resolución, tiempos y procesamiento propietario siguen pendientes. |
| Extracción asistida | NotebookLM mezcló resultados de K-NN y MLP en P3, cifras de ubicaciones en P6 y paginaciones ajenas a los PDF locales. Las correcciones constan en la matriz. |
| Cobertura de la revisión | El corpus llega a diez publicaciones con seis incluidas por interés parcial o metodológico. No se consultó Scopus, en las consultas ampliadas se revisaron sobre todo los títulos y 51 decisiones de cribado no constan como revisadas por Diego. |

## Conclusiones

1. **La instrumentación reducida tiene respaldo experimental.** Los resultados de P1 con dos manos, P6 con sensores individuales y P7 con una IMU en palo justifican comparar palo y muñeca en el prototipo. La ubicación más conveniente deberá determinarse con los cuatro gestos y el mismo protocolo.

2. **La aportación del proyecto está en la detección continua de gestos definidos.** P1 y P2 ofrecen referencias de clasificación, mientras P5 y P7 aportan ensayos de eventos continuos. La combinación de pase, recepción, tiro de muñeca, regate y undefined en hockey línea conserva preguntas experimentales abiertas.

3. **La recepción merece atención específica.** Los estudios de hockey hierba permiten estudiar su tratamiento como clase y sus confusiones. Hará falta comprobar esa separación con el material y la superficie del proyecto.

4. **Las cifras más altas dependen del problema y su validación.** La exactitud del 99 % de P7 corresponde a jugadores presentes en entrenamiento y prueba, mientras el 76 % corresponde a jugadores no vistos. La comparación del prototipo deberá registrar participantes, sesiones, clases y unidad de evaluación.

5. **La preferencia por pocas falsas detecciones exige evaluación por eventos.** Se propone medir precisión y sensibilidad por gesto, falsas detecciones por minuto y el efecto de la decisión temporal. La tolerancia de emparejamiento con vídeo y el máximo de errores aceptable siguen por definir con Diego.

6. **El muestreo y la ablación de sensores deben compararse dentro del mismo experimento.** El intervalo de 100 a 400 Hz en grabación, y de 100 a 240 Hz en procesado, que siguen todos menos P10, sirve como referencia bibliográfica. La elección final requiere medir el efecto de frecuencia, resolución, ubicación y señales disponibles sobre los datos propios, incluido su coste de procesamiento.

Estas conclusiones orientan el diseño experimental y conservan el alcance de la evidencia recuperada. La revisión completa de las fuentes y de las decisiones de cribado permitirá consolidar la versión académica del estado del arte.

## Referencias

**P1.** Tremblay, S., Renaud, P. J., Robbins, S. M., Pearsall, D. J. y Dixon, P. C. (2026). Sensors, 26, 3361. *A Deep Learning Approach to Automatically Classify Ice Hockey Shooting Actions Using Acceleration Signals*. [DOI](https://doi.org/10.3390/s26113361) · [PDF local](papers/utiles/A%20Deep%20Learning%20Approach%20to%20Automatically%20Classify%20Ice%20Hockey%20Shooting%20Actions%20Using%20Acceleration%20Signals.pdf)

**P2.** Phillips, A. (2025). Tesis de máster, McGill University. *Assessing Deep Learning Techniques for Ice Hockey Human Activity Recognition from Game Simulated Inertial Measurement Unit Data: A Comparative Analysis of CNN, Transformer, and Hybrid Models*. [PDF local](papers/utiles/Assessing%20Deep%20Learning%20Techniques%20for%20Ice%20Hockey%20Human%20Activity%20Recognition%20from.pdf)

**P3.** Shahar, N. et al. (2025). Sensors, 25, 7615. *Inertial Sensor-Based Recognition of Field Hockey Activities Using a Hybrid Feature Selection Framework*. [DOI](https://doi.org/10.3390/s25247615) · [PDF local](papers/utiles/Inertial%20Sensor-Based%20Recognition%20of%20Field%20Hockey%20Activities%20Using%20a%20Hybrid%20Feature%20Selection%20Framework.pdf)

**P4.** Léger, T., Renaud, P. J., Robbins, S. M. y Pearsall, D. J. (2022). Sensors, 22, 3419. *Pilot Study of Embedded IMU Sensors and Machine Learning Algorithms for Automated Ice Hockey Stick Fitting*. [DOI](https://doi.org/10.3390/s22093419) · [PDF local](papers/utiles/Pilot%20Study%20of%20Embedded%20IMU%20Sensors%20and%20Machine%20Learning%20Algorithms%20for%20Automated%20Ice%20Hockey%20Stick%20Fitting.pdf)

**P5.** Hardegger, M. et al. (2015). IEEE 12th International Conference on Wearable and Implantable Body Sensor Networks (BSN). *Sensor Technology for Ice Hockey and Skating*. [DOI](https://doi.org/10.1109/BSN.2015.7299368) · [PDF local](papers/utiles/Sensor%20Technology%20for%20Ice%20Hockey%20and%20Skating.pdf)

**P6.** Shahar, N., Ghazali, N. F., As’ari, M. A. y Swee, T. T. (2020). Journal of Physics: Conference Series, 1529, 022015. *Wearable Inertial Sensor for Human Activity Recognition in Field Hockey: Influence of Sensor Combination and Sensor Location*. [DOI](https://doi.org/10.1088/1742-6596/1529/2/022015) · [PDF local](papers/utiles/Shahar%202020%20-%20Wearable%20Inertial%20Sensor%20for%20Human%20Activity%20Recognition%20in%20Field%20Hockey.pdf)

**P7.** Vleugels, R., Van Herbruggen, B., Fontaine, J. y De Poorter, E. (2021). Sensors, 21, 4650. *Ultra-Wideband Indoor Positioning and IMU-Based Activity Recognition for Ice Hockey Analytics*. [DOI](https://doi.org/10.3390/s21144650) · [PDF local](papers/utiles/Ultra-Wideband%20Indoor%20Positioning%20and%20IMU-Based%20Activity%20Recognition%20for%20Ice%20Hockey%20Analytics.pdf)

**P8.** Shahar, N., Arsad, N., Mohd Ihsan, A. K. A., Ibrahim, M. F., Huddin, A. B. y As’ari, M. A. (2025b). *Ensemble Fusion for Inertial-Sensor-Based Field Hockey Activity Recognition*. [DOI](https://doi.org/10.1109/ICEEI68459.2025.11330997) · [PDF local](papers/utiles/Ensemble%20Fusion%20for%20Inertial-Sensor-Based%20Field%20Hockey%20Activity%20Recognition.pdf)

**P9.** Shahar, N., As’ari, M. A., Swee, T. T. y Ghazali, N. F. (2024). IEEE Access, 12. *Optimal Activity Recognition Framework Based on Improvement of Regularized Neighborhood Component Analysis (RNCA)*. [DOI](https://doi.org/10.1109/ACCESS.2024.3413822) · [PDF local](papers/utiles/Optimal%20Activity%20Recognition%20Framework%20Based%20on%20Improvement%20of%20Regularized%20Neighborhood%20Component%20Analysis%20-RNCA-.pdf)

**P10.** Mitchell, E., Monaghan, D. y O’Connor, N. E. (2013). Sensors, 13, 5317–5337. *Classification of Sporting Activities Using Smartphone Accelerometers*. [DOI](https://doi.org/10.3390/s130405317) · Sin PDF local

## Documentación del proyecto

- [Marco PICOS y pregunta de investigación](README.md).
- [Cribado personal y motivos de selección](cribado-de-papers.md).
- [Cribado de IA y cadenas de búsqueda](cribado-de-papers-ia.md).
- [Búsquedas del 28 de diciembre y recuentos para PRISMA](busquedas-y-recuentos-prisma.md).
- [Extracción completa, resultados y comprobaciones](entregable-paso-3.md).
- [Matriz de evidencia con niveles de verificación](matriz-de-evidencia-hockey-inercial.xlsx).
