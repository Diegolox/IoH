# Analizador de ventanas: diseño y ejecución

Objetivo solicitado: decidir conjuntamente el tamaño de las ventanas de clasificación con las duraciones etiquetadas del dataset, separadas por jugador y movimiento.

Decisión de implementación: aplicación local Python/Tkinter con Matplotlib, como las herramientas existentes. Núcleo de cálculo independiente, pruebas con datos sintéticos conocidos, lanzador CMD, carga automática de `doc/pre-dataset`, filtros y exportación reproducible. No modificar capturas ni seleccionar una ventana óptima sin validación del clasificador.

## Cálculo

- Un tramo es una secuencia contigua de la misma etiqueta dentro de un CSV y sin huecos temporales >5 veces la mediana del intervalo de esa captura.
- Duración de soporte: desde la primera muestra hasta la siguiente etiqueta; última muestra del archivo/bloque recibe un intervalo mediano estimado. También conservar `última−primera` para comparabilidad con las gráficas anteriores. Una sola muestra se señala como incidencia, sin excluirla silenciosamente.
- Tabla por jugador/clase: n, mínimo, mediana, media, desviación, P90, P95, máximo y número de tramos de una muestra. Todos los tramos, sin recortes arbitrarios.
- Ventanas fijas en segundos sobre cada bloque de cada CSV; salto = ventana × (1−solapamiento). No cruzar archivos ni huecos; no completar ventanas cortas con ceros.
- Proporciones de etiquetas por duración real de intersección, incluyendo `undefined`. Asignar clase dominante solo si cumple el umbral; empates quedan mixtos.
- Para pase/recepción/tiro distinguir: cabe por duración; queda completo dentro de alguna ventana de la rejilla; queda completo dentro de una ventana aceptada de su propia clase. Son propiedades del etiquetado, no métricas de precisión del modelo.
- Para manejo/reposo no interpretar un tramo completo como una sola acción; mostrar número de ventanas aceptadas.
- Comparativa de 0,5/0,75/1/1,25/1,5/2/2,5/3 s con mismo solapamiento y umbral. Cobertura media entre grupos jugador×gesto con datos, sin que César domine por tener más capturas. No preseleccionar un ganador.

## Archivos

- `code/herramientas/analizar_ventanas/modelo.py`: lectura, segmentación, estadísticas, simulación y exportación.
- `code/herramientas/analizar_ventanas/analizar_ventanas.py`: interfaz con distribución, simulación y revisión de tramos con señales.
- `code/herramientas/analizar_ventanas/test_modelo.py`: casos de duración, huecos, límites de archivo, pureza, empates, alineación y conservación de CSV.
- `abrir_analizador_ventanas.cmd`, `requirements.txt` y `README.md` en la carpeta de la herramienta.
- Resultados exportados a `doc/pre-dataset/analisis_ventanas/`, con hashes y configuración; sin copiar datos personales adicionales.

## Pasos verificables

1. [x] Escribir y ejecutar pruebas del núcleo con resultados conocidos; implementar y pasarlas.
2. [x] Construir interfaz y lanzador; probar carga del dataset y cambios de controles.
3. [x] Abrir desde CMD, revisar las tres pestañas y una selección real con entrada de Windows.
4. [x] Exportar análisis del dataset, comprobar hashes/recuentos y revisar resultados numéricos.
5. [x] Revisar el cambio, resolver hallazgos y actualizar la memoria del proyecto con comprobaciones y límites.

Verificación final: trece pruebas correctas; 15 CSV/346 tramos, 1643 ventanas con 2 s/50 %/80 %. Exportación CLI e interfaz probadas; hashes intactos. Se resolvió un hallazgo de revisión sobre estado de filtros cuando la entrada es inválida, con prueba que falla antes y pasa después. La app muestra la última configuración evaluada y la exportación usa ese mismo estado.
