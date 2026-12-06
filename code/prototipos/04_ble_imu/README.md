# Prototipo 04: estado de guardado destacado

Basado en el prototipo 03. El panel de Windows coloca el estado del CSV en
un bloque de alto contraste, antes de la batería y de las lecturas.

Abre **[pc/IoH-Captura-04.exe](pc/IoH-Captura-04.exe)** con doble clic,
escribe el nombre de la muestra y espera a que se conecte la XIAO.
Mantén la ventana activa y pulsa **Espacio** para iniciar o detener el CSV.
Cada inicio crea un archivo nuevo en `pc/registros/`; no sobrescribe capturas.

| Bloque superior | Significado |
| --- | --- |
| **Verde: GUARDANDO DATOS** | Se están escribiendo muestras en el CSV. El contador aumenta tras cada escritura correcta. |
| **Rojo: NO SE ESTÁ GUARDANDO** | No hay un CSV activo. Ver datos en pantalla no los guarda. Tras detener, el contador corresponde al último CSV cerrado. |
| **Amarillo: ESPERANDO DATOS** | Se ha abierto un CSV, pero todavía no se ha escrito su primera muestra. |
| **Amarillo: SIN DATOS NUEVOS** | El CSV sigue abierto, pero lleva al menos dos segundos sin escribir muestras. Vuelve a verde cuando se reanuda la escritura. |
| **Rojo: ERROR DE GUARDADO** | Ha fallado la apertura, escritura o cierre. El detalle del error queda visible. Revisa el archivo y la carpeta de destino; Espacio permite intentar una nueva sesión. |

La instrucción de Espacio cambia según el estado. Debajo se distingue el
**CSV activo** del **último CSV**, y se conserva la batería, los seis ejes,
las frecuencias, los saltos y las etiquetas. Al terminar con Ctrl+C,
desconectarse o producirse un error, el panel final deja de indicar guardado.

El contador acredita escrituras aceptadas por el sistema de archivos. No es
una garantía de persistencia ante un apagado o fallo físico del disco.

## Firmware y etiquetas

El firmware de `xiao/` es idéntico al del prototipo 03. **Si la XIAO ya tiene
el firmware 03, no necesitas volver a cargarlo.** Se conserva Battery Service,
la adquisición nominal a 104 Hz y el formato BLE `<IH6h`.

Las teclas mantenidas siguen siendo P=pase, R=recepción, T=tiro, M=manejo y
Q=reposo. Ninguna o varias a la vez producen `undefined`. Las etiquetas se
asignan al recibir la muestra en el PC, sin compensación temporal.
La detección de estas teclas es global en Windows; Espacio y Ctrl+C requieren
foco en la terminal. El esquema CSV no cambia respecto al 03.

## Desarrollo y comprobaciones

Desde `pc/`, con un Python que tenga instaladas las dependencias:

```powershell
python -m pip install -r requirements.txt
python imu_terminal.py
python imu_terminal.py --vista-previa
python -m unittest discover -v
python -m pip install pyinstaller
.\compilar.cmd
```

El ejecutable se genera localmente y está excluido de Git. La vista previa
muestra datos de ejemplo con la grabación detenida; no conecta por BLE.

Se han comprobado por simulación las transiciones de grabación, las sesiones
independientes, errores de apertura y escritura, la salida con Ctrl+C,
el etiquetado y la batería. Panel revisado a 60 y 100 columnas. No se ha
validado esta versión con una captura física BLE ni con el teclado real.
