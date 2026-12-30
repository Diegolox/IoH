# Detección de gestos técnicos en hockey mediante sensores inerciales

**LAB Sensores · Estado de la cuestión · Índice de la carpeta**

Esta carpeta reúne la revisión bibliográfica del proyecto: qué se buscó, qué artículos se eligieron, qué datos se extrajeron y qué se concluye de ellos.

## Por dónde empezar

| Orden | Documento | Para qué |
| ---: | --- | --- |
| 1 | [Entregable 1](#entregable-1), en esta misma página | Conocer la pregunta y los criterios de selección (PICOS). |
| 2 | [Cribado de Diego](cribado-de-papers.md) | Ver qué artículos se incluyen o se excluyen y por qué. |
| 3 | [Estado del arte](estado-del-arte.md) | Leer la síntesis y las conclusiones. |
| 4 | [Matriz de evidencia](matriz-de-evidencia-hockey-inercial.xlsx) | Consultar los datos de cada artículo y su calidad. |
| 5 | [Plantilla del artículo](../paper/plantilla-paper-ioh.docx) | Ir al artículo, que se escribe ahora en `doc/paper`. |

## Qué hay en la carpeta

**Vigente**: es la referencia actual. **Apoyo**: detalle o material de consulta. **Histórico**: se conserva, pero ya no se actualiza.

| Archivo o carpeta | Qué contiene | Entregable | Estado |
| --- | --- | --- | --- |
| [README.md](README.md) | Este índice y el texto del entregable 1. | 1 | Vigente |
| [cribado-de-papers.md](cribado-de-papers.md) | **Decisiones de Diego** sobre cada artículo. Las que aún no ha revisado conservan la propuesta de la IA y están marcadas como pendientes. | 2 | Vigente |
| [cribado-de-papers.csv](cribado-de-papers.csv) | Las mismas decisiones en tabla, con autores, DOI y origen. | 2 | Vigente |
| [cribado-de-papers-ia.md](cribado-de-papers-ia.md) | **Propuesta de la IA**, criterio a criterio, con las cadenas de búsqueda y los resultados de cada base de datos. | 2 | Apoyo |
| [busquedas-y-recuentos-prisma.md](busquedas-y-recuentos-prisma.md) | Búsquedas del 28 de diciembre, recuentos para el diagrama PRISMA y motivo por el que la selección se cierra en diez publicaciones. La décima, Mitchell 2013 (P10), se incluye por interés metodológico. Tres de las diez, Shahar 2024 y los dos trabajos de 2025, comparten datos de los mismos jugadores. La etapa y el código de cada exclusión son una propuesta de la IA, pendiente de revisión por Diego. | 2 | Vigente |
| [matriz-de-evidencia-hockey-inercial.xlsx](matriz-de-evidencia-hockey-inercial.xlsx) | Datos extraídos de los artículos. La hoja «Calidad y sesgo» es el **entregable 4**. | 3 y 4 | Vigente |
| [entregable-paso-3.md](entregable-paso-3.md) | Informe de extracción. Repite en texto casi todo el Excel, salvo la hoja «Calidad y sesgo» y los tres últimos estudios añadidos, P8, P9 y P10. | 3 | Apoyo |
| [resumen-ameno-papers.md](../paper/resumen-ameno-papers.md) | Resumen divulgativo de los nueve primeros artículos incluidos (P1 a P9) y qué aporta cada uno a IoH. Falta Mitchell 2013 (P10). Está en `doc/paper`. Escrito por IA, pendiente de revisión por Diego. | Sin número | Apoyo |
| [estado-del-arte.md](estado-del-arte.md) | Síntesis, gráficas, conclusiones y referencias. | Sin número | Vigente |
| [comparacion-ubicacion-sensores.md](comparacion-ubicacion-sensores.md) | Qué dicen los siete primeros artículos (P1 a P7) sobre dónde colocar los sensores. | Sin número | Apoyo |
| [comparacion-resolucion-datos.md](comparacion-resolucion-datos.md) | Qué dicen esos mismos siete sobre frecuencia de muestreo, bits y decimales. | Sin número | Apoyo |
| [borrador-articulo-ieee.md](borrador-articulo-ieee.md) | Borrador antiguo del artículo. Ahora se escribe en [plantilla-paper-ioh.docx](../paper/plantilla-paper-ioh.docx). | 5 | Histórico |
| [papers/](papers/) | PDF de los artículos, separados en `utiles` y `descartados`, y el CSV exportado de PubMed. Falta el PDF de Mitchell 2013 (P10), que Diego debe guardar en `utiles`. | 2 | Apoyo |
| [figuras/](figuras/) | Imágenes que usan los documentos de esta carpeta. | Sin número | Apoyo |
| [fuentes-notebooklm/](fuentes-notebooklm/) | Respuestas originales de NotebookLM, de las que parte la extracción. | 3 | Apoyo |
| [notas/](notas/) | Preguntas y respuestas con las que se definió el PICOS. | 1 | Apoyo |

## Entregable 1

### Pregunta de investigación

¿Qué configuraciones con acelerómetro se han evaluado para detectar pases, recepciones de pase, tiros de muñeca o regates en hockey en línea y sobre hielo, y qué proporción de aciertos y falsas detecciones reportan al contrastar sus resultados con una referencia?

### Marco PICOS

| Componente | Alcance e inclusión | Exclusión |
| --- | --- | --- |
| **P · Población** | Jugadores de hockey en línea o sobre hielo. | Estudios de otros deportes o sin resultados identificables para jugadores de hockey. |
| **I · Tecnología** | Detección de al menos uno de los gestos objetivo con un acelerómetro, solo o combinado con otras señales. | Sistemas sin acelerometría o que solo miden carga física o desplazamiento. |
| **C · Comparador** | Se admiten estudios con una sola configuración si contrastan las detecciones con una referencia, como vídeo o anotaciones manuales. Si comparan configuraciones, se registran las diferencias de ubicación, resolución de los datos y combinación de sensores que reporten. | Estudios sin una referencia que permita comprobar las detecciones. |
| **O · Resultados** | En varias secuencias de prueba etiquetadas, el estudio detecta correctamente más de la mitad de las ejecuciones del gesto objetivo evaluado y permite cuantificar las falsas detecciones. | Estudios sin resultados cuantitativos suficientes, con una única secuencia de prueba o que no detectan correctamente más de la mitad de las ejecuciones del gesto evaluado. |
| **S · Diseño de los estudios** | Estudios experimentales con datos de jugadores reales en condiciones controladas o de juego. | Estudios basados exclusivamente en simulación. |

El criterio de acierto se comprueba por gesto mediante la sensibilidad, calculada como las ejecuciones correctamente detectadas divididas entre las ejecuciones anotadas en las secuencias de prueba. Se recoge también el número o la tasa de falsas detecciones. El máximo aceptable de falsas detecciones para el prototipo queda por definir.

### Diez términos de búsqueda en inglés

`inline hockey`, `roller hockey`, `ice hockey`, `inertial measurement unit`, `accelerometer`, `sports action recognition`, `passing`, `pass reception`, `wrist shot`, `stickhandling`.

### Justificación

Un registro automático permitiría al entrenador analizar el rendimiento del equipo después del partido y detectar patrones por jugador, como recibir el disco muchas veces y realizar pocos pases, sin anotar las acciones a mano. La revisión orientará la elección de sensores y su ubicación para una primera prueba de gestos en estático con jugadores de hockey en línea de 15 a 20 años, de nivel intermedio a avanzado, en una pista de hormigón.

> **Nota.** La «primera prueba» de la justificación es el plan de noviembre de 2026. Los experimentos hechos y los previstos están en [doc/experimental](../experimental/).

[Preguntas y respuestas del proyecto](notas/preguntas-y-respuestas.md) · [Guía metodológica del profesor](../doc_prof/metodologia_EdC.docx)
