"""
Cambiador de estilo
-------------------
Prepara fotografías y un mensaje para editar imágenes manualmente en Gemini o ChatGPT.

Requisitos: Python 3.10+ y Pillow -> pip install Pillow
Ejecutar: python app.py
"""

import json
import os
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk, colorchooser

from PIL import Image, ImageGrab, ImageTk, ImageOps
from accesorios import (available_accessory_kinds, can_add_accessory, available_piercing_areas, available_piercing_sides, PIERCING_SIDE_AREAS, accessory_prompt_en, accessory_prompt_es)
from paquetes import split_reference_order

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    DND_FILES = None
    TkinterDnD = None

BaseTk = TkinterDnD.Tk if TkinterDnD is not None else tk.Tk



CONFIG_FILE = Path.home() / ".transformador_chroma.json"

APP_VERSION = "1.06a-Vic"

SLOTS = [
    ("base", "1. Foto base (mono o normal)"),
    ("peinado", "2. Peinado"),
    ("unas", "3. Uñas"),
    ("ropa", "4. Ropa general"),
    ("parte_arriba", "5. Parte de arriba"),
    ("parte_abajo", "6. Parte de abajo"),
    ("fondo", "7. Fondo"),
    ("pose", "8. Pose"),
    ("calzado", "9. Calzado"),
    ("maquillaje", "10. Maquillaje"),
]

NAMES = {
    "base": "mono.jpg — foto BASE original",
    "ropa": "ropa.jpg — referencia de vestuario general",
    "parte_arriba": "parte_arriba.jpg — referencia de prenda de arriba",
    "parte_abajo": "parte_abajo.jpg — referencia de prenda de abajo",
    "peinado": "peinado.jpg — referencia de peinado",
    "unas": "uñas.jpg — referencia de uñas",
    "fondo": "fondo.jpg — referencia de fondo",
    "pose": "pose.jpg — referencia de pose corporal",
    "calzado": "calzado.jpg — referencia de calzado",
    "maquillaje": "maquillaje.jpg — referencia de maquillaje",
}

FILE_NAMES = {
    "base": "mono.jpg",
    "ropa": "ropa.jpg",
    "parte_arriba": "parte_arriba.jpg",
    "parte_abajo": "parte_abajo.jpg",
    "peinado": "peinado.jpg",
    "unas": "uñas.jpg",
    "fondo": "fondo.jpg",
    "pose": "pose.jpg",
    "calzado": "calzado.jpg",
    "maquillaje": "maquillaje.jpg",
}

CHEST_OPTIONS = ["Sin cambios", "Pequeño", "Mediano", "Grande"]
FIGURE_OPTIONS = [
    "Sin cambios", "Cintura más marcada", "Caderas más anchas", "Reloj de arena",
]
CHECK_OPTIONS = [
    ("sin_bulto", "Silueta lisa en la entrepierna (sin bulto)"),
    ("sin_vello", "Sin vello en brazos y piernas"),
    ("sin_vello_facial", "Sin barba (afeitado)"),
    ("piel_suave", "Piel suave y uniforme"),
    ("maquillaje_natural", "Maquillaje natural femenino"),
    ("hombros", "Hombros más estrechos"),
]

AUTO = "Automático"
HEIGHT_OPTIONS = ["Sin cambios", "Más alto/a", "Más bajo/a"]
BUILD_OPTIONS = ["Sin cambios", "Más delgado/a", "Más corpulento/a", "Más musculoso/a"]
INTENSITY_OPTIONS = ["Sutil", "Moderada", "Marcada"]
HAIR_COLORS = [AUTO, "Negro", "Castaño oscuro", "Castaño claro", "Rubio", "Rubio platino",
               "Pelirrojo", "Gris/plateado", "Fantasía", "Personalizado"]
BANGS_OPTIONS = [AUTO, "Sin flequillo", "Flequillo recto", "Flequillo cortina", "Flequillo lateral",
                 "Flequillo corto", "Flequillo desfilado"]
HAIRSTYLE_OPTIONS = [AUTO, "Suelto", "Coleta alta", "Coleta baja", "Moño alto", "Moño bajo", "Trenza",
                     "Semirrecogido", "Con ondas", "Liso", "Rizado"]
HAIR_LENGTH_OPTIONS = [AUTO, "Muy corto", "Corto", "Media melena", "Por los hombros", "Largo", "Muy largo"]
SKIN_OPTIONS = ["Foto base", "Más claro", "Más oscuro", "Personalizado", "Otra foto"]
NAIL_LENGTH_OPTIONS = [AUTO, "Muy cortas", "Cortas", "Medias", "Largas", "Muy largas"]
NAIL_SHAPE_OPTIONS = [AUTO, "Cuadradas", "Cuadradas redondeadas", "Redondas", "Ovaladas", "Almendra",
                      "Estilete", "Bailarina (coffin)"]
NAIL_FINISH_OPTIONS = [AUTO, "Brillo", "Mate", "Efecto gel", "Glitter", "Cromado / espejo", "Francesa",
                       "Perlado", "Degradado"]
# El tipo se pregunta al cargar la foto del hueco «Ropa», no en un selector permanente.
CLOTHING_TYPES = ["Otros", "Vestido", "Conjunto", "Bikini", "Bañador", "Falda y top",
                  "Pantalón y top", "Conjunto deportivo", "Mono"]
UPPER_CLOTHING_TYPES = ["Camiseta", "Top", "Blusa", "Camisa", "Jersey", "Sudadera",
                        "Chaqueta", "Abrigo", "Chaleco", "Body", "Sujetador", "Otra"]
LOWER_CLOTHING_TYPES = ["Pantalón", "Vaqueros", "Shorts", "Bermudas", "Falda",
                        "Leggings", "Mallas", "Pantalón corto", "Otra"]
GARMENT_LENGTH_OPTIONS = [AUTO, "Corto", "Por encima de la rodilla", "Midi", "Largo"]
SLEEVE_OPTIONS = [AUTO, "Sin mangas", "Tirantes", "Mangas cortas", "Tres cuartos", "Mangas largas"]
OUTPUT_FORMATS = ["JPEG, calidad máxima", "PNG (sin pérdida)"]
PROMPT_STYLES = ["Breve (recomendado)", "Detallado"]

# Traducciones para el mensaje breve (en inglés, como la versión que mejor funcionó).
CLOTHING_EN = {"Otros": "an appropriate outfit", "Vestido": "a dress", "Conjunto": "a coordinated outfit/set",
               "Bikini": "a bikini", "Bañador": "a one-piece swimsuit", "Falda y top": "a skirt and top",
               "Pantalón y top": "trousers and a top", "Conjunto deportivo": "a sportswear set",
               "Mono": "a one-piece jumpsuit"}
GARMENT_LENGTH_EN = {"Corto": "short", "Por encima de la rodilla": "above the knee", "Midi": "midi", "Largo": "long"}
SLEEVE_EN = {"Sin mangas": "sleeveless", "Tirantes": "thin straps", "Mangas cortas": "short sleeves",
             "Tres cuartos": "three-quarter sleeves", "Mangas largas": "long sleeves"}
HAIR_COLOR_EN = {"Negro": "black", "Castaño oscuro": "dark brown", "Castaño claro": "light brown",
                 "Rubio": "blonde", "Rubio platino": "platinum blonde", "Pelirrojo": "red",
                 "Gris/plateado": "gray / silver", "Fantasía": "a fantasy color"}
BANGS_EN = {"Sin flequillo": "no bangs", "Flequillo recto": "straight bangs", "Flequillo cortina": "curtain bangs",
            "Flequillo lateral": "side-swept bangs", "Flequillo corto": "short bangs",
            "Flequillo desfilado": "layered bangs"}
HAIRSTYLE_EN = {"Suelto": "worn down", "Coleta alta": "high ponytail", "Coleta baja": "low ponytail",
                "Moño alto": "high bun", "Moño bajo": "low bun", "Trenza": "braid", "Semirrecogido": "half-up",
                "Con ondas": "waves", "Liso": "straight", "Rizado": "curly"}
HAIR_LENGTH_EN = {"Muy corto": "very short", "Corto": "short", "Media melena": "medium length",
                  "Por los hombros": "shoulder-length", "Largo": "long", "Muy largo": "very long"}
NAIL_LENGTH_EN = {"Muy cortas": "very short", "Cortas": "short", "Medias": "medium", "Largas": "long",
                  "Muy largas": "very long"}
NAIL_SHAPE_EN = {"Cuadradas": "square", "Cuadradas redondeadas": "squoval", "Redondas": "round", "Ovaladas": "oval",
                 "Almendra": "almond", "Estilete": "stiletto", "Bailarina (coffin)": "coffin"}
NAIL_FINISH_EN = {"Brillo": "glossy", "Mate": "matte", "Efecto gel": "gel", "Glitter": "glitter",
                  "Cromado / espejo": "chrome / mirror", "Francesa": "French", "Perlado": "pearlescent",
                  "Degradado": "ombré"}
FORMATS = {
    "JPEG": (".jpg", "JPEG"),
    "PNG": (".png", "PNG"),
    "WEBP": (".webp", "WEBP"),
}


# ----------------------------------------------------------------------
# CARPETAS
# ----------------------------------------------------------------------

def app_folder():
    """Carpeta del EXE o, si se ejecuta desde Python, carpeta de app.py."""
    import sys
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def create_model_package():
    """Crea Modelos/fecha_hora junto al programa, sin sobrescribir paquetes."""
    models_dir = app_folder() / "Modelos"
    models_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    package_dir = models_dir / stamp
    counter = 2
    while package_dir.exists():
        package_dir = models_dir / f"{stamp}_{counter}"
        counter += 1
    package_dir.mkdir(parents=True, exist_ok=False)
    return package_dir


def load_config():
    """Recupera solo los ajustes visuales; ignora cualquier antigua clave/API."""
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        clean = {"ajustes": data.get("ajustes", {})}
        # Migra el archivo antiguo y elimina del disco claves y modelos guardados.
        CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
        return clean
    except Exception:
        return {"ajustes": {}}


def save_config(cfg):
    """Guarda exclusivamente preferencias de la interfaz, nunca credenciales."""
    try:
        CONFIG_FILE.write_text(
            json.dumps({"ajustes": cfg.get("ajustes", {})}, ensure_ascii=False),
            encoding="utf-8",
        )
    except Exception:
        pass



# ----------------------------------------------------------------------
# VISTAS DE IMAGEN
# ----------------------------------------------------------------------

class ImageView(tk.Canvas):
    """Muestra una imagen ajustada al espacio disponible y se reescala sola."""

    def __init__(self, master, placeholder="(sin imagen)", upscale=False, on_click=None):
        super().__init__(master, width=50, height=50, bg="#e4e4e4", highlightthickness=0)
        self.placeholder = placeholder
        self.upscale = upscale
        self.image = None
        self._tk = None
        self._job = None
        self.bind("<Configure>", self._schedule)
        if on_click:
            self.bind("<Button-1>", lambda _e: on_click())
            self.configure(cursor="hand2")

    def set_image(self, img):
        self.image = img
        self._draw()

    def _schedule(self, _event=None):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(40, self._draw)

    def _draw(self):
        self._job = None
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 10 or h < 10:
            return
        if self.image is None:
            self.create_text(w / 2, h / 2, text=self.placeholder, fill="#666",
                             width=max(w - 12, 20), justify="center")
            return
        iw, ih = self.image.size
        scale = min(w / iw, h / ih)
        if not self.upscale:
            scale = min(scale, 1.0)
        size = (max(1, int(iw * scale)), max(1, int(ih * scale)))
        self._tk = ImageTk.PhotoImage(self.image.resize(size, Image.LANCZOS))
        self.create_image(w / 2, h / 2, image=self._tk)


class ZoomImageView(tk.Canvas):
    """Visor ampliable: rueda para zoom y arrastre para desplazarse."""
    def __init__(self, master, image):
        super().__init__(master, background="#202020", highlightthickness=0)
        self.original = image.copy()
        self.scale = 1.0
        self.photo = None
        self.item = None
        self.bind("<Configure>", self._fit_once)
        self.bind("<MouseWheel>", self._zoom)
        self.bind("<ButtonPress-1>", self._pan_start)
        self.bind("<B1-Motion>", self._pan_move)
        self._fitted = False
        self._draw()

    def _fit_once(self, _event=None):
        if self._fitted or self.winfo_width() < 20 or self.winfo_height() < 20:
            return
        self._fitted = True
        self.scale = min(self.winfo_width() / self.original.width,
                         self.winfo_height() / self.original.height, 1.0)
        self._draw()

    def _draw(self):
        self.delete("all")
        w = max(1, int(self.original.width * self.scale))
        h = max(1, int(self.original.height * self.scale))
        resized = self.original.resize((w, h), Image.LANCZOS)
        self.photo = ImageTk.PhotoImage(resized)
        self.item = self.create_image(0, 0, anchor="nw", image=self.photo)
        self.configure(scrollregion=(0, 0, w, h))

    def _zoom(self, event):
        factor = 1.15 if event.delta > 0 else 1 / 1.15
        new_scale = max(0.1, min(6.0, self.scale * factor))
        if new_scale != self.scale:
            self.scale = new_scale
            self._draw()

    def _pan_start(self, event):
        self.scan_mark(event.x, event.y)

    def _pan_move(self, event):
        self.scan_dragto(event.x, event.y, gain=1)


class HairCropDialog:
    """Permite seleccionar y ampliar la zona de cabello antes de usar la referencia."""
    def __init__(self, parent, image, slot_label="referencia"):
        self.image = image.copy()
        self.result = None
        self.scale = min(850 / image.width, 570 / image.height, 1.0)
        self.start = None
        self.rect = None
        self.photo = None
        self.win = tk.Toplevel(parent)
        self.win.title(f"Seleccionar zona de {slot_label}")
        self.win.geometry("1000x760")
        self.win.minsize(600, 450)
        self.win.transient(parent)
        self.win.grab_set()
        ttk.Label(self.win, text="Amplía con +/− y arrastra para marcar la zona exacta que quieres que la IA observe.").pack(pady=(10, 5))
        tools = ttk.Frame(self.win)
        tools.pack(fill="x", padx=10)
        ttk.Button(tools, text="−", width=4, command=lambda: self.zoom(0.8)).pack(side="left")
        ttk.Button(tools, text="+", width=4, command=lambda: self.zoom(1.25)).pack(side="left", padx=4)
        ttk.Button(tools, text="Ajustar", command=self.fit).pack(side="left", padx=4)
        # Acción principal también arriba, siempre a la vista incluso en pantallas bajas.
        ttk.Button(tools, text="ACEPTAR SELECCIÓN", command=self.accept).pack(side="right", padx=6)
        # Los botones se fijan abajo antes de crear el área expansible,
        # para que nunca queden fuera de la ventana.
        buttons = ttk.Frame(self.win)
        buttons.pack(side="bottom", fill="x", pady=(4, 12))
        ttk.Button(buttons, text="Cancelar", command=self.win.destroy).pack(side="left", padx=5)
        ttk.Button(buttons, text="Usar selección", command=self.accept).pack(side="left", padx=5)
        area = ttk.Frame(self.win)
        area.pack(fill="both", expand=True, padx=10, pady=8)
        self.canvas = tk.Canvas(area, bg="#202020", highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        xs = ttk.Scrollbar(area, orient="horizontal", command=self.canvas.xview)
        ys = ttk.Scrollbar(area, orient="vertical", command=self.canvas.yview)
        xs.grid(row=1, column=0, sticky="ew")
        ys.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        area.rowconfigure(0, weight=1); area.columnconfigure(0, weight=1)
        self.canvas.bind("<ButtonPress-1>", self.begin)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.finish)
        self.draw()
        self.win.bind("<Escape>", lambda _e: self.win.destroy())
        parent.wait_window(self.win)

    def draw(self):
        w = max(1, int(self.image.width * self.scale))
        h = max(1, int(self.image.height * self.scale))
        self.photo = ImageTk.PhotoImage(self.image.resize((w, h), Image.LANCZOS))
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo, tags="photo")
        self.canvas.configure(scrollregion=(0, 0, w, h))
        self.rect = None

    def fit(self):
        self.scale = min(850 / self.image.width, 570 / self.image.height, 1.0)
        self.draw()

    def zoom(self, factor):
        self.scale = max(0.1, min(5.0, self.scale * factor))
        self.draw()

    def begin(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        self.start = (x, y)
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(x, y, x, y, outline="#00ff66", width=3)

    def drag(self, event):
        if self.start and self.rect:
            x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
            self.canvas.coords(self.rect, self.start[0], self.start[1], x, y)

    def finish(self, _event):
        pass

    def accept(self):
        if not self.rect:
            messagebox.showinfo("Selecciona el cabello", "Arrastra sobre la imagen para marcar la zona que quieres recortar.", parent=self.win)
            return
        x1, y1, x2, y2 = self.canvas.coords(self.rect)
        left, right = sorted((int(x1 / self.scale), int(x2 / self.scale)))
        top, bottom = sorted((int(y1 / self.scale), int(y2 / self.scale)))
        left, top = max(0, left), max(0, top)
        right, bottom = min(self.image.width, right), min(self.image.height, bottom)
        if right - left < 10 or bottom - top < 10:
            messagebox.showinfo("Recorte demasiado pequeño", "Selecciona una zona un poco más grande.", parent=self.win)
            return
        self.result = self.image.crop((left, top, right, bottom))
        self.win.destroy()


class ImageSlot(ttk.LabelFrame):
    def __init__(self, master, title, app):
        super().__init__(master, text=title, padding=6)
        self.app = app
        self.image = None
        self.base_title = title
        self.source_path = None
        self.view = ImageView(
            self,
            placeholder="Haz clic para elegir una foto\n(o pasa el ratón y Ctrl+V)",
            upscale=True, on_click=self.preview_or_choose,
        )
        self.view.grid(row=0, column=0, columnspan=4, sticky="nsew")
        self.enabled = True
        self.buttons = [
            ttk.Button(self, text="Ver", command=self.preview),
            ttk.Button(self, text="Elegir", command=self.choose),
            ttk.Button(self, text="Pegar", command=self.paste),
            ttk.Button(self, text="Quitar", command=self.clear),
        ]
        for col, button in enumerate(self.buttons):
            button.grid(row=1, column=col, pady=(5, 0), sticky="ew")
        self.rowconfigure(0, weight=1, minsize=125)
        self.columnconfigure((0, 1, 2, 3), weight=1, uniform="slotbuttons")
        for widget in (self, self.view):
            widget.bind("<Enter>", lambda _e: setattr(self.app, "active_slot", self))
        if DND_FILES is not None:
            self.view.drop_target_register(DND_FILES)
            self.view.dnd_bind("<<Drop>>", self._drop_file)

    def set_image(self, img, source_path=None):
        self.image = img
        self.source_path = str(source_path) if source_path else None
        self.view.set_image(img)
        if img is None:
            self.configure(text=self.base_title)
        else:
            source = Path(self.source_path).name if self.source_path else "imagen pegada"
            self.configure(text=f"{self.base_title} · {img.width}×{img.height} · {source[:22]}")

    def set_enabled(self, enabled):
        self.enabled = bool(enabled)
        state = "normal" if self.enabled else "disabled"
        for button in self.buttons:
            button.configure(state=state)
        self.view.configure(
            bg="#e4e4e4" if self.enabled else "#d5d5d5",
            cursor="hand2" if self.enabled else "arrow"
        )
        self.view.placeholder = (
            "Haz clic para elegir una foto\n(o pasa el ratón y Ctrl+V)"
            if self.enabled else "No disponible en este modo"
        )
        self.view._draw()

    def _drop_file(self, event):
        try:
            paths = self.app.tk.splitlist(event.data)
            if paths:
                if self is self.app.slots.get("base") and not self._ask_base_type():
                    return "break"
                self._load_path(paths[0])
        except Exception as e:
            messagebox.showerror("No se pudo cargar el archivo", str(e), parent=self.app)
        return "break"

    def preview_or_choose(self):
        if not self.enabled:
            return
        if self.image is None:
            self.choose()
        else:
            self.preview()

    def preview(self):
        if not self.enabled:
            return
        if self.image is None:
            self.choose()
            return
        win = tk.Toplevel(self)
        win.title(f"Vista ampliada — {self.cget('text')}")
        win.geometry("1050x820")
        win.minsize(520, 420)
        win.transient(self.winfo_toplevel())
        win.columnconfigure(0, weight=1)
        win.rowconfigure(0, weight=1)
        viewer = ZoomImageView(win, self.image)
        viewer.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        xbar = ttk.Scrollbar(win, orient="horizontal", command=viewer.xview)
        ybar = ttk.Scrollbar(win, orient="vertical", command=viewer.yview)
        xbar.grid(row=1, column=0, sticky="ew", padx=10)
        ybar.grid(row=0, column=1, sticky="ns", pady=10)
        viewer.configure(xscrollcommand=xbar.set, yscrollcommand=ybar.set)
        ttk.Label(win, text=f"{self.image.width} × {self.image.height} píxeles",
                  anchor="center").grid(row=2, column=0, sticky="ew", padx=10, pady=(4, 6))
        ttk.Button(win, text="Cerrar", command=win.destroy).grid(row=3, column=0, pady=(0, 10))
        win.bind("<Escape>", lambda _e: win.destroy())

    def _ask_base_type(self):
        if self is not self.app.slots.get("base"):
            return True
        answer = messagebox.askyesnocancel(
            "Tipo de fotografía",
            "¿La foto base muestra a una persona con mono chroma?\n\nSí = mono chroma\nNo = elegir tipo de foto",
            parent=self.app,
        )
        if answer is None:
            return False
        if answer:
            self.app.base_is_normal = False
            self.app.base_description = ""
            self.app.update_photo_mode_ui()
            return True

        mode = self.app.choose_normal_photo_mode()
        if mode is None:
            return False
        self.app.base_is_normal = True
        self.app.base_description = mode.lower()
        if mode == "Con ropa":
            # Con ropa conserva los selectores y la categoría de vestuario actuales.
            pass
        # Aplicar el modo inmediatamente, sin esperar a que se cargue la foto base.
        self.app.update_photo_mode_ui()
        return True

    def choose(self):
        if not self.enabled:
            return
        if not self._ask_base_type():
            return
        path = filedialog.askopenfilename(
            title="Elegir imagen",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
        )
        if path:
            self._load_path(path)

    def _load_path(self, path):
        try:
            if self is self.app.slots.get("ropa"):
                clothing_type = self.app.ask_clothing_reference_type()
                if clothing_type is None:
                    return
                self.app.clothing_var.set(clothing_type)
            elif self is self.app.slots.get("parte_arriba"):
                garment_type = self.app.ask_clothing_part_type("parte_arriba")
                if garment_type is None:
                    return
                self.app.upper_clothing_var.set(garment_type)
            elif self is self.app.slots.get("parte_abajo"):
                garment_type = self.app.ask_clothing_part_type("parte_abajo")
                if garment_type is None:
                    return
                self.app.lower_clothing_var.set(garment_type)
            img = ImageOps.exif_transpose(Image.open(path))
            img.load()
            img = img.convert("RGB")
            if self is not self.app.slots.get("base"):
                crop = HairCropDialog(self.winfo_toplevel(), img, self.base_title).result
                if crop is None:
                    return
                img = crop
            self.set_image(img, source_path=path)
            if self is self.app.slots.get("base"):
                self.app.update_photo_mode_ui()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la imagen:\n{e}")

    def paste(self):
        if not self.enabled:
            return
        if not self._ask_base_type():
            return
        try:
            data = ImageGrab.grabclipboard()
        except Exception:
            data = None
        if isinstance(data, Image.Image):
            if self is self.app.slots.get("ropa"):
                clothing_type = self.app.ask_clothing_reference_type()
                if clothing_type is None:
                    return
                self.app.clothing_var.set(clothing_type)
            elif self is self.app.slots.get("parte_arriba"):
                garment_type = self.app.ask_clothing_part_type("parte_arriba")
                if garment_type is None:
                    return
                self.app.upper_clothing_var.set(garment_type)
            elif self is self.app.slots.get("parte_abajo"):
                garment_type = self.app.ask_clothing_part_type("parte_abajo")
                if garment_type is None:
                    return
                self.app.lower_clothing_var.set(garment_type)
            img = data.convert("RGB")
            if self is not self.app.slots.get("base"):
                crop = HairCropDialog(self.winfo_toplevel(), img, self.base_title).result
                if crop is None:
                    return
                img = crop
            self.set_image(img)
            if self is self.app.slots.get("base"):
                self.app.update_photo_mode_ui()
        elif isinstance(data, list) and data:
            self._load_path(data[0])
        else:
            messagebox.showinfo(
                "Portapapeles vacío",
                "Primero copia una imagen (por ejemplo, clic derecho → «Copiar imagen» "
                "en el navegador o Ctrl+C sobre un archivo) y vuelve a pulsar «Pegar».",
            )

    def clear(self):
        if not self.enabled:
            return
        self.set_image(None)
        if self is self.app.slots.get("ropa"):
            self.app.clothing_var.set("Otros")
        if self is self.app.slots.get("base"):
            self.app.base_is_normal = False
            self.app.base_description = ""
            self.app.update_photo_mode_ui()


# ----------------------------------------------------------------------
# APLICACIÓN
# ----------------------------------------------------------------------

class App(BaseTk):
    def __init__(self):
        super().__init__()
        self.title("Cambiador 1.06a-Vic")
        # Generar el icono actualizado al ejecutar desde el código fuente.
        import sys
        if not getattr(sys, "frozen", False):
            try:
                from generar_icono import crear_icono
                crear_icono(app_folder() / "icono.ico")
            except Exception:
                pass
        # En el EXE, priorizar el recurso incluido en el paquete.
        _icon_dirs = [Path(getattr(sys, "_MEIPASS", app_folder())), app_folder()]
        for _name in ("icono.ico", "icon.ico"):
            _ico = next((folder / _name for folder in _icon_dirs if (folder / _name).exists()), None)
            if _ico is not None:
                try:
                    self.iconbitmap(str(_ico))
                except tk.TclError:
                    pass
                break
        self.geometry("1450x960")
        self.minsize(1100, 720)
        # Abrir la ventana principal maximizada desde el primer inicio.
        try:
            self.state("zoomed")
        except tk.TclError:
            pass
        self.cfg = load_config()
        self.active_slot = None
        self.base_is_normal = False
        self.base_description = ""
        self.last_package_dir = None
        self.last_package_file = app_folder() / ".ultima_carpeta_cambiador.txt"
        try:
            saved_last = self.last_package_file.read_text(encoding="utf-8").strip()
            if saved_last and Path(saved_last).is_dir():
                self.last_package_dir = saved_last
        except Exception:
            pass
        self._undo_snapshot = None

        style = ttk.Style(self)
        style.configure("Big.TButton", font=("Segoe UI", 12, "bold"), padding=(20, 10))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Barra superior: acción manual principal y accesos a las IA.
        top = ttk.Frame(self, padding=10)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        title = ttk.Label(top, text="Cambiador", font=("Segoe UI", 16, "bold"))
        title.grid(row=0, column=0, sticky="w", pady=(0, 8))
        bar = ttk.Frame(top)
        bar.grid(row=1, column=0, sticky="ew")
        self.btn = ttk.Button(
            bar, text="📋 Copiar contenido de carpeta", style="Big.TButton",
            command=self.copy_instructions,
        )
        self.btn.pack(side="left", padx=(0, 10))
        ttk.Button(bar, text="🌐 Abrir Gemini",
                   command=lambda: __import__("webbrowser").open_new_tab("https://gemini.google.com/")).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="🤖 Abrir ChatGPT",
                   command=lambda: __import__("webbrowser").open_new_tab("https://chatgpt.com/")).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="👁 Vista previa", command=self.preview_prompt).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="🗑 Limpiar todo", command=self.clear_all).pack(side="left")

        # Zona de trabajo: cuatro columnas a todo el ancho, con barra de desplazamiento
        # por si la pantalla es pequeña (así nunca se corta nada por abajo).
        body = ttk.Frame(self, padding=(8, 0, 8, 8))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)
        canvas = tk.Canvas(body, highlightthickness=0, borderwidth=0)
        vsb = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        self.main_canvas = canvas
        left = ttk.Frame(canvas)
        self.left_frame = left
        win_id = canvas.create_window((0, 0), window=left, anchor="nw")

        def _sync_canvas(_event=None):
            # El contenido ocupa todo el ancho y, si sobra alto, también todo el alto.
            height = max(canvas.winfo_height(), left.winfo_reqheight())
            canvas.itemconfigure(win_id, width=canvas.winfo_width(), height=height)
            canvas.configure(scrollregion=(0, 0, canvas.winfo_width(), height))

        canvas.bind("<Configure>", _sync_canvas)
        left.bind("<Configure>", _sync_canvas)
        # La rueda del ratón desplaza la página (y no cambia por error los desplegables).
        self.unbind_class("TCombobox", "<MouseWheel>")
        self.bind_all("<MouseWheel>", self._on_mousewheel)

        left.columnconfigure((0, 1, 2, 3), weight=1, uniform="cols")
        left.rowconfigure((0, 1, 2), weight=1, uniform="slotrows", minsize=190)
        self.slots = {}
        for i, (key, slot_title) in enumerate(SLOTS):
            slot = ImageSlot(left, slot_title, self)
            slot.grid(row=i // 4, column=i % 4, padx=6, pady=6, sticky="nsew")
            self.slots[key] = slot
        self.slot_original_positions = {key: (i // 4, i % 4) for i, (key, _title) in enumerate(SLOTS)}

        saved = self.cfg.get("ajustes", {})

        def sv(key, default):
            return tk.StringVar(value=saved.get(key, default))

        def combo_row(parent, row, label, var, values, width=17):
            ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 6), pady=2)
            box = ttk.Combobox(parent, textvariable=var, values=values, state="readonly", width=width)
            box.grid(row=row, column=1, sticky="ew", pady=2)
            return box

        # ---- Fila 2 · columna 1: cuerpo
        body_f = ttk.LabelFrame(left, text="Cuerpo", padding=6)
        self.body_frame = body_f
        body_f.grid(row=3, column=0, padx=6, pady=4, sticky="nsew")
        body_f.columnconfigure(1, weight=1)
        self.chest_var = sv("pecho", "Mediano")
        self.figure_var = sv("figura", FIGURE_OPTIONS[0])
        self.height_var = sv("altura", HEIGHT_OPTIONS[0])
        self.build_var = sv("complexion", BUILD_OPTIONS[0])
        self.intensity_var = sv("intensidad", INTENSITY_OPTIONS[1])
        combo_row(body_f, 0, "Pecho:", self.chest_var, CHEST_OPTIONS)
        combo_row(body_f, 1, "Figura:", self.figure_var, FIGURE_OPTIONS)
        combo_row(body_f, 2, "Altura:", self.height_var, HEIGHT_OPTIONS)
        combo_row(body_f, 3, "Complexión:", self.build_var, BUILD_OPTIONS)
        combo_row(body_f, 4, "Intensidad:", self.intensity_var, INTENSITY_OPTIONS)

        # ---- Fila 2 · columna 2: pelo
        hair_f = ttk.LabelFrame(left, text="Pelo", padding=6)
        self.hair_frame = hair_f
        hair_f.grid(row=3, column=1, padx=6, pady=4, sticky="nsew")
        hair_f.columnconfigure(1, weight=1)
        self.hair_color_var = sv("color_pelo", AUTO)
        self.hair_custom_var = sv("color_pelo_personalizado", "")
        self.bangs_var = sv("flequillo", AUTO)
        self.hairstyle_var = sv("peinado_estilo", AUTO)
        self.hair_length_var = sv("longitud_pelo", AUTO)
        combo_row(hair_f, 0, "Color:", self.hair_color_var, HAIR_COLORS)
        self.hair_picker = self._make_color_picker(
            hair_f, 1, self.hair_custom_var, "Elegir color…", "Color personalizado del pelo")
        combo_row(hair_f, 2, "Flequillo:", self.bangs_var, BANGS_OPTIONS)
        combo_row(hair_f, 3, "Peinado:", self.hairstyle_var, HAIRSTYLE_OPTIONS)
        combo_row(hair_f, 4, "Longitud:", self.hair_length_var, HAIR_LENGTH_OPTIONS)

        # ---- Fila 2 · columna 3: piel (arriba) y uñas (abajo)
        mid = ttk.Frame(left)
        self.mid_frame = mid
        mid.grid(row=3, column=2, padx=6, pady=4, sticky="nsew")
        mid.columnconfigure(0, weight=1)

        skin_f = ttk.LabelFrame(mid, text="Piel", padding=6)
        self.skin_frame = skin_f
        skin_f.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        skin_f.columnconfigure(1, weight=1)
        self.skin_tone_var = sv("tono_piel", SKIN_OPTIONS[0])
        self.skin_custom_var = sv("tono_piel_personalizado", "")
        self.skin_reference_image = None
        combo_row(skin_f, 0, "Tono:", self.skin_tone_var, SKIN_OPTIONS)
        self.skin_picker = self._make_color_picker(
            skin_f, 1, self.skin_custom_var, "Elegir tono…", "Tono de piel personalizado")
        skin_ref_frame = ttk.Frame(skin_f)
        skin_ref_frame.grid(row=1, column=0, columnspan=2, sticky="w", pady=2)
        self.skin_ref_frame = skin_ref_frame
        ttk.Button(skin_ref_frame, text="Foto de referencia…", command=self.choose_skin_reference).pack(side="left")
        self.skin_ref_label = ttk.Label(skin_ref_frame, text="Sin foto", width=14)
        self.skin_ref_label.pack(side="left", padx=6)
        ttk.Button(skin_ref_frame, text="Quitar", command=self.clear_skin_reference).pack(side="left")

        nails_f = ttk.LabelFrame(mid, text="Uñas", padding=6)
        self.nails_frame = nails_f
        nails_f.grid(row=1, column=0, sticky="ew")
        nails_f.columnconfigure(1, weight=1)
        self.nail_length_var = sv("unas_longitud", AUTO)
        self.nail_shape_var = sv("unas_forma", AUTO)
        self.nail_finish_var = sv("unas_acabado", AUTO)
        combo_row(nails_f, 0, "Longitud:", self.nail_length_var, NAIL_LENGTH_OPTIONS)
        combo_row(nails_f, 1, "Forma:", self.nail_shape_var, NAIL_SHAPE_OPTIONS)
        combo_row(nails_f, 2, "Acabado:", self.nail_finish_var, NAIL_FINISH_OPTIONS)

        # ---- Fila 2 · columna 4: ropa
        clothing_f = ttk.LabelFrame(left, text="Ropa", padding=6)
        self.clothing_frame = clothing_f
        clothing_f.grid(row=3, column=3, padx=6, pady=4, sticky="nsew")
        clothing_f.columnconfigure(1, weight=1)
        self.clothing_var = sv("tipo_prenda", CLOTHING_TYPES[0])
        self.upper_clothing_var = sv("tipo_prenda_arriba", UPPER_CLOTHING_TYPES[0])
        self.lower_clothing_var = sv("tipo_prenda_abajo", LOWER_CLOTHING_TYPES[0])
        if self.upper_clothing_var.get() not in UPPER_CLOTHING_TYPES:
            self.upper_clothing_var.set(UPPER_CLOTHING_TYPES[0])
        if self.lower_clothing_var.get() not in LOWER_CLOTHING_TYPES:
            self.lower_clothing_var.set(LOWER_CLOTHING_TYPES[0])
        if self.clothing_var.get() not in CLOTHING_TYPES:
            self.clothing_var.set("Otros")
        self.garment_length_var = sv("largo_prenda", AUTO)
        self.sleeves_var = sv("mangas", AUTO)
        ttk.Label(clothing_f, text="Tipo (se pregunta al subir la foto):").grid(
            row=0, column=0, sticky="w", padx=(0, 6), pady=2)
        ttk.Label(clothing_f, textvariable=self.clothing_var, foreground="#245b86").grid(
            row=0, column=1, sticky="w", pady=2)
        combo_row(clothing_f, 1, "Largo:", self.garment_length_var, GARMENT_LENGTH_OPTIONS)
        combo_row(clothing_f, 2, "Mangas:", self.sleeves_var, SLEEVE_OPTIONS)
        self.avoid_cleavage_var = tk.BooleanVar(value=bool(saved.get("evitar_escote", False)))
        ttk.Checkbutton(clothing_f, text="Evitar escote", variable=self.avoid_cleavage_var).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))

        # Los selectores de color solo aparecen cuando se elige «Personalizado» (o «Otra foto» en piel).
        self.hair_color_var.trace_add("write", lambda *_: self.update_color_controls())
        self.skin_tone_var.trace_add("write", lambda *_: self.update_color_controls())
        self.update_color_controls()

        # ---- Fila 3: casillas, repartidas a lo ancho en cuatro columnas
        details = ttk.LabelFrame(left, text="Detalles de cuerpo y piel", padding=6)
        self.details_frame = details
        details.grid(row=4, column=0, columnspan=4, padx=6, pady=4, sticky="ew")
        details.columnconfigure((0, 1, 2, 3), weight=1, uniform="checks")
        self.check_vars = {}
        for i, (key, label_text) in enumerate(CHECK_OPTIONS):
            var = tk.BooleanVar(value=(key != "hombros"))
            self.check_vars[key] = var
            ttk.Checkbutton(details, text=label_text, variable=var).grid(
                row=i // 4, column=i % 4, sticky="w", pady=2)

        # ---- Fila 4: descripciones · accesorios · instrucciones adicionales (2 columnas)
        descriptions = ttk.LabelFrame(left, text="Descripciones (combinables con foto)", padding=6)
        self.descriptions_frame = descriptions
        descriptions.grid(row=5, column=0, padx=6, pady=4, sticky="nsew")
        descriptions.columnconfigure(1, weight=1)
        ttk.Label(descriptions, text="Fondo:").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.background_text = tk.StringVar()
        ttk.Entry(descriptions, textvariable=self.background_text).grid(row=0, column=1, sticky="ew", pady=2)
        ttk.Label(descriptions, text="Pose:").grid(row=1, column=0, sticky="w", padx=(0, 6))
        self.pose_text = tk.StringVar()
        ttk.Entry(descriptions, textvariable=self.pose_text).grid(row=1, column=1, sticky="ew", pady=2)

        # Accesorios: seleccionar tipo en cada alta; ubicación para piercing y tatuajes.
        extras = ttk.LabelFrame(left, text="Accesorios", padding=5)
        self.accessories_frame = extras
        extras.grid(row=5, column=1, padx=6, pady=4, sticky="nsew")
        extras.columnconfigure(0, weight=1)
        extras.rowconfigure(0, weight=1)
        self.accessory_list = tk.Listbox(extras, height=4, exportselection=False)
        self.accessory_list.grid(row=0, column=0, columnspan=2, sticky="nsew")
        ttk.Button(extras, text="Añadir accesorio", command=self.add_accessory).grid(row=1, column=0, sticky="ew", pady=(4, 0))
        ttk.Button(extras, text="Quitar", command=self.remove_accessory).grid(row=1, column=1, sticky="ew", padx=(4, 0), pady=(4, 0))
        self.accessories = []
        self.accessory_counter = 0
        self.accessory_list.bind("<Double-Button-1>", lambda _e: self.preview_accessory())

        extra_f = ttk.LabelFrame(left, text="Instrucciones adicionales (opcional)", padding=6)
        self.extra_frame = extra_f
        extra_f.grid(row=5, column=2, columnspan=2, padx=6, pady=4, sticky="nsew")
        extra_f.columnconfigure(0, weight=1)
        extra_f.rowconfigure(0, weight=1)
        self.extra = tk.Text(extra_f, height=5, wrap="word")
        self.extra.grid(row=0, column=0, sticky="nsew")
        fmt_row = ttk.Frame(extra_f)
        fmt_row.grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Label(fmt_row, text="Formato del resultado:").pack(side="left")
        self.output_format_var = sv("formato_salida", OUTPUT_FORMATS[0])
        ttk.Combobox(fmt_row, textvariable=self.output_format_var, values=OUTPUT_FORMATS,
                     state="readonly", width=22).pack(side="left", padx=6)
        ttk.Label(fmt_row, text="Mensaje:").pack(side="left", padx=(12, 0))
        self.prompt_style_var = sv("estilo_mensaje", PROMPT_STYLES[0])
        ttk.Combobox(fmt_row, textvariable=self.prompt_style_var, values=PROMPT_STYLES,
                     state="readonly", width=20).pack(side="left", padx=6)

        # Barra de estado sin panel de resultados ni progreso de generación.
        sb = ttk.Frame(self, relief="sunken")
        sb.grid(row=2, column=0, sticky="ew")
        sb.columnconfigure(0, weight=1)
        status_text = "Consejo: pulsa «Ver» o haz clic en una miniatura para ampliarla. Doble clic en un accesorio para verlo. Ctrl+V pega una imagen en el hueco activo."
        if DND_FILES is not None:
            status_text += " También puedes arrastrar imágenes desde una carpeta a cada hueco."
        self.status = ttk.Label(
            sb, text=status_text,
            padding=(10, 3), anchor="w",
        )
        self.status.grid(row=0, column=0, sticky="ew")

        self.bind("<Control-v>", self._on_paste)
        self.bind("<Control-V>", self._on_paste)

    def _on_paste(self, _event):
        widget = self.focus_get()
        if isinstance(widget, (tk.Text, tk.Entry, ttk.Entry, ttk.Combobox)):
            return
        slot = self.active_slot
        if slot is None:
            slot = next((s for s in self.slots.values() if s.image is None), self.slots["base"])
        slot.paste()
        return "break"

    @staticmethod
    def _center_window(win, parent):
        """Centra una ventana modal respecto a su ventana principal."""
        win.update_idletasks()
        parent.update_idletasks()
        width = win.winfo_reqwidth()
        height = win.winfo_reqheight()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = max(parent.winfo_width(), 1)
        ph = max(parent.winfo_height(), 1)
        x = px + (pw - width) // 2
        y = py + (ph - height) // 2
        win.geometry(f"+{max(0, x)}+{max(0, y)}")

    def ask_clothing_reference_type(self):
        """Identifica el tipo de prenda mostrado en la foto que se está cargando en Ropa."""
        win = tk.Toplevel(self)
        win.title("Tipo de prenda de la referencia")
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text="¿Qué tipo de prenda o conjunto aparece en esta fotografía?").grid(
            row=0, column=0, padx=16, pady=(14, 6), sticky="w")
        value = tk.StringVar(value=self.clothing_var.get() if self.clothing_var.get() in CLOTHING_TYPES else "Otros")
        combo = ttk.Combobox(win, textvariable=value, values=CLOTHING_TYPES,
                             state="readonly", width=27)
        combo.grid(row=1, column=0, padx=16, pady=4, sticky="ew")
        ttk.Label(win, text="Esto ayuda a interpretar la referencia; los detalles visibles de la foto siguen mandando.",
                  wraplength=330).grid(row=2, column=0, padx=16, pady=(2, 8), sticky="w")
        result = {"value": None}
        def accept():
            result["value"] = value.get()
            win.destroy()
        def cancel():
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=3, column=0, padx=16, pady=(4, 14), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=cancel).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _e: accept())
        win.bind("<Escape>", lambda _e: cancel())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def ask_clothing_part_type(self, part):
        """Pregunta qué prenda concreta aparece en la referencia superior o inferior."""
        if part == "parte_arriba":
            title, label, options, variable = (
                "Tipo de prenda de arriba", "¿Qué prenda aparece en esta fotografía?",
                UPPER_CLOTHING_TYPES, self.upper_clothing_var)
        else:
            title, label, options, variable = (
                "Tipo de prenda de abajo", "¿Qué prenda aparece en esta fotografía?",
                LOWER_CLOTHING_TYPES, self.lower_clothing_var)
        win = tk.Toplevel(self)
        win.title(title)
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text=label).grid(row=0, column=0, padx=16, pady=(14, 6), sticky="w")
        value = tk.StringVar(value=variable.get() if variable.get() in options else options[0])
        combo = ttk.Combobox(win, textvariable=value, values=options, state="readonly", width=27)
        combo.grid(row=1, column=0, padx=16, pady=4, sticky="ew")
        ttk.Label(win, text="La categoría orienta a la IA; el diseño y los detalles visibles de la foto tienen prioridad.",
                  wraplength=330).grid(row=2, column=0, padx=16, pady=(2, 8), sticky="w")
        result = {"value": None}
        def accept():
            result["value"] = value.get()
            win.destroy()
        def cancel():
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=3, column=0, padx=16, pady=(4, 14), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=cancel).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _e: accept())
        win.bind("<Escape>", lambda _e: cancel())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def choose_normal_photo_mode(self):
        """Pide el tipo concreto de foto cuando no se utiliza el mono chroma."""
        win = tk.Toplevel(self)
        win.title("Tipo de fotografía")
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text="¿Qué tipo de foto vas a utilizar?").grid(
            row=0, column=0, padx=16, pady=(14, 6), sticky="w"
        )
        value = tk.StringVar(value="Con ropa")
        combo = ttk.Combobox(
            win, textvariable=value,
            values=["Con ropa", "Solo peinado", "Solo uñas"],
            state="readonly", width=22,
        )
        combo.grid(row=1, column=0, padx=16, pady=4, sticky="ew")
        result = {"value": None}
        def accept():
            result["value"] = value.get()
            win.destroy()
        def cancel():
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=2, column=0, padx=16, pady=(6, 14), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=cancel).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _e: accept())
        win.bind("<Escape>", lambda _e: cancel())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def _choose_from_options(self, title, question, choices, width=28):
        if not choices:
            return None
        win = tk.Toplevel(self)
        win.title(title)
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text=question).grid(row=0, column=0, padx=14, pady=(12, 5), sticky="w")
        value = tk.StringVar(value=choices[0])
        combo = ttk.Combobox(win, textvariable=value, values=choices, state="readonly", width=width)
        combo.grid(row=1, column=0, padx=14, pady=4, sticky="ew")
        result = {"value": None}
        def accept():
            if value.get() not in choices:
                messagebox.showwarning("Selección necesaria", "Elige una opción de la lista.", parent=win)
                return
            result["value"] = value.get()
            win.destroy()
        def cancel():
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=2, column=0, padx=14, pady=(5, 12), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=cancel).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _e: accept())
        win.bind("<Escape>", lambda _e: cancel())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def _choose_accessory_type(self):
        choices = available_accessory_kinds(self.accessories, self.slots["unas"].image is not None)
        if not choices:
            messagebox.showinfo("Sin accesorios disponibles", "No quedan categorías compatibles. Quita una referencia para liberar sus opciones.", parent=self)
            return None
        return self._choose_from_options("Añadir accesorio", "¿Qué vas a subir?", choices)

    def _choose_piercing_location(self):
        area = self._choose_from_options("Ubicación del piercing", "¿En qué zona quieres colocarlo?", available_piercing_areas(self.accessories))
        if not area:
            return None
        if area not in PIERCING_SIDE_AREAS:
            return area
        side = self._choose_from_options(f"Lado del piercing · {area.lower()}", f"¿En qué lado quieres el piercing de {area.lower()}?", available_piercing_sides(self.accessories, area))
        return f"{area} · {side}" if side else None

    def _choose_accessory_position(self, kind):
        if kind == "Reloj":
            question, choices = "¿En qué muñeca quieres colocar el reloj?", ["Izquierda", "Derecha"]
        elif kind == "Pulseras":
            question, choices = "¿En qué muñeca quieres colocar las pulseras?", ["Izquierda", "Derecha", "Ambas"]
        else:
            question, choices = "¿En qué tobillo quieres colocar la tobillera?", ["Izquierda", "Derecha", "Ambas"]
        return self._choose_from_options(f"Posición · {kind.lower()}", question, choices)

    def add_accessory(self):
        kind = self._choose_accessory_type()
        if not kind:
            return
        if not can_add_accessory(kind, self.accessories, self.slots["unas"].image is not None):
            messagebox.showinfo("Categoría no disponible", "Esta categoría está bloqueada por una referencia ya añadida o por una incompatibilidad.", parent=self)
            return
        label, location = kind, ""
        if kind == "Tatuaje":
            label = simpledialog.askstring("Tatuaje", "¿Qué diseño muestra la referencia? (breve descripción)", parent=self)
            if not label or not label.strip():
                return
            location = simpledialog.askstring("Ubicación del tatuaje", "¿En qué parte del cuerpo quieres colocarlo?", parent=self)
            if not location or not location.strip():
                return
        elif kind == "Piercing":
            location = self._choose_piercing_location()
            if not location:
                return
        elif kind in ("Reloj", "Pulseras", "Tobilleras"):
            location = self._choose_accessory_position(kind)
            if not location:
                return
        path = filedialog.askopenfilename(
            title=f"Elegir referencia: {kind}",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            img = ImageOps.exif_transpose(Image.open(path))
            img.load()
            img = img.convert("RGB")
            crop = HairCropDialog(self, img, f"accesorio: {kind}").result
            if crop is None:
                return
            img = crop
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir o recortar la imagen:\\n{e}")
            return
        import re, unicodedata
        stem = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode("ascii").lower()
        stem = re.sub(r"[^a-z0-9]+", "_", stem).strip("_") or "accesorio"
        self.accessory_counter += 1
        filename = f"accesorio_{self.accessory_counter:02d}_{stem}.jpg"
        item = {"kind": kind, "label": label.strip(), "location": location.strip(), "filename": filename, "image": img}
        self.accessories.append(item)
        suffix = f" · {location.strip()}" if location else ""
        self.accessory_list.insert("end", f"{kind}: {label.strip()}{suffix}")

    def remove_accessory(self):
        selection = self.accessory_list.curselection()
        if selection:
            del self.accessories[selection[0]]
            self.accessory_list.delete(selection[0])

    def preview_accessory(self):
        selection = self.accessory_list.curselection()
        if not selection:
            return
        item = self.accessories[selection[0]]
        win = tk.Toplevel(self)
        win.title(f"Vista ampliada — {item['label']}")
        win.geometry("1050x820")
        win.minsize(520, 420)
        win.transient(self)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(0, weight=1)
        viewer = ZoomImageView(win, item["image"])
        viewer.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        xbar = ttk.Scrollbar(win, orient="horizontal", command=viewer.xview)
        ybar = ttk.Scrollbar(win, orient="vertical", command=viewer.yview)
        xbar.grid(row=1, column=0, sticky="ew", padx=10)
        ybar.grid(row=0, column=1, sticky="ns", pady=10)
        viewer.configure(xscrollcommand=xbar.set, yscrollcommand=ybar.set)
        ttk.Label(win, text=f"{item['filename']} · {item['image'].width} × {item['image'].height} píxeles", anchor="center").grid(row=2, column=0, sticky="ew", padx=10, pady=(4, 6))
        ttk.Button(win, text="Cerrar", command=win.destroy).grid(row=3, column=0, pady=(0, 10))
        win.bind("<Escape>", lambda _e: win.destroy())

    def _snapshot_before_clear(self):
        names = (
            "chest_var", "figure_var", "height_var", "build_var", "intensity_var",
            "hair_color_var", "hair_custom_var", "bangs_var", "hairstyle_var",
            "hair_length_var", "skin_tone_var", "skin_custom_var", "nail_length_var",
            "nail_shape_var", "nail_finish_var", "clothing_var", "garment_length_var",
            "sleeves_var", "upper_clothing_var", "lower_clothing_var",
            "avoid_cleavage_var", "output_format_var", "prompt_style_var",
            "background_text", "pose_text",
        )
        values = {name: getattr(self, name).get() for name in names}
        values["checks"] = {key: var.get() for key, var in self.check_vars.items()}
        values["extra"] = self.extra.get("1.0", "end")
        values["images"] = {key: slot.image for key, slot in self.slots.items()}
        values["accessories"] = list(self.accessories)
        values["skin_reference_image"] = self.skin_reference_image
        values["base_is_normal"] = self.base_is_normal
        values["base_description"] = self.base_description
        return values

    def undo_clear(self):
        if not self._undo_snapshot:
            messagebox.showinfo("Deshacer", "No hay ninguna limpieza reciente que se pueda deshacer.", parent=self)
            return
        state = self._undo_snapshot
        special = {"checks", "extra", "images", "accessories", "skin_reference_image",
                    "base_is_normal", "base_description"}
        for name, value in state.items():
            if name not in special:
                getattr(self, name).set(value)
        for key, value in state["checks"].items():
            self.check_vars[key].set(value)
        self.extra.delete("1.0", "end")
        self.extra.insert("1.0", state["extra"])
        for key, img in state["images"].items():
            self.slots[key].set_image(img)
        self.accessories[:] = state["accessories"]
        self.accessory_list.delete(0, "end")
        for item in self.accessories:
            suffix = f' · {item["location"]}' if item.get("location") else ""
            self.accessory_list.insert("end", f'{item["kind"]}: {item["label"]}{suffix}')
        self.skin_reference_image = state["skin_reference_image"]
        self.skin_ref_label.configure(text="Referencia cargada" if self.skin_reference_image else "Sin foto")
        self.base_is_normal = state["base_is_normal"]
        self.base_description = state["base_description"]
        self.update_photo_mode_ui()
        self.update_color_controls()
        self._undo_snapshot = None
        self.status.configure(text="Se ha recuperado el estado anterior a la última limpieza.")

    def _profile_values(self):
        names = (
            "chest_var", "figure_var", "height_var", "build_var", "intensity_var",
            "hair_color_var", "hair_custom_var", "bangs_var", "hairstyle_var",
            "hair_length_var", "skin_tone_var", "skin_custom_var", "nail_length_var",
            "nail_shape_var", "nail_finish_var", "clothing_var", "garment_length_var",
            "sleeves_var", "upper_clothing_var", "lower_clothing_var",
            "avoid_cleavage_var", "output_format_var", "prompt_style_var",
            "background_text", "pose_text",
        )
        return {
            "variables": {name: getattr(self, name).get() for name in names},
            "checks": {key: var.get() for key, var in self.check_vars.items()},
            "extra": self.extra.get("1.0", "end").strip(),
        }

    def manage_profile(self):
        choice = messagebox.askyesnocancel(
            "Perfiles de configuración",
            "Sí: guardar la configuración actual como perfil\nNo: cargar un perfil guardado\nCancelar: salir",
            parent=self,
        )
        if choice is None:
            return
        if choice:
            path = filedialog.asksaveasfilename(
                parent=self, title="Guardar perfil", defaultextension=".json",
                filetypes=[("Perfil Cambiador de estilo", "*.json")],
            )
            if not path:
                return
            try:
                Path(path).write_text(json.dumps(self._profile_values(), ensure_ascii=False, indent=2), encoding="utf-8")
                self.status.configure(text=f"Perfil guardado: {Path(path).name}")
                messagebox.showinfo("Perfil guardado", "Se han guardado los ajustes y las casillas. Las fotografías no se incluyen en el perfil.", parent=self)
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo guardar el perfil:\n{e}", parent=self)
        else:
            path = filedialog.askopenfilename(
                parent=self, title="Cargar perfil",
                filetypes=[("Perfil Cambiador de estilo", "*.json"), ("Todos", "*.*")],
            )
            if not path:
                return
            try:
                data = json.loads(Path(path).read_text(encoding="utf-8"))
                for name, value in data.get("variables", {}).items():
                    if hasattr(self, name):
                        getattr(self, name).set(value)
                for key, value in data.get("checks", {}).items():
                    if key in self.check_vars:
                        self.check_vars[key].set(bool(value))
                self.extra.delete("1.0", "end")
                self.extra.insert("1.0", data.get("extra", ""))
                self.update_color_controls()
                self.status.configure(text=f"Perfil cargado: {Path(path).name}")
            except Exception as e:
                messagebox.showerror("Perfil no válido", f"No se pudo cargar el perfil:\n{e}", parent=self)

    def preview_prompt(self):
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto base", "Carga primero la fotografía base para preparar la vista previa.", parent=self)
            return
        prompt, order = self.build_prompt()
        refs = [f'{item["filename"]} — {item["label"]}' for item in order]
        missing = []
        if self.slots["ropa"].image is None:
            missing.append("Ropa: no hay foto específica; se usarán las instrucciones y referencias disponibles.")
        if self.slots["pose"].image is None and not self.pose_text.get().strip():
            missing.append("Pose: no hay referencia ni descripción; se mantendrá una pose coherente.")
        if self.slots["fondo"].image is None and not self.background_text.get().strip():
            missing.append("Fondo: no hay referencia ni descripción; se aplicará el comportamiento previsto por el mensaje.")
        win = tk.Toplevel(self)
        win.title("Vista previa del mensaje completo")
        win.geometry("1000x760")
        win.minsize(650, 480)
        win.transient(self)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(1, weight=1)
        selected = [label for key, label in CHECK_OPTIONS if self.check_vars[key].get()]
        if self.chest_var.get() != CHEST_OPTIONS[0]: selected.append(f"Pecho: {self.chest_var.get()}")
        if self.figure_var.get() != FIGURE_OPTIONS[0]: selected.append(f"Figura: {self.figure_var.get()}")
        if self.height_var.get() != HEIGHT_OPTIONS[0]: selected.append(f"Altura: {self.height_var.get()}")
        if self.build_var.get() != BUILD_OPTIONS[0]: selected.append(f"Complexión: {self.build_var.get()}")
        summary = f"Mensaje: {len(prompt):,} caracteres · Referencias adicionales: {len(refs)} · Fotos cargadas: {sum(1 for slot in self.slots.values() if slot.image is not None) + len(self.accessories) + (1 if self.skin_reference_image is not None else 0)}"
        if selected:
            summary += "\nCambios corporales: " + ", ".join(selected)
        if refs:
            summary += "\n" + " | ".join(refs)
        ttk.Label(win, text=summary, wraplength=950, justify="left").grid(row=0, column=0, sticky="ew", padx=10, pady=8)
        text_frame = ttk.Frame(win)
        text_frame.grid(row=1, column=0, sticky="nsew", padx=10)
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)
        viewer = tk.Text(text_frame, wrap="word", font=("Consolas", 10))
        scroll = ttk.Scrollbar(text_frame, orient="vertical", command=viewer.yview)
        viewer.configure(yscrollcommand=scroll.set)
        viewer.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        viewer.insert("1.0", prompt)
        viewer.configure(state="disabled")
        if missing:
            ttk.Label(win, text="Avisos: " + " ".join(missing), wraplength=950, foreground="#8a5a00").grid(
                row=2, column=0, sticky="ew", padx=10, pady=6)
        buttons = ttk.Frame(win)
        buttons.grid(row=3, column=0, sticky="e", padx=10, pady=10)
        ttk.Button(buttons, text="Copiar mensaje", command=lambda: self._copy_text(prompt)).pack(side="left", padx=5)
        ttk.Button(buttons, text="Cerrar", command=win.destroy).pack(side="left")
        win.bind("<Escape>", lambda _e: win.destroy())

    def _copy_text(self, value):
        self.clipboard_clear()
        self.clipboard_append(value)
        self.update()
        self.status.configure(text="Mensaje copiado al portapapeles.")

    def open_last_package(self):
        if not self.last_package_dir or not Path(self.last_package_dir).is_dir():
            messagebox.showinfo("Última carpeta", "Todavía no se ha preparado ninguna carpeta en esta sesión.", parent=self)
            return
        try:
            if os.name == "nt":
                os.startfile(self.last_package_dir)
            else:
                import subprocess
                subprocess.Popen(["xdg-open", str(self.last_package_dir)])
        except Exception as e:
            messagebox.showerror("No se pudo abrir", str(e), parent=self)

    def clear_all(self):
        """Restablece toda la aplicación a sus valores iniciales."""
        self._undo_snapshot = self._snapshot_before_clear()
        # Vaciar todas las fotografías, incluso si algún hueco estaba desactivado.
        for slot in self.slots.values():
            slot.set_enabled(True)
            slot.set_image(None)

        # Restablecer el tipo de foto base y el tipo de ropa.
        self.base_is_normal = False
        self.base_description = ""
        self.clothing_var.set(CLOTHING_TYPES[0])
        self.upper_clothing_var.set(UPPER_CLOTHING_TYPES[0])
        self.lower_clothing_var.set(LOWER_CLOTHING_TYPES[0])

        # Cuerpo.
        self.chest_var.set(CHEST_OPTIONS[0])
        self.figure_var.set(FIGURE_OPTIONS[0])
        self.height_var.set(HEIGHT_OPTIONS[0])
        self.build_var.set(BUILD_OPTIONS[0])
        self.intensity_var.set(INTENSITY_OPTIONS[1])
        for key, var in self.check_vars.items():
            var.set(key != "hombros")

        # Pelo.
        self.hair_color_var.set(AUTO)
        self.hair_custom_var.set("")
        self.bangs_var.set(AUTO)
        self.hairstyle_var.set(AUTO)
        self.hair_length_var.set(AUTO)

        # Piel y uñas.
        self.skin_tone_var.set(SKIN_OPTIONS[0])
        self.skin_custom_var.set("")
        self.clear_skin_reference()
        self.nail_length_var.set(AUTO)
        self.nail_shape_var.set(AUTO)
        self.nail_finish_var.set(AUTO)

        # Ropa.
        self.garment_length_var.set(AUTO)
        self.sleeves_var.set(AUTO)
        self.avoid_cleavage_var.set(False)

        # Descripciones e instrucciones adicionales.
        self.background_text.set("")
        self.pose_text.set("")
        self.extra.delete("1.0", "end")

        # Accesorios.
        self.accessories.clear()
        self.accessory_counter = 0
        self.accessory_list.delete(0, "end")

        # Formato y estilo del mensaje.
        self.output_format_var.set(OUTPUT_FORMATS[0])
        self.prompt_style_var.set(PROMPT_STYLES[0])

        # Borrar también los ajustes guardados para que no reaparezcan al reiniciar.
        self.cfg["ajustes"] = {}
        save_config(self.cfg)

        self.update_photo_mode_ui()
        self.update_color_controls()
        self.active_slot = None
        self.status.configure(text="Todo restablecido a los valores iniciales.")

    def _make_color_picker(self, parent, row, variable, button_text, title):
        """Fila con botón, muestra de color y código hexadecimal (oculta hasta que haga falta)."""
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Button(frame, text=button_text,
                   command=lambda: self.pick_custom_color(variable, title)).pack(side="left")
        swatch = tk.Label(frame, width=4, relief="sunken", bg="#d9d9d9")
        swatch.pack(side="left", padx=6)
        ttk.Label(frame, textvariable=variable, width=9).pack(side="left")

        def refresh(*_):
            color = variable.get().strip()
            try:
                swatch.configure(bg=color if color.startswith("#") else "#d9d9d9")
            except tk.TclError:
                swatch.configure(bg="#d9d9d9")

        variable.trace_add("write", refresh)
        refresh()
        return frame

    def _on_mousewheel(self, event):
        """La rueda desplaza la página, salvo sobre listas y cuadros de texto (que se desplazan solos)."""
        try:
            widget = self.winfo_containing(event.x_root, event.y_root)
        except (KeyError, tk.TclError):
            return
        if widget is None or widget.winfo_toplevel() is not self:
            return
        if isinstance(widget, (tk.Listbox, tk.Text)):
            return
        canvas = self.main_canvas
        box = canvas.bbox("all")
        if box and box[3] > canvas.winfo_height():
            canvas.yview_scroll(int(-event.delta / 120), "units")

    def clear_skin_reference(self):
        self.skin_reference_image = None
        self.skin_ref_label.configure(text="Sin foto")

    @staticmethod
    def _join_bits(pairs):
        """Une «etiqueta: valor» para los selectores que no están en Automático."""
        return "; ".join(f"{label}: {value.lower()}" for label, value in pairs if value and value != AUTO)

    @staticmethod
    def image_tool_line():
        """Ordena editar las imágenes adjuntas, no redactar otro prompt."""
        return ("ORDEN DIRECTA: REALIZA AHORA LA EDICIÓN DE LAS FOTOGRAFÍAS ADJUNTAS Y DEVUELVE LA IMAGEN FINAL. "
                "No me redactes un prompt, no me expliques cómo hacerlo y no preguntes si quiero que lo redactes. "
                "Usa la herramienta de edición/generación de imágenes disponible en esta conversación. "
                "La primera fotografía adjunta es la BASE y los demás archivos son referencias por categoría, "
                "identificadas por sus nombres y por la lista de este mensaje. Si no puedes ver las fotografías "
                "adjuntas, dilo claramente y pide que se adjunten; nunca finjas haberlas recibido ni sustituyas "
                "la edición por una propuesta de redactar un prompt.")

    def output_format_line(self):
        """Pide el formato de entrega. JPEG siempre comprime algo: calidad 100 % es lo más cercano a «sin comprimir»."""
        if self.output_format_var.get().startswith("PNG"):
            return ("FORMATO DE ENTREGA: entrega el resultado como archivo PNG (.png) sin pérdida de calidad, "
                    "sin marcas de agua y sin reducir la resolución. Si el sistema no permite elegir el formato, "
                    "ofrece el archivo en la mayor calidad disponible.")
        return ("FORMATO DE ENTREGA: entrega el resultado como archivo JPEG (.jpg) con la calidad máxima posible "
                "(calidad 100 %), sin compresión adicional, sin submuestreo de croma (4:4:4), sin marcas de agua "
                "y sin reducir la resolución. Si el sistema no permite elegir el formato, ofrece el archivo en "
                "la mayor calidad disponible.")

    def hair_description(self):
        return self._join_bits([
            ("flequillo", self.bangs_var.get()),
            ("peinado", self.hairstyle_var.get()),
            ("longitud del cabello", self.hair_length_var.get()),
        ])

    def nail_description(self):
        return self._join_bits([
            ("longitud de las uñas", self.nail_length_var.get()),
            ("forma de las uñas", self.nail_shape_var.get()),
            ("acabado de las uñas", self.nail_finish_var.get()),
        ])

    def clothing_description(self):
        return self._join_bits([
            ("largo de la prenda", self.garment_length_var.get()),
            ("mangas", self.sleeves_var.get()),
        ])

    def pick_custom_color(self, variable, title):
        """Abre el selector nativo de color y guarda el valor hexadecimal elegido."""
        initial = variable.get().strip() or "#b07a55"
        _rgb, hex_color = colorchooser.askcolor(
            color=initial if initial.startswith("#") else None,
            title=title,
            parent=self,
        )
        if hex_color:
            variable.set(hex_color.upper())

    def update_color_controls(self):
        """Muestra los selectores de color solo cuando son necesarios."""
        if self.hair_color_var.get() == "Personalizado":
            self.hair_picker.grid()
        else:
            self.hair_picker.grid_remove()
        if self.skin_tone_var.get() == "Personalizado":
            self.skin_picker.grid()
            self.skin_ref_frame.grid_remove()
        elif self.skin_tone_var.get() == "Otra foto":
            self.skin_picker.grid_remove()
            self.skin_ref_frame.grid()
        else:
            self.skin_picker.grid_remove()
            self.skin_ref_frame.grid_remove()

    def choose_skin_reference(self):
        path = filedialog.askopenfilename(
            title="Elegir fotografía de referencia para el tono de piel",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")]
        )
        if not path:
            return
        try:
            img = ImageOps.exif_transpose(Image.open(path))
            img.load()
            self.skin_reference_image = img.convert("RGB")
            self.skin_ref_label.configure(text=Path(path).name[:18])
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la imagen:\n{e}")

    def update_photo_mode_ui(self):
        """Activa solo los selectores correspondientes al modo de foto normal."""
        mode = self.base_description.lower() if self.base_is_normal else "chroma"
        hair_only = self.base_is_normal and mode == "solo peinado"
        nail_only = self.base_is_normal and mode == "solo uñas"

        if hair_only:
            allowed = {"base", "peinado"}
        elif nail_only:
            allowed = {"base", "unas"}
        else:
            allowed = set(self.slots)

        for key, slot in self.slots.items():
            slot.set_enabled(key in allowed)

        panels = (
            self.body_frame, self.hair_frame, self.skin_frame, self.clothing_frame,
            self.details_frame, self.descriptions_frame, self.accessories_frame,
        )
        for panel in panels:
            panel.grid()

        self.mid_frame.grid()
        # En los modos exclusivos se ocultan los controles ajenos a la tarea.
        if hair_only:
            for panel in (
                self.body_frame, self.skin_frame, self.clothing_frame,
                self.details_frame, self.descriptions_frame, self.accessories_frame,
            ):
                panel.grid_remove()
            self.nails_frame.grid_remove()
            self.mid_frame.grid_remove()
            self.active_slot = self.slots.get("peinado")
        elif nail_only:
            for panel in (
                self.body_frame, self.hair_frame, self.clothing_frame,
                self.details_frame, self.descriptions_frame, self.accessories_frame,
            ):
                panel.grid_remove()
            self.skin_frame.grid_remove()
            self.nails_frame.grid()
            self.active_slot = self.slots.get("unas")
        else:
            self.skin_frame.grid()
            self.nails_frame.grid()
            self.active_slot = self.slots.get("base")

    def adjustment_lines(self):
        """Devuelve en español los ajustes corporales y de aspecto seleccionados."""
        out = []
        sizes = {"Pequeño": "pecho pequeño", "Mediano": "pecho mediano", "Grande": "pecho grande"}
        chest = self.chest_var.get()
        if chest in sizes:
            out.append(f"- PECHO: dar a la persona un {sizes[chest]}, de aspecto natural y proporcionado bajo la ropa.")
        figures = {
            "Cintura más marcada": "una cintura más definida y estrecha",
            "Caderas más anchas": "caderas más anchas y llenas",
            "Reloj de arena": "una silueta de reloj de arena, con cintura definida y caderas más llenas",
        }
        figure = self.figure_var.get()
        if figure in figures:
            out.append(f"- FIGURA: conseguir {figures[figure]}, de forma realista y proporcionada.")
        height = self.height_var.get()
        if height == "Más alto/a":
            out.append("- ALTURA: hacer que la persona parezca algo más alta, alargando de forma sutil y anatómicamente creíble las proporciones generales. No deformar cabeza, manos ni extremidades.")
        elif height == "Más bajo/a":
            out.append("- ALTURA: hacer que la persona parezca algo más baja, ajustando de forma sutil y anatómicamente creíble las proporciones generales. No deformar cabeza, manos ni extremidades.")
        build = self.build_var.get()
        build_text = {
            "Más delgado/a": "una complexión más delgada y estilizada, reduciendo volumen corporal de manera natural",
            "Más corpulento/a": "una complexión más corpulenta y voluminosa, con cambios proporcionados en el conjunto del cuerpo",
            "Más musculoso/a": "una complexión más musculosa y definida, sin exageraciones",
        }
        if build in build_text:
            out.append(f"- COMPLEXIÓN: {build_text[build]}.")
        skin = self.skin_tone_var.get()
        if skin == "Más claro":
            out.append("- TONO DE PIEL: aclara ligeramente el tono de piel de la persona de la foto base, manteniendo matices naturales y uniformes.")
        elif skin == "Más oscuro":
            out.append("- TONO DE PIEL: oscurece ligeramente el tono de piel de la persona de la foto base, manteniendo matices naturales y uniformes.")
        elif skin == "Personalizado" and self.skin_custom_var.get().strip():
            out.append(f"- TONO DE PIEL: utiliza un tono personalizado aproximado al color {self.skin_custom_var.get().strip()}. Aplícalo de forma natural y uniforme en las zonas de piel visibles, conservando textura y sombras.")
        elif skin == "Otra foto" and self.skin_reference_image is not None:
            out.append("- TONO DE PIEL: toma únicamente el tono de piel de la fotografía de referencia adicional, adaptándolo de forma natural a la iluminación de la foto base. No copies ningún otro elemento de esa fotografía.")
        elif skin == "Otra foto":
            out.append("- TONO DE PIEL: conserva el tono de piel de la foto base porque no se ha seleccionado una fotografía de referencia adicional.")
        v = self.check_vars
        if v["sin_bulto"].get():
            out.append("- SILUETA: dejar lisa y plana la zona de la entrepierna bajo la ropa, sin bulto visible.")
        if v["sin_vello"].get():
            out.append("- VELLO CORPORAL: eliminar el vello visible de brazos, piernas y demás zonas de piel visibles, manteniendo un aspecto natural.")
        out.append("- VELLO FACIAL (OBLIGATORIO EN TODAS LAS IMÁGENES): rostro completamente afeitado, sin barba, bigote, perilla ni sombra de barba. Mantén una textura de piel realista; no suavices el rostro en exceso.")
        if v["piel_suave"].get():
            out.append("- PIEL: conseguir una piel suave y uniforme, pero realista y con textura natural.")
        if v["maquillaje_natural"].get():
            out.append("- MAQUILLAJE NATURAL FEMENINO: aplicar maquillaje femenino suave de diario, con acabado ligero y realista, un toque discreto de colorete, ojos y cejas suavemente definidos y labios con un tono natural. Debe aportar una apariencia femenina sin resultar recargado ni ocultar la textura real de la piel.")
        if v["hombros"].get():
            out.append("- HOMBROS: hacer los hombros ligeramente más estrechos y suaves, manteniendo la anatomía natural.")
        return out

    def build_prompt(self):
        """Devuelve el mensaje según el estilo elegido (breve o detallado)."""
        if self.prompt_style_var.get().startswith("Breve"):
            return self.build_prompt_brief()
        return self.build_prompt_detailed()

    # ------------------------------------------------------------------
    # MENSAJE BREVE (en inglés): mismas instrucciones, mucho menos texto
    def _en(self, table, value):
        return table.get(value, "") if value and value != AUTO else ""

    def output_format_line_en(self):
        if self.output_format_var.get().startswith("PNG"):
            return ("Deliver the final image as a lossless PNG file, with no watermark and no reduction in "
                    "resolution. If the format can't be chosen, use the highest quality available.")
        return ("Deliver the final image as a JPEG file at maximum quality (100%, no extra compression, 4:4:4 "
                "chroma, no watermark, no reduction in resolution). If the format can't be chosen, use the "
                "highest quality available.")

    def closing_lines_en(self, base_w, base_h):
        return [
            "Output a single highly photorealistic, natural-looking edited photograph, not an illustration or beauty-filtered image.",
            "Preserve realistic skin texture, pores, fine lines, natural facial asymmetry, believable body anatomy, fabric behavior, reflections, shadows and camera perspective. Avoid plastic-looking skin, excessive retouching, artificial body proportions, oversharpening, CGI appearance and exaggerated makeup.",
            "The person must be completely clean-shaven in the final image: no beard, moustache, goatee or visible stubble.",
            f"Keep the same orientation and framing as the first image, at least {base_w}×{base_h} pixels (or higher).",
            self.output_format_line_en(),
            "EXECUTE THE EDIT NOW: use the image generation/editing tool on the attached files and return the actual finished image. Do not offer to write or optimize another prompt. If the attachments are missing or inaccessible, explicitly ask the user to attach the listed image files; do not pretend to have them.",
            "Respect the selected output format above (PNG lossless or maximum-quality JPEG) whenever the image tool supports it. If the tool cannot control file encoding, still return the generated image itself at the highest native resolution and quality available; never claim a format was produced if it was not.",
        ]

    def adjustment_lines_en(self):
        out = []
        sizes = {"Pequeño": "small", "Mediano": "medium", "Grande": "large"}
        chest = self.chest_var.get()
        if chest in sizes:
            out.append(f"- BUST: give the person a natural-looking {sizes[chest]} bust, shaped realistically under the clothing.")
        figs = {"Cintura más marcada": "a more defined, narrower waist", "Caderas más anchas": "wider, fuller hips",
                "Reloj de arena": "an hourglass figure (defined waist with fuller hips)"}
        if self.figure_var.get() in figs:
            out.append(f"- FIGURE: give the person {figs[self.figure_var.get()]}, realistic and proportionate.")
        height = self.height_var.get()
        if height == "Más alto/a":
            out.append("- HEIGHT: make the person look slightly taller by subtly adjusting overall proportions; do not distort head, hands or limbs.")
        elif height == "Más bajo/a":
            out.append("- HEIGHT: make the person look slightly shorter by subtly adjusting overall proportions; do not distort head, hands or limbs.")
        builds = {"Más delgado/a": "a slimmer, more streamlined build", "Más corpulento/a": "a sturdier, fuller build",
                  "Más musculoso/a": "a more muscular, defined build, without exaggeration"}
        if self.build_var.get() in builds:
            out.append(f"- BUILD: give the person {builds[self.build_var.get()]}.")
        v = self.check_vars
        if v["sin_bulto"].get():
            out.append("- SILHOUETTE: make the groin area under the clothing look smooth and flat, with no visible bulge.")
        if v["sin_vello"].get():
            out.append("- BODY HAIR: remove visible hair from the arms, legs and other visible skin, leaving smooth natural-looking skin.")
        out.append("- FACIAL HAIR (MANDATORY IN EVERY RESULT): make the person completely clean-shaven, with no beard, moustache, goatee or stubble. Keep realistic facial skin texture; do not over-smooth the face.")
        if v["piel_suave"].get():
            out.append("- SKIN: make the skin look soft, smooth and even, while keeping it realistic.")
        if v["maquillaje_natural"].get():
            out.append("- NATURAL FEMININE MAKEUP: apply subtle everyday feminine makeup with a light realistic complexion, a touch of soft blush, gently defined eyes and brows, and a natural lip tint. Keep it understated and preserve realistic skin texture.")
        if v["hombros"].get():
            out.append("- SHOULDERS: make the shoulders slightly narrower and softer, keeping the anatomy natural.")
        if out and self.intensity_var.get() in ("Sutil", "Marcada"):
            level = {"Sutil": "subtle", "Marcada": "pronounced but still natural"}[self.intensity_var.get()]
            out.append(f"Apply these body adjustments with {level} intensity, without distorting the anatomy.")
        return out

    def build_prompt_brief(self):
        """Mensaje corto con la estructura del que funcionó: misma información, menos reglas."""
        base = self.slots["base"].image
        base_w, base_h = base.size
        hand = self.base_is_normal and self.base_description.lower() == "solo uñas"
        hair_only = self.base_is_normal and self.base_description.lower() == "solo peinado"
        base_filename = "mano.jpg" if hand else ("original.jpg" if self.base_is_normal else "mono.jpg")
        order = []

        def ref(key_or_name, label, image):
            order.append({"filename": key_or_name, "label": label, "image": image})
            return len(order) + 1

        extra = self.extra.get("1.0", "end").strip()
        lines = []

        # ---- Modo mano / uñas
        if hand:
            lines.append(f"Edit the FIRST image ({base_filename}). It shows a hand. Change ONLY the fingernails; keep the hand, fingers, skin, pose, framing and lighting exactly as they are.")
            if self.slots["unas"].image is not None:
                n = ref(FILE_NAMES["unas"], NAMES["unas"], self.slots["unas"].image)
                lines.append(f"- NAILS: copy the nail design (color, pattern, finish, decoration) from image {n} ({FILE_NAMES['unas']}). Do not copy the hand from that image.")
            else:
                lines.append("- NAILS: create a harmonious, realistic design.")
            bits = [b for b in (
                f"length: {self._en(NAIL_LENGTH_EN, self.nail_length_var.get())}" if self._en(NAIL_LENGTH_EN, self.nail_length_var.get()) else "",
                f"shape: {self._en(NAIL_SHAPE_EN, self.nail_shape_var.get())}" if self._en(NAIL_SHAPE_EN, self.nail_shape_var.get()) else "",
                f"finish: {self._en(NAIL_FINISH_EN, self.nail_finish_var.get())}" if self._en(NAIL_FINISH_EN, self.nail_finish_var.get()) else "",
            ) if b]
            if bits:
                lines.append(f"- NAIL DETAILS (they take priority over the reference): {', '.join(bits)}.")
            if extra:
                lines.append(f"Additional instructions from the user: {extra}")
            lines.extend(self.closing_lines_en(base_w, base_h))
            return "\n".join(lines), order

        # ---- Modo exclusivo de peinado: editar únicamente el cabello
        if hair_only:
            lines.append(f"Edit the FIRST image ({base_filename}). Change ONLY the person's hair; preserve the same person and the entire rest of the photograph.")
            if self.slots["peinado"].image is not None:
                n = ref(FILE_NAMES["peinado"], NAMES["peinado"], self.slots["peinado"].image)
                lines.append(f"- HAIR REFERENCE: reproduce the exact hairstyle from image {n} ({FILE_NAMES['peinado']}), including cut, length, parting, direction, silhouette, volume distribution, layers, texture and wave/curl pattern. Do not mirror or reinterpret it; do not copy the reference person's face.")
            color = self.hair_color_var.get()
            color_en = f"approximately {self.hair_custom_var.get().strip()}" if color == "Personalizado" and self.hair_custom_var.get().strip() else self._en(HAIR_COLOR_EN, color)
            hair_bits = [b for b in (
                f"bangs: {self._en(BANGS_EN, self.bangs_var.get())}" if self._en(BANGS_EN, self.bangs_var.get()) else "",
                f"style: {self._en(HAIRSTYLE_EN, self.hairstyle_var.get())}" if self._en(HAIRSTYLE_EN, self.hairstyle_var.get()) else "",
                f"length: {self._en(HAIR_LENGTH_EN, self.hair_length_var.get())}" if self._en(HAIR_LENGTH_EN, self.hair_length_var.get()) else "",
            ) if b]
            if color_en:
                lines.append(f"- HAIR COLOR: change only the hair color to {color_en}; preserve hair structure and direction.")
            if hair_bits:
                lines.append(f"- HAIR DETAILS: {', '.join(hair_bits)}.")
            if extra:
                lines.append(f"Additional instructions from the user: {extra}")
            lines.extend([
                "Do not change the face, identity, facial expression, skin, body, clothes, pose, hands, background, lighting, framing or any non-hair pixels unless a tiny adjustment is necessary to blend the hair naturally.",
                f"Keep the original image dimensions ({base_w}×{base_h}), orientation and composition. Return the same photograph with only the requested hair edit.",
                self.output_format_line_en(),
                "EXECUTE THE HAIR EDIT NOW and return the actual edited image. If the image is unavailable, ask for it; do not pretend to have edited it.",
            ])
            return "\n".join(lines), order

        # ---- Modo persona
        if self.base_is_normal:
            lines.append(f"Edit the FIRST image ({base_filename}). It shows the person to edit, wearing their normal clothes.")
            old_clothes = "current clothes"
        else:
            lines.append(f"Edit the FIRST image ({base_filename}). It shows a person wearing a solid chroma-key colored bodysuit (morphsuit) that covers their body.")
            old_clothes = "chroma bodysuit"
        adj = self.adjustment_lines_en()
        tone = self.skin_tone_var.get()
        tone_changes = (tone in ("Más claro", "Más oscuro")
                        or (tone == "Personalizado" and self.skin_custom_var.get().strip())
                        or (tone == "Otra foto" and self.skin_reference_image is not None))
        if tone_changes:
            lines.append("Keep the person's face identity exactly as in the first image, and keep the skin tone and the body proportions except for the adjustments listed below.")
        elif adj:
            lines.append("Keep the person's face identity and skin tone exactly as in the first image, and keep the body proportions except for the body adjustments listed below.")
        else:
            lines.append("Keep the person's face identity and skin tone exactly as in the first image, and keep the body proportions exactly as well.")
        lines.append("Only change what is listed below.")
        lines.extend([
            "STRICT REFERENCE SEPARATION: each reference controls ONLY its assigned category. General outfit, upper garment, lower garment, hairstyle, nails, makeup, background, pose, footwear and accessories must not overwrite or influence unrelated categories. Never transfer details between categories.",
            "EXACT GARMENT FIDELITY: preserve the visible garment design exactly, including original colors and color contrast, print placement and scale, logos, buttons, zippers, seams, lace, transparency, ruffles, straps, sleeves, neckline, hems, texture, fabric and embellishments. Do not beautify, modernize, simplify, redesign, symmetrize or invent details.",
            "NO INVENTED DETAILS: if a garment or accessory area is hidden, cropped, blurred or unclear, do not guess pockets, buttons, belts, ornaments, closures or construction. Reproduce only details that are actually visible; keep unclear areas simple and plausible.",
            "ACCESSORY FIDELITY AND PLACEMENT: preserve every requested earring, ring, bracelet, necklace, piercing or tattoo in its specified location, orientation and realistic scale. Do not duplicate, relocate, omit or invent accessories.",
            "NATURAL PHYSICAL INTEGRATION: fit garments to the BASE person's real anatomy and the selected pose without deforming the body. Keep straps, sleeves, waistlines and hems correctly placed. Prevent hair, hands, fingers or other objects from unnaturally intersecting clothing. Keep feet grounded with coherent contact shadows.",
            "IDENTITY AND BASE ANATOMY: preserve the BASE person's recognizable face, facial features, skin tone and natural body proportions. Never borrow or substitute the face, identity or body proportions from a reference model.",
            "POSE FIDELITY: reproduce the pose reference's body orientation, limb placement, balance and hand/foot direction while adapting it to the BASE person's own anatomy and proportions. Do not copy the pose model's body shape or distort the BASE person.",
            "LIGHTING AND IMAGE INTEGRATION: make the person and background consistent in perspective, scale, lighting direction, exposure, shadows and reflections. Keep realistic contact between feet and floor; avoid cut-out edges or a pasted-on appearance."
            "COLOR AND MATERIAL ACCURACY: preserve the exact visible colors, undertones, contrast and color placement of every reference. Do not shift colors to make the outfit more harmonious. Preserve fabric grain, weave, knit, lace, transparency, gloss, matte finish, embroidery and fine surface details; do not smooth away or replace textures."
            "BODY SHAPE AND PHOTOGRAPHIC REALISM: keep the BASE person's anatomy and proportions unchanged except for adjustments explicitly selected by the user. Clothing must follow gravity and the real body naturally, without slimming, enlarging, reshaping or beautifying the person. Match light direction, color temperature, exposure, shadows and reflections to the BASE photo and scene."
            "HAIR COLOR AND STRUCTURE: preserve the reference hair color, highlights, roots, tonal variation, texture, volume, length, layers, parting and direction. Do not recolor, mirror, flatten, inflate or restyle the hair unless a specific hair setting requests that exact change."
        ])
        lines.append("FEMININE PRESENTATION (DEFAULT): give the person a naturally feminine overall appearance while preserving the exact same recognizable identity and facial features. Remove all beard, moustache, goatee and beard shadow, including visible stubble. Apply subtle, natural everyday feminine makeup by default: a light realistic complexion, a touch of blush, softly defined eyes and brows, and a subtle natural lip tint. Keep it understated and photorealistic. If a dedicated makeup reference is provided, follow it for the makeup style while retaining the clean-shaven feminine finish.")

        # Ropa
        ctype = self.clothing_var.get() or "Otros"
        bits = [b for b in (
            f"length: {self._en(GARMENT_LENGTH_EN, self.garment_length_var.get())}" if self._en(GARMENT_LENGTH_EN, self.garment_length_var.get()) else "",
            f"sleeves: {self._en(SLEEVE_EN, self.sleeves_var.get())}" if self._en(SLEEVE_EN, self.sleeves_var.get()) else "",
        ) if b]
        if self.slots["ropa"].image is not None:
            n = ref(FILE_NAMES["ropa"], NAMES["ropa"], self.slots["ropa"].image)
            text = f"- CLOTHING: carefully inspect image {n} ({FILE_NAMES['ropa']}) and take ONLY the outfit details: garment type, silhouette, cut, neckline, straps/sleeves, length, colors, fabric, texture, pattern, seams and visible trims. Recreate those details faithfully, fitting the clothes naturally to the BASE person's body and pose. Do not copy the reference person's identity, face, body, pose or background."
            if ctype != "Otros":
                text += f" Garment type: {CLOTHING_EN.get(ctype, ctype)}."
            if bits:
                text += f" These details take priority over the reference: {', '.join(bits)}."
        else:
            text = f"- CLOTHING: replace the {old_clothes} with {CLOTHING_EN.get(ctype, 'an appropriate outfit')}"
            text += f" ({', '.join(bits)})." if bits else "."
        if self.avoid_cleavage_var.get():
            text += " Use a closed, modest neckline (nothing deep or open at the chest)."
        lines.append(text)
        if self.slots["parte_arriba"].image is not None:
            n = ref(FILE_NAMES["parte_arriba"], NAMES["parte_arriba"], self.slots["parte_arriba"].image)
            lines.append(f"- UPPER-BODY CLOTHING: use image {n} ({FILE_NAMES['parte_arriba']}) only for the upper garment ({self.upper_clothing_var.get()}). Reproduce its exact cut, neckline, sleeves/straps, length, fit, color, fabric, texture, pattern and details. Do not copy the reference person or background.")
        if self.slots["parte_abajo"].image is not None:
            n = ref(FILE_NAMES["parte_abajo"], NAMES["parte_abajo"], self.slots["parte_abajo"].image)
            lines.append(f"- LOWER-BODY CLOTHING: use image {n} ({FILE_NAMES['parte_abajo']}) only for the lower garment ({self.lower_clothing_var.get()}). Reproduce its exact cut, waist, rise, length, fit, color, fabric, texture, pattern and details. Do not copy the reference person or background.")

        # Pelo
        color = self.hair_color_var.get()
        if color == "Personalizado":
            color_en = f"approximately {self.hair_custom_var.get().strip()}" if self.hair_custom_var.get().strip() else ""
        else:
            color_en = self._en(HAIR_COLOR_EN, color)
        bits = [b for b in (
            f"bangs: {self._en(BANGS_EN, self.bangs_var.get())}" if self._en(BANGS_EN, self.bangs_var.get()) else "",
            f"style: {self._en(HAIRSTYLE_EN, self.hairstyle_var.get())}" if self._en(HAIRSTYLE_EN, self.hairstyle_var.get()) else "",
            f"length: {self._en(HAIR_LENGTH_EN, self.hair_length_var.get())}" if self._en(HAIR_LENGTH_EN, self.hair_length_var.get()) else "",
        ) if b]
        if self.slots["peinado"].image is not None:
            n = ref(FILE_NAMES["peinado"], NAMES["peinado"], self.slots["peinado"].image)
            what = "cut, length, texture" if color_en else "cut, length, color, texture"
            text = f"- HAIRSTYLE — EXACT REFERENCE MATCH: inspect image {n} ({FILE_NAMES['peinado']}) and reproduce the hairstyle as faithfully as possible on the BASE person. Preserve the EXACT same hairstyle layout and direction shown in the reference: which side the parting is on, the precise parting line, which side the hair falls toward, the direction and sweep of the fringe/front strands, asymmetry, volume distribution, silhouette, length, layers, texture and wave/curl pattern. If the reference has long hair swept to the LEFT or RIGHT, it MUST remain swept to that same side in the result. NEVER mirror, flip, reverse, swap sides, re-part, re-sweep, center-part, or creatively reinterpret the hairstyle. Do not move the parting or change the direction of the hair even if another arrangement seems more balanced. Treat the reference as a strict visual blueprint, not loose inspiration. Change only what is necessary to fit the BASE person's head and perspective; do not copy the reference person's face, identity or background."
        elif bits or color_en:
            text = "- HAIRSTYLE: restyle the person's hair as described."
        else:
            text = ""
        if text:
            if color_en:
                text += f" Hair color: {color_en}."
            if bits:
                text += f" These details take priority over the reference: {', '.join(bits)}."
            lines.append(text)

        # Uñas
        bits = [b for b in (
            f"length: {self._en(NAIL_LENGTH_EN, self.nail_length_var.get())}" if self._en(NAIL_LENGTH_EN, self.nail_length_var.get()) else "",
            f"shape: {self._en(NAIL_SHAPE_EN, self.nail_shape_var.get())}" if self._en(NAIL_SHAPE_EN, self.nail_shape_var.get()) else "",
            f"finish: {self._en(NAIL_FINISH_EN, self.nail_finish_var.get())}" if self._en(NAIL_FINISH_EN, self.nail_finish_var.get()) else "",
        ) if b]
        if self.slots["unas"].image is not None:
            n = ref(FILE_NAMES["unas"], NAMES["unas"], self.slots["unas"].image)
            text = f"- NAILS: apply the nail design (shape, length, color, pattern) shown in image {n} ({FILE_NAMES['unas']}) to the person's fingernails, if they are visible."
            if bits:
                text += f" These details take priority over the reference: {', '.join(bits)}."
            lines.append(text)
        elif bits:
            lines.append(f"- NAILS: give the person's fingernails this look: {', '.join(bits)} (only if the nails are visible).")

        # Fondo y pose
        bg_text = self.background_text.get().strip()
        if self.slots["fondo"].image is not None:
            n = ref(FILE_NAMES["fondo"], NAMES["fondo"], self.slots["fondo"].image)
            text = f"- BACKGROUND: inspect image {n} ({FILE_NAMES['fondo']}) and use ONLY its environment: room/location, wall and floor details, furniture, objects, colors, layout, perspective, camera viewpoint and lighting mood. Recreate that setting around the BASE person; do not copy people or clothing from the reference."
            if bg_text:
                text += f" Also follow this description: {bg_text}."
            lines.append(text + f" Adjust the lighting, shadows and color on the person so it looks natural and photorealistic. Do not copy any people that appear in image {n}.")
        elif bg_text:
            lines.append(f"- BACKGROUND: place the person in this setting: {bg_text}. Adjust the lighting, shadows and color on the person so it looks natural and photorealistic.")
        pose_text = self.pose_text.get().strip()
        if self.slots["pose"].image is not None:
            n = ref(FILE_NAMES["pose"], NAMES["pose"], self.slots["pose"].image)
            text = f"- POSE: inspect image {n} ({FILE_NAMES['pose']}) and take ONLY the body pose: torso orientation, weight distribution, hip/shoulder angle, arm and hand placement, leg spacing/bend, foot direction and head angle. Adapt it plausibly to the BASE person's anatomy; do not copy the reference person's identity, face, body shape, clothes or background."
            if pose_text:
                text += f" Also follow this description: {pose_text}."
            lines.append(text + " Use that image only as a pose reference: do not copy that person's face, body, clothes or background.")
        elif pose_text:
            lines.append(f"- POSE: change the person's pose to this: {pose_text}.")

        # Calzado y maquillaje
        if self.slots["calzado"].image is not None:
            n = ref(FILE_NAMES["calzado"], NAMES["calzado"], self.slots["calzado"].image)
            lines.append(f"- SHOES: inspect image {n} ({FILE_NAMES['calzado']}) and take ONLY the footwear design: shoe/sandal type, color, material, straps, heel/sole, buckles and visible details. Fit it correctly to the BASE person's feet and pose; do not copy anything else from the reference.")
        if self.slots["maquillaje"].image is not None:
            n = ref(FILE_NAMES["maquillaje"], NAMES["maquillaje"], self.slots["maquillaje"].image)
            lines.append(f"- MAKEUP: inspect image {n} ({FILE_NAMES['maquillaje']}) and take ONLY the makeup details: complexion finish, blush placement/tone, eye-shadow colors, eyeliner shape, mascara/lash definition, eyebrow grooming and lip color/finish. Adapt them to the BASE person's own facial features and skin tone; do not copy the reference person's identity. Keep the result wearable and natural.")

        # Accesorios
        for item in self.accessories:
            n = ref(item["filename"], f'{item["kind"]}: {item["label"]}', item["image"])
            lines.append(accessory_prompt_en(item["kind"], item.get("location", ""), item["filename"], n))
            if item["kind"] == "Tatuaje":
                lines.append(f"TATTOO DESIGN: {item['label']}.")

        # Tono de piel
        tone = self.skin_tone_var.get()
        if tone == "Más claro":
            lines.append("- SKIN TONE: make the skin tone slightly lighter, keeping natural, even shading.")
        elif tone == "Más oscuro":
            lines.append("- SKIN TONE: make the skin tone slightly darker, keeping natural, even shading.")
        elif tone == "Personalizado" and self.skin_custom_var.get().strip():
            lines.append(f"- SKIN TONE: use a skin tone approximately {self.skin_custom_var.get().strip()}, applied naturally and evenly, keeping texture and shadows.")
        elif tone == "Otra foto" and self.skin_reference_image is not None:
            n = ref("tono_piel_referencia.jpg", "referencia exclusiva para el tono de piel", self.skin_reference_image)
            lines.append(f"- SKIN TONE: take ONLY the skin tone from image {n} (tono_piel_referencia.jpg), adapted naturally to the lighting of the first image. Do not copy anything else from it.")

        # Ajustes corporales
        lines.extend(adj)

        if order:
            lines.append("REFERENCE-BY-REFERENCE ANALYSIS (IMPORTANT): inspect every attached reference separately before editing. For each image, identify precisely which visible features belong to its assigned category and transfer ONLY those features. Clothing reference = clothing construction, cut, colors, fabric and pattern; hairstyle reference = hair only; nails reference = nail shape/design only; background reference = setting and scene only; pose reference = body position only; shoes reference = footwear only; makeup reference = makeup only; accessories = the specific item only. Never borrow the reference person's identity, face or unrelated body/clothing/background details. Do not guess details hidden by blur, cropping or obstruction; reproduce only what is genuinely visible.")
        lines.append("Everything must remain fully clothed, tasteful and non-explicit: the clothing stays on and covers the body naturally.")
        if not self.base_is_normal:
            lines.append("If any chroma-colored areas (face-covering, hands, feet) remain after the changes, replace them with natural skin or matching clothing.")
        if extra:
            lines.append(f"Additional instructions from the user: {extra}")
        lines.append("FINAL CHECK: before finishing, review hands, fingers, nails, ears, hair, fabrics, jewelry placement, shoes, lighting and shadows. No extra fingers, no duplicated jewelry, no deformed details, no cut-out edges and no inconsistent perspective. Do not invent details that cannot be seen in the references.")
        lines.extend(self.closing_lines_en(base_w, base_h))
        return "\n".join(lines), order

    # ------------------------------------------------------------------
    # MENSAJE DETALLADO (en español)
    def build_prompt_detailed(self):
        """Genera un prompt completo en español y devuelve las referencias en orden de subida."""
        adj = self.adjustment_lines()
        base = self.slots["base"].image
        base_width, base_height = base.size
        base_filename = "mano.jpg" if self.base_is_normal and self.base_description.lower() == "solo uñas" else ("original.jpg" if self.base_is_normal else "mono.jpg")
        order = []
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            lines = [
                self.image_tool_line(),
                f"FOTO BASE: {base_filename} es la fotografía original de la mano y debe editarse directamente. Devuelve esa misma fotografía modificada.",
                "EDICIÓN DE UÑAS SOBRE LA MANO DE LA FOTO BASE. No generes una persona nueva ni una mano distinta.",
                "Conserva exactamente la mano original, sus dedos, articulaciones, tono y textura de piel, anatomía, pose, perspectiva, iluminación y encuadre.",
                "Modifica únicamente las uñas. No cambies la forma ni el tamaño de los dedos, no añadas ni elimines dedos y no alteres el resto de la fotografía.",
            ]
            if self.slots["unas"].image is not None:
                order.append({"filename": FILE_NAMES["unas"], "label": NAMES["unas"], "image": self.slots["unas"].image})
                lines.append(f"REFERENCIA DE UÑAS: {FILE_NAMES['unas']} es la imagen de referencia. Úsala como prioridad absoluta para reproducir colores, tonos, diseño, acabado y decoración. No copies la mano de la referencia, solo el estilo de las uñas.")
            else:
                lines.append("No hay una foto de referencia de uñas: crea un diseño armonioso y realista, sin modificar nada más.")
            nail_desc = self.nail_description()
            if nail_desc:
                lines.append(f"AJUSTES DE UÑAS SELECCIONADOS EN LA APLICACIÓN ({nail_desc}). Tienen prioridad sobre la referencia en esos aspectos; en lo demás, sigue la referencia.")
            extra = self.extra.get("1.0", "end").strip()
            if extra:
                lines.append(f"INSTRUCCIONES ADICIONALES DEL USUARIO (también deben cumplirse): {extra}")
            lines.append(self.output_format_line())
            return "\n".join(lines), order

        # ---- Modo exclusivo de peinado
        if self.base_is_normal and self.base_description.lower() == "solo peinado":
            lines = [
                self.image_tool_line(),
                f"FOTO BASE: {base_filename} es la fotografía original que debes editar directamente.",
                "MODO SOLO PEINADO: modifica exclusivamente el cabello de la persona de la foto BASE. No generes otra persona ni una imagen nueva.",
                "Conserva exactamente la identidad, rostro, rasgos faciales, expresión, piel, cuerpo, ropa, pose, manos, fondo, iluminación, perspectiva, encuadre y composición de la foto BASE.",
            ]
            if self.slots["peinado"].image is not None:
                order.append({"filename": FILE_NAMES["peinado"], "label": NAMES["peinado"], "image": self.slots["peinado"].image})
                lines.append(
                    f"REFERENCIA DE PEINADO: {FILE_NAMES['peinado']} es la referencia exclusiva para el cabello. "
                    "Reproduce fielmente corte, longitud, raya, dirección, distribución de mechones, silueta, volumen, capas, textura y patrón de ondas/rizos. "
                    "No espejes, inviertas ni reinterpretes el peinado. No copies el rostro ni la identidad de la persona de referencia."
                )
            color = self.hair_color_var.get()
            if color == "Personalizado" and self.hair_custom_var.get().strip():
                lines.append(f"COLOR DEL PELO: cambia únicamente el color del cabello a {self.hair_custom_var.get().strip()}, conservando su estructura.")
            elif color != AUTO:
                lines.append(f"COLOR DEL PELO: cambia únicamente el color del cabello a {color}, conservando su estructura.")
            hair_desc = self.hair_description()
            if hair_desc:
                lines.append(f"AJUSTES DE PEINADO: {hair_desc}.")
            extra = self.extra.get("1.0", "end").strip()
            if extra:
                lines.append(f"INSTRUCCIONES ADICIONALES: {extra}")
            lines.extend([
                "No retoques ni modifiques ninguna zona ajena al cabello. Si un detalle no se ve en la referencia, no lo inventes.",
                f"Conserva orientación, encuadre y resolución de la BASE ({base_width} × {base_height} píxeles).",
                self.output_format_line(),
                "REALIZA AHORA LA EDICIÓN DEL CABELLO Y DEVUELVE LA MISMA FOTOGRAFÍA MODIFICADA.",
            ])
            return "\n".join(lines), order

        lines = [
            self.image_tool_line(),
            "TAREA DE EDICIÓN FOTOGRÁFICA. Sigue cuidadosamente estas instrucciones y el listado de referencias. Usa los nombres exactos de los archivos para identificar cada imagen.",
            "ANÁLISIS VISUAL OBLIGATORIO DE CADA REFERENCIA: antes de editar, examina una por una todas las fotografías adjuntas. Para cada archivo, identifica qué elemento concreto se debe extraer y describe mentalmente sus rasgos visibles con precisión (forma, color, material, textura, proporciones, posición, orientación, detalles y contexto pertinente). Transfiere únicamente esos rasgos a la categoría asignada a esa foto. No mezcles referencias ni copies accidentalmente la identidad, rostro, cuerpo, ropa o fondo de una persona de otra categoría. Si un detalle no se distingue claramente, no lo inventes: conserva solo lo que realmente se ve.",
            "SEPARACIÓN ESTRICTA DE REFERENCIAS: cada fotografía controla exclusivamente su categoría. Ropa general, parte superior, parte inferior, peinado, uñas, maquillaje, fondo, pose, calzado y accesorios no pueden modificar ni sustituir elementos de otras categorías. No transfieras detalles entre referencias.",
            "FIDELIDAD EXACTA DE LAS PRENDAS: conserva colores y contrastes originales, estampados y su posición/escala, logotipos, botones, cremalleras, costuras, encajes, transparencias, volantes, tirantes, mangas, escote, bajos, tejido, textura y adornos visibles. No embellezcas, modernices, simplifiques, rediseñes, simetrices ni reinterpretes las prendas.",
            "NO INVENTAR DETALLES: si una zona está tapada, fuera del recorte, borrosa o no se distingue, no inventes bolsillos, botones, cinturones, cierres, adornos ni construcciones. Reproduce solo lo realmente visible y mantén sencillas las zonas inciertas.",
            "FIDELIDAD Y COLOCACIÓN DE ACCESORIOS: conserva cada pendiente, anillo, pulsera, collar, piercing o tatuaje solicitado en su ubicación, orientación y escala correctas. No dupliques, desplaces, omitas ni inventes accesorios.",
            "INTEGRACIÓN FÍSICA NATURAL: adapta las prendas a la anatomía real de la persona BASE y a la pose sin deformar el cuerpo. Coloca correctamente tirantes, mangas, cintura y bajos. Evita que pelo, manos o dedos atraviesen la ropa de forma antinatural. Mantén los pies apoyados en el suelo con sombras de contacto coherentes.",
            "IDENTIDAD Y ANATOMÍA DE LA BASE: conserva el rostro reconocible, rasgos faciales, tono de piel y proporciones corporales naturales de la persona BASE. Nunca sustituyas su cara, identidad o complexión por las de una modelo de referencia.",
            "FIDELIDAD DE LA POSE: reproduce orientación corporal, posición de extremidades, equilibrio y dirección de manos y pies de la referencia de pose, adaptándolos a la anatomía y proporciones propias de la persona BASE. No copies la complexión de la modelo de pose ni deformes a la persona BASE.",
            "INTEGRACIÓN DE LUZ Y ESCENA: iguala perspectiva, escala, dirección de luz, exposición, sombras y reflejos entre persona y fondo. Mantén los pies en contacto realista con el suelo y evita bordes recortados o aspecto de imagen pegada.",
            "REALISMO FOTOGRÁFICO PRIORITARIO: el resultado debe parecer una fotografía real tomada con cámara, no una imagen sintética ni una ilustración. Conserva textura de piel, poros y pequeñas irregularidades naturales; respeta anatomía, proporciones, gravedad, caída de tejidos, reflejos, iluminación, sombras y perspectiva. Evita piel de plástico, retoque excesivo, simetría artificial, maquillaje exagerado, contornos irreales, manos deformes y aspecto CGI.",
            "APARIENCIA FEMENINA PREDETERMINADA: presenta a la misma persona con una apariencia general naturalmente femenina, conservando su identidad reconocible, estructura facial y rasgos propios. Elimina por completo barba, bigote, perilla y sombra de barba, incluido cualquier rastro de vello incipiente. Aplica por defecto maquillaje femenino natural de diario: piel con acabado ligero y realista, un toque suave de colorete, ojos y cejas ligeramente definidos y labios con un tono natural. Debe apreciarse un acabado femenino incluso sin foto de maquillaje, pero sin maquillaje intenso, filtros ni piel artificial. Si se aporta una referencia específica de maquillaje, sigue esa referencia para el estilo de maquillaje, manteniendo el rostro afeitado y la apariencia femenina.",
            f"IMAGEN BASE: {base_filename} es la única fotografía original que debes editar. Es la fuente de identidad, rostro, tono de piel, anatomía, proporciones corporales (salvo los ajustes expresamente seleccionados) y detalle fotográfico. Edita directamente esta fotografía; no recrees a la persona desde cero.",
            f"CALIDAD Y RESOLUCIÓN: la imagen BASE mide {base_width} × {base_height} píxeles. Conserva su proporción, orientación, encuadre y todos los detalles. Solicita como mínimo las mismas dimensiones o una resolución superior. No reduzcas deliberadamente el tamaño, no recortes ni disminuyas la calidad. Utiliza la máxima resolución y calidad disponibles, dentro de los límites del modelo de imagen.",
            f"REFERENCIAS Y PRIORIDADES: {base_filename} es siempre la fuente principal de identidad, rostro y anatomía. Una fotografía específica subida para una categoría tiene prioridad ABSOLUTA para esa categoría. Si también hay texto, combina ambos. Nunca sustituyas una referencia específica por detalles de otra imagen.",
            "Si una categoría no tiene foto específica, busca primero detalles útiles en la foto BASE SOLO si se indicó que la persona lleva ropa normal; después examina las demás referencias no base. Si la BASE lleva mono chroma, no la uses como inspiración de estilo. Si no hay ejemplos útiles, crea una solución coherente con las elecciones de la aplicación, sin añadir elementos inesperados.",
        ]
        if self.base_is_normal:
            lines.append(f"TIPO DE FOTO SIN CHROMA INDICADO POR EL USUARIO: {self.base_description or 'persona con ropa normal'}.")
            if self.base_description.lower() == "solo uñas":
                lines.append("MODO MANO / UÑAS: la fotografía base muestra una mano. No conviertas la mano en mono chroma ni generes una persona de cuerpo entero. Conserva mano, dedos, anatomía, tono de piel, encuadre y pose originales. Edita únicamente las uñas siguiendo la referencia específica y las instrucciones de uñas; no cambies nada más de la imagen.")
            else:
                lines.append("PASO PREVIO OBLIGATORIO — CONVERTIR LA ROPA EN MONO CHROMA: sustituye las prendas de la persona por un mono enterizo verde chroma uniforme y mate. Conserva identidad, rostro, cabello, piel visible, anatomía, proporciones, postura, manos, pies, iluminación, encuadre y fondo. No conviertas la piel en verde. El mono es una base técnica temporal, no el vestuario final.")
                lines.append("PASO SIGUIENTE — APLICAR EL ESTILISMO: después de establecer la base chroma, aplica todos los cambios solicitados. El resultado final no debe mostrar el mono chroma, salvo que se haya pedido expresamente.")

        def add_ref(filename, label, image):
            number = len(order) + 2
            order.append({"filename": filename, "label": label, "image": image})
            lines.append(f"IMAGEN DE REFERENCIA {number}: {filename} — {label}.")
            return number

        if self.skin_tone_var.get() == "Otra foto" and self.skin_reference_image is not None:
            add_ref("tono_piel_referencia.jpg", "referencia exclusiva para el tono de piel", self.skin_reference_image)
            lines.append("TONO DE PIEL: utiliza la fotografía tono_piel_referencia.jpg exclusivamente como referencia cromática para el tono de piel. No copies su identidad, rostro, cuerpo, pose, ropa ni iluminación.")

        slot_ref = {}
        for key in ("ropa", "parte_arriba", "parte_abajo", "peinado", "unas", "fondo", "pose", "calzado", "maquillaje"):
            img = self.slots[key].image
            if img is not None:
                slot_ref[key] = add_ref(FILE_NAMES[key], NAMES[key], img)

        accessory_refs = []
        for item in self.accessories:
            description = f'{item["kind"]}: {item["label"]}'
            if item["location"]:
                description += f' · ubicación: {item["location"]}'
            n = add_ref(item["filename"], description, item["image"])
            accessory_refs.append((item, n))

        def category_rule(title, key, description="", detail=""):
            filename = FILE_NAMES.get(key)
            n = slot_ref.get(key)
            desc = description.strip()
            if n and desc:
                lines.append(f"{title}: utiliza {filename} (imagen de referencia {n}) como referencia visual principal Y sigue también esta descripción escrita: {desc}. {detail}")
            elif n:
                lines.append(f"{title}: utiliza {filename} (imagen de referencia {n}) como referencia visual principal y prioritaria. {detail}")
            elif desc:
                lines.append(f"{title}: no se ha proporcionado una fotografía específica; sigue esta descripción escrita: {desc}. Examina también las demás imágenes que no sean la BASE para encontrar detalles complementarios visibles. {detail}")
            else:
                base_fallback = " También puedes utilizar los detalles visibles de la foto BASE porque muestra ropa normal." if self.base_is_normal else " No utilices la BASE como referencia de estilo porque muestra un mono chroma."
                lines.append(f"{title}: no se ha proporcionado fotografía específica ni descripción escrita. {base_fallback} Busca además ejemplos en las demás referencias y utiliza únicamente detalles que realmente se vean. Si no hay ejemplos útiles, elige una solución discreta y coherente con las elecciones marcadas. {detail}")

        clothing_type = self.clothing_var.get() or "Otros"
        clothing_detail = f"El tipo de prenda identificado en la referencia es {clothing_type}. Usa esta clasificación para entender la estructura general de la ropa: Vestido = una sola prenda tipo vestido; Conjunto = varias prendas coordinadas; Bikini = conjunto de dos piezas de baño; Bañador = una sola pieza de baño; Falda y top = falda más parte superior; Pantalón y top = pantalón más parte superior; Conjunto deportivo = ropa deportiva coordinada; Mono = prenda de una sola pieza tipo jumpsuit. Si es Otros, interpreta la ropa a partir de lo que realmente se ve. Esta etiqueta sirve para situar la referencia, pero NO debe sustituir ni inventar detalles: respeta fielmente el diseño, corte, color, tejido y demás características visibles en la foto. No cambies la categoría por otra."
        if self.avoid_cleavage_var.get():
            clothing_detail += " EVITAR ESCOTE: diseña la prenda sin escote pronunciado ni abertura que exponga el pecho; utiliza un corte cerrado o discreto, sin alterar el tamaño de pecho elegido."
        clothing_detail += " Examina la referencia de ropa con atención y extrae solo la prenda: tipo, silueta, patrón de corte, escote, tirantes/mangas, largo, ajuste, colores, tejido, brillo, textura, estampado, costuras y adornos visibles. No copies a la persona, su cara, su cuerpo ni el fondo de esa referencia. Sustituye el mono chroma por la prenda o conjunto generado y ajústalo a la anatomía y pose reales de la BASE."
        if self.base_is_normal and self.slots["ropa"].image is None and clothing_type == "Otros":
            clothing_detail += " Como no hay una foto específica de ropa y se ha seleccionado Otros, toma la ropa visible en la foto BASE como referencia principal de estilo, sin copiarla de forma obligatoria si otras referencias aportan un conjunto más claro."
        clothing_desc = self.clothing_description()
        if clothing_desc:
            clothing_detail += " Los ajustes de largo y mangas seleccionados en la aplicación tienen prioridad sobre la referencia en esos aspectos."
        category_rule("ROPA GENERAL", "ropa", clothing_desc, clothing_detail)
        upper_detail = (
            f"La prenda superior está clasificada como {self.upper_clothing_var.get()}. "
            "La fotografía es la autoridad principal: identifica y reproduce exactamente la prenda que aparece, sin sustituirla por otra. Respeta su tipo y construcción real: si es crop top/crop, debe seguir siendo corto y dejar visible la misma zona de cintura/abdomen; si es un top de tirantes, conserva los tirantes y su anchura/posición; si es palabra de honor, manga corta, manga larga, asimétrica, body, camiseta u otro diseño, conserva exactamente esa configuración. No añadas mangas, no quites tirantes, no conviertas una prenda corta en larga ni al revés, no cierres ni abras el escote y no cambies el largo, la cobertura o el ajuste. Copia fielmente también el corte, escote, mangas o tirantes, largo, ajuste, color, tejido, textura, estampado, costuras y adornos visibles. La etiqueta de tipo es solo orientativa y NUNCA debe imponerse sobre lo que se ve en la foto. "
            "Aplica únicamente a la parte superior del cuerpo. No copies la persona ni el fondo."
        )
        lower_detail = (
            f"La prenda inferior está clasificada como {self.lower_clothing_var.get()}. "
            "Utiliza esta etiqueta solo para identificar el tipo; copia fielmente de la fotografía el corte, cintura, tiro, largo, ajuste, color, tejido, textura, estampado, costuras y adornos. "
            "Aplica únicamente a la parte inferior del cuerpo. No copies la persona ni el fondo."
        )
        category_rule("PARTE DE ARRIBA", "parte_arriba", "", upper_detail)
        category_rule("PARTE DE ABAJO", "parte_abajo", "", lower_detail)
        hair_color = self.hair_color_var.get()
        if hair_color == "Personalizado":
            hair_color = self.hair_custom_var.get().strip() or "un color personalizado que deberá concretarse"
        hair_detail = "La referencia de PEINADO es un patrón visual ESTRICTO que debe reproducirse, no una inspiración libre. Conserva exactamente la disposición y dirección del cabello que aparecen en la imagen: lado concreto donde está la raya, recorrido y posición de la línea de la raya, hacia qué lado cae o se peina el cabello, dirección del flequillo y de los mechones delanteros, asimetría, silueta, reparto del volumen, longitud, capas, textura y ondas/rizos. Si el cabello largo cae o está peinado hacia la izquierda o la derecha en la referencia, debe caer hacia ESE MISMO LADO en el resultado. PROHIBIDO espejar, invertir, cambiar de lado, cambiar la raya, crear una raya centrada o reinterpretar libremente el peinado. No cambies la dirección del cabello para hacerlo más simétrico o estético. Replica la referencia con fidelidad y adapta solo lo imprescindible a la cabeza y perspectiva de la persona BASE. Extrae únicamente los rasgos capilares visibles; no copies la identidad, rostro ni fondo de la persona de referencia."
        if hair_color != "Automático":
            hair_detail += f" COLOR DE PELO SELECCIONADO: {hair_color}. Si es un código hexadecimal, úsalo como referencia cromática aproximada. Mantén el corte, forma, longitud y peinado de la referencia y modifica únicamente el color del cabello."
        hair_desc = self.hair_description()
        if hair_desc:
            hair_detail += " Los ajustes de flequillo, peinado y longitud seleccionados en la aplicación tienen prioridad sobre la referencia en esos aspectos."
        category_rule("PEINADO", "peinado", hair_desc, hair_detail)
        nail_desc = self.nail_description()
        nail_detail = "Analiza la referencia de uñas y reproduce únicamente los rasgos visibles del diseño: forma, longitud, color, acabado, patrón, decoración y distribución en cada uña. No copies la mano, dedos ni tono de piel de la referencia."
        if nail_desc:
            nail_detail += " Los ajustes de longitud, forma y acabado seleccionados en la aplicación tienen prioridad sobre la referencia en esos aspectos."
        category_rule("UÑAS", "unas", nail_desc, nail_detail)
        category_rule("MAQUILLAJE", "maquillaje", detail="Examina la referencia y extrae únicamente los elementos de maquillaje que se vean: acabado de la base, colorete y su colocación, tonos y difuminado de sombras, delineado, máscara/pestañas, cejas y color/acabado de labios. Adáptalos a los rasgos faciales y tono de piel de la persona BASE; no copies la identidad de la persona de referencia. El acabado debe ser favorecedor, femenino si corresponde al estilo solicitado, sutil y fotográficamente natural, sin efecto de filtro.")
        category_rule("CALZADO", "calzado", detail="Utiliza un calzado adecuado y conserva los detalles visibles de su diseño. Colócalo correctamente en los pies.")
        if accessory_refs:
            for item, n in accessory_refs:
                lines.append(accessory_prompt_es(item["kind"], item.get("location", ""), item["filename"], n))
                if item["kind"] == "Tatuaje":
                    lines.append(f"DISEÑO DEL TATUAJE: {item['label']}.")
        else:
            lines.append("ACCESORIOS Y JOYERÍA: no añadas piezas innecesarias ni inventes piercings o tatuajes.")

        category_rule(
            "FONDO", "fondo", self.background_text.get(),
            "Analiza la foto de fondo y extrae únicamente el escenario: ubicación/interior, paredes, suelo, muebles, objetos, distribución, paleta de color, perspectiva, punto de vista de cámara y tipo/dirección de luz. Si también hay texto, combínalo. Integra a la persona ajustando escala, perspectiva, iluminación, sombras y reflejos. No copies a las personas que aparezcan en la referencia."
        )
        category_rule(
            "POSE CORPORAL", "pose", self.pose_text.get(),
            "Analiza la foto de pose y extrae únicamente la postura: orientación del torso, distribución del peso, inclinación de hombros y caderas, posición de brazos/manos, separación y flexión de piernas, dirección de los pies y ángulo de cabeza. Adapta la postura a la anatomía real de la persona BASE. Si también hay texto, combínalo. No copies la identidad, rostro, complexión, ropa ni fondo de la persona de referencia."
        )

        lines.append("FIDELIDAD OBLIGATORIA: conserva la identidad, rostro y rasgos faciales de la persona. No cambies las proporciones corporales por iniciativa propia. Solo modifica las características corporales que estén expresamente seleccionadas en los controles de la aplicación.")
        lines.append("AFEITADO OBLIGATORIO EN TODAS LAS FOTOS: el resultado final debe mostrar siempre el rostro completamente afeitado, sin barba, bigote, perilla ni sombra de barba, aunque la casilla de vello facial no esté marcada. Mantén textura de piel realista y evita el suavizado artificial.")
        if adj:
            lines.append("AJUSTES CORPORALES Y DE ASPECTO SELECCIONADOS EN LA APLICACIÓN:")
            lines.extend(adj)
            intensity_text = {
                "Sutil": "sutil: cambios discretos pero visibles, muy naturales",
                "Moderada": "moderada: cambios claramente visibles, naturales y proporcionados",
                "Marcada": "marcada: cambios muy evidentes, sin deformar la anatomía ni resultar irreales",
            }.get(self.intensity_var.get(), "moderada: cambios claramente visibles, naturales y proporcionados")
            lines.append(f"INTENSIDAD DE LOS CAMBIOS CORPORALES: {intensity_text}.")
        lines.extend([
            "ELIMINACIÓN DEL CHROMA: elimina todos los restos de color verde, azul u otro color de chroma, incluidos los que queden en la ropa, cubiertas del rostro, manos o pies. Sustitúyelos por piel natural o por la ropa seleccionada, según corresponda.",
            "COHERENCIA DEL CONJUNTO: coordina colores, materiales, texturas y acabados de ropa, cabello, uñas, maquillaje, joyería y calzado. La armonía nunca debe imponerse sobre una referencia específica o una instrucción escrita. Adapta toda la ropa a la pose y anatomía reales de la persona de la BASE.",
            "REALISMO Y REVISIÓN FINAL: conserva anatomía y proporciones realistas. Revisa manos, dedos, uñas, orejas, cabello, tejidos, colocación de joyas, calzado, iluminación y sombras. Los pendientes van en las orejas, los anillos en los dedos y las pulseras en las muñecas. Mantén poros y textura cutánea natural, variaciones reales de luz y pequeñas imperfecciones; evita piel artificial o plastificada, retoque excesivo, bordes recortados, perspectivas incoherentes, dedos de más, joyas duplicadas y detalles deformes. Si una referencia está borrosa o no permite distinguir un detalle, utiliza únicamente lo que realmente pueda verse; no inventes detalles que no se aprecian.",
            "FIDELIDAD CROMÁTICA Y DE MATERIALES: conserva los tonos exactos, matices, contraste y distribución de color de cada referencia. No cambies colores para armonizar el conjunto. Reproduce la textura real del tejido y sus detalles finos: trama, punto, encaje, transparencias, brillo, acabado mate, bordados y relieve; no alises ni sustituyas las superficies.",
            "PROPORCIONES Y CAÍDA NATURAL: conserva la anatomía y las proporciones de la persona BASE, salvo los ajustes expresamente seleccionados. No estilices, adelgaces, ensanches ni embellezcas el cuerpo por iniciativa propia. La ropa debe seguir la gravedad y adaptarse al cuerpo sin deformaciones.",
            "COHERENCIA DE ILUMINACIÓN: integra persona, ropa, cabello y fondo con la dirección y temperatura de luz, exposición, sombras de contacto y reflejos coherentes con la fotografía BASE y la escena. Evita iluminación plana, halos y aspecto de recorte.",
            "FIDELIDAD DEL CABELLO: conserva el color de referencia, raíces, mechas, variaciones tonales, textura, volumen, longitud, capas, raya y dirección. No recolorees, espejes, aplastes, infles ni reinterpretes el peinado, salvo que un ajuste específico solicite exactamente ese cambio.",
            "Mantén un resultado elegante, realista y completamente vestido. No alteres la identidad de la persona. No añadas objetos ajenos ni cambies categorías que se hayan especificado expresamente.",
        ])
        extra = self.extra.get("1.0", "end").strip()
        if extra:
            lines.append(f"INSTRUCCIONES ADICIONALES DEL USUARIO (también deben cumplirse): {extra}")
        lines.append(self.output_format_line())
        lines.append(f"EJECUCIÓN Y ENTREGA: edita ahora los archivos adjuntos y devuelve una única imagen final fotorrealista basada en {base_filename}. No respondas ofreciendo redactar otro prompt. Si no recibes realmente los archivos adjuntos, pide que se adjunten; no describas una edición que no has realizado. Respeta el formato seleccionado ({self.output_format_var.get()}); si la herramienta no permite fijar la codificación, devuelve la imagen en su formato nativo con la máxima resolución y calidad disponibles.")
        return "\n".join(lines), order

    # ------------------------------------------------------------------
    # MODO GRATUITO: PAQUETE DE FOTOS + MENSAJE

    def copy_instructions(self):
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero una fotografía base (con mono chroma o ropa normal).")
            return
        try:
            _prompt, order = self.build_prompt()
        except Exception as e:
            messagebox.showerror("No se pudo preparar la generación", f"Detalle: {e}", parent=self)
            return
        if len(order) + 1 <= 9 or (self.base_is_normal and self.base_description.lower() == "solo uñas"):
            return self._copy_instructions_single()
        part_count = (len(order) + 7) // 8
        accepted = messagebox.askokcancel(
            "Generación en varias partes",
            f"Hay {len(order) + 1} fotografías contando la foto BASE. Se dividirá en {part_count} partes.\n\n"
            "La primera parte incluirá la BASE y hasta 8 referencias; las siguientes incluirán hasta 8 referencias "
            "cada una. Copia y envía las partes en orden, siempre en la misma conversación de la IA.\n\n¿Preparar las partes?",
            parent=self,
        )
        if accepted:
            self._copy_instructions_split(order)

    def _copy_instructions_split(self, full_order):
        """Divide las referencias en bloques completos, conservando el orden de build_prompt()."""
        self.cfg["ajustes"] = {
            "pecho": self.chest_var.get(),
            "figura": self.figure_var.get(),
            "tipo_prenda": self.clothing_var.get(),
            "tipo_prenda_arriba": self.upper_clothing_var.get(),
            "tipo_prenda_abajo": self.lower_clothing_var.get(),
            "altura": self.height_var.get(),
            "complexion": self.build_var.get(),
            "tono_piel": self.skin_tone_var.get(),
            "tono_piel_personalizado": self.skin_custom_var.get(),
            "color_pelo": self.hair_color_var.get(),
            "color_pelo_personalizado": self.hair_custom_var.get(),
            "evitar_escote": self.avoid_cleavage_var.get(),
            "intensidad": self.intensity_var.get(),
            "formato_salida": self.output_format_var.get(),
            "estilo_mensaje": self.prompt_style_var.get(),
            "flequillo": self.bangs_var.get(),
            "peinado_estilo": self.hairstyle_var.get(),
            "longitud_pelo": self.hair_length_var.get(),
            "unas_longitud": self.nail_length_var.get(),
            "unas_forma": self.nail_shape_var.get(),
            "unas_acabado": self.nail_finish_var.get(),
            "largo_prenda": self.garment_length_var.get(),
            "mangas": self.sleeves_var.get(),
            **{key: var.get() for key, var in self.check_vars.items()},
        }
        save_config(self.cfg)

        chunks = split_reference_order(full_order, max_refs=8)
        saved_slots = {key: slot.image for key, slot in self.slots.items()}
        saved_accessories = list(self.accessories)
        saved_skin_reference = self.skin_reference_image
        saved_vars = {
            name: getattr(self, name).get()
            for name in (
                "chest_var", "figure_var", "height_var", "build_var", "intensity_var",
                "hair_color_var", "hair_custom_var", "bangs_var", "hairstyle_var", "hair_length_var",
                "skin_tone_var", "skin_custom_var", "nail_length_var", "nail_shape_var", "nail_finish_var",
                "clothing_var", "upper_clothing_var", "lower_clothing_var", "garment_length_var",
                "sleeves_var", "avoid_cleavage_var",
            )
        }
        saved_checks = {key: var.get() for key, var in self.check_vars.items()}
        saved_text = (self.background_text.get(), self.pose_text.get())
        parts = []
        phase_dirs = []
        base_filename = (
            "mano.jpg" if self.base_is_normal and self.base_description.lower() == "solo uñas"
            else ("original.jpg" if self.base_is_normal else "mono.jpg")
        )

        def prepare_part(keep_names, part_number):
            for key, slot in self.slots.items():
                if key != "base":
                    filename = FILE_NAMES.get(key)
                    slot.image = saved_slots[key] if filename in keep_names else None
            self.accessories = [item for item in saved_accessories if item["filename"] in keep_names]
            self.skin_reference_image = saved_skin_reference if "tono_piel_referencia.jpg" in keep_names else None

            if "peinado.jpg" not in keep_names:
                self.hair_color_var.set(AUTO)
                self.hair_custom_var.set("")
                self.bangs_var.set(AUTO)
                self.hairstyle_var.set(AUTO)
                self.hair_length_var.set(AUTO)
            if "uñas.jpg" not in keep_names:
                self.nail_length_var.set(AUTO)
                self.nail_shape_var.set(AUTO)
                self.nail_finish_var.set(AUTO)
            if "tono_piel_referencia.jpg" not in keep_names:
                self.skin_tone_var.set(SKIN_OPTIONS[0])
                self.skin_custom_var.set("")
            if "ropa.jpg" not in keep_names:
                self.clothing_var.set("Otros")
            if "parte_arriba.jpg" not in keep_names:
                self.upper_clothing_var.set(UPPER_CLOTHING_TYPES[0])
            if "parte_abajo.jpg" not in keep_names:
                self.lower_clothing_var.set(LOWER_CLOTHING_TYPES[0])
            if not any(name in keep_names for name in ("ropa.jpg", "parte_arriba.jpg", "parte_abajo.jpg")):
                self.garment_length_var.set(AUTO)
                self.sleeves_var.set(AUTO)
                self.avoid_cleavage_var.set(False)
            if "pose.jpg" not in keep_names and part_number > 1:
                self.pose_text.set("")
            if "fondo.jpg" not in keep_names and part_number > 1:
                self.background_text.set("")
            if part_number > 1:
                self.chest_var.set(CHEST_OPTIONS[0])
                self.figure_var.set(FIGURE_OPTIONS[0])
                self.height_var.set(HEIGHT_OPTIONS[0])
                self.build_var.set(BUILD_OPTIONS[0])
                self.intensity_var.set(INTENSITY_OPTIONS[1])
                for var in self.check_vars.values():
                    var.set(False)

        try:
            for part_number, chunk in enumerate(chunks, start=1):
                keep_names = {item["filename"] for item in chunk}
                prepare_part(keep_names, part_number)
                prompt, part_order = self.build_prompt()
                expected = [item["filename"] for item in chunk]
                actual = [item["filename"] for item in part_order]
                if actual != expected:
                    raise RuntimeError(
                        f"El orden de referencias de la parte {part_number} no coincide. "
                        f"Esperado: {expected}; obtenido: {actual}"
                    )
                if part_number == 1:
                    prompt += (
                        "\n\nPASO 1 — RESULTADO INTERMEDIO: aplica únicamente los cambios y referencias "
                        "incluidos en esta parte. Devuelve una imagen completa que será la BASE de la parte siguiente. "
                        "No apliques cambios cuyas referencias se han reservado para partes posteriores."
                    )
                else:
                    previous = part_number - 1
                    prompt = prompt.replace("mono.jpg", f"imagen 1 (resultado generado en la parte {previous})")
                    prompt = prompt.replace("original.jpg", f"imagen 1 (resultado generado en la parte {previous})")
                    prompt_lines = [
                        line for line in prompt.splitlines()
                        if not line.startswith("ORDEN DIRECTA:") and not line.startswith("FOTO BASE:") and not line.startswith("IMAGEN BASE:")
                    ]
                    prompt = "\n".join(prompt_lines)
                    prefix = (
                        f"PARTE {part_number} — CONTINUAR SOBRE EL RESULTADO DE LA PARTE {previous}. "
                        "Utiliza la última imagen generada en esta misma conversación como única BASE. "
                        "Los archivos adjuntos de esta parte son solo referencias, no una nueva fotografía BASE. "
                        "Conserva identidad, rostro, anatomía y todos los cambios correctos anteriores. "
                        "Aplica únicamente las instrucciones y referencias de esta parte; no reconstruyas a la persona desde cero."
                    )
                    prompt = prefix + "\n\n" + prompt
                    prompt += (
                        f"\n\nEJECUTA LA PARTE {part_number}: edita el resultado de la parte anterior con las referencias "
                        "de esta parte. Conserva los cambios previos y devuelve una sola imagen. Si falta el resultado "
                        "anterior en la conversación, solicítalo; nunca lo sustituyas por la foto original."
                    )
                parts.append((prompt, part_order))
        except Exception as e:
            messagebox.showerror("No se pudo dividir el prompt", f"No se han preparado las partes.\n\nDetalle: {e}", parent=self)
            return
        finally:
            for key, image in saved_slots.items():
                self.slots[key].image = image
            self.accessories = saved_accessories
            self.skin_reference_image = saved_skin_reference
            for name, value in saved_vars.items():
                getattr(self, name).set(value)
            for key, value in saved_checks.items():
                self.check_vars[key].set(value)
            self.background_text.set(saved_text[0])
            self.pose_text.set(saved_text[1])

        try:
            package_dir = create_model_package()
            for part_number, (prompt, part_order) in enumerate(parts, start=1):
                phase_dir = package_dir / f"Parte_{part_number}"
                phase_dir.mkdir(parents=True, exist_ok=False)
                phase_dirs.append(phase_dir)
                if part_number == 1:
                    self.slots["base"].image.convert("RGB").save(
                        phase_dir / base_filename, "JPEG", quality=100, subsampling=0, optimize=True
                    )
                for item in part_order:
                    item["image"].convert("RGB").save(
                        phase_dir / item["filename"], "JPEG", quality=100, subsampling=0, optimize=True
                    )
                (phase_dir / "mensaje.txt").write_text(prompt, encoding="utf-8")
        except Exception as e:
            messagebox.showerror("No se pudo guardar la generación", f"Detalle: {e}", parent=self)
            return

        self.last_package_dir = str(package_dir)
        try:
            self.last_package_file.write_text(self.last_package_dir, encoding="utf-8")
        except Exception:
            pass
        self.status.configure(text=f"{len(parts)} partes preparadas en: {package_dir}")
        self._show_multi_phase_window(package_dir, phase_dirs, parts)

    def _copy_phase_to_clipboard(self, phase_dir, prompt, references, step_number):
        try:
            self.clipboard_clear()
            self.clipboard_append(prompt)
            self.update()
            if os.name == "nt":
                import ctypes
                from ctypes import wintypes
                files = []
                if step_number == 1:
                    for name in ("mano.jpg", "original.jpg", "mono.jpg"):
                        base_path = phase_dir / name
                        if base_path.is_file():
                            files.append(str(base_path))
                            break
                files.extend(str(phase_dir / item["filename"]) for item in references)
                message_path = phase_dir / "mensaje.txt"
                if message_path.is_file():
                    files.append(str(message_path))
                file_data = ("\0".join(files) + "\0\0").encode("utf-16le")

                class DROPFILES(ctypes.Structure):
                    _fields_ = [("pFiles", wintypes.DWORD), ("pt_x", wintypes.LONG),
                                ("pt_y", wintypes.LONG), ("fNC", wintypes.BOOL), ("fWide", wintypes.BOOL)]
                drop = DROPFILES(ctypes.sizeof(DROPFILES), 0, 0, False, True)
                user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
                kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
                kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
                kernel32.GlobalLock.restype = ctypes.c_void_p
                kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
                user32.SetClipboardData.restype = wintypes.HANDLE
                user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
                hdrop = kernel32.GlobalAlloc(0x0002, ctypes.sizeof(drop) + len(file_data))
                if not hdrop:
                    raise OSError("No se pudo reservar memoria para las fotografías.")
                ptr = kernel32.GlobalLock(hdrop)
                if not ptr:
                    raise OSError("No se pudo acceder a la memoria de las fotografías.")
                ctypes.memmove(ptr, ctypes.byref(drop), ctypes.sizeof(drop))
                ctypes.memmove(ptr + ctypes.sizeof(drop), file_data, len(file_data))
                kernel32.GlobalUnlock(hdrop)
                text_data = (prompt + "\0").encode("utf-16le")
                htext = kernel32.GlobalAlloc(0x0002, len(text_data))
                if not htext:
                    raise OSError("No se pudo reservar memoria para el prompt.")
                tptr = kernel32.GlobalLock(htext)
                if not tptr:
                    raise OSError("No se pudo acceder a la memoria del prompt.")
                ctypes.memmove(tptr, text_data, len(text_data))
                kernel32.GlobalUnlock(htext)
                if not user32.OpenClipboard(None):
                    raise OSError("Windows no ha permitido abrir el portapapeles.")
                try:
                    user32.EmptyClipboard()
                    if not user32.SetClipboardData(15, hdrop):
                        raise OSError("No se pudieron copiar las fotografías.")
                    if not user32.SetClipboardData(13, htext):
                        raise OSError("No se pudo copiar el texto del prompt.")
                finally:
                    user32.CloseClipboard()
            self.status.configure(text=f"Parte {step_number} copiada al portapapeles.")
        except Exception as e:
            messagebox.showerror("No se pudo copiar la parte", f"Los archivos siguen guardados en:\n{phase_dir}\n\nDetalle: {e}", parent=self)

    def _show_multi_phase_window(self, package_dir, phase_dirs, parts):
        win = tk.Toplevel(self)
        win.title("Copiar generación — Cambiador")
        height = min(680, 210 + len(parts) * 44)
        win.geometry(f"520x{height}")
        win.minsize(440, 300)
        win.transient(self)
        ttk.Label(win, text=f"Generación preparada en {len(parts)} partes", font=("Segoe UI", 13, "bold")).pack(padx=16, pady=(16, 6))
        ttk.Label(
            win,
            text="Pulsa cada parte en orden y envíala en la misma conversación de la IA. La parte siguiente continúa desde el resultado anterior.",
            wraplength=480, justify="center",
        ).pack(padx=16, pady=(0, 12))
        buttons = ttk.Frame(win)
        buttons.pack(fill="both", expand=True, padx=24, pady=4)
        for index, (prompt, refs) in enumerate(parts):
            ttk.Button(
                buttons, text=f"Copiar parte {index + 1}",
                command=lambda i=index: self._copy_phase_to_clipboard(
                    phase_dirs[i], parts[i][0], parts[i][1], i + 1
                ),
            ).pack(fill="x", pady=3)
        ttk.Button(win, text="Abrir carpeta de partes", command=lambda: os.startfile(package_dir)).pack(pady=(8, 4))
        ttk.Button(win, text="Cerrar", command=win.destroy).pack(pady=(4, 12))
        self._center_window(win, self)
        win.grab_set()
        win.focus_set()

    def _copy_instructions_single(self):
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero una fotografía base (con mono chroma o ropa normal).")
            return

        self.cfg["ajustes"] = {
            "pecho": self.chest_var.get(),
            "figura": self.figure_var.get(),
            "tipo_prenda": self.clothing_var.get(),
            "tipo_prenda_arriba": self.upper_clothing_var.get(),
            "tipo_prenda_abajo": self.lower_clothing_var.get(),
            "altura": self.height_var.get(),
            "complexion": self.build_var.get(),
            "tono_piel": self.skin_tone_var.get(),
            "tono_piel_personalizado": self.skin_custom_var.get(),
            "color_pelo": self.hair_color_var.get(),
            "color_pelo_personalizado": self.hair_custom_var.get(),
            "evitar_escote": self.avoid_cleavage_var.get(),
            "intensidad": self.intensity_var.get(),
            "formato_salida": self.output_format_var.get(),
            "estilo_mensaje": self.prompt_style_var.get(),
            "flequillo": self.bangs_var.get(),
            "peinado_estilo": self.hairstyle_var.get(),
            "longitud_pelo": self.hair_length_var.get(),
            "unas_longitud": self.nail_length_var.get(),
            "unas_forma": self.nail_shape_var.get(),
            "unas_acabado": self.nail_finish_var.get(),
            "largo_prenda": self.garment_length_var.get(),
            "mangas": self.sleeves_var.get(),
            **{key: var.get() for key, var in self.check_vars.items()},
        }
        save_config(self.cfg)
        prompt, order = self.build_prompt()
        base_filename = "mano.jpg" if self.base_is_normal and self.base_description.lower() == "solo uñas" else ("original.jpg" if self.base_is_normal else "mono.jpg")
        listing = "\n".join([f"  1. {base_filename} — foto BASE original"] + [
            f'  {i}. {item["filename"]} — {item["label"]}' for i, item in enumerate(order, 2)
        ])
        try:
            package_dir = create_model_package()
            self.slots["base"].image.convert("RGB").save(
                package_dir / base_filename, "JPEG", quality=100, subsampling=0, optimize=True
            )
            for item in order:
                item["image"].convert("RGB").save(
                    package_dir / item["filename"], "JPEG", quality=100, subsampling=0, optimize=True
                )
            (package_dir / "mensaje.txt").write_text(prompt, encoding="utf-8")
        except Exception as e:
            messagebox.showerror(
                "No se pudo crear el paquete",
                "No se han podido guardar las fotografías.\n\n"
                f"Detalle: {e}\n\nComprueba que tienes permisos para escribir "
                "en la carpeta donde está el programa.",
            )
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(prompt)
            self.update()
            # En Windows, publica los archivos reales (CF_HDROP) y el prompt (CF_UNICODETEXT)
            # como dos formatos del mismo portapapeles, para que la app destino elija.
            if os.name == "nt":
                import ctypes
                from ctypes import wintypes
                files = [str(x) for x in package_dir.iterdir() if x.is_file()]
                file_data = ("\0".join(files) + "\0\0").encode("utf-16le")
                class DROPFILES(ctypes.Structure):
                    _fields_ = [("pFiles", wintypes.DWORD), ("pt_x", wintypes.LONG), ("pt_y", wintypes.LONG), ("fNC", wintypes.BOOL), ("fWide", wintypes.BOOL)]
                drop = DROPFILES(ctypes.sizeof(DROPFILES), 0, 0, False, True)
                user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
                kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
                kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
                kernel32.GlobalLock.restype = ctypes.c_void_p
                kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
                user32.SetClipboardData.restype = wintypes.HANDLE
                user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
                hdrop = kernel32.GlobalAlloc(0x0002, ctypes.sizeof(drop) + len(file_data))
                ptr = kernel32.GlobalLock(hdrop)
                ctypes.memmove(ptr, ctypes.byref(drop), ctypes.sizeof(drop))
                ctypes.memmove(ptr + ctypes.sizeof(drop), file_data, len(file_data))
                kernel32.GlobalUnlock(hdrop)
                text_data = (prompt + "\0").encode("utf-16le")
                htext = kernel32.GlobalAlloc(0x0002, len(text_data))
                tptr = kernel32.GlobalLock(htext)
                ctypes.memmove(tptr, text_data, len(text_data))
                kernel32.GlobalUnlock(htext)
                if not user32.OpenClipboard(None):
                    raise OSError("Windows no ha permitido abrir el portapapeles.")
                try:
                    user32.EmptyClipboard()
                    if not user32.SetClipboardData(15, hdrop):
                        raise OSError("No se pudieron copiar las fotografías.")
                    if not user32.SetClipboardData(13, htext):
                        raise OSError("No se pudo copiar el texto del prompt.")
                finally:
                    user32.CloseClipboard()
        except Exception as e:
            messagebox.showerror("Error con el portapapeles", f"Se preparó la carpeta, pero no se pudo copiar su contenido al portapapeles:\n{e}")
        self.last_package_dir = str(package_dir)
        try:
            self.last_package_file.write_text(self.last_package_dir, encoding="utf-8")
        except Exception:
            pass
        self.status.configure(text=f"Paquete preparado en: {package_dir}")
        messagebox.showinfo(
            "Paquete preparado",
            "La carpeta se ha preparado con todas las fotografías y mensaje.txt.\n\n"
            "IMPORTANTE: comprueba que las fotografías aparecen como archivos adjuntos en el chat de la IA. Si no aparecen automáticamente, abre esta carpeta, selecciona las imágenes y arrástralas al chat (o adjúntalas con el botón +). Después pega el texto del prompt. Pegar solo el texto NO envía las fotografías.\n\n"
            f"Carpeta: {package_dir}\n\n"
            f"Contenido: {listing}",
        )
        try:
            os.startfile(package_dir)
        except Exception:
            pass



if __name__ == "__main__":
    App().mainloop()
