# Reconstrucción automática de mosaicos de parches

Proyecto semestral del curso IEE2714 Fundamentos de Procesamiento de Imágenes

Integrantes:
- Nicolas Sanchez
- Adrian Godoy

## Descripción

La entrada es una imagen RGB armada con R x C parches desordenados, separados por franjas
de ceros de ancho d. El valor de d puede ser 0, 1, 3 o 5 y el programa no lo conoce.
El programa estima d, saca los parches y los vuelve a ordenar usando un ancla conocida
(r_s, c_s) -> (r_t, c_t).

## Estado del proyecto

- [x] Estructura inicial del repositorio
- [x] Randomizador de parches con ground truth
  - [x] Parte a: recorte, parches e interleave
  - [x] Parte b: permutación, ancla y ground truth
- [x] Estimación del interleave y extracción de parches
- [x] Evaluación externa (A_pos, A_adj)
- [x] Costo baseline de compatibilidad
- [x] Descriptor y costo de compatibilidad propio en Lab
- [x] Ensamblador preliminar desde el ancla con el costo baseline
- [x] Refinamiento por intercambios de pares
- [x] Interfaz de escritorio para preparar y reconstruir casos de desarrollo
- [x] Interpolación de franjas para visualización
- [x] Experimentos reproducibles y figuras de comparación, sensibilidad y tiempos

## Instalación

Se necesita Python 3.11 a 3.14. Instala NumPy, scikit-image y Pillow con `python -m pip install numpy scikit-image pillow`. La interfaz también requiere Tkinter, que se incluye en instalaciones de Python para Windows con Tcl/Tk habilitado.

Para regenerar las figuras de los experimentos, instala Matplotlib con `python -m pip install matplotlib`.

Si la interfaz falla al cargar `init.tcl`, comprueba la instalación de Tcl/Tk con `python -m tkinter`. La ejecución por consola usa únicamente las dependencias de procesamiento de imágenes.

## Estructura del repositorio

```
mosaico/            paquete con todo el código del método
tests/              tests de cada parte
data/originales/    imágenes originales para generar casos
data/casos/         mosaicos desordenados (entrada del ensamblador)
data/gt/            ground truth de cada caso
resultados/         resultados del ensamblador (P̂ en .json)
docs/               informe de avance e informe final
```

Las imágenes de `data/originales/` son de Unsplash. Los autores y los links están en
`data/originales/CREDITOS.md`.

Los mosaicos de `data/casos/` y el ground truth de `data/gt/` no se suben al repositorio,
porque se pueden volver a generar con la misma semilla. Tampoco se suben los archivos de
`resultados/`.

El ensamblador nunca lee `data/gt/`. El ground truth solo lo usa la rutina de evaluación,
después de terminar el ensamblado.

## Convención de índices

Hacia afuera (el ancla que se le entrega al programa, la matriz P̂ que se guarda y este
README) usamos la misma convención del enunciado: filas de 1 a R, columnas de 1 a C,
y cada parche se identifica con

```
k = (r - 1) * C + c        con k entre 1 y R*C
```

Dentro del código todo parte en 0, como en numpy:

```
k = r * C + c              con k entre 0 y R*C - 1
```

El cambio de una convención a la otra se hace solo en `mosaico/utils.py`.

La matriz P̂ tiene tamaño R x C. P̂[r_t, c_t] es el número k del parche de la imagen de
entrada que quedó en la posición (r_t, c_t) de la salida. El ground truth P_GT usa la misma
definición, así que para evaluar basta comparar P̂ y P_GT elemento a elemento.

Ejemplo con R = 4, C = 6 y ancla (2, 3) -> (4, 1):

- Afuera: el parche de entrada es k = (2 - 1) * 6 + 3 = 9.
- Adentro: el ancla queda (1, 2) -> (3, 0) y el parche es k = 1 * 6 + 2 = 8.

## Estimación del interleave

El mosaico mide R·alto_celda x C·ancho_celda, así que el tamaño de cada celda se calcula
directo (alto_celda = H / R, ancho_celda = W / C). Para cada d posible ya sabemos en qué
filas y columnas tendrían que estar las franjas negras, así que solo revisamos si esas
filas y columnas son todas exactamente 0 (en los tres canales). Se prueba d = 5, 3 y 1 en
ese orden, y el primero que tiene el 100 % de sus franjas en 0 es el d estimado. Si ninguno
cumple, d = 0.

Las franjas de d = 1 están dentro de las de d = 3, y las de d = 3 dentro de las de d = 5,
así que el d real siempre cumple. Solo nos podríamos equivocar hacia arriba, y para eso la
imagen tendría que ser negra justo en esas filas y columnas en todos los parches. Las
líneas o bloques negros de una imagen real aparecen solo en algunos parches, así que no
alcanzan a engañar al método. Lo probamos con `easter_eggs_black.jpg`, que tiene cerca del
60 % de sus píxeles exactamente en 0.

Además del d, `estimar_interleave` devuelve como diagnóstico el porcentaje de ceros en las
franjas de cada candidato, por ejemplo `{5: 83.7, 3: 100.0, 1: 100.0}`. Con el d estimado,
los parches se sacan con la misma geometría del randomizador. El código está en
`mosaico/interleave.py`.

## Compatibilidad entre parches

Para cada par de parches (a, b) se calcula un costo: mientras más chico, más probable que b
vaya pegado a a. Hay dos direcciones: b a la derecha de a (horizontal) y b abajo de a
(vertical). Con todos los pares se arman dos matrices de N x N (N = R·C):
`costo_horizontal[i, j]` es el costo de poner j a la derecha de i, y `costo_vertical[i, j]`
el de poner j abajo de i. La diagonal es infinito, porque un parche no puede ser vecino de sí
mismo. El ensamblador usa estas dos matrices.

**Baseline.** El primer costo es el MSE entre los dos bordes que quedarían pegados (la última
columna de a con la primera de b, o la última fila de a con la primera de b). Es la medida más
simple y se usa como referencia para comparar el costo propio. El código está en
`mosaico/compatibilidad.py`.

**Costo Lab.** El descriptor convierte los cuatro bordes de cada parche a Lab y aplica un filtro gaussiano a lo largo de cada borde con `σ = d estimado + 1`. El costo es el promedio de las diferencias absolutas entre las muestras y los canales Lab de los dos bordes en contacto. Este es el costo por defecto.

**Diagnóstico.** Para saber qué tan bueno es un costo, `evaluacion.diagnostico_compatibilidad`
revisa cada par de vecinos verdaderos (a, b) y ve en qué lugar queda b entre todos los
candidatos para ir junto a a, ordenados de menor a mayor costo. El resultado principal es el
porcentaje de veces que el vecino verdadero queda en primer lugar. Si hay empates, cuentan en
contra. Como usa el ground truth, este diagnóstico está del lado de la evaluación.

Con el baseline el vecino verdadero queda primero casi siempre cuando d = 0, pero el
porcentaje baja a medida que d crece (por ejemplo, con 6 x 6 y semilla 7, `shanghai_street.jpg`
pasa de 100 % con d = 0 a 67 % con d = 5). Esto pasa porque los píxeles de las franjas se
botan, y dos vecinos verdaderos quedan con bordes que en la imagen original estaban separados
por d píxeles. Ese es el problema que tiene que mejorar el costo propio.

## Ensamblaje

El ensamblador coloca el ancla y hace crecer la reconstrucción por las celdas vecinas. Da prioridad a la celda cuyo mejor candidato tiene la mayor ventaja sobre el segundo, según el costo promedio con sus vecinos ya colocados. Después recorre una vez todos los pares de celdas móviles y conserva los intercambios que reducen la suma de costos de las uniones. El ancla permanece fija.

## Uso rápido

Ejecuta `python interfaz.py` para seleccionar una imagen de `data/originales/`, la grilla y la semilla. Al pulsar **Randomizar**, el generador usa la semilla para elegir un interleave válido y propone un ancla. Puedes usarla o elegir otra haciendo clic en una celda de la imagen original recortada. La interfaz resalta la celda correspondiente del mosaico. Pulsa **Reconstruir** para ver el resultado y las métricas del caso. Usa **Vista interpolada** para alternar entre la imagen interpolada y la reconstrucción con franjas. Los archivos se guardan con un sufijo `_aF-C` que identifica la celda de destino del ancla.

Para un mosaico ya desordenado, selecciona la pestaña **Abrir mosaico** y carga su PNG. Indica las filas, las columnas y las coordenadas de origen y destino del ancla (todas desde 1), o usa **Cargar JSON** para llenar los campos. El JSON usa `filas`, `columnas` y `ancla`, por ejemplo `{"filas": 6, "columnas": 6, "ancla": [[4, 1], [5, 3]]}`. Al pulsar **Reconstruir**, el programa estima `d` y guarda ambos PNG y el JSON del resultado en `resultados/mosaicos/`. La grilla resalta la pieza de origen para confirmar las coordenadas antes de ejecutar.

El mismo ensamblador se puede ejecutar por consola sobre casos guardados o sobre un mosaico nuevo. Ejemplo desde la raíz del repositorio:

```sh
python randomizar.py data/originales/shanghai_street.jpg --filas 6 --columnas 6 --interleave 5 --semilla 7
python ensamblar.py data/casos/shanghai_street_6x6_d5_s7.png --metadatos data/casos/shanghai_street_6x6_d5_s7.json
python visualizar.py resultados/shanghai_street_6x6_d5_s7.png
python evaluar.py resultados/shanghai_street_6x6_d5_s7.json
```

Si el ancla se entrega por separado, pasa `--filas R --columnas C --ancla RS CS RT CT` en lugar de `--metadatos`. Todas las coordenadas empiezan en 1. Por defecto se escribe en `resultados/` con el nombre del mosaico. `--salida` permite indicar otra ruta base sin extensión.

Para comparar métodos, usa `--costo mse` y `--sin-intercambios`. Se pueden combinar ambas opciones para repetir la versión inicial del ensamblador.

## Entradas y salidas

Entrada del ensamblador (lo que deja el randomizador en `data/casos/`):

- el mosaico como imagen RGB de 8 bits (`<nombre>.png`)
- R, C y el ancla, partiendo en 1 (`<nombre>.json`)

El ensamblador guarda `resultados/<nombre>.png` con las dimensiones del mosaico de entrada y `resultados/<nombre>.json` con el orden estimado, el interleave, el ancla, el porcentaje de ceros por candidato y los tiempos en segundos. El JSON también registra el método, el costo total antes y después del refinamiento y el número de intercambios aceptados. `visualizar.py` guarda la vista continua en `resultados/<nombre>_interpolada.png`. La interfaz guarda ambos PNG al reconstruir.

```
{
  "interleave_estimado": 3,
  "matriz_estimada": [[...], ...],
  "diagnosticos": {...}
}
```

## Scripts

Todos los scripts se corren desde la raiz.

### randomizar.py

Genera un caso de prueba a partir de una imagen: la recorta al centro, la corta en R x C
parches, pone franjas de ceros de ancho d y desordena los parches con una semilla.

```
python randomizar.py data/originales/mountain_flowers.jpg --filas 5 --columnas 6 --interleave 3 --semilla 42
```

Si la configuración no es válida (d distinto de 0, 1, 3 o 5, R o C fuera de 4 a 9, o parches
fuera de 64 a 512 px), el script la rechaza y no guarda nada.

Archivos que genera. El nombre por defecto es `imagen_RxC_dD_sSEMILLA` y se puede cambiar
con `--nombre`:

```
data/casos/<nombre>.png       mosaico desordenado (entrada del ensamblador)
data/casos/<nombre>.json      R, C y ancla (partiendo en 1)
data/gt/<nombre>.json         P_GT (partiendo en 1), d, semilla y tamaños
data/gt/<nombre>_ref.png      imagen recortada sin desordenar, para comparar
```

Con la misma imagen, la misma configuración y la misma semilla siempre sale el mismo caso.

### visualizar.py

Lee el PNG reconstruido y el JSON correspondiente, del que obtiene la grilla y el `d` estimado. La interpolación trabaja canal a canal en RGB. Rellena las franjas internas en forma lineal, usa interpolación bilineal en sus cruces y extiende el píxel útil más cercano en el borde externo. Conserva las dimensiones y los píxeles de cada parche. Para `d = 0`, la vista coincide con la reconstrucción.

```sh
python visualizar.py resultados/shanghai_street_6x6_d5_s7.png
```

`--resultado` permite especificar un JSON en otra ubicación y `--salida` permite escoger la ruta del PNG interpolado.

### evaluar.py

Compara los resultados del ensamblador con el ground truth. Es la única parte del programa
que lee `data/gt/`, y se usa solo después de ensamblar.

```
python evaluar.py resultados/mountain_flowers_5x6_d3_s42.json     # un caso
python evaluar.py resultados                                       # todos los casos de la carpeta
```

Para cada `resultados/<nombre>.json` busca el ground truth en `data/gt/<nombre>.json` (la
carpeta del ground truth se puede cambiar con `--carpeta_gt`). Por cada caso muestra A_pos,
A_adj, si el d quedó bien y si P̂ tiene cada parche una sola vez. Al final muestra los
promedios y la tasa de éxito (casos con A_pos = 1).

Métricas, como en el enunciado:

- A_pos = parches en su celda correcta / (R·C)
- A_adj = adyacencias verdaderas recuperadas / N_adj, con N_adj = R(C − 1) + (R − 1)C.
  Se cuentan solo las adyacencias izquierda → derecha y arriba → abajo. Una adyacencia
  cuenta aunque el par esté corrido de su posición, siempre que sigan siendo vecinos en la
  misma dirección.

Si P̂ tiene parches repetidos se evalúa igual, pero se marca, porque quiere decir que el
ensamblador tiene un error.

## Reproducir los experimentos

```sh
python experimentos.py
```

El script cruza las imágenes RGB JPG o PNG de `data/originales` con cuatro grillas (4 × 4, 6 × 6, 9 × 9 y 5 × 8), los cuatro valores de `d` y las semillas 7, 17 y 42. Usa el ensamblador con MSE y Lab, en ambos casos con y sin intercambios. Evalúa el orden con el *ground truth* en memoria después de cada reconstrucción y registra por separado las configuraciones que dejan parches fuera de rango.

En `resultados/experimentos/` se guardan `casos.csv` (un registro por caso y método), `resumen.csv` (resultados globales y por `d`, grilla, imagen y semilla), `omitidos.csv` y `configuracion.json` (parámetros, versiones y ejemplos). Las figuras PNG muestran la comparación global, sensibilidad, tiempos y ejemplos visuales. `--originales` y `--salida` permiten cambiar las carpetas de entrada y salida. El análisis de la ejecución está en [docs/proyecto.md](docs/proyecto.md).
