"""Interfaz de escritorio para generar casos y reconstruir mosaicos entregados."""

import tkinter as tk
from pathlib import Path
from random import Random
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from mosaico import ensamblador, evaluacion, randomizador, utils, visualizacion


class VistaMosaico:
    TAMANO = (310, 350)

    def __init__(self, padre, titulo, columna):
        self.marco = ttk.LabelFrame(padre, text=titulo, padding=6)
        self.marco.grid(row=0, column=columna, padx=4, sticky="nsew")
        self.canvas = tk.Canvas(self.marco, width=self.TAMANO[0], height=self.TAMANO[1],
                                background="#17212b", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.foto = None

    def mostrar(self, imagen, filas=1, columnas=1, ancla=None):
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
        ventana.geometry("1030x615")
        ventana.minsize(1020, 590)
        ventana.columnconfigure(0, weight=1)
        self.ventana = ventana
        self.caso = None
        self.ruta_mosaico = None
        self.mosaico_cargado = None
        self.reconstruccion = None
        self.interpolada = None
        self.directorio = Path(__file__).resolve().parent
        carpeta = self.directorio / "data" / "originales"
        extensiones = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
        self.imagenes = sorted(ruta.name for ruta in carpeta.iterdir()
                               if ruta.is_file() and ruta.suffix.lower() in extensiones) if carpeta.is_dir() else []

        self.modos = ttk.Notebook(ventana)
        self.modos.grid(row=0, column=0, padx=12, pady=(12, 0), sticky="ew")
        controles = ttk.Frame(self.modos, padding=10)
        self.controles_mosaico = ttk.Frame(self.modos, padding=10)
        self.modos.add(controles, text="Generar caso")
        self.modos.add(self.controles_mosaico, text="Abrir mosaico")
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
        self.configurar_apertura(self.controles_mosaico)

        acciones = ttk.Frame(ventana, padding=(12, 8))
        acciones.grid(row=1, column=0, sticky="ew")
        self.boton_reconstruir = ttk.Button(acciones, text="Reconstruir", command=self.reconstruir,
                                            state="disabled")
        self.boton_reconstruir.grid(row=0, column=0)
        self.ver_interpolada = tk.BooleanVar(value=True)
        self.selector_vista = ttk.Checkbutton(acciones, text="Vista interpolada", variable=self.ver_interpolada,
                                              command=self.mostrar_reconstruccion, state="disabled")
        self.selector_vista.grid(row=0, column=1, padx=(14, 0))

        self.ancla_texto = tk.StringVar()
        ttk.Label(acciones, textvariable=self.ancla_texto).grid(row=0, column=2, padx=(16, 0), sticky="w")

        panel = ttk.Frame(ventana, padding=(8, 0))
        panel.grid(row=2, column=0)
        self.original = VistaMosaico(panel, "Original recortada · clic para elegir el ancla", 0)
        self.mosaico = VistaMosaico(panel, "Mosaico desordenado", 1)
        self.resultado = VistaMosaico(panel, "Reconstrucción", 2)
        self.original.canvas.bind("<Button-1>", self.elegir_ancla)

        self.estado = tk.StringVar()
        ttk.Label(ventana, padding=12, textvariable=self.estado, wraplength=980).grid(row=3, sticky="w")
        for variable in (self.imagen, self.filas, self.columnas, self.semilla):
            variable.trace_add("write", self.invalidar_caso)
        for variable in self.campos_mosaico:
            variable.trace_add("write", self.actualizar_mosaico_cargado)
        self.modos.bind("<<NotebookTabChanged>>", self.cambiar_modo)
        self.cambiar_modo()

    def configurar_apertura(self, controles):
        self.nombre_mosaico = tk.StringVar(value="Ningún mosaico cargado")
        ttk.Button(controles, text="Abrir PNG…", command=self.abrir_mosaico).grid(row=1, column=0, padx=(0, 8))
        ttk.Button(controles, text="Cargar JSON…", command=self.cargar_metadatos).grid(row=1, column=1, padx=(0, 14))
        ttk.Label(controles, textvariable=self.nombre_mosaico, width=26).grid(row=1, column=2, padx=(0, 12), sticky="w")

        etiquetas = ("Filas", "Columnas", "Fila origen", "Col. origen", "Fila destino", "Col. destino")
        self.campos_mosaico = [tk.StringVar() for _ in etiquetas]
        for columna, (etiqueta, variable) in enumerate(zip(etiquetas, self.campos_mosaico), start=3):
            ttk.Label(controles, text=etiqueta).grid(row=0, column=columna, sticky="w", padx=(0, 8))
            ttk.Entry(controles, textvariable=variable, width=7).grid(row=1, column=columna, sticky="w", padx=(0, 8))

    def modo_mosaico(self):
        return self.modos.select() == str(self.controles_mosaico)

    def cambiar_modo(self, _evento=None):
        if self.modo_mosaico():
            self.original.marco.grid_remove()
            self.actualizar_mosaico_cargado()
        else:
            self.original.marco.grid()
            if self.caso is None:
                self.invalidar_caso()
            else:
                self.mostrar_caso()
                self.boton_reconstruir.state(["!disabled"])

    def abrir_mosaico(self):
        ruta = filedialog.askopenfilename(parent=self.ventana, title="Abrir mosaico desordenado",
                                          filetypes=[("Mosaico PNG", "*.png")])
        if not ruta:
            return
        try:
            imagen = utils.leer_imagen(ruta)
        except (OSError, ValueError) as error:
            messagebox.showerror("No se pudo abrir el mosaico", str(error), parent=self.ventana)
            return
        ruta = Path(ruta)
        if self.ruta_mosaico is not None and self.ruta_mosaico != ruta:
            for campo in self.campos_mosaico:
                campo.set("")
        self.ruta_mosaico, self.mosaico_cargado = ruta, imagen
        nombre = ruta.name if len(ruta.name) <= 26 else ruta.name[:22] + "…"
        self.nombre_mosaico.set(nombre)
        self.actualizar_mosaico_cargado()

    def cargar_metadatos(self):
        opciones = {"parent": self.ventana, "title": "Cargar grilla y ancla", "filetypes": [("Metadatos JSON", "*.json")]}
        if self.ruta_mosaico is not None:
            opciones["initialdir"] = str(self.ruta_mosaico.parent)
            opciones["initialfile"] = self.ruta_mosaico.with_suffix(".json").name
        ruta = filedialog.askopenfilename(**opciones)
        if not ruta:
            return
        try:
            filas, columnas, ancla = utils.leer_metadatos_caso(ruta)
            origen, destino = ensamblador.validar_ancla(filas, columnas, ancla)
        except (OSError, KeyError, TypeError, ValueError) as error:
            messagebox.showerror("No se pudo cargar el JSON", str(error), parent=self.ventana)
            return
        for campo, valor in zip(self.campos_mosaico, (filas, columnas, *origen, *destino)):
            campo.set(str(int(valor)))

    def parametros_mosaico(self):
        try:
            filas, columnas, rs, cs, rt, ct = (int(campo.get()) for campo in self.campos_mosaico)
        except ValueError as error:
            raise ValueError("Ingresa la grilla y las cuatro coordenadas del ancla, desde 1, o carga un JSON.") from error
        ancla = ensamblador.validar_ancla(filas, columnas, ((rs, cs), (rt, ct)))
        return filas, columnas, ancla

    def actualizar_mosaico_cargado(self, *_):
        if not self.modo_mosaico():
            return
        self.limpiar_reconstruccion()
        self.ancla_texto.set("")
        self.boton_reconstruir.state(["disabled"])
        if self.mosaico_cargado is None:
            self.mosaico.limpiar()
            self.estado.set("Abre el PNG del mosaico desordenado.")
            return
        try:
            filas, columnas, ancla = self.parametros_mosaico()
        except ValueError as error:
            self.mosaico.mostrar(self.mosaico_cargado)
            self.estado.set(str(error))
            return
        origen, destino = ancla
        self.mosaico.mostrar(self.mosaico_cargado, filas, columnas, utils.ancla_a_interno(ancla)[0])
        self.ancla_texto.set(f"Ancla (fila, columna)    Mosaico {origen} → Salida {destino}")
        self.estado.set("Pulsa Reconstruir para ensamblar el mosaico con el ancla indicada.")
        self.boton_reconstruir.state(["!disabled"])

    def invalidar_caso(self, *_):
        self.caso = None
        if self.modo_mosaico():
            return
        for vista in (self.original, self.mosaico):
            vista.limpiar()
        self.limpiar_reconstruccion()
        self.ancla_texto.set("")
        self.estado.set("Genera un mosaico con la configuración seleccionada." if self.imagenes
                        else "Agrega imágenes RGB a data/originales y vuelve a abrir la interfaz.")
        self.boton_reconstruir.state(["disabled"])

    def limpiar_reconstruccion(self):
        self.reconstruccion = None
        self.interpolada = None
        self.resultado.limpiar()
        self.selector_vista.state(["disabled"])

    def mostrar_reconstruccion(self):
        if self.reconstruccion is not None:
            imagen = self.interpolada if self.ver_interpolada.get() else self.reconstruccion
            self.resultado.mostrar(imagen)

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
        self.limpiar_reconstruccion()
        origen_externo, destino_externo = utils.ancla_a_externo(self.caso["ancla"])
        self.ancla_texto.set(f"Ancla (fila, columna)    Mosaico {origen_externo} → Original {destino_externo}")
        self.estado.set("Usa el ancla resaltada o elige otra celda en la imagen original.")

    def elegir_ancla(self, evento):
        if self.modo_mosaico() or self.caso is None:
            return
        filas, columnas = self.caso["filas"], self.caso["columnas"]
        destino = self.original.celda(evento, filas, columnas)
        if destino is not None:
            pieza = int(self.caso["matriz_gt"][destino])
            self.caso["ancla"] = utils.numero_a_posicion(pieza, columnas), destino
            self.mostrar_caso()

    def reconstruir(self):
        caso = None if self.modo_mosaico() else self.caso
        try:
            if caso is None:
                filas, columnas, ancla = self.parametros_mosaico()
                mosaico = self.mosaico_cargado
                base = self.directorio / "resultados" / "mosaicos" / (self.ruta_mosaico.stem + "_reconstruido")
            else:
                filas, columnas = caso["filas"], caso["columnas"]
                ancla = utils.ancla_a_externo(caso["ancla"])
                mosaico = caso["mosaico"]
                nombre = randomizador.nombre_caso(self.imagen.get(), filas, columnas, caso["interleave"], caso["semilla"])
                nombre += f"_a{ancla[1][0]}-{ancla[1][1]}"
                base = self.directorio / "resultados" / nombre
            resultado = ensamblador.reconstruir(mosaico, filas, columnas, ancla)
            d = resultado["interleave_estimado"]
            interpolada = visualizacion.interpolar_franjas(resultado["imagen"], filas, columnas, d)
            if caso is not None:
                datos = self.directorio / "data"
                randomizador.guardar_caso(base.name, caso, self.imagen.get(), datos / "casos", datos / "gt")
            ruta_png, _ = ensamblador.guardar_reconstruccion(base, resultado)
            utils.guardar_imagen(ruta_png.with_name(ruta_png.stem + "_interpolada.png"), interpolada)
        except (OSError, ValueError) as error:
            messagebox.showerror("No se pudo reconstruir", str(error), parent=self.ventana)
            return

        self.reconstruccion = resultado["imagen"]
        self.interpolada = interpolada
        self.selector_vista.state(["!disabled"])
        self.mostrar_reconstruccion()
        resumen = f"d estimado {d}"
        if caso is not None:
            metricas = evaluacion.evaluar_caso(resultado["matriz_estimada"], caso["matriz_gt"], d, caso["interleave"])
            resumen += f"   ·   A_pos {metricas['a_pos']:.1%}   ·   A_adj {metricas['a_adj']:.1%}"
        segundos = resultado["diagnosticos"]["tiempos_segundos"]["total"]
        ruta_relativa = base.relative_to(self.directorio).as_posix()
        self.estado.set(f"{resumen}   ·   {segundos:.2f} s\nGuardado en {ruta_relativa} (dos PNG y JSON)")


if __name__ == "__main__":
    ventana = tk.Tk()
    Aplicacion(ventana)
    ventana.mainloop()
