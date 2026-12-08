# funciones de apoyo:
# leer y guardar imagenes, y cambiar entre la convencion de indices
# del enunciado (parte en 1) y la del codigo (parte en 0)

import os
import json

import numpy as np
import skimage.io


# -----------------------
# leer y guardar imgs
# -----------------------

def leer_imagen(ruta):
    # leer con skimage y no con cv2, porque cv2 entrega los canales en BGR
    imagen = skimage.io.imread(ruta)

    if imagen.dtype != np.uint8:
        raise ValueError("La imagen tiene que ser de 8 bits (uint8), pero es " + str(imagen.dtype))

    if imagen.ndim != 3:
        raise ValueError("La imagen tiene que ser RGB, pero tiene forma " + str(imagen.shape))

    num_canales = imagen.shape[2]

    # si viene con canal alpha (por ejemplo un PNG), hay que sacar
    if num_canales == 4:
        imagen = imagen[:, :, 0:3]
        num_canales = 3

    if num_canales != 3:
        raise ValueError("La imagen tiene que tener 3 canales, pero tiene " + str(num_canales))

    return imagen


def guardar_imagen(ruta, imagen):
    # crear la carpeta si no existe
    carpeta = os.path.dirname(ruta)
    if carpeta != "":
        os.makedirs(carpeta, exist_ok=True)

    # check_contrast=False para que no salga el warning de "imagen con poco contraste"
    skimage.io.imsave(ruta, imagen, check_contrast=False)


# -----------------------------------------------------------
# convencion de indices
#
# afuera: todo parte en 1
#     k = (r - 1) * C + c
# adentro del codigo: todo parte en 0, como numpy
#     k = r * C + c
# ----------------------------------------------------------

def posicion_a_numero(fila, columna, num_columnas):
    # convencion del codigo: fila, columna y numero parten en 0
    numero = fila * num_columnas + columna
    return numero


def numero_a_posicion(numero, num_columnas):
    # la inversa de posicion_a_numero
    fila = numero // num_columnas
    columna = numero % num_columnas
    return fila, columna


def ancla_a_interno(ancla):
    # el ancla viene como en el enunciado, partiendo en 1:
    # ((r_s, c_s), (r_t, c_t))
    # aca restar 1 a todo para usarla con numpy
    posicion_origen = ancla[0]
    posicion_destino = ancla[1]

    fila_origen = posicion_origen[0] - 1
    columna_origen = posicion_origen[1] - 1
    fila_destino = posicion_destino[0] - 1
    columna_destino = posicion_destino[1] - 1

    return (fila_origen, columna_origen), (fila_destino, columna_destino)


def ancla_a_externo(ancla_interna):
    # al reves de ancla_a_interno: sumar 1 a todo para guardarla como en el enunciado
    posicion_origen = ancla_interna[0]
    posicion_destino = ancla_interna[1]

    fila_origen = posicion_origen[0] + 1
    columna_origen = posicion_origen[1] + 1
    fila_destino = posicion_destino[0] + 1
    columna_destino = posicion_destino[1] + 1

    return (fila_origen, columna_origen), (fila_destino, columna_destino)


def matriz_orden_a_externo(matriz_orden):
    # para guardar o mostrar P_hat: los numeros pasan de 0..R*C-1 a 1..R*C
    matriz_externa = np.array(matriz_orden) + 1
    return matriz_externa


def matriz_orden_a_interno(matriz_externa):
    # al reves: de 1..R*C a 0..R*C-1 (por ejemplo al leer el ground truth)
    matriz_orden = np.array(matriz_externa) - 1
    return matriz_orden



# -----------------------------
# archivo de resultados (P_hat)
# -----------------------------

def leer_metadatos_caso(ruta):
    with open(ruta, encoding="utf-8-sig") as archivo:
        caso = json.load(archivo)
    return caso["filas"], caso["columnas"], caso["ancla"]


def guardar_resultado(ruta, matriz_estimada, interleave_estimado, *, diagnosticos=None):
    # guardar lo que entrega el ensamblador, igual que el ground truth:
    # un json con la matriz partiendo en 1
    carpeta = os.path.dirname(ruta)
    if carpeta != "":
        os.makedirs(carpeta, exist_ok=True)

    matriz_externa = matriz_orden_a_externo(matriz_estimada)
    resultado = {
        "interleave_estimado": int(interleave_estimado),
        "matriz_estimada": matriz_externa.tolist(),
    }
    if diagnosticos is not None:
        resultado["diagnosticos"] = diagnosticos
    with open(ruta, "w") as archivo:
        json.dump(resultado, archivo, indent=2)


def leer_resultado(ruta):
    # leer un archivo de resultados y dejar la matriz partiendo en 0 (como en el codigo)
    with open(ruta) as archivo:
        resultado = json.load(archivo)

    matriz_estimada = matriz_orden_a_interno(resultado["matriz_estimada"])
    interleave_estimado = resultado["interleave_estimado"]
    return matriz_estimada, interleave_estimado
