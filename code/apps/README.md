# Aplicaciones de IoH

Doble clic para abrirlas. No necesitan Python instalado. Déjalas en esta carpeta:
así encuentran los datos del repositorio.

| Aplicación | Para qué sirve | Dónde lee y guarda |
| --- | --- | --- |
| `IoH-Captura.exe` | Capturar la IMU por Bluetooth y etiquetar con el teclado (prototipo 04) | Guarda en `prototipos/04_ble_imu/pc/registros/` |
| `IoH-Etiquetador.exe` | Corregir etiquetas con el ratón | El CSV que abras; antes de la primera edición crea una copia |
| `IoH-Analizador-Ventanas.exe` | Comparar tamaños de ventana, duraciones y señales | Abre `doc/pre-dataset/`; exporta donde elijas |
| `IoH-Graficas.exe` | Elegir CSV y gráficas, verlas y guardarlas si quieres | Muestra `doc/pre-dataset/` y admite otros CSV; solo guarda al pulsar «Guardar», en la carpeta que elijas |
| `IoH-Video-Gestos.exe` | Grabar webcam y gestos con el mismo reloj | Guarda en la carpeta que elijas |

`IoH-Graficas.exe` también se abre arrastrando CSV sobre él, y desde una terminal admite
los argumentos de [`graficar.py`](../herramientas/graficar/README.md). Con doble clic puede
quedar una consola minimizada en la barra de tareas; al cerrarla se cierra la aplicación.

Cada `.exe` lleva dentro una copia del código. Si cambias el código, vuelve a
compilar con `compilar\compilar.cmd`, o solo uno, por ejemplo
`compilar\compilar.cmd captura`. Los `.exe` no se suben a Git por su tamaño.
