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
- [ ] Descriptor y costo de compatibilidad propio
- [ ] Ensamblador preliminar desde el ancla
- [ ] Experimentos iniciales

## Instalación

Se necesita Python 3.11 a 3.14 y las siguientes librerias (hasta el momento): skimage y numpy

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

## Uso rápido

(pendiente)

## Entradas y salidas

Entrada del ensamblador (lo que deja el randomizador en `data/casos/`):

- el mosaico como imagen RGB de 8 bits (`<nombre>.png`)
- R, C y el ancla, partiendo en 1 (`<nombre>.json`)

Salida del ensamblador, en `resultados/<nombre>.json`, con el mismo formato que el ground
truth:

```
{
  "interleave_estimado": 3,
  "matriz_estimada": [[...], ...]      (P̂ de R x C, partiendo en 1)
}
```

La imagen reconstruida, los tiempos y los demás diagnósticos se agregan cuando esté el
ensamblador.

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

(pendiente)
