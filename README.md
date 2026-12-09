# Reconstrucción automática de mosaicos de parches

Proyecto semestral del curso IEE2714 Fundamentos de Procesamiento de Imágenes.

Integrantes:
- Nicolás Sánchez
- Adrian Godoy

## Descripción

La entrada es una imagen RGB de 8 bits formada por R x C parches desordenados, separados por
franjas de ceros de ancho d (0, 1, 3 o 5). El programa no conoce d. Lo único que se le entrega
es la imagen, R, C y un ancla: el parche que está en la celda (r_s, c_s) del mosaico va en la
celda (r_t, c_t) de la imagen original.

Con eso el programa:

1. estima d revisando las filas y columnas donde tendrían que estar las franjas,
2. saca los parches,
3. calcula un costo de compatibilidad para cada par de parches, comparando sus bordes en Lab,
4. arma la imagen partiendo desde el ancla y después prueba intercambios de parches.

El ensamblaje es completamente automático: no hay que ajustar parámetros para cada imagen ni
elegir nada a mano.

## Instalación

Se necesita Python 3.11 a 3.14. Desde la carpeta principal del repositorio:

```
python -m pip install -r requirements.txt
```

Esto instala NumPy, scikit-image, Pillow, Matplotlib (solo para las figuras de los
experimentos) y pytest (solo para los tests).

La interfaz (`interfaz.py`) también necesita Tkinter, que viene con Python en Windows. Si no
abre, se puede revisar con `python -m tkinter`. Los demás scripts no usan Tkinter.

Para correr los tests:

```
python -m pytest
```

Todos los comandos se corren desde la carpeta principal del repositorio.

## Uso del ensamblador

El punto de entrada principal es `ensamblar.py`. Ejemplo mínimo:

```
python ensamblar.py mosaico.png --filas 6 --columnas 6 --ancla 4 1 5 3
```

Ejemplo completo con un caso generado por nosotros (generar, ensamblar, visualizar y evaluar):

```
python randomizar.py data/originales/shanghai_street.jpg --filas 6 --columnas 6 --interleave 5 --semilla 7
python ensamblar.py data/casos/shanghai_street_6x6_d5_s7.png --metadatos data/casos/shanghai_street_6x6_d5_s7.json
python visualizar.py resultados/shanghai_street_6x6_d5_s7.png
python evaluar.py resultados/shanghai_street_6x6_d5_s7.json
```

### Entradas obligatorias

- `imagen`: el mosaico, como imagen RGB de 8 bits. Conviene que sea PNG, porque con JPEG las
  franjas dejan de ser exactamente 0.
- `--filas R` y `--columnas C`: entre 4 y 9.
- `--ancla RS CS RT CT`: el parche de la celda (RS, CS) del mosaico va en la celda (RT, CT) de
  la imagen original. Filas y columnas parten en 1.
- En vez de las tres opciones anteriores se puede usar `--metadatos <caso>.json`, con el
  formato `{"filas": 6, "columnas": 6, "ancla": [[4, 1], [5, 3]]}`.

El valor de d no se entrega: el programa lo estima solo.

### Parámetros opcionales

| Parámetro | Por defecto | Qué hace |
|---|---|---|
| `--costo` | `lab` | Costo de compatibilidad: `lab` (el nuestro) o `mse` (referencia, para comparar) |
| `--sin-intercambios` | no se usa | Se salta el paso de intercambios |
| `--salida` | `resultados/<nombre del mosaico>` | Ruta base, sin extensión, para los archivos de salida |

Con los valores por defecto el programa funciona en cualquier caso válido. Los parámetros
opcionales son solo para comparar métodos.

### Salidas

En la terminal se muestra el d estimado y dónde quedaron los archivos. Se guardan dos archivos:

- `resultados/<nombre>.png`: la imagen reconstruida, del mismo tamaño que el mosaico de entrada,
  con las franjas todavía en negro (la vista continua se hace con `visualizar.py`).
- `resultados/<nombre>.json`:

```
{
  "interleave_estimado": 5,
  "matriz_estimada": [[...], ...],
  "diagnosticos": {...}
}
```

`matriz_estimada` es P̂, una matriz de R x C. P̂[r_t, c_t] es el número k del parche del
mosaico de entrada que quedó en la celda (r_t, c_t) de la salida, con k = (r - 1)·C + c
(parte en 1, como en el enunciado).

`diagnosticos` guarda el método usado, el ancla, el porcentaje de ceros en las franjas de cada
d candidato, el costo total antes y después de los intercambios, cuántos intercambios se
aceptaron y el tiempo de cada paso en segundos.

Si la imagen, R, C o el ancla no sirven, el programa muestra `No se pudo ensamblar: ...` y no
guarda nada.

## Otros scripts

### visualizar.py

Rellena las franjas negras de una reconstrucción para verla como una imagen continua. Usa
interpolación lineal en las franjas, bilineal en los cruces y, en el borde externo, repite el
píxel útil más cercano. La imagen mantiene su tamaño y los píxeles de los parches no cambian.
Con d = 0 la salida es igual a la entrada. La interpolación es solo para mirar el resultado:
no se usa para ensamblar ni para evaluar.

```
python visualizar.py resultados/shanghai_street_6x6_d5_s7.png
```

Lee el JSON con el mismo nombre (para saber R, C y d) y guarda
`resultados/<nombre>_interpolada.png`. Con `--resultado` se puede indicar otro JSON y con
`--salida` otra ruta para el PNG.

### randomizar.py

Genera un caso de prueba a partir de una imagen: la recorta al centro, la corta en R x C
parches, pone franjas de ceros de ancho d y desordena los parches con una semilla. Con la misma
imagen, configuración y semilla siempre sale el mismo caso.

```
python randomizar.py data/originales/mountain_flowers.jpg --filas 5 --columnas 6 --interleave 3 --semilla 42
```

Si la configuración no es válida (d distinto de 0, 1, 3 o 5, R o C fuera de 4 a 9, o parches
fuera de 64 a 512 px), la rechaza y no guarda nada. El nombre por defecto es
`imagen_RxC_dD_sSEMILLA` y se puede cambiar con `--nombre`. Archivos que genera:

```
data/casos/<nombre>.png       mosaico desordenado (entrada del ensamblador)
data/casos/<nombre>.json      R, C y ancla
data/gt/<nombre>.json         ground truth P_GT, d y semilla
data/gt/<nombre>_ref.png      imagen recortada sin desordenar
```

### evaluar.py

Compara los resultados del ensamblador con el ground truth, después de ensamblar.

```
python evaluar.py resultados/mountain_flowers_5x6_d3_s42.json     # un caso
python evaluar.py resultados                                       # todos los casos de la carpeta
```

Para cada `resultados/<nombre>.json` busca `data/gt/<nombre>.json`, así que el resultado tiene
que tener el mismo nombre que el caso (la carpeta del ground truth se cambia con
`--carpeta_gt`). Muestra para cada caso:

- A_pos = parches en su celda correcta / (R·C)
- A_adj = adyacencias verdaderas recuperadas / N_adj, con N_adj = R(C - 1) + (R - 1)C. Solo se
  cuentan las adyacencias izquierda → derecha y arriba → abajo, y una adyacencia cuenta aunque
  el par esté corrido, siempre que sigan siendo vecinos en la misma dirección.
- si el d estimado es correcto.

Al final muestra los promedios y la tasa de éxito (porcentaje de casos con A_pos = 1).

### interfaz.py

```
python interfaz.py
```

Tiene dos pestañas:

- **Generar caso**: se elige una imagen de `data/originales/`, la grilla y la semilla, y se
  genera un mosaico. El ancla se puede cambiar haciendo clic en una celda de la imagen original.
  Ese clic solo define el ancla del caso de prueba. Al reconstruir se muestran d, A_pos, A_adj
  y el tiempo.
- **Abrir mosaico**: se carga un PNG ya desordenado y se escriben R, C y el ancla (o se cargan
  desde un JSON como el de `--metadatos`). Esta pestaña no usa ground truth y es la que usamos
  para la demo. Los resultados quedan en `resultados/mosaicos/`.

En las dos pestañas el ensamblaje es automático, igual que en `ensamblar.py`. Se guardan el PNG
con franjas, el PNG interpolado y el JSON, y con **Vista interpolada** se cambia entre las dos
imágenes.

## Reproducir los experimentos

```
python experimentos.py
```

Corre las diez imágenes de `data/originales/` con las grillas 4 x 4, 6 x 6, 9 x 9 y 5 x 8, los
cuatro valores de d y las semillas 7, 17 y 42. Las configuraciones con parches fuera de 64 a
512 px se saltan, y quedan 408 casos. Cada caso se ensambla con cuatro variantes: costo MSE o
Lab, con y sin intercambios. Tarda unos 2 minutos.

Todo se guarda en `resultados/experimentos/`:

```
casos.csv            un registro por caso y variante (A_pos, A_adj, d estimado, tiempos)
resumen.csv          promedios globales y por d, grilla, imagen y semilla
omitidos.csv         configuraciones que se saltaron
configuracion.json   parámetros y versiones usadas
comparacion.png      comparación global de las cuatro variantes
sensibilidad.png     resultados según d y según la grilla, y vecino verdadero en primer lugar
tiempos.png          tiempos del ensamblador
ejemplos.png         una reconstrucción exacta y un caso de falla
```

Para probar con cuatro imágenes que no usamos durante el desarrollo (vienen con scikit-image):

```
python -c "from pathlib import Path; from skimage import data; from mosaico.utils import guardar_imagen; p=Path('resultados/muestras_rgb'); [guardar_imagen(p/(n+'.png'),getattr(data,n)()) for n in ('astronaut','coffee','rocket','hubble_deep_field')]"
python experimentos.py --originales resultados/muestras_rgb --salida resultados/experimentos_muestras
```

Los resultados quedan en `resultados/experimentos_muestras/`, con los mismos archivos de arriba.

### Figuras y tablas del informe

Después de correr los dos comandos de `experimentos.py`, cada figura y tabla del informe final
sale de estos archivos:

| Informe | De dónde sale |
|---|---|
| Fig. 1 (etapas del método) | Diagrama hecho en LaTeX, no se genera con código |
| Tabla 1 (resultados globales) | Filas `global` de `resumen.csv`, en `resultados/experimentos/` y en `resultados/experimentos_muestras/` |
| Fig. 2 (sensibilidad) | `resultados/experimentos/sensibilidad.png` |
| Tabla 2 (resultados por imagen) | Filas `imagen` de los mismos dos `resumen.csv`, con intercambios |
| Fig. 3 (ejemplos) | `resultados/experimentos/ejemplos.png` (en el informe le sacamos el título y los espacios en blanco) |

Los números del texto también salen de `resumen.csv` (resultados por d, por grilla y vecino en
primer lugar) y de `casos.csv` (resultados de cada caso y tiempos). Los tiempos dependen del
computador, así que pueden variar un poco al repetirlos.

La prueba con un mosaico guardado en JPEG, que se menciona en las limitaciones del informe, se
repite así (el d estimado sale 0, aunque el real es 5):

```
python randomizar.py data/originales/torii_gates.jpg --filas 5 --columnas 5 --interleave 5 --semilla 7
python -c "from PIL import Image; Image.open('data/casos/torii_gates_5x5_d5_s7.png').save('data/casos/torii_jpeg.jpg', quality=92)"
python ensamblar.py data/casos/torii_jpeg.jpg --metadatos data/casos/torii_gates_5x5_d5_s7.json
```

## Estructura del repositorio

```
mosaico/            código del método (randomizador, interleave, compatibilidad, ensamblador,
                    evaluación y visualización)
tests/              tests de cada parte
data/originales/    imágenes originales y sus créditos (CREDITOS.md)
data/casos/         mosaicos desordenados (entrada del ensamblador)
data/gt/            ground truth de cada caso
resultados/         salidas del ensamblador y de los experimentos
docs/               enunciado, informes y notas de los experimentos
ensamblar.py        punto de entrada principal
visualizar.py       vista interpolada
randomizar.py       genera casos de prueba
evaluar.py          evalúa con el ground truth
experimentos.py     corre los experimentos y hace las figuras (usa figuras.py)
interfaz.py         interfaz de escritorio
```

El ensamblador nunca lee `data/gt/`: el ground truth solo se usa en la evaluación, después de
ensamblar. Los archivos de `data/casos/`, `data/gt/` y `resultados/` no se suben al repositorio,
porque se pueden volver a generar con la misma semilla.
