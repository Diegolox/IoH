# Reconocimiento de gestos técnicos en hockey con sensores inerciales

Diego López Esteban · Universidad de Zaragoza

## Versiones

El artículo para la asignatura se compila desde main.tex y se guarda como IoH.pdf. Tiene seis páginas en doble columna con IEEEtran 1.8b en modo conferencia A4, seis tablas, una figura y quince referencias.

La versión de consulta se compila desde ampliada.tex y se guarda como IoH-ampliada.pdf. Conserva el índice, el glosario con enlaces, las cuatro ecuaciones, la valoración de cada trabajo y los saltos de página entre secciones. El acceso integra.tex también genera esta versión. Ambos documentos comparten los mismos textos y tablas.

## Compilación

Con TeX Live, IEEEtran y Times New Roman instalados, ejecutar en esta carpeta.

~~~sh
latexmk -xelatex -jobname=IoH main.tex
latexmk -xelatex -jobname=IoH-ampliada ampliada.tex
~~~

Los PDF se comprobaron con Tectonic y el paquete IEEEtran de CTAN. La caché local de compilación incluye un archivo de definición de fuente para usar Times New Roman con XeTeX. La paginación puede variar en otras instalaciones.

El diseño se encuentra en maqueta.tex. Las secciones y la bibliografía se editan en secciones y las seis tablas en tablas. Las tablas IV y V comparten gestos.tex. El diagrama se encuentra en figuras/prisma.png. El archivo referencias.bib se conserva como copia para BibTeX.

## Antes de entregar

Revisar el reparto por etapa y motivo de 28 exclusiones y la inclusión de Shahar 2024 según ../../state_of_art/busquedas-y-recuentos-prisma.md. Si cambia alguna decisión, actualizar el diagrama, el texto y las tablas antes de volver a compilar. La versión previa está en ../versiones_anteriores/lectura-antes-IEEE.zip.
