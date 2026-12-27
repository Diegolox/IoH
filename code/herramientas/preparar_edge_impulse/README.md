# Preparar dataset para Edge Impulse

Exporta el experimento 4 sin modificar los CSV de entrada: maestro original, ventanas de 2 s a 100 Hz, índice, manifiesto y paquete con CSV por ventana e `info.labels`.

Desde la raíz del repositorio, con Python 3 y las dependencias del analizador de ventanas:

```powershell
python -B code/herramientas/preparar_edge_impulse/preparar_edge_impulse.py --entrada "doc/experimental/experimento_4/muestras reetiquetadas" --salida "doc/experimental/experimento_4/edge_impulse_2s_nueva" --test-player CESAR
```

La salida debe ser nueva para conservar exportaciones anteriores. Los nombres de entrada deben identificar jugador y toma (`CARLOS_01_…csv`); el experimento es explícitamente el 4. Reutiliza el lector y la detección de bloques del analizador. Las variantes de contexto solo se aplican al entrenamiento; prueba se separa por jugador antes de generar recortes. No aplica mayoría de etiqueta, relleno ni normalización. El ZIP contiene únicamente los datos importables y su anotación.

`preparar_por_jugador.py` crea un dataset por jugador, con entrenamiento y prueba del mismo jugador: `--entrada doc/pre-dataset --salida <carpeta nueva> --excluir LUISMI_03`.
No sobrescribe carpetas existentes; reparto y recuentos en [paquetes_edge_impulse](../../../doc/pre-dataset/paquetes_edge_impulse/README.md).

`preparar_mezclado.py` crea el dataset `mezclado`, con los tres jugadores en entrenamiento y prueba: `--entrada doc/pre-dataset --salida <carpeta nueva> --excluir LUISMI_03`.
Entrenamiento: 720 ventanas, 48 por jugador y clase. Prueba: 105, los mismos gestos reservados en los datasets por jugador, sin equilibrar. Ninguna ventana de entrenamiento comparte tiempo con una de prueba.
Donde hay pocos gestos se toman más encuadres de cada uno (hasta 24 de un mismo tramo de manejo de Carlos), así que equilibra las ventanas, no la variedad.

En el dataset `todos`, en cambio, Carlos y Luismi son el entrenamiento y César la prueba: mide el resultado con una persona no vista.

Parámetros, clases y pasos de importación en el [README del dataset](../../../doc/experimental/experimento_4/edge_impulse_2s/README.md).

```powershell
python -B -m unittest discover -s code/herramientas/preparar_edge_impulse -v
```
