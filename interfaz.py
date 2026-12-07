"""Interfaz de escritorio para preparar y reconstruir casos de desarrollo."""

import tkinter as tk
from pathlib import Path
from random import Random
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

from mosaico import ensamblador, evaluacion, randomizador, utils


class VistaMosaico:
    TAMANO = (310, 350)

    def __init__(self, padre, titulo, columna):
        marco = ttk.LabelFrame(padre, text=titulo, padding=6)
        marco.grid(row=0, column=columna, padx=4, sticky="nsew")
        self.canvas = tk.Canvas(marco, width=self.TAMANO[0], height=self.TAMANO[1],
                                background="#17212b", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.foto = None

    def mostrar(self, imagen, filas, columnas, ancla=None):
        # Redimensionar sólo la vista previa. El caso conserva sus píxeles originales.
        vista = Image.fromarray(imagen)
        vista.thumbnail(self.TAMANO, Image.Resampling.LANCZOS)
        ancho, alto = vista.size
        self.foto = ImageTk.PhotoImage(vista)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.foto, anchor="nw")
        for fila in range(1, filas):
            y = fila * alto / filas
            self.canvas.create_line(0, y, ancho, y, fill="#cbd5e1", dash=(2, 4))
        for columna in range(1, columnas):
            x = columna * ancho / columnas
            self.canvas.create_line(x, 0, x, alto, fill="#cbd5e1", dash=(2, 4))
        if ancla is not None:
            fila, columna = ancla
            self.canvas.create_rectangle(columna * ancho / columnas, fila * alto / filas,
                                         (columna + 1) * ancho / columnas, (fila + 1) * alto / filas,
                                         outline="#ffd166", width=3)

    def celda(self, evento, filas, columnas):
        if self.foto is None:
            return None
        ancho, alto = self.foto.width(), self.foto.height()
        if 0 <= evento.x < ancho and 0 <= evento.y < alto:
            return evento.y * filas // alto, evento.x * columnas // ancho
        return None

    def limpiar(self):
        self.canvas.delete("all")
        self.foto = None


class Aplicacion:
    def __init__(self, ventana):
        ventana.title("Reconstrucción de mosaicos · IEE2714")
        ventana.geometry("1030x550")
        ventana.minsize(1020, 530)
        ventana.columnconfigure(0, weight=1)
        self.ventana = ventana
        self.caso = None
        self.directorio = Path(__file__).resolve().parent
        carpeta = self.directorio / "data" / "originales"
        extensiones = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
        self.imagenes = sorted(ruta.name for ruta in carpeta.iterdir()
                               if ruta.is_file() and ruta.suffix.lower() in extensiones) if carpeta.is_dir() else []

        controles = ttk.Frame(ventana, padding=12)
        controles.grid(row=0, column=0, sticky="ew")
        self.imagen = tk.StringVar(value=self.imagenes[0] if self.imagenes else "")
        self.filas = tk.StringVar(value="6")
        self.columnas = tk.StringVar(value="6")
        self.semilla = tk.StringVar(value="7")
        ttk.Label(controles, text="Imagen original").grid(row=0, column=0, sticky="w")
        ttk.Combobox(controles, textvariable=self.imagen, values=self.imagenes,
                     state="readonly", width=26).grid(row=1, column=0, padx=(0, 10), sticky="w")
        for columna, (etiqueta, variable, valores) in enumerate([
            ("Filas", self.filas, tuple(range(4, 10))),
            ("Columnas", self.columnas, tuple(range(4, 10))),
        ], start=1):
            ttk.Label(controles, text=etiqueta).grid(row=0, column=columna, sticky="w")
            ttk.Combobox(controles, textvariable=variable, values=valores, state="readonly",
                         width=5).grid(row=1, column=columna, sticky="w", padx=(0, 10))
        ttk.Label(controles, text="Semilla").grid(row=0, column=3, sticky="w")
        ttk.Entry(controles, textvariable=self.semilla, width=9).grid(row=1, column=3, padx=(0, 10))
        ttk.Button(controles, text="Randomizar", command=self.randomizar,
                   state="normal" if self.imagenes else "disabled").grid(row=1, column=4, padx=(0, 8))
        self.boton_reconstruir = ttk.Button(controles, text="Reconstruir", command=self.reconstruir,
                                            state="disabled")
        self.boton_reconstruir.grid(row=1, column=5)

        panel = ttk.Frame(ventana, padding=(8, 0))
        panel.grid(row=2, column=0, sticky="nsew")
        self.original = VistaMosaico(panel, "Original recortada · clic para elegir el ancla", 0)
        self.mosaico = VistaMosaico(panel, "Mosaico desordenado", 1)
        self.resultado = VistaMosaico(panel, "Reconstrucción", 2)
        self.original.canvas.bind("<Button-1>", self.elegir_ancla)

        self.ancla_texto = tk.StringVar()
        self.estado = tk.StringVar(value="Genera un mosaico para comenzar." if self.imagenes
                                   else "Agrega imágenes RGB a data/originales y vuelve a abrir la interfaz.")
        ttk.Label(ventana, padding=(12, 0, 12, 8), textvariable=self.ancla_texto).grid(row=1, sticky="w")
        ttk.Label(ventana, padding=12, textvariable=self.estado, wraplength=630).grid(row=3, sticky="w")
        for variable in (self.imagen, self.filas, self.columnas, self.semilla):
            variable.trace_add("write", self.invalidar_caso)

    def invalidar_caso(self, *_):
        self.caso = None
        for vista in (self.original, self.mosaico, self.resultado):
            vista.limpiar()
        self.ancla_texto.set("")
        self.estado.set("Genera un mosaico con la configuración seleccionada.")
        self.boton_reconstruir.state(["disabled"])

    def randomizar(self):
        try:
            ruta = self.directorio / "data" / "originales" / self.imagen.get()
            imagen = utils.leer_imagen(ruta)
            filas, columnas, semilla = int(self.filas.get()), int(self.columnas.get()), int(self.semilla.get())
            alto, ancho = imagen.shape[:2]
            separaciones = randomizador.interleaves_para_celda(alto // filas, ancho // columnas)
            if not separaciones:
                raise ValueError("Con esta grilla no se pueden generar parches de 64 a 512 píxeles por lado.")
            separacion = Random(semilla).choice(separaciones)
            self.caso = randomizador.generar_caso(imagen, filas, columnas, separacion, semilla)
        except (OSError, ValueError) as error:
            messagebox.showerror("No se pudo randomizar", str(error), parent=self.ventana)
            return
        self.mostrar_caso()
        self.boton_reconstruir.state(["!disabled"])

    def mostrar_caso(self):
        filas, columnas = self.caso["filas"], self.caso["columnas"]
        origen, destino = self.caso["ancla"]
        self.original.mostrar(self.caso["imagen_recortada"], filas, columnas, destino)
        self.mosaico.mostrar(self.caso["mosaico"], filas, columnas, origen)
        self.resultado.limpiar()
        origen_externo, destino_externo = utils.ancla_a_externo(self.caso["ancla"])
        self.ancla_texto.set(f"Ancla (fila, columna)    Mosaico {origen_externo} → Original {destino_externo}")
        self.estado.set("Usa el ancla resaltada o elige otra celda en la imagen original.")

    def elegir_ancla(self, evento):
        if self.caso is None:
            return
        filas, columnas = self.caso["filas"], self.caso["columnas"]
        destino = self.original.celda(evento, filas, columnas)
        if destino is not None:
            pieza = int(self.caso["matriz_gt"][destino])
            self.caso["ancla"] = utils.numero_a_posicion(pieza, columnas), destino
            self.mostrar_caso()

    def reconstruir(self):
        caso = self.caso
        filas, columnas = caso["filas"], caso["columnas"]
        ancla = utils.ancla_a_externo(caso["ancla"])
        nombre = randomizador.nombre_caso(self.imagen.get(), filas, columnas, caso["interleave"], caso["semilla"])
        nombre += f"_a{ancla[1][0]}-{ancla[1][1]}"
        try:
            resultado = ensamblador.reconstruir(caso["mosaico"], filas, columnas, ancla)
            datos = self.directorio / "data"
            randomizador.guardar_caso(nombre, caso, self.imagen.get(), datos / "casos", datos / "gt")
            _, ruta_json = ensamblador.guardar_reconstruccion(self.directorio / "resultados" / nombre, resultado)
        except (OSError, ValueError) as error:
            messagebox.showerror("No se pudo reconstruir", str(error), parent=self.ventana)
            return

        self.resultado.mostrar(resultado["imagen"], filas, columnas, caso["ancla"][1])
        d = resultado["interleave_estimado"]
        metricas = evaluacion.evaluar_caso(resultado["matriz_estimada"], caso["matriz_gt"], d, caso["interleave"])
        segundos = resultado["diagnosticos"]["tiempos_segundos"]["total"]
        self.estado.set(f"d estimado {d}   ·   A_pos {metricas['a_pos']:.1%}   ·   A_adj {metricas['a_adj']:.1%}"
                        f"   ·   {segundos:.2f} s\nGuardado en resultados/{ruta_json.stem} (.png y .json)")


if __name__ == "__main__":
    ventana = tk.Tk()
    Aplicacion(ventana)
    ventana.mainloop()
