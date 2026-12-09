# Reconstrucción automática de mosaicos de parches

IEE2714 · Nicolás Sánchez y Adrian Godoy · [Informe final](docs/informe_final.pdf)

## Instalación

Use Python 3.11–3.14 para la interfaz. Ejecute los comandos de esta guía desde la raíz del repositorio, donde está `interfaz.py`.

Deben estar las librerias instaladas: numpy, scikit-image, pillow, matplotlib, pytest y tkintet

## Probar con la interfaz (recomendado)

```sh
python interfaz.py
```

### Con un mosaico ya desordenado

1. En **Abrir mosaico**, pulse **Abrir PNG** y seleccione el mosaico RGB de 8 bits. Puede estar en cualquier carpeta.
2. Ingrese las filas y columnas (de 4 a 9) y las coordenadas del ancla, o pulse **Cargar JSON** y seleccione el archivo de metadatos que acompaña al PNG.
3. Pulse **Reconstruir**. El programa estima el ancho de las franjas `d` automáticamente. Use **Vista interpolada** para alternar las dos vistas.

En el siguiente JSON, el parche de la celda `(4, 1)` del mosaico va a la celda `(5, 3)` de la salida. Cada par indica fila y columna, y las coordenadas empiezan en 1.

```json
{"filas": 6, "columnas": 6, "ancla": [[4, 1], [5, 3]]}
```

En `resultados/mosaicos/` quedan los dos PNG, con franjas e interpolado, y el JSON con el orden estimado, `d` y los tiempos de ejecución.

### Con una imagen de ejemplo

En **Generar caso**, elija una imagen, una grilla y una semilla, y pulse **Randomizar**. Puede usar el ancla propuesta o cambiarla con un clic en la imagen original. Al pulsar **Reconstruir**, verá `A_pos` y `A_adj`. El PNG desordenado y su JSON se guardan con el mismo nombre en `data/casos/` y se pueden volver a abrir desde **Abrir mosaico**.

## Alternativa por terminal

En este ejemplo, `mosaico.png` está en la raíz del repositorio. Si está en otra carpeta, pase su ruta relativa o absoluta, como `data/mosaico.png`. Puede ejecutar los comandos desde la raíz sin mover el PNG.

4 1 son las coordenadas del ancla, 5 3 son las coordenadas de donde debe ir esa celda en la imagen real.

```sh
python ensamblar.py mosaico.png --filas 6 --columnas 6 --ancla 4 1 5 3
python visualizar.py resultados/mosaico.png
```

Si tiene el JSON, use `--metadatos ruta/al/caso.json` en lugar de `--filas`, `--columnas` y `--ancla`.

| Archivo de salida | Contenido |
| --- | --- |
| `resultados/mosaico.png` | Reconstrucción con franjas y las mismas dimensiones de entrada. |
| `resultados/mosaico_interpolada.png` | Vista continua generada por `visualizar.py`. |
| `resultados/mosaico.json` | `matriz_estimada` (orden de los parches numerados por filas desde 1), `interleave_estimado` y diagnósticos, incluidos los tiempos. |

El ensamblador usa Lab y aplica intercambios por defecto. Use `--costo mse` o `--sin-intercambios` para comparar variantes. `--salida` permite cambiar la ruta base del PNG y el JSON.

### Generar y verificar un caso desde la terminal (el ejemplo que se muestra es con nuestra data)

```sh
python randomizar.py data/originales/shanghai_street.jpg --filas 6 --columnas 6 --interleave 5 --semilla 7 --nombre prueba_test
python ensamblar.py data/casos/prueba_test.png --metadatos data/casos/prueba_test.json
python visualizar.py resultados/prueba_test.png
python evaluar.py resultados/prueba_test.json
```

Este ejemplo debe dar `d = 5`, `A_pos = 1` y `A_adj = 1`. El generador guarda la solución en `data/gt/` para que `evaluar.py` la use después de reconstruir.

## Reproducir los resultados del informe

```sh
python experimentos.py
```

Los CSV y las figuras se guardan en `resultados/experimentos/`. Para repetir el conjunto de [imágenes nuevas](docs/proyecto.md#comprobación-con-cuatro-imágenes-nuevas), siga los dos comandos de la bitácora.

En ambos conjuntos, `resumen.csv` contiene las filas `global` para la Tabla 1 y las filas `imagen` con intercambios para la Tabla 2. En el conjunto principal, `sensibilidad.png` y `ejemplos.png` corresponden a las Figuras 2 y 3. La Figura 1 está incluida en el informe.

Para ejecutar las pruebas automáticas, use `python -m pytest`.
