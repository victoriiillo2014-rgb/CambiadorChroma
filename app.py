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

from PIL import Image, ImageGrab, ImageTk



CONFIG_FILE = Path.home() / ".transformador_chroma.json"

SLOTS = [
    ("base", "1. Foto base (mono o normal)"),
    ("peinado", "2. Peinado"),
    ("unas", "3. Uñas"),
    ("ropa", "4. Ropa"),
    ("fondo", "5. Fondo"),
    ("pose", "6. Pose"),
    ("calzado", "7. Calzado"),
    ("maquillaje", "8. Maquillaje"),
]

NAMES = {
    "base": "mono.jpg — foto BASE original",
    "ropa": "ropa.jpg — referencia de vestuario",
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
    ("maquillaje", "Maquillaje natural"),
    ("hombros", "Hombros más estrechos"),
]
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


class ImageSlot(ttk.LabelFrame):
    def __init__(self, master, title, app):
        super().__init__(master, text=title, padding=6)
        self.app = app
        self.image = None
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
        self.rowconfigure(0, weight=1, minsize=92)
        self.columnconfigure((0, 1, 2, 3), weight=1, uniform="slotbuttons")
        for widget in (self, self.view):
            widget.bind("<Enter>", lambda _e: setattr(self.app, "active_slot", self))

    def set_image(self, img):
        self.image = img
        self.view.set_image(img)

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
            "Haz clic para elegir una foto\\n(o pasa el ratón y Ctrl+V)"
            if self.enabled else "No disponible en modo uñas"
        )
        self.view._draw()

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
        viewer = ImageView(win, placeholder="", upscale=True)
        viewer.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        viewer.set_image(self.image)
        ttk.Label(win, text=f"{self.image.width} × {self.image.height} píxeles",
                  anchor="center").grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))
        ttk.Button(win, text="Cerrar", command=win.destroy).grid(row=2, column=0, pady=(0, 10))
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
            return True

        mode = self.app.choose_normal_photo_mode()
        if mode is None:
            return False
        self.app.base_is_normal = True
        self.app.base_description = mode.lower()
        if mode in ("Vestido", "Bikini", "Otro"):
            self.app.clothing_var.set("Otros" if mode == "Otro" else mode)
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
            img = Image.open(path)
            img.load()
            self.set_image(img.convert("RGB"))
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
            self.set_image(data.convert("RGB"))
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
        if self is self.app.slots.get("base"):
            self.app.base_is_normal = False
            self.app.base_description = ""
            self.app.update_photo_mode_ui()


# ----------------------------------------------------------------------
# APLICACIÓN
# ----------------------------------------------------------------------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Cambiador de estilo")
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

        style = ttk.Style(self)
        style.configure("Big.TButton", font=("Segoe UI", 12, "bold"), padding=(20, 10))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Barra superior: acción manual principal y accesos a las IA.
        top = ttk.Frame(self, padding=10)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        title = ttk.Label(top, text="Cambiador de estilo", font=("Segoe UI", 16, "bold"))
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
        ttk.Button(bar, text="🗑 Limpiar todo", command=self.clear_all).pack(side="left")

        # Zona de trabajo: una única columna para aprovechar todo el ancho.
        body = ttk.Frame(self, padding=(8, 0, 8, 8))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)
        left = ttk.Frame(body)
        self.left_frame = left
        left.grid(row=0, column=0, sticky="nsew")
        left.columnconfigure((0, 1, 2), weight=1, uniform="slots")
        left.rowconfigure((0, 1, 2), weight=1, uniform="slotrows", minsize=128)
        self.slots = {}
        for i, (key, slot_title) in enumerate(SLOTS):
            slot = ImageSlot(left, slot_title, self)
            slot.grid(row=i // 3, column=i % 3, padx=6, pady=6, sticky="nsew")
            self.slots[key] = slot
        self.slot_original_positions = {key: (i // 3, i % 3) for i, (key, _title) in enumerate(SLOTS)}

        # Accesorios: seleccionar tipo en cada alta; ubicación para piercing y tatuajes.
        extras = ttk.LabelFrame(left, text="Accesorios", padding=5)
        self.accessories_frame = extras
        extras.grid(row=2, column=2, padx=6, pady=6, sticky="nsew")
        extras.columnconfigure(0, weight=1)
        extras.rowconfigure(0, weight=1)
        self.accessory_list = tk.Listbox(extras, height=5, exportselection=False)
        self.accessory_list.grid(row=0, column=0, columnspan=2, sticky="nsew")
        ttk.Button(extras, text="Añadir accesorio", command=self.add_accessory).grid(row=1, column=0, sticky="ew", pady=(4, 0))
        ttk.Button(extras, text="Quitar", command=self.remove_accessory).grid(row=1, column=1, sticky="ew", padx=(4, 0), pady=(4, 0))
        self.accessories = []
        self.accessory_counter = 0
        self.accessory_list.bind("<Double-Button-1>", lambda _e: self.preview_accessory())

        descriptions = ttk.LabelFrame(left, text="Descripciones opcionales (puedes combinarlas con una foto)", padding=6)
        self.descriptions_frame = descriptions
        descriptions.grid(row=3, column=0, columnspan=3, sticky="ew", padx=4, pady=(2, 4))
        descriptions.columnconfigure(1, weight=1)
        ttk.Label(descriptions, text="Fondo:").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.background_text = tk.StringVar()
        ttk.Entry(descriptions, textvariable=self.background_text).grid(row=0, column=1, sticky="ew", pady=2)
        ttk.Label(descriptions, text="Pose:").grid(row=1, column=0, sticky="w", padx=(0, 6))
        self.pose_text = tk.StringVar()
        ttk.Entry(descriptions, textvariable=self.pose_text).grid(row=1, column=1, sticky="ew", pady=2)

        adj = ttk.LabelFrame(left, text="Ajustes de cuerpo y aspecto (opcional)", padding=6)
        self.adjustments_frame = adj
        adj.grid(row=4, column=0, columnspan=3, sticky="ew", padx=4, pady=(2, 4))
        saved = self.cfg.get("ajustes", {})
        self.chest_var = tk.StringVar(value=saved.get("pecho", CHEST_OPTIONS[0]))
        self.figure_var = tk.StringVar(value=saved.get("figura", FIGURE_OPTIONS[0]))
        ttk.Label(adj, text="Pecho:").grid(row=0, column=0, sticky="w")
        ttk.Combobox(adj, textvariable=self.chest_var, values=CHEST_OPTIONS,
                     state="readonly", width=14).grid(row=0, column=1, padx=(4, 16), sticky="w")
        ttk.Label(adj, text="Figura:").grid(row=0, column=2, sticky="w")
        ttk.Combobox(adj, textvariable=self.figure_var, values=FIGURE_OPTIONS,
                     state="readonly", width=20).grid(row=0, column=3, padx=4, sticky="w")
        # La prenda se elige al seleccionar la foto base; no hace falta duplicar ese selector aquí.
        self.clothing_var = tk.StringVar(value=saved.get("tipo_prenda", "Otros"))

        ttk.Label(adj, text="Altura:").grid(row=0, column=4, sticky="w", padx=(14, 0))
        self.height_var = tk.StringVar(value=saved.get("altura", "Sin cambios"))
        ttk.Combobox(adj, textvariable=self.height_var,
                     values=["Sin cambios", "Más alto/a", "Más bajo/a"],
                     state="readonly", width=16).grid(row=0, column=5, padx=4, sticky="w")

        ttk.Label(adj, text="Complexión:").grid(row=1, column=4, sticky="w", padx=(14, 0))
        self.build_var = tk.StringVar(value=saved.get("complexion", "Sin cambios"))
        ttk.Combobox(adj, textvariable=self.build_var,
                     values=["Sin cambios", "Más delgado/a", "Más corpulento/a", "Más musculoso/a"],
                     state="readonly", width=16).grid(row=1, column=5, padx=4, sticky="w")

        ttk.Label(adj, text="Color del pelo:").grid(row=2, column=4, sticky="w", padx=(14, 0))
        self.hair_color_var = tk.StringVar(value=saved.get("color_pelo", "Automático"))
        hair_combo = ttk.Combobox(
            adj, textvariable=self.hair_color_var,
            values=["Automático", "Negro", "Castaño oscuro", "Castaño claro", "Rubio", "Rubio platino", "Pelirrojo", "Gris/plateado", "Fantasía", "Personalizado"],
            state="readonly", width=16
        )
        hair_combo.grid(row=2, column=5, padx=4, sticky="w")
        self.hair_custom_var = tk.StringVar(value=saved.get("color_pelo_personalizado", ""))
        hair_picker = ttk.Frame(adj)
        hair_picker.grid(row=3, column=4, columnspan=2, sticky="w", padx=(14, 0))
        ttk.Button(hair_picker, text="Elegir color…",
                   command=lambda: self.pick_custom_color(self.hair_custom_var, "Color personalizado del pelo")).pack(side="left")
        ttk.Label(hair_picker, textvariable=self.hair_custom_var, width=14).pack(side="left", padx=6)

        ttk.Label(adj, text="Tono de piel:").grid(row=3, column=4, sticky="w", padx=(14, 0))
        self.skin_tone_var = tk.StringVar(value=saved.get("tono_piel", "Foto base"))
        skin_combo = ttk.Combobox(
            adj, textvariable=self.skin_tone_var,
            values=["Foto base", "Más claro", "Más oscuro", "Personalizado", "Otra foto"],
            state="readonly", width=16
        )
        skin_combo.grid(row=3, column=5, padx=4, sticky="w")
        self.skin_custom_var = tk.StringVar(value=saved.get("tono_piel_personalizado", ""))
        skin_picker = ttk.Frame(adj)
        skin_picker.grid(row=4, column=4, columnspan=2, sticky="w", padx=(14, 0))
        ttk.Button(skin_picker, text="Elegir tono…",
                   command=lambda: self.pick_custom_color(self.skin_custom_var, "Tono de piel personalizado")).pack(side="left")
        ttk.Label(skin_picker, textvariable=self.skin_custom_var, width=14).pack(side="left", padx=6)

        self.skin_reference_image = None
        skin_ref_frame = ttk.Frame(adj)
        skin_ref_frame.grid(row=4, column=4, columnspan=2, sticky="w", padx=(14, 0))
        self.skin_ref_button = ttk.Button(skin_ref_frame, text="Elegir otra foto…", command=self.choose_skin_reference)
        self.skin_ref_button.pack(side="left")
        self.skin_ref_label = ttk.Label(skin_ref_frame, text="Sin foto", width=14)
        self.skin_ref_label.pack(side="left", padx=6)

        # Los controles de color solo aparecen cuando se elige «Personalizado».
        self.hair_picker = hair_picker
        self.skin_picker = skin_picker
        self.skin_ref_frame = skin_ref_frame
        self.hair_color_var.trace_add("write", lambda *_: self.update_color_controls())
        self.skin_tone_var.trace_add("write", lambda *_: self.update_color_controls())
        self.update_color_controls()

        self.avoid_cleavage_var = tk.BooleanVar(value=bool(saved.get("evitar_escote", False)))
        ttk.Checkbutton(adj, text="Evitar escote", variable=self.avoid_cleavage_var).grid(row=4, column=0, columnspan=2, sticky="w", padx=(0, 0))
        self.check_vars = {}
        for i, (key, label_text) in enumerate(CHECK_OPTIONS):
            var = tk.BooleanVar(value=bool(saved.get(key, False)))
            self.check_vars[key] = var
            # Repartir las casillas por el espacio horizontal libre.
            row = 1 + i // 2
            col = (i % 2) * 2
            ttk.Checkbutton(adj, text=label_text, variable=var).grid(
                row=row, column=col, columnspan=2, sticky="w", pady=(3, 0)
            )

        self.extra_label = ttk.Label(left, text="Instrucciones extra (opcional):")
        self.extra_label.grid(row=5, column=0, columnspan=3, sticky="w", padx=4)
        self.extra = tk.Text(left, height=3, wrap="word")
        self.extra.grid(row=6, column=0, columnspan=3, sticky="ew", padx=4, pady=(0, 4))

        # Barra de estado sin panel de resultados ni progreso de generación.
        sb = ttk.Frame(self, relief="sunken")
        sb.grid(row=2, column=0, sticky="ew")
        sb.columnconfigure(0, weight=1)
        self.status = ttk.Label(
            sb, text="Consejo: pulsa «Ver» o haz clic en una miniatura para ampliarla. Doble clic en un accesorio para verlo. Ctrl+V pega una imagen en el hueco activo.",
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
        value = tk.StringVar(value="Vestido")
        combo = ttk.Combobox(
            win, textvariable=value,
            values=["Vestido", "Bikini", "Uñas", "Otro"],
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

    def _choose_accessory_type(self):
        win = tk.Toplevel(self)
        win.title("Añadir accesorio")
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text="¿Qué vas a subir?").grid(row=0, column=0, padx=12, pady=(12, 4), sticky="w")
        value = tk.StringVar(value="Pendientes")
        choices = ["Pendientes", "Collares", "Gargantillas", "Pulseras", "Anillos", "Tobilleras", "Piercing", "Tatuaje"]
        combo = ttk.Combobox(win, textvariable=value, values=choices, state="readonly", width=24)
        combo.grid(row=1, column=0, padx=12, pady=4, sticky="ew")
        result = {"value": None}
        def accept():
            result["value"] = value.get()
            win.destroy()
        def cancel():
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=2, column=0, padx=12, pady=(4, 12), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=cancel).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _e: accept())
        win.bind("<Escape>", lambda _e: cancel())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def add_accessory(self):
        kind = self._choose_accessory_type()
        if not kind:
            return
        label = kind
        location = ""
        if kind == "Tatuaje":
            label = simpledialog.askstring("Tatuaje", "¿Qué diseño muestra la referencia? (breve descripción)", parent=self)
            if not label or not label.strip():
                return
            location = simpledialog.askstring("Ubicación del tatuaje", "¿En qué parte del cuerpo quieres colocarlo?", parent=self)
            if not location or not location.strip():
                return
        elif kind == "Piercing":
            location = simpledialog.askstring("Ubicación del piercing", "¿Dónde quieres colocarlo? (por ejemplo, nariz, ceja, ombligo u oreja)", parent=self)
            if not location or not location.strip():
                return
        path = filedialog.askopenfilename(
            title=f"Elegir referencia: {kind}",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            img = Image.open(path)
            img.load()
            img = img.convert("RGB")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la imagen:\n{e}")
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
        viewer = ImageView(win, placeholder="", upscale=True)
        viewer.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        viewer.set_image(item["image"])
        ttk.Label(win, text=f"{item['filename']} · {item['image'].width} × {item['image'].height} píxeles", anchor="center").grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))
        ttk.Button(win, text="Cerrar", command=win.destroy).grid(row=2, column=0, pady=(0, 10))
        win.bind("<Escape>", lambda _e: win.destroy())

    def clear_all(self):
        # Reactivar temporalmente todos los huecos para poder vaciarlos,
        # incluso si la aplicación estaba en modo uñas.
        for slot in self.slots.values():
            slot.set_enabled(True)
            slot.clear()
        self.accessories.clear()
        self.accessory_counter = 0
        self.accessory_list.delete(0, "end")
        self.skin_reference_image = None
        self.skin_ref_label.configure(text="Sin foto")
        self.background_text.set("")
        self.pose_text.set("")
        self.extra.delete("1.0", "end")
        self.base_is_normal = False
        self.base_description = ""
        self.update_photo_mode_ui()
        self.status.configure(text="Todo limpio.")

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
            img = Image.open(path)
            img.load()
            self.skin_reference_image = img.convert("RGB")
            self.skin_ref_label.configure(text=Path(path).name[:18])
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la imagen:\\n{e}")

    def update_photo_mode_ui(self):
        """En modo uñas solo quedan activas la base y la referencia de uñas."""
        hand_mode = self.base_is_normal and self.base_description.lower() == "uñas"
        for key, slot in self.slots.items():
            slot.set_enabled(not hand_mode or key in ("base", "unas"))
        if hand_mode:
            self.active_slot = self.slots.get("base")
            self.accessories_frame.grid_remove()
            self.descriptions_frame.grid_remove()
            self.adjustments_frame.grid_remove()
            self.extra_label.grid_remove()
            self.extra.grid_remove()
        else:
            self.accessories_frame.grid()
            self.descriptions_frame.grid()
            self.adjustments_frame.grid()
            self.extra_label.grid()
            self.extra.grid()
        # Las demás casillas permanecen visibles pero inactivas; no se borran sus fotos.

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
        if v["sin_vello_facial"].get():
            out.append("- VELLO FACIAL: dejar el rostro completamente afeitado, sin barba ni sombra de barba.")
        if v["piel_suave"].get():
            out.append("- PIEL: conseguir una piel suave y uniforme, pero realista y con textura natural.")
        if v["maquillaje"].get():
            out.append("- MAQUILLAJE: añadir un maquillaje natural y discreto.")
        if v["hombros"].get():
            out.append("- HOMBROS: hacer los hombros ligeramente más estrechos y suaves, manteniendo la anatomía natural.")
        return out

    def build_prompt(self):
        """Genera un prompt completo en español y devuelve las referencias en orden de subida."""
        adj = self.adjustment_lines()
        base = self.slots["base"].image
        base_width, base_height = base.size
        base_filename = "mano.jpg" if self.base_is_normal and self.base_description.lower() == "uñas" else ("original.jpg" if self.base_is_normal else "mono.jpg")
        order = []
        if self.base_is_normal and self.base_description.lower() == "uñas":
            lines = [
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
            return "\n".join(lines), order
        lines = [
            "TAREA DE EDICIÓN FOTOGRÁFICA. Sigue cuidadosamente estas instrucciones y el listado de referencias. Usa los nombres exactos de los archivos para identificar cada imagen.",
            f"IMAGEN BASE: {base_filename} es la única fotografía original que debes editar. Es la fuente de identidad, rostro, tono de piel, anatomía, proporciones corporales (salvo los ajustes expresamente seleccionados) y detalle fotográfico. Edita directamente esta fotografía; no recrees a la persona desde cero.",
            f"CALIDAD Y RESOLUCIÓN: la imagen BASE mide {base_width} × {base_height} píxeles. Conserva su proporción, orientación, encuadre y todos los detalles. Solicita como mínimo las mismas dimensiones o una resolución superior. No reduzcas deliberadamente el tamaño, no recortes ni disminuyas la calidad. Utiliza la máxima resolución y calidad disponibles, dentro de los límites del modelo de imagen.",
            f"REFERENCIAS Y PRIORIDADES: {base_filename} es siempre la fuente principal de identidad, rostro y anatomía. Una fotografía específica subida para una categoría tiene prioridad ABSOLUTA para esa categoría. Si también hay texto, combina ambos. Nunca sustituyas una referencia específica por detalles de otra imagen.",
            "Si una categoría no tiene foto específica, busca primero detalles útiles en la foto BASE SOLO si se indicó que la persona lleva ropa normal; después examina las demás referencias no base. Si la BASE lleva mono chroma, no la uses como inspiración de estilo. Si no hay ejemplos útiles, crea una solución coherente con las elecciones de la aplicación, sin añadir elementos inesperados.",
        ]
        if self.base_is_normal:
            lines.append(f"TIPO DE FOTO SIN CHROMA INDICADO POR EL USUARIO: {self.base_description or 'persona con ropa normal'}.")
            if self.base_description.lower() == "uñas":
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
        for key in ("ropa", "peinado", "unas", "fondo", "pose", "calzado", "maquillaje"):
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

        clothing_type = (
            {"vestido": "Vestido", "bikini": "Bikini", "otro": "Otros"}.get(
                self.base_description.lower(), self.clothing_var.get()
            ) if self.base_is_normal else "Otros"
        )
        clothing_detail = f"El tipo de prenda elegido es {clothing_type}. Si es Vestido, genera un vestido; si es Bikini, genera un bikini; si es Otros, interpreta libremente el conjunto apropiado según las referencias y el resto de instrucciones (por ejemplo, pantalón con top, falda o conjunto), sin pedir aclaraciones. No sustituyas un tipo expresamente elegido por otro."
        if self.avoid_cleavage_var.get():
            clothing_detail += " EVITAR ESCOTE: diseña la prenda sin escote pronunciado ni abertura que exponga el pecho; utiliza un corte cerrado o discreto, sin alterar el tamaño de pecho elegido."
        clothing_detail += " Sustituye el mono chroma por la prenda o conjunto generado y ajústalo a la anatomía real. No copies automáticamente la ropa original; genera según el tipo y las referencias seleccionadas."
        if self.base_is_normal and self.slots["ropa"].image is None and clothing_type == "Otros":
            clothing_detail += " Como no hay una foto específica de ropa y se ha seleccionado Otros, toma la ropa visible en la foto BASE como referencia principal de estilo, sin copiarla de forma obligatoria si otras referencias aportan un conjunto más claro."
        category_rule("ROPA", "ropa", detail=clothing_detail)
        hair_color = self.hair_color_var.get()
        if hair_color == "Personalizado":
            hair_color = self.hair_custom_var.get().strip() or "un color personalizado que deberá concretarse"
        hair_detail = "Utiliza las referencias visibles de corte, longitud, color, textura y peinado. No copies la identidad de otra persona."
        if hair_color != "Automático":
            hair_detail += f" COLOR DE PELO SELECCIONADO: {hair_color}. Si es un código hexadecimal, úsalo como referencia cromática aproximada. Mantén el corte, forma, longitud y peinado de la referencia y modifica únicamente el color del cabello."
        category_rule("PEINADO", "peinado", detail=hair_detail)
        category_rule("UÑAS", "unas", detail="Reproduce la forma, longitud, color y decoración de las uñas cuando sean visibles.")
        category_rule("MAQUILLAJE", "maquillaje", detail="Aplica el maquillaje de forma natural y realista, coordinándolo con el estilismo general.")
        category_rule("CALZADO", "calzado", detail="Utiliza un calzado adecuado y conserva los detalles visibles de su diseño. Colócalo correctamente en los pies.")
        if accessory_refs:
            for item, n in accessory_refs:
                if item["kind"] == "Tatuaje":
                    lines.append(f'TATUAJE: {item["filename"]} (imagen {n}) contiene el diseño «{item["label"]}». Colócalo exclusivamente en {item["location"]}. Conserva fielmente diseño, tamaño relativo y orientación; no inventes tatuajes adicionales ni cambies su ubicación.')
                elif item["kind"] == "Piercing":
                    lines.append(f'PIERCING: {item["filename"]} (imagen {n}) es la referencia del piercing. Colócalo exclusivamente en {item["location"]}, respetando anatomía y escala. No añadas piercings adicionales ni cambies su ubicación.')
                else:
                    lines.append(f'ACCESORIO / JOYERÍA: {item["filename"]} (imagen {n}) es una referencia de {item["kind"].lower()}. Reproduce esa pieza con fidelidad y colócala correctamente. No la sustituyas ni añadas piezas no solicitadas.')
        else:
            lines.append("ACCESORIOS Y JOYERÍA: no añadas piezas innecesarias ni inventes piercings o tatuajes.")

        category_rule(
            "FONDO", "fondo", self.background_text.get(),
            "Si se ha proporcionado una foto, úsala como referencia principal del escenario; si también hay texto, combina ambos. Ajusta perspectiva, escala, iluminación, sombras y colores para integrar a la persona de forma natural. No copies a las personas que aparezcan en la referencia."
        )
        category_rule(
            "POSE CORPORAL", "pose", self.pose_text.get(),
            "Si se ha proporcionado una foto de pose, úsala como referencia principal para la posición del cuerpo, brazos, piernas, manos y ángulo de la cabeza, adaptándola a la anatomía de la persona de la BASE. Si también hay texto, combina ambos. No copies la identidad, rostro ni forma corporal de la persona de referencia."
        )

        lines.append("FIDELIDAD OBLIGATORIA: conserva la identidad, rostro y rasgos faciales de la persona. No cambies las proporciones corporales por iniciativa propia. Solo modifica las características corporales que estén expresamente seleccionadas en los controles de la aplicación.")
        if adj:
            lines.append("AJUSTES CORPORALES Y DE ASPECTO SELECCIONADOS EN LA APLICACIÓN:")
            lines.extend(adj)
        lines.extend([
            "ELIMINACIÓN DEL CHROMA: elimina todos los restos de color verde, azul u otro color de chroma, incluidos los que queden en la ropa, cubiertas del rostro, manos o pies. Sustitúyelos por piel natural o por la ropa seleccionada, según corresponda.",
            "COHERENCIA DEL CONJUNTO: coordina colores, materiales, texturas y acabados de ropa, cabello, uñas, maquillaje, joyería y calzado. La armonía nunca debe imponerse sobre una referencia específica o una instrucción escrita. Adapta toda la ropa a la pose y anatomía reales de la persona de la BASE.",
            "REALISMO Y REVISIÓN FINAL: conserva una anatomía realista y revisa manos, dedos, uñas, orejas, cabello, tejidos, colocación de joyas, calzado, iluminación y sombras. Los pendientes van en las orejas, los anillos en los dedos y las pulseras en las muñecas. Evita dedos de más, joyas duplicadas, detalles deformes, piel artificial, bordes recortados o perspectivas incoherentes. Si una referencia está borrosa o no permite distinguir un detalle, utiliza únicamente lo que realmente pueda verse; no inventes detalles que no se aprecian.",
            "Mantén un resultado elegante, realista y completamente vestido. No alteres la identidad de la persona. No añadas objetos ajenos ni cambies categorías que se hayan especificado expresamente.",
        ])
        extra = self.extra.get("1.0", "end").strip()
        if extra:
            lines.append(f"INSTRUCCIONES ADICIONALES DEL USUARIO (también deben cumplirse): {extra}")
        lines.append(f"Devuelve una única imagen final editada, fotorrealista y basada en {base_filename}, con la máxima resolución y calidad de imagen disponibles.")
        return "\n".join(lines), order

    # ------------------------------------------------------------------
    # MODO GRATUITO: PAQUETE DE FOTOS + MENSAJE

    def copy_instructions(self):
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero una fotografía base (con mono chroma o ropa normal).")
            return

        self.cfg["ajustes"] = {
            "pecho": self.chest_var.get(),
            "figura": self.figure_var.get(),
            "tipo_prenda": self.clothing_var.get(),
            "altura": self.height_var.get(),
            "complexion": self.build_var.get(),
            "tono_piel": self.skin_tone_var.get(),
            "tono_piel_personalizado": self.skin_custom_var.get(),
            "color_pelo": self.hair_color_var.get(),
            "color_pelo_personalizado": self.hair_custom_var.get(),
            "evitar_escote": self.avoid_cleavage_var.get(),
            **{key: var.get() for key, var in self.check_vars.items()},
        }
        save_config(self.cfg)
        prompt, order = self.build_prompt()
        base_filename = "mano.jpg" if self.base_is_normal and self.base_description.lower() == "uñas" else ("original.jpg" if self.base_is_normal else "mono.jpg")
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
        self.status.configure(text=f"Paquete preparado en: {package_dir}")
        messagebox.showinfo(
            "Paquete preparado",
            "La carpeta se ha preparado con todas las fotografías y mensaje.txt.\n\n"
            "En Windows se han copiado también los archivos reales al portapapeles: puedes probar Ctrl+V en el cuadro de adjuntos de la IA. El prompt completo está en mensaje.txt y también queda copiado como texto si la aplicación de destino admite ambos formatos.\n\n"
            f"Carpeta: {package_dir}\n\n"
            f"Contenido: {listing}",
        )
        try:
            os.startfile(package_dir)
        except Exception:
            pass



if __name__ == "__main__":
    App().mainloop()
