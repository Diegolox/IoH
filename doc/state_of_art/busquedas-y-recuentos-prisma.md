# Búsquedas del 28 de diciembre y recuentos para PRISMA

28 de diciembre de 2026. Búsquedas y recuentos hechos por IA. El 28 de diciembre Diego descartó los cinco candidatos nuevos e incorporó Shahar 2025, *Ensemble Fusion*. Shahar 2024 se incluyó a partir de su commit c958944, pendiente de su confirmación. El 30 de diciembre Diego recuperó Mitchell 2013, uno de los cinco candidatos. Quedan diez publicaciones.

## Cómo se llega a diez estudios

> El 28 de diciembre de 2026 se repitieron la primera consulta de IEEE Xplore y la consulta refinada de PubMed y se amplió la búsqueda con una consulta más general en PubMed, OpenAlex y búsquedas web. Ninguno de los registros examinados aportó un estudio nuevo de hockey sobre hielo o en línea que detectara los gestos objetivo con acelerometría, y los cinco candidatos más próximos trataban otra población o no detectaban todos esos gestos. Para reunir las diez publicaciones recomendadas se incorporaron por interés metodológico tres trabajos de hockey sobre hierba. Dos procedían de las exclusiones previas y clasifican pase, recepción y regate. El tercero, uno de los cinco candidatos, reconoce el regate y el golpeo de bola con un acelerómetro en partidos reales. Tres de las diez comparten datos, de modo que aportan como máximo ocho muestras independientes. La búsqueda no puede considerarse exhaustiva, ya que no se consultó Scopus y en las consultas ampliadas solo se revisaron los títulos.

## Búsquedas

| Dónde | Cadena | Resultados | Revisión |
| --- | --- | ---: | --- |
| IEEE Xplore | Consulta 1, sin filtros. Cadena en [cribado de IA](cribado-de-papers-ia.md) | 24 | Todos cribados |
| PubMed | Consulta refinada. Cadena en [cribado de IA](cribado-de-papers-ia.md) | 5 | Los mismos cinco, ya cribados |
| PubMed | `hockey[tiab] AND (acceleromet*[tiab] OR inertial[tiab] OR IMU[tiab] OR IMUs[tiab] OR gyroscop*[tiab])` | 87 | Títulos |
| PubMed | La anterior con `AND full text[sb]` | 85 | Solo recuento |
| PubMed | La anterior con `free full text[sb]` | 36 | Solo recuento |
| OpenAlex, título y resumen | `hockey AND (accelerometer OR accelerometers OR inertial OR IMU OR gyroscope) AND (shot OR shots OR shooting OR passing OR pass OR stickhandling OR dribbling OR stick OR recognition OR classification)` | 46 | Títulos y algunos resúmenes |
| Buscador web | Búsquedas libres sobre hockey, floorball, lacrosse, hurling, hockey patines y bandy | Sin recuento | Resultados mostrados |

La consulta 2 de IEEE Xplore no se repitió. Sus 12 resultados son del 13 de noviembre. Los 36 resultados de PubMed anotados ese día coinciden con el filtro *Free full text*, no con *Full text*.

## Recuentos

| Paso | Número | Detalle |
| --- | ---: | --- |
| Registros de bases de datos | 41 | IEEE Xplore 36 (24 + 12), PubMed refinada 5 |
| Registros de otros métodos | 35 | Consensus 20, Elicit 10, búsquedas del 28 de diciembre 5 |
| Total de registros | 76 | |
| Duplicados | 16 | 6 entre las consultas de IEEE, 1 entre IEEE y Elicit, 4 entre PubMed y Elicit, 5 entre Consensus y Elicit |
| Publicaciones cribadas | 60 | |
| Excluidas por título y resumen | 45 | 32 WF, 8 NR-1 y 5 SER |
| Evaluadas a texto completo | 15 | |
| Excluidas a texto completo | 5 | 4 NR-2 y 1 LR-1 |
| **Incluidas** | **10** | 4 cumplen el PICOS y 6 entraron por interés parcial o metodológico |

En total hay 50 excluidas. El reparto por etapa y código incluye la propuesta de IA para las 28 exclusiones de noviembre que se mantienen, pendiente de revisión por Diego.

## Los cuatro trabajos de Shahar

| Fila | Trabajo | Datos | Decisión |
| ---: | --- | --- | --- |
| 5 | 2020, *Wearable Inertial Sensor* | 11 jugadores, Physilog 4 a 200 Hz | Incluido |
| 27 | 2024, *RNCA* | 43 jugadores, Physilog 5 a 128 Hz | Incluido, pendiente de confirmar |
| 6 | 2025, *Hybrid Feature Selection* | Los de 2024 | Incluido |
| 29 | 2025, *Ensemble Fusion* | Los de 2024, sin indicar el número de jugadores | Incluido |

- **Muestras.** Son dos captaciones, no cuatro. El artículo de *Hybrid Feature Selection* dice que sus datos proceden del trabajo de 2024. *Ensemble Fusion* dice que los suyos proceden de trabajos previos y parte de los mismos conjuntos de características. No hay que sumar sus jugadores ni contarlos como resultados independientes. Los PDF no aclaran si algún jugador de 2020 repitió en la captación de 43.
- **Shahar 2024.** El PDF enumera las cuatro posiciones, pecho, cintura y ambas muñecas, y compara dos, tres y cuatro sensores (93,5 %, 93,7 % y 94,5 % de exactitud). No dice qué posiciones forman las combinaciones de dos y de tres, así que no permite saber dónde conviene colocarlos. La comparación por ubicación está en el de 2020. Diego lo incluía si trataba ese punto, pero su commit c958944 indica después usar todos los trabajos de Shahar. Si no lo confirma, serían 9 incluidas y 6 excluidas a texto completo.

## Lo que conviene revisar

- **Códigos y etapas de las 28 exclusiones de noviembre.** Los propuso la IA el 28 de diciembre según el motivo registrado. En noviembre no se anotó la etapa, así que es la probable, no un dato.
- **Cuatro casos dudosos.** Si se cambia el código de los tres primeros a WF, pasan a título y resumen.

| Fila | Publicación | Propuesta | Alternativa |
| ---: | --- | --- | --- |
| 12 | Thiel 2012 | NR-2 | WF, porque el resumen ya dice que es hockey sobre hierba |
| 22 | Aplicación de hockey en línea | LR-1 | WF, porque el resumen ya dice que no hubo participantes |
| 24 | TFG de hockey sobre patines | NR-2 | WF, porque el resumen ya dice que se juega con pelota |
| 11 | Taborri 2020 | SER | WF, porque revisa sensores en varios deportes. No cambia de etapa |

| Código | Filas de noviembre | Total |
| --- | --- | ---: |
| WF | 13–20, 23, 25, 28, 30–35 y 37 | 18 |
| NR-1 | 26 y 36 | 2 |
| SER | 7–11 | 5 |
| NR-2 | 12 y 24 | 2 |
| LR-1 | 22 | 1 |

- **Calidad.** Diego confirmó el 30/12/2026 las puntuaciones de Ensemble Fusion (5,5/8), Shahar 2024 (4,5/8) y Mitchell 2013 (5,0/8), recogidas en la [matriz](matriz-de-evidencia-hockey-inercial.xlsx), hoja «Calidad y sesgo».
- **Mitchell 2013.** El F1 global de 82,3 % incluye parado, andar, trotar y esprintar. En los gestos con bola acierta menos: 20 de 30 regates, 19 de 30 golpeos y 15 de 30 entradas (tabla 7 del artículo). Los datos se tomaron de la web de la revista y el PDF no está archivado.
- **Consensus y Elicit.** Se cuentan las publicaciones aportadas, no el total de resultados, que no consta.
- **Consultas ampliadas.** De los 87 resultados de PubMed, los 46 de OpenAlex y la web solo se cuentan los cinco candidatos registrados.
- **Lectura.** Iizuka y Thiel se valoraron por el resumen. Leddy y Stoeve se leyeron con ayuda de IA.
