# Re-etiquetador IoH

Abre `abrir_re_etiquetador.cmd` con doble clic en Windows. Requiere Python 3 con
Tkinter. Desde esta carpeta también puedes ejecutar `python re_etiquetador.py`
o abrir una captura directamente con `python re_etiquetador.py "ruta\captura.csv"`.

1. Pulsa **Abrir CSV** y elige una captura IoH con columna `label`.
2. Localiza el gesto en las gráficas de aceleración y giro. Los colores indican
   las etiquetas actuales. Usa la rueda para acercarte al cursor, el botón
   derecho o la barra horizontal inferior para desplazar la vista y **Ver todo**
   para recuperar la captura completa. La barra indica el tramo visible; acerca
   primero con la rueda y arrástrala para recorrer las muestras manteniendo el zoom.
3. Haz clic para seleccionar la muestra más cercana al cursor o arrastra para
   seleccionar todas las muestras entre los dos extremos, incluidos ambos.
4. Elige la etiqueta y pulsa **Aplicar a la selección**. Si te adelantaste,
   selecciona las muestras sobrantes y asigna **Sin etiqueta** (`undefined`).
   Si soltaste la tecla en mitad del gesto, selecciona el hueco y asigna el gesto.
   Puedes revertir la última corrección con **Deshacer** o **Ctrl+Z**.
5. Pulsa **Guardar CSV** (o **Ctrl+S**) para actualizar el archivo abierto.
   Si está abierto en Excel y Windows impide guardarlo, cierra ese archivo en Excel.

La casilla **Habilitar atajos de etiquetado** está desactivada cada vez que abres la
aplicación. Actívalo y selecciona una muestra o tramo: basta pulsar **P** para
aplicar Pase directamente, sin Ctrl ni pulsar el botón de aplicar.

Los atajos disponibles son:

| Tecla | Acción |
| --- | --- |
| **P** | Pase |
| **R** | Recepción |
| **T** | Tiro de muñeca |
| **M** | Manejo |
| **Q** | Reposo |
| **Supr** o **Retroceso** | Quitar etiqueta (`undefined`) |
| **Ctrl+Z** | Deshacer |
| **Ctrl+S** | Guardar CSV |
| **Ctrl+O** | Abrir CSV |

Las letras funcionan en mayúsculas y minúsculas. Con el interruptor activado,
funcionan también si el foco está en el selector de etiquetas o en un botón.
Requieren que la ventana esté activa. Al desactivarlo, las letras y Supr/Retroceso
dejan de modificar etiquetas; el botón de aplicar y Ctrl+Z/Ctrl+S/Ctrl+O siguen
disponibles. Los cambios se escriben en el CSV al guardar.

El guardado modifica los campos `label` seleccionados y conserva los demás
datos y el formato del CSV. El primer guardado crea al lado una copia
`<nombre>.csv.original.bak`, que se conserva en las ediciones siguientes.
Si se detecta que el CSV cambió desde que se abrió, el editor rechaza el guardado.
