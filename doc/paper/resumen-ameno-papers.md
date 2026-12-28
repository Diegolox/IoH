# Los nueve papers, contados para leerlos del tirón

Resumen de las nueve publicaciones incluidas en la revisión, con más espacio para las cuatro de hockey hielo que más os afectan. Escrito por IA el 28 de diciembre de 2026 a partir de los PDF de [papers/utiles](../state_of_art/papers/utiles/). Las páginas entre paréntesis son las del PDF, para que podáis comprobar cada cifra antes de citarla. Los párrafos «Para IoH» son interpretación nuestra, no de los autores.

## La historia en un minuto

Poner sensores a un jugador de hockey y que un algoritmo adivine qué hace funciona sorprendentemente bien. Hasta que cambias de jugador.

Eso le pasó a Vleugels: 99 % con jugadores conocidos y 76 % con desconocidos. Y os ha pasado a vosotros: 95,2 % cuando los tres jugadores están en entrenamiento y 83,5 % cuando César es nuevo, con solo 19 de sus 40 pases acertados. Vuestras dos pruebas usan tests distintos, así que no se pueden restar sin más, pero la dirección es la misma.

El otro personaje recurrente es **el pase**, un gesto sin una forma fija. Tremblay y Phillips se tropiezan con él y explican por qué.

**Los nueve de un vistazo:**

- **Vleugels 2021:** 1 sensor en el palo, 5 jugadores. Exactitud del 76 % con jugadores nuevos y del 99 % con conocidos.
- **Tremblay 2026:** 17 sensores, o solo 2 en las manos, y 39 jugadores. F1 de 93,5 % con dos sensores y jugadores nuevos.
- **Phillips 2025:** 17, 3 o 2 sensores y 48 jugadores. F1 de 83,7 % con tres sensores y jugadores nuevos.
- **Hardegger 2015:** 3 sensores en el cuerpo y 4 jugadores. F1 de 0,70 detectando gestos en una grabación. Separa por rondas, no por jugador.
- **Léger 2022:** 2 sensores en los guantes y 10 jugadores. Acierta entre el 90 % y el 98 % al elegir palo. No consta si separa a los jugadores.
- **Shahar 2020:** de 1 a 4 sensores en el cuerpo y 11 jugadores. Exactitud del 96,7 % con cuatro. No consta si separa a los jugadores.
- **Shahar 2024:** de 2 a 4 sensores y 43 jugadores. Exactitud del 94,5 % con cuatro. No consta si separa a los jugadores.
- **Shahar 2025, Sensors:** 4 sensores y los mismos 43 jugadores. Exactitud del 92,8 %, con reparto aleatorio.
- **Shahar 2025, Ensemble Fusion:** 4 sensores y, por lo que se deduce de sus trabajos anteriores, los mismos 43 jugadores. Exactitud del 86,0 % con jugadores nuevos.

Estas cifras no forman una clasificación: cambian los gestos, los sensores, la métrica y la forma de evaluar.

**Tres palabras para no perderse.** La *sensibilidad* dice cuántos pases reales se detectan. La *precisión*, cuántas veces acierta el modelo cuando grita «¡pase!». El *F1* junta las dos en un solo número.

## Los cuatro principales

### 1. Vleugels 2021: el primo belga de IoH

*Ultra-Wideband Indoor Positioning and IMU-Based Activity Recognition for Ice Hockey Analytics* · [DOI](https://doi.org/10.3390/s21144650) · [PDF](../state_of_art/papers/utiles/Ultra-Wideband%20Indoor%20Positioning%20and%20IMU-Based%20Activity%20Recognition%20for%20Ice%20Hockey%20Analytics.pdf)

**El plan.** Cinco jugadores de la BeNe-league, una IMU en el palo y seis actividades: cuatro tipos de tiro, regate y postura de espera. En total, 413 ejecuciones de 1,5 s (p. 6). Además montan un sistema de radio para saber en qué punto de la pista está cada jugador.

**El giro.** Con jugadores que la red ya conoce, 99 %. Con un jugador nuevo, 76 % de media, y según quién sea va del 69 % al 90 % (pp. 8–9). Para los autores, es señal de que cada uno ejecuta los gestos a su manera y de que harían falta más datos.

**Los gemelos.** El tiro de muñeca y el *snap shot* se parecen tanto que el modelo los confunde: acierta el 62 % de los de muñeca y toma por *snap* otro 34 %. Al juntarlos en una sola clase, el total sube al 87 %. Los autores añaden que, en partido, la mayoría de los tiros están a medio camino entre los dos (pp. 8–9).

**La prueba en movimiento.** Con un jugador patinando, regateando y tirando sin cortes, el sistema reconoce 23 de 24 tiros y confunde un regate con un tiro (p. 10). Es una demostración prometedora, pero pequeña.

**Lo que falta.** El pase. No está entre las seis actividades, y la propia tabla de posibilidades del artículo marca los pases a un compañero como algo que su sistema no puede medir (p. 16).

**Para IoH.** Es vuestra comparación más directa: IMU en el palo, seis ejes, datos grabados a 400 Hz y reducidos a 100 Hz para clasificar, y caída con jugadores nuevos. También enseña dónde podéis aportar algo, porque vosotros sí incluís pase y recepción. Un detalle curioso: grabaron también con una IMU en la muñeca, pero dicen que no usaron esos datos (p. 6). La comparación entre palo y muñeca se quedó en el cajón.

### 2. Tremblay 2026: dos guantes contra diecisiete sensores

*A Deep Learning Approach to Automatically Classify Ice Hockey Shooting Actions Using Acceleration Signals* · [DOI](https://doi.org/10.3390/s26113361) · [PDF](../state_of_art/papers/utiles/A%20Deep%20Learning%20Approach%20to%20Automatically%20Classify%20Ice%20Hockey%20Shooting%20Actions%20Using%20Acceleration%20Signals.pdf)

**El plan.** Cubrir a jugadores de élite con 17 sensores, de la cabeza a los pies, y preguntarse después si hacía falta tanto. De 43 participantes se aprovechan 39: los otros cuatro caen por sensores despegados o archivos dañados (p. 5). El problema del sensor que se suelta no es solo vuestro.

**El giro.** Con los 17 sensores, un F1 de 95,0 %. Con solo los dos de las manos, 93,5 % (p. 9). Quince sensores menos cuestan un punto y medio. Y usan solo aceleración, sin giróscopo.

**El pase, otra vez.** Es la clase con peor F1 en ambos montajes: 82,1 % con todos los sensores y 87,9 % con las manos. Con dos sensores detecta el 88,5 % de los pases y el 97,2 % de los tiros de muñeca (p. 9). Los autores señalan que un pase fuerte puede parecer un tiro de muñeca, y que la variedad entre pases cortos, lentos y rápidos complica el trabajo (p. 10). También había menos ejemplos: 5 pases por persona frente a 15 tiros de muñeca (p. 4).

**La letra pequeña.** Los gestos estaban recortados a mano con ayuda del vídeo, en un entorno controlado y sin equipación completa (pp. 5 y 11). El modelo no tiene que encontrar el gesto, solo ponerle nombre.

**Para IoH.** Aquí también se prueba con jugadores nuevos y el resultado aguanta mucho mejor que en Vleugels. Una diferencia es que entrenan con 31 personas, no con cuatro. No demuestra que esa sea la causa, porque también cambian los sensores y los gestos, pero encaja con vuestra idea de grabar a más gente en el experimento 5.

### 3. Phillips 2025: ¿y si dejamos de portarnos bien?

*Assessing Deep Learning Techniques for Ice Hockey Human Activity Recognition* · Tesis de máster, McGill University · [PDF](../state_of_art/papers/utiles/Assessing%20Deep%20Learning%20Techniques%20for%20Ice%20Hockey%20Human%20Activity%20Recognition%20from.pdf)

**El plan.** Phillips critica el trabajo previo de Tremblay, su tesis de 2022: en un entorno tan controlado, cada tiro salía casi igual (pp. 33–34). Así que llena la pista de obstáculos, da las órdenes a viva voz antes de cada secuencia y pide a 48 jugadores, de élite y aficionados, que ataquen la portería como en un partido.

**El giro.** Al acercarse a la realidad, las notas bajan. El mejor modelo, que combina dos tipos de red neuronal, llega a un F1 de 83,7 %. Lo consigue con tres sensores, manos y esternón, y no con los 17 (p. 62). Más sensores no siempre es mejor.

**El modelo que veía pases por todas partes.** Detecta el 93,5 % de los pases, una cifra estupenda. Pero cuando dice «pase», acierta el 77,3 % de las veces (p. 62). De 150 avisos, 34 eran otra cosa, sobre todo tiros de revés, control del disco y patinaje sin disco (p. 71).

**Por qué cuesta tanto.** La tesis lo explica muy bien: hubo pases casi sin movimiento, otros que parecían regates, otros que parecían tiros de muñeca y otros de revés (p. 77).

**Para IoH.** Es la mejor cita para explicar vuestro problema, porque vuestro modelo confunde con manejo 17 de los 40 pases de César. Ojo, que el fallo va al revés: el de Phillips ve pases de más y el vuestro se los pierde. Por eso conviene dar siempre las dos cifras, sensibilidad y precisión.

### 4. Hardegger 2015: el pionero con la pila suelta

*Sensor Technology for Ice Hockey and Skating* · [DOI](https://doi.org/10.1109/BSN.2015.7299368) · [PDF](../state_of_art/papers/utiles/Sensor%20Technology%20for%20Ice%20Hockey%20and%20Skating.pdf)

**El plan.** Tres inventos en seis páginas: un sensor en el patín, un palo lleno de sensores y un sistema que sigue la actividad del jugador.

**El patín.** Con un solo patinador en línea, un F1 de 0,92. Con seis patinadores de distinto nivel sobre hielo, 0,65. Los autores recomiendan entrenar con datos de cada usuario o adaptar el algoritmo (pp. 2–3). La misma historia, seis años antes de Vleugels.

**El palo.** Lleva IMU, galgas que miden cuánto se dobla y sensores que detectan dónde están las manos. Distingue tiro de muñeca y *slap shot* con un 100 %, pero hay truco: el contacto de las pilas fallaba justo en los golpes fuertes, y solo analizaron 100 tiros elegidos por tener pocos o ningún dato perdido (p. 4).

**El seguimiento del jugador.** Tres IMU, en las muñecas y el torso, y cuatro profesionales haciendo un circuito. El F1 es de 0,70 (p. 5). Aquí el sistema sí tiene que descubrir cuándo ocurre algo. También intentaron saber quién llevaba el disco, funcionó muy mal y lo descartaron, contado con una honestidad de agradecer (p. 5).

**Para IoH.** Sirve de aviso para cuando paséis de ventanas ya preparadas a una grabación continua: es un problema más difícil. Las muestras son pequeñas, no incluye el pase y no era un partido real. Y su pila suelta es buena compañía para vuestra muestra 3 de Luismi.

## Los de apoyo

### 5. Léger 2022: el probador de palos

*Pilot Study of Embedded IMU Sensors and Machine Learning Algorithms for Automated Ice Hockey Stick Fitting* · [DOI](https://doi.org/10.3390/s22093419) · [PDF](../state_of_art/papers/utiles/Pilot%20Study%20of%20Embedded%20IMU%20Sensors%20and%20Machine%20Learning%20Algorithms%20for%20Automated%20Ice%20Hockey%20Stick%20Fitting.pdf)

**La idea.** Entras en la tienda, te pones unos guantes con sensores, tiras unas cuantas veces y te dicen qué palo te conviene. Para probarlo, diez jugadores hacen 80 tiros cada uno con cuatro palos distintos, parados sobre hielo sintético.

**Lo interesante.** De media, ningún palo daba *slap shots* significativamente más rápidos (pp. 7–8). Lo que cambia es qué palo le va mejor a cada persona. El modelo acierta esa preferencia entre el 90 % y el 98 % de las veces en *slap shot* y entre el 93 % y el 97 % en tiro de muñeca (p. 12).

**La letra pequeña.** Son diez hombres adultos y con experiencia, y el artículo no dice que separase a los jugadores al evaluar. Puede que el modelo ya conociera a quien estaba midiendo.

**Para IoH.** No reconoce gestos, así que no compitáis con sus porcentajes. Sirve para otra cosa: apoya que el movimiento de las manos lleva una firma personal. Justo lo que complica acertar con un jugador nuevo.

### La saga Shahar: cuatro papers de hockey hierba

Cambiamos el disco por una bola y el hielo por la hierba. A cambio, llega el gesto que los de hielo no tratan como clase propia: **la recepción**. Los cuatro clasifican seis acciones, entre ellas pase, regate y recepción.

Un aviso para el paper: el de 2024 y los dos de 2025 usan **los mismos 43 jugadores**. Son tres análisis de unos datos, no tres confirmaciones independientes.

#### Shahar 2020: ¿dónde pongo el sensor?

[DOI](https://doi.org/10.1088/1742-6596/1529/2/022015) · [PDF](../state_of_art/papers/utiles/Shahar%202020%20-%20Wearable%20Inertial%20Sensor%20for%20Human%20Activity%20Recognition%20in%20Field%20Hockey.pdf)

Once jugadores y cuatro sensores: pecho, cintura y las dos muñecas. Con todos, 96,7 %. Con uno solo, la cintura da un 89,8 % y la muñeca izquierda un 86,2 %, mientras que el pecho se queda en el 65,5 % y la muñeca derecha en el 63,8 % (pp. 7–8).

Entre una muñeca y la otra hay más de 22 puntos. Los autores lo atribuyen a que en hockey hierba la mano izquierda hace la mayor parte del trabajo.

**Para IoH.** El sitio donde va el sensor puede cambiarlo todo, así que anotad siempre la posición y la lateralidad. No probó el palo ni aclara si separó a los jugadores al evaluar.

#### Shahar 2024: ¿cuántos sensores hacen falta?

[DOI](https://doi.org/10.1109/ACCESS.2024.3413822) · [PDF](../state_of_art/papers/utiles/Optimal%20Activity%20Recognition%20Framework%20Based%20on%20Improvement%20of%20Regularized%20Neighborhood%20Component%20Analysis%20-RNCA-.pdf)

Con dos sensores, 93,5 %. Con tres, 93,7 %. Con cuatro, 94,5 % (p. 11). Duplicar el equipo da un punto. La pena es que no dice qué dos o qué tres sensores eran, así que no sirve para decidir dónde ponerlos.

**Para IoH.** Otro argumento a favor de los montajes sencillos, con una reserva: no documenta que probara con jugadores nuevos ni da resultados por gesto.

#### Shahar 2025 en *Sensors*: menos es (casi) lo mismo

[DOI](https://doi.org/10.3390/s25247615) · [PDF](../state_of_art/papers/utiles/Inertial%20Sensor-Based%20Recognition%20of%20Field%20Hockey%20Activities%20Using%20a%20Hybrid%20Feature%20Selection%20Framework.pdf)

De cada ventana sacan 432 características y luego hacen limpieza hasta quedarse con 83. El acierto se mantiene en el 92,8 %, y con otro clasificador llega al 94,1 %.

La recepción baja la nota: en la matriz de prueba se aciertan 16 de 25 (p. 20). El total sale tan alto en parte porque dos acciones fáciles, regate y golpeo, suman el 80 % de las ventanas de esa matriz. Además, las ventanas se reparten al azar, sin separar a los jugadores.

**Para IoH.** Dos lecciones: mirad siempre el acierto por gesto, y no os fieis de un reparto aleatorio. Vuestra validación del 100 % frente al 83,5 % en test cuenta lo mismo.

#### Shahar 2025, *Ensemble Fusion*: la prueba de fuego

[DOI](https://doi.org/10.1109/ICEEI68459.2025.11330997) · [PDF](../state_of_art/papers/utiles/Ensemble%20Fusion%20for%20Inertial-Sensor-Based%20Field%20Hockey%20Activity%20Recognition.pdf)

Los mismos datos, pero ahora con el examen difícil: entrenar con todos menos uno y probar con el que falta. Las mismas 83 características, que antes daban un 92,8 %, dan ahora un 85,0 % (p. 4). También cambia el clasificador, así que la caída no se debe solo al examen.

Combinar dos modelos por votación lo deja en 86,0 %, una mejora mínima. Por gestos, el regate alcanza un F1 de 89,9 %, el pase 78,4 % y la recepción 57,1 % (p. 6). La variación entre jugadores es enorme: ±14,6 puntos.

**Para IoH.** Es el Shahar que mejor encaja con vuestro discurso. Ojo al contraste: a ellos se les atraganta la recepción, mientras que vosotros acertáis 54 de las 61 de César y falláis en el pase.

## Qué os lleváis para vuestro paper

1. **La caída con jugadores nuevos no es un accidente vuestro.** Vleugels la mide de forma directa, y el patín de Hardegger y los datos de Shahar apuntan en la misma dirección.
2. **El pase es difícil porque no hay un solo pase.** Phillips y Tremblay lo explican. En vuestro caso se suma que había pocos ejemplos y solo dos jugadores para entrenar.
3. **Pocos sensores pueden bastar.** Lo apoyan Tremblay con dos manos y Vleugels con uno en el palo.
4. **Vuestro hueco está bastante claro.** Ninguno de los nueve combina una sola IMU en el palo con pase, recepción, tiro, manejo y reposo.
5. **Lo que todavía no podéis afirmar.** Con tres jugadores y uno de prueba tenéis un indicio, no una conclusión general. Tampoco habéis medido aún el sistema en una grabación continua.

**Si solo leéis dos a fondo**, que sean Vleugels, por ser el más parecido, y Tremblay, por ser el mejor ejemplo de evaluación con muchos jugadores. Si os queda energía, las páginas 76 y 77 de Phillips explican los errores entre gestos parecidos mejor que nadie.

## Para la introducción: cinco revisiones en una línea

- **[Camomilla 2018](../state_of_art/papers/descartados/Camomilla%202018%20-%20Trends%20Supporting%20the%20In-Field%20Use%20of%20Wearable%20Inertial%20Sensors.pdf):** el mapa general. Reúne 286 estudios de sensores inerciales en deporte, y solo 19 trataban de clasificar actividades.
- **[Cust 2019](../state_of_art/papers/descartados/Cust%202019%20-%20Machine%20and%20deep%20learning%20for%20sport-specific%20movement%20recognition.pdf):** 52 estudios sobre reconocer gestos deportivos con sensores o vídeo. El algoritmo favorito era la SVM.
- **[McGrath 2021](../state_of_art/papers/descartados/McGrath%202021%20-%20Upper%20body%20activity%20classification%20-%20Capitulo%20de%20tesis%20AUT.pdf):** 20 artículos sobre gestos del tren superior. No hay un modelo ganador para todo, y aconseja entrenar con niveles de juego variados.
- **[Taborri 2020](../state_of_art/papers/descartados/Taborri%202020%20-%20Sport%20Biomechanics%20Applications%20Using%20Inertial%20Force%20and%20EMG%20Sensors.pdf):** panorama de sensores inerciales, de fuerza y musculares. Los inerciales son los más extendidos, y correr, el deporte más estudiado.
- **[Kranzinger 2023](../state_of_art/papers/descartados/Kranzinger%202023%20-%20Classification%20of%20Human%20Motion%20Data%20Based%20on%20Inertial%20Measurement%20Units%20in%20Sports.pdf):** 93 artículos sobre clasificar movimiento con IMU. Pocos equilibraban los datos o los ampliaban artificialmente.

## De dónde salen las cifras

Las de los artículos, de sus PDF. Las vuestras, de los [resultados de Edge Impulse del experimento 4](../experimental/experimento_4/resultados_edge_impulse.md): 83,5 % es la prueba B y 95,2 %, la C. Para los datos completos, id a la [matriz de evidencia](../state_of_art/matriz-de-evidencia-hockey-inercial.xlsx) y al [estado del arte](../state_of_art/estado-del-arte.md).
