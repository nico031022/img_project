# Reconstrucción automática de mosaicos de parches

## Estado de la implementación

- El randomizador genera casos repetibles por semilla. El mosaico y los metadatos de entrada se guardan aparte de la permutación de referencia.
- El estimador comprueba franjas horizontales y verticales de ceros exactos. El ensamblador considera los anchos que dejan parches de 64 a 512 px y extrae las piezas siguiendo la geometría del enunciado.
- El ensamblador convierte a Lab los cuatro bordes de cada pieza y aplica un filtro gaussiano a lo largo de cada borde con `σ = d estimado + 1`. La compatibilidad usa la media de las diferencias absolutas en las tres componentes. Se conserva el MSE en RGB como referencia.
- El ensamblador coloca el ancla y luego llena las celdas vacías adyacentes a piezas colocadas. Para cada celda promedia los costos con sus vecinos. Asigna primero la celda con mayor diferencia entre el segundo menor costo y el menor. Si hay empate, elige por orden de la grilla y de las piezas de entrada. Cada pieza se usa una vez y las coordenadas externas empiezan en 1.
- El refinamiento recorre los pares de celdas una vez en orden de grilla y excluye el ancla. Recalcula las uniones incidentes, contando una sola vez la unión entre ambas celdas cuando son vecinas, y conserva el intercambio si la suma baja. El JSON registra el costo inicial y final, el número de intercambios aceptados y el tiempo de refinamiento.
- `ensamblar.py` recibe el mosaico, `R`, `C` y un ancla. Guarda PNG y JSON con la matriz de orden, `d`, diagnósticos y tiempos. El núcleo puede ejecutarse por consola con un mosaico nuevo y usa sólo esos datos.
- `visualizar.py` lee el PNG reconstruido y su JSON. Rellena las franjas internas por interpolación lineal en RGB y los cruces por interpolación bilineal. En el borde externo extiende el píxel útil más cercano. Las franjas se ubican por geometría, así que el contenido negro de los parches se conserva. Las dimensiones y los píxeles útiles no cambian. Con `d = 0` la salida coincide con la entrada.
- `interfaz.py` lista las imágenes en `data/originales/`. Al generar un caso, elige un `d` válido de forma reproducible a partir de la semilla y propone un ancla. Para preparar un caso propio se puede cambiar la celda de destino con un clic. La interfaz entrega la correspondencia al ensamblador y calcula `A_pos` y `A_adj` después. Guarda ambas vistas y permite alternarlas con **Vista interpolada**.
- Para la demo, la pestaña **Abrir mosaico** recibe un PNG desordenado y la grilla y el ancla entregadas, por campos o mediante el mismo JSON que usa `ensamblar.py`. Resalta la pieza de origen para confirmar la entrada. Luego ejecuta la configuración automática y guarda ambos PNG y el JSON en `resultados/mosaicos/`. Este flujo no genera casos ni usa el *ground truth*.
- `experimentos.py` ejecuta las cuatro variantes con la misma entrada por caso y escribe las mediciones y figuras. Los tiempos se toman dentro del ensamblador en memoria. La generación, la entrada y salida de archivos, el diagnóstico de vecinos y la interpolación visual están fuera de ese tiempo.

## Antecedentes del informe de avance

El PDF de avance del 17 de noviembre reporta 306 reconstrucciones exactas de 408 con el descriptor propio (75 %) frente a 58,8 % con MSE. Se reimplementaron el descriptor y los intercambios a partir del PDF. Los scripts `experimentos.py` y `figuras.py` que menciona el avance no estaban en esta copia del repositorio. La nueva medición está abajo con sus semillas explícitas.

También documenta resultados inferiores al extrapolar gradientes con `d = 5`, pérdida de detalle por suavizado en texturas repetidas y ambigüedad entre parches negros idénticos. El descriptor Lab y el suavizado se relacionan con las unidades de espacios de color y filtrado espacial. La interpolación de franjas se relaciona con la unidad de operaciones geométricas e interpolación.

## Verificación de la primera versión

Pasaron 64 pruebas automáticas. También se verificó que un ancla elegida por clic se guarde y que el mismo caso, ejecutado por consola, produzca la misma matriz e imagen. Para la prueba de escritorio se cargaron temporalmente los recursos Tcl/Tk incluidos en el Python local.

Se ejecutó el ejemplo de consola del README sobre `shanghai_street.jpg`, con grilla 6 × 6 y semilla 7. Se repitió el comando para los cuatro valores de `d`. Los cuatro órdenes fueron permutaciones válidas y se estimó correctamente cada interleave.

| d | A_pos | A_adj |
|---:|---:|---:|
| 0 | 1,000 | 1,000 |
| 1 | 1,000 | 1,000 |
| 3 | 1,000 | 1,000 |
| 5 | 0,472 | 0,400 |

La prueba de la primera versión usó una sola imagen. Al repetir el caso `shanghai_street` con `d = 5` y el descriptor Lab, tanto el crecimiento inicial como el refinado alcanzaron `A_pos = A_adj = 1`.

## Comparación del descriptor y los intercambios

`python experimentos.py` cruza las diez imágenes originales JPG con las grillas 4 × 4, 6 × 6, 9 × 9 y 5 × 8, `d ∈ {0, 1, 3, 5}` y las semillas 7, 17 y 42. Se omitieron 72 configuraciones fuera del rango de tamaño permitido y se evaluaron 408 casos válidos, cada uno con las cuatro variantes. Se estimó correctamente `d` y se obtuvo una permutación válida en todos. El script regenera [casos.csv](../resultados/experimentos/casos.csv), [resumen.csv](../resultados/experimentos/resumen.csv), [omitidos.csv](../resultados/experimentos/omitidos.csv) y [configuracion.json](../resultados/experimentos/configuracion.json).

| Costo | Intercambios | A_pos media | A_adj media | Reconstrucciones exactas |
|---|---|---:|---:|---:|
| MSE | No | 0,797 | 0,816 | 224/408 (54,9 %) |
| MSE | Sí | 0,793 | 0,810 | 244/408 (59,8 %) |
| Lab | No | 0,916 | 0,928 | 300/408 (73,5 %) |
| Lab | Sí | 0,918 | 0,932 | 309/408 (75,7 %) |

![Comparación global de los cuatro métodos](../resultados/experimentos/comparacion.png)

Con Lab, los intercambios mejoraron `A_pos` en 27 casos, la redujeron en 27 y la dejaron igual en 354. Aun así, la configuración refinada completó nueve mosaicos más. Con MSE, los intercambios también aumentaron la tasa de casos exactos, aunque los promedios de posición y adyacencias bajaron levemente.

### Sensibilidad al interleave

| `d` (px) | Exactas con MSE e intercambios | Exactas con Lab e intercambios | Vecino primero con MSE | Vecino primero con Lab |
|---:|---:|---:|---:|---:|
| 0 | 82/102 (80,4 %) | 91/102 (89,2 %) | 94,0 % | 95,4 % |
| 1 | 62/102 (60,8 %) | 85/102 (83,3 %) | 87,6 % | 93,9 % |
| 3 | 56/102 (54,9 %) | 69/102 (67,6 %) | 83,7 % | 90,6 % |
| 5 | 44/102 (43,1 %) | 64/102 (62,7 %) | 77,9 % | 87,2 % |

El aumento de `d` reduce la tasa de reconstrucción exacta con ambos costos. Con `d = 5`, Lab supera a MSE por 19,6 puntos porcentuales en reconstrucciones exactas. La tasa de vecino en primer lugar es el promedio por caso y cuenta los empates en contra.

### Sensibilidad a la grilla, la imagen y la semilla

Con Lab e intercambios, se completaron 87/96 casos (90,6 %) en 4 × 4, 76/96 (79,2 %) en 6 × 6, 69/96 (71,9 %) en 5 × 8 y 77/120 (64,2 %) en 9 × 9. Las dos imágenes de mayor tamaño sólo admitieron la grilla de 9 × 9, por lo que la mezcla de imágenes también cambia en esa comparación. [Figura de sensibilidad](../resultados/experimentos/sensibilidad.png)

| Imagen | Exactas con MSE e intercambios | Exactas con Lab e intercambios |
|---|---:|---:|
| `akihabara_night` | 42/48 | 47/48 |
| `easter_eggs_black` | 4/48 | 4/48 |
| `golden_gai_big` | 11/12 | 12/12 |
| `island_big` | 6/12 | 12/12 |
| `manhattan_night` | 12/48 | 32/48 |
| `mountain_flowers` | 47/48 | 48/48 |
| `shanghai_street` | 30/48 | 43/48 |
| `shop_signs` | 32/48 | 41/48 |
| `torii_gates` | 39/48 | 36/48 |
| `white_building_sky` | 21/48 | 34/48 |

Lab con intercambios obtuvo 103/136, 106/136 y 100/136 reconstrucciones exactas para las semillas 7, 17 y 42, respectivamente. La semilla cambia la permutación y el ancla. `easter_eggs_black` sigue siendo difícil por los parches negros indistinguibles. En `torii_gates`, Lab logra mejores promedios de `A_pos` y `A_adj` aunque completa tres casos menos que MSE. Esto coincide con la dificultad que el informe de avance describe para texturas repetitivas.

### Ejemplos de reconstrucción e interpolación

La figura muestra el original recortado, el mosaico de entrada y las dos vistas de reconstrucción. En `akihabara_night` (9 × 9, `d = 5`, semilla 7) el orden es exacto. En `manhattan_night` con la misma configuración, `A_pos = 2,5 %` y `A_adj = 47,9 %`. Se conservó parte de la estructura, como tramos de la línea de edificios, aunque quedaron desplazados de su posición correcta. [Ejemplo exacto y caso de falla](../resultados/experimentos/ejemplos.png)

### Tiempos del ensamblador

Medición local en Windows 11 con Python 3.14.7, NumPy 2.4.2 y scikit-image 0.26.0. Con Lab e intercambios, el ensamblaje completo en memoria tuvo una mediana de 11,8 ms, un percentil 95 de 62,8 ms y un máximo de 71,6 ms. Con MSE e intercambios, la mediana fue de 22,8 ms en esta implementación. Lab calcula y reutiliza el descriptor de cada pieza, mientras que la referencia MSE vuelve a convertir los bordes a punto flotante en cada comparación. [Figura de tiempos](../resultados/experimentos/tiempos.png)

| Grilla | Mediana con Lab e intercambios (ms) | Percentil 95 (ms) |
|---|---:|---:|
| 4 × 4 | 5,7 | 6,9 |
| 6 × 6 | 10,7 | 13,1 |
| 5 × 8 | 12,3 | 15,6 |
| 9 × 9 | 29,1 | 68,0 |

### Comprobación con cuatro imágenes nuevas

Se mantuvieron los parámetros y semillas del experimento principal y se usaron cuatro imágenes de ejemplo de scikit-image que estaban fuera de las diez originales. Hubo 141 casos válidos y 51 omitidos por la geometría. Las cuatro variantes conservaron una permutación válida y estimaron correctamente `d` en todos los casos. La grilla rectangular de 5 × 8 tuvo 26/39 reconstrucciones exactas con Lab e intercambios. Por imagen, esa variante obtuvo 25/27 en `astronaut`, 30/30 en `coffee`, 32/36 en `rocket` y 13/48 en `hubble_deep_field`. [Comparación de las muestras nuevas](../resultados/experimentos_muestras/comparacion.png) · [Ejemplos](../resultados/experimentos_muestras/ejemplos.png)

| Costo | Intercambios | A_pos media | A_adj media | Reconstrucciones exactas |
|---|---|---:|---:|---:|
| MSE | No | 0,697 | 0,719 | 70/141 (49,6 %) |
| MSE | Sí | 0,702 | 0,725 | 75/141 (53,2 %) |
| Lab | No | 0,779 | 0,803 | 98/141 (69,5 %) |
| Lab | Sí | 0,782 | 0,814 | 100/141 (70,9 %) |

```sh
python -c "from pathlib import Path; from skimage import data; from mosaico.utils import guardar_imagen; p=Path('resultados/muestras_rgb'); [guardar_imagen(p/(n+'.png'),getattr(data,n)()) for n in ('astronaut','coffee','rocket','hubble_deep_field')]"
python experimentos.py --originales resultados/muestras_rgb --salida resultados/experimentos_muestras
```

Los archivos de ambas ejecuciones se generan en `resultados/`. En una copia limpia se pueden recrear con los comandos anteriores y `python experimentos.py` para el conjunto principal. La suite actual tiene 71 pruebas. La interfaz y `visualizar.py` produjeron vistas idénticas para el mismo caso de prueba.

## Pendientes para la entrega final

1. Preparar el informe científico con los resultados y seleccionar las figuras o tablas que van en la entrega.
2. Ensayar el flujo por consola sobre un mosaico nuevo y con el ancla proporcionada. Verificar la instalación desde una copia limpia del repositorio.
3. Documentar el uso de IA en el informe final. Se usó Codex para revisar el repositorio, implementar y probar el ensamblador, la interfaz, el descriptor Lab, los intercambios, la interpolación y los experimentos, y documentar los resultados.
