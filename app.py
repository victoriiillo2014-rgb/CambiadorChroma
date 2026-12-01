"""
Transformador de mono chroma
----------------------------
Sube una foto de una persona con mono chroma y referencias opcionales.
Modo gratis: prepara fotos y mensaje para usarlos manualmente en Gemini.

Requisitos: Python 3.10+ -> pip install -r requirements.txt
Ejecutar: python app.py
"""

import io
import json
import os
import threading
import tkinter as tk
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from PIL import Image, ImageGrab, ImageTk

try:
    from google import genai
except ImportError:
    genai = None


CONFIG_FILE = Path.home() / ".transformador_chroma.json"
AUTO_DIR = Path.home() / "Pictures" / "TransformadorChroma"
KEY_URL = "https://aistudio.google.com/apikey"
DEFAULT_MODEL = "gemini-2.5-flash-image"

MODEL_CHOICES = {
    "Nano Banana (gemini-2.5-flash-image)": "gemini-2.5-flash-image",
    "Nano Banana Pro (gemini-3-pro-image-preview)": "gemini-3-pro-image-preview",
}
MAX_SIDE = 1536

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
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_config(cfg):
    try:
        CONFIG_FILE.write_text(json.dumps(cfg), encoding="utf-8")
    except Exception:
        pass


def image_model_ids(names):
    out = []
    for name in names:
        name = name.replace("models/", "")
        low = name.lower()
        if "image" in low and not low.startswith("imagen") and name not in out:
            out.append(name)
    return sorted(out)


def prepare(img):
    """Redimensionado utilizado por la vía API. Se mantiene como en la versión original."""
    img = img.copy()
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    return img


def friendly_error(msg):
    m = msg.lower()
    if "resource_exhausted" in m or "429" in m or "quota" in m:
        return "quota", (
            "Esta clave de Google no tiene cuota para generar imágenes.\n\n"
            "Los modelos de imágenes de Gemini no están en el nivel gratuito. "
            "Para usarlos desde la app hay que activar la facturación en "
            "aistudio.google.com/apikey (se paga unos céntimos por imagen)."
        )
    if ("api key" in m or "api_key" in m or "permission_denied" in m
            or "unauthenticated" in m):
        return "key", "La API key no es válida o no tiene permisos. Revisa que la hayas copiado completa."
    if "not found" in m or "404" in m:
        return "model", "Ese modelo no existe o no está disponible para tu clave. Prueba otro en «Modelo»."
    if ("safety" in m or "blocked" in m or "prohibited" in m
            or "no devolvió ninguna imagen" in m):
        return "safety", (
            "El modelo no ha generado la imagen (filtros de seguridad u otro motivo). "
            "Prueba con menos ajustes, otras fotos o instrucciones más simples."
        )
    if any(x in m for x in ("getaddrinfo", "connect", "timed out", "timeout")):
        return "net", "No hay conexión con Google. Comprueba tu internet y vuelve a intentarlo."
    return "other", "Ha ocurrido un error al generar la imagen."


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
        ttk.Button(self, text="Ver", command=self.preview).grid(row=1, column=0, pady=(4, 0), sticky="ew")
        ttk.Button(self, text="Elegir", command=self.choose).grid(row=1, column=1, pady=(4, 0), sticky="ew")
        ttk.Button(self, text="Pegar", command=self.paste).grid(row=1, column=2, pady=(4, 0), sticky="ew")
        ttk.Button(self, text="Quitar", command=self.clear).grid(row=1, column=3, pady=(4, 0), sticky="ew")
        self.rowconfigure(0, weight=1, minsize=82)
        self.columnconfigure((0, 1, 2, 3), weight=1, uniform="slotbuttons")
        for widget in (self, self.view):
            widget.bind("<Enter>", lambda _e: setattr(self.app, "active_slot", self))

    def set_image(self, img):
        self.image = img
        self.view.set_image(img)

    def preview_or_choose(self):
        if self.image is None:
            self.choose()
        else:
            self.preview()

    def preview(self):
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
            "¿La persona lleva un mono chroma?\n\nSí = mono chroma\nNo = ropa normal",
            parent=self,
        )
        if answer is None:
            return False
        self.app.base_is_normal = not answer
        self.app.base_description = ""
        if not answer:
            description = simpledialog.askstring(
                "Tipo de fotografía",
                "¿Qué aparece en la foto? (por ejemplo: persona con ropa, mano para uñas...)",
                parent=self,
            )
            if description is None or not description.strip():
                return False
            self.app.base_description = description.strip()
        return True

    def choose(self):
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
        self.set_image(None)


# ----------------------------------------------------------------------
# APLICACIÓN
# ----------------------------------------------------------------------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Transformador de mono chroma")
        self.geometry("1540x960")
        self.minsize(1180, 760)
        self.cfg = load_config()
        self.result_img = None
        self.active_slot = None
        self.base_is_normal = False
        self.base_description = ""

        style = ttk.Style(self)
        style.configure("Big.TButton", font=("Segoe UI", 11, "bold"), padding=(14, 6))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Barra superior: claves y modelos
        top = ttk.Frame(self, padding=8)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(2, weight=1)
        self.keys = dict(self.cfg.get("keys", {}))
        if not self.keys and self.cfg.get("api_key"):
            self.keys = {"Principal": self.cfg["api_key"]}

        ttk.Label(top, text="Clave:").grid(row=0, column=0, sticky="w")
        self.profile_var = tk.StringVar(value=self.cfg.get("key_name", next(iter(self.keys), "")))
        self.profile_box = ttk.Combobox(top, textvariable=self.profile_var,
                                        values=list(self.keys), state="readonly", width=14)
        self.profile_box.grid(row=0, column=1, padx=6)
        self.profile_box.bind("<<ComboboxSelected>>", self._select_profile)
        self.key_var = tk.StringVar(value=self.keys.get(self.profile_var.get(), self.cfg.get("api_key", "")))
        self.key_entry = ttk.Entry(top, textvariable=self.key_var, show="•")
        self.key_entry.grid(row=0, column=2, padx=(0, 6), sticky="ew")
        self.show_key = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="Ver", variable=self.show_key, command=self._toggle_key).grid(row=0, column=3)
        ttk.Button(top, text="Guardar clave", command=self.save_key_profile).grid(row=0, column=4, padx=(6, 0))
        ttk.Button(top, text="Borrar", command=self.delete_key_profile).grid(row=0, column=5, padx=6)
        ttk.Button(top, text="Conseguir clave", command=lambda: webbrowser.open(KEY_URL)).grid(row=0, column=6)

        self.model_choices = dict(MODEL_CHOICES)
        saved_id = self.cfg.get("model", DEFAULT_MODEL)
        label = next((k for k, v in self.model_choices.items() if v == saved_id), saved_id)
        ttk.Label(top, text="Modelo:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.model_var = tk.StringVar(value=label)
        self.model_box = ttk.Combobox(top, textvariable=self.model_var, values=list(self.model_choices))
        self.model_box.grid(row=1, column=1, columnspan=2, padx=6, pady=(6, 0), sticky="ew")
        ttk.Button(top, text="🔍 Buscar modelos de imágenes de mi clave",
                   command=self.refresh_models).grid(row=1, column=3, columnspan=4, sticky="w", pady=(6, 0))

        bar = ttk.Frame(top)
        bar.grid(row=2, column=0, columnspan=7, sticky="w", pady=(8, 0))
        self.btn = ttk.Button(bar, text="✨ Transformar", style="Big.TButton", command=self.generate)
        self.btn.pack(side="left")
        ttk.Button(bar, text="📋 Copiar contenido de carpeta",
                   command=self.copy_instructions).pack(side="left", padx=8)
        ttk.Button(bar, text="🌐 Abrir Gemini",
                   command=lambda: webbrowser.open_new_tab("https://gemini.google.com/")).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="🤖 Abrir ChatGPT",
                   command=lambda: webbrowser.open_new_tab("https://chatgpt.com/")).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="🗑 Limpiar todo", command=self.clear_all).pack(side="left")

        # Cuerpo principal
        body = ttk.Frame(self, padding=(8, 0, 8, 8))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)
        left = ttk.Frame(body)
        self.left_frame = left
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        left.columnconfigure((0, 1, 2), weight=1, uniform="slots")
        left.rowconfigure((0, 1, 2), weight=1, uniform="slotrows")
        self.slots = {}
        for i, (key, title) in enumerate(SLOTS):
            slot = ImageSlot(left, title, self)
            slot.grid(row=i // 3, column=i % 3, padx=4, pady=4, sticky="nsew")
            self.slots[key] = slot
        self.slot_original_positions = {key: (i // 3, i % 3) for i, (key, _title) in enumerate(SLOTS)}

        # Accesorios: seleccionar tipo en cada alta; ubicación para piercing y tatuajes.
        extras = ttk.LabelFrame(left, text="Accesorios", padding=5)
        self.accessories_frame = extras
        extras.grid(row=2, column=2, padx=4, pady=4, sticky="nsew")
        extras.columnconfigure(0, weight=1)
        extras.rowconfigure(0, weight=1)
        self.accessory_list = tk.Listbox(extras, height=5, exportselection=False)
        self.accessory_list.grid(row=0, column=0, columnspan=2, sticky="nsew")
        ttk.Button(extras, text="Añadir accesorio", command=self.add_accessory).grid(row=1, column=0, sticky="ew", pady=(4, 0))
        ttk.Button(extras, text="Quitar", command=self.remove_accessory).grid(row=1, column=1, sticky="ew", padx=(4, 0), pady=(4, 0))
        self.accessories = []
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
        ttk.Label(adj, text="Tipo de prenda:").grid(row=0, column=4, sticky="w", padx=(14, 0))
        self.clothing_var = tk.StringVar(value=saved.get("tipo_prenda", "Otros"))
        ttk.Combobox(adj, textvariable=self.clothing_var, values=["Vestido", "Bikini", "Otros"],
                     state="readonly", width=12).grid(row=0, column=5, padx=4, sticky="w")
        ttk.Label(adj, text="Color del pelo:").grid(row=1, column=4, sticky="w", padx=(14, 0))
        self.hair_color_var = tk.StringVar(value=saved.get("color_pelo", "Automático"))
        ttk.Combobox(adj, textvariable=self.hair_color_var,
                     values=["Automático", "Negro", "Castaño oscuro", "Castaño claro", "Rubio", "Rubio platino", "Pelirrojo", "Gris/plateado", "Fantasía", "Personalizado"],
                     state="readonly", width=16).grid(row=1, column=5, padx=4, sticky="w")
        self.hair_custom_var = tk.StringVar(value=saved.get("color_pelo_personalizado", ""))
        ttk.Entry(adj, textvariable=self.hair_custom_var, width=18).grid(row=2, column=5, padx=4, sticky="w")
        self.avoid_cleavage_var = tk.BooleanVar(value=bool(saved.get("evitar_escote", False)))
        ttk.Checkbutton(adj, text="Evitar escote", variable=self.avoid_cleavage_var).grid(row=3, column=4, columnspan=2, sticky="w", padx=(14, 0))
        self.check_vars = {}
        for i, (key, label_text) in enumerate(CHECK_OPTIONS):
            var = tk.BooleanVar(value=bool(saved.get(key, False)))
            self.check_vars[key] = var
            ttk.Checkbutton(adj, text=label_text, variable=var).grid(
                row=1 + i // 2, column=(i % 2) * 2, columnspan=2, sticky="w",
                pady=(4, 0) if i < 2 else 0,
            )

        self.extra_label = ttk.Label(left, text="Instrucciones extra (opcional):")
        self.extra_label.grid(row=5, column=0, columnspan=3, sticky="w", padx=4)
        self.extra = tk.Text(left, height=3, wrap="word")
        self.extra.grid(row=6, column=0, columnspan=3, sticky="ew", padx=4, pady=(0, 4))

        right = ttk.LabelFrame(body, text="Resultado", padding=8)
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)
        self.result_view = ImageView(right, placeholder="Aquí aparecerá la imagen.", upscale=True)
        self.result_view.grid(row=0, column=0, sticky="nsew")
        export_bar = ttk.Frame(right)
        export_bar.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        export_bar.columnconfigure(2, weight=1)
        ttk.Label(export_bar, text="Formato:").grid(row=0, column=0, sticky="w")
        self.fmt_var = tk.StringVar(value=self.cfg.get("format", "JPEG"))
        ttk.Combobox(export_bar, textvariable=self.fmt_var, values=list(FORMATS),
                     state="readonly", width=8).grid(row=0, column=1, padx=6)
        ttk.Button(export_bar, text="📁 Exportar...", command=self.export).grid(row=0, column=2, sticky="ew")
        ttk.Button(export_bar, text="Abrir carpeta de resultados",
                   command=self.open_results_folder).grid(row=1, column=0, columnspan=3,
                                                           sticky="ew", pady=(6, 0))

        # Estado y progreso
        sb = ttk.Frame(self, relief="sunken")
        sb.grid(row=2, column=0, sticky="ew")
        sb.columnconfigure(0, weight=1)
        self.status = ttk.Label(
            sb, text="Consejo: pulsa «Ver» o haz clic en una miniatura para ampliarla. Doble clic en un accesorio para verlo. Ctrl+V pega una imagen en el hueco activo.",
            padding=(10, 2), anchor="w",
        )
        self.status.grid(row=0, column=0, sticky="ew")
        self.progress = ttk.Progressbar(sb, mode="indeterminate", length=160)
        self.progress.grid(row=0, column=1, padx=8)
        self.progress.grid_remove()

        self.bind("<Control-Return>", lambda _e: self.generate())
        self.bind("<Control-v>", self._on_paste)
        self.bind("<Control-V>", self._on_paste)

    # ------------------------------------------------------------------
    # CLAVES Y MODELOS

    def model_id(self):
        value = self.model_var.get().strip()
        return self.model_choices.get(value, value or DEFAULT_MODEL)

    def _select_profile(self, _event=None):
        name = self.profile_var.get()
        if name in self.keys:
            self.key_var.set(self.keys[name])
            self.cfg["key_name"] = name
            save_config(self.cfg)

    def save_key_profile(self):
        key = self.key_var.get().strip()
        if not key:
            messagebox.showinfo("Guardar clave", "Primero pega la clave en el campo.")
            return
        name = simpledialog.askstring(
            "Guardar clave", "Ponle un nombre a esta clave (por ejemplo: Personal):",
            initialvalue=self.profile_var.get() or "Principal", parent=self,
        )
        if not name or not name.strip():
            return
        name = name.strip()
        self.keys[name] = key
        self.profile_var.set(name)
        self.profile_box.configure(values=list(self.keys))
        self.cfg.update(keys=self.keys, key_name=name)
        save_config(self.cfg)
        self.status.configure(text=f"Clave «{name}» guardada.")

    def delete_key_profile(self):
        name = self.profile_var.get()
        if name not in self.keys:
            return
        if not messagebox.askyesno("Borrar clave", f"¿Borrar la clave guardada «{name}» de este ordenador?"):
            return
        del self.keys[name]
        self.profile_var.set(next(iter(self.keys), ""))
        self.profile_box.configure(values=list(self.keys))
        self.key_var.set(self.keys.get(self.profile_var.get(), ""))
        self.cfg.update(keys=self.keys, key_name=self.profile_var.get())
        if not self.keys:
            self.cfg.pop("api_key", None)
        save_config(self.cfg)

    def refresh_models(self):
        if genai is None:
            messagebox.showerror("Falta una librería", "Ejecuta:  pip install google-genai")
            return
        key = self.key_var.get().strip()
        if not key:
            messagebox.showinfo("Buscar modelos", "Primero pega tu clave de Gemini.")
            return
        self.status.configure(text="Buscando modelos de imágenes disponibles...")

        def work():
            try:
                client = genai.Client(api_key=key)
                ids = image_model_ids([m.name for m in client.models.list()])
                self.after(0, self._models_found, ids)
            except Exception as e:
                self.after(0, self._show_error, str(e))

        threading.Thread(target=work, daemon=True).start()

    def _models_found(self, ids):
        if not ids:
            self.status.configure(text="No se han encontrado modelos de imágenes para esta clave.")
            return
        known = {v: k for k, v in MODEL_CHOICES.items()}
        for model_id in ids:
            self.model_choices.setdefault(known.get(model_id, model_id), model_id)
        self.model_box.configure(values=list(self.model_choices))
        self.status.configure(text=f"Encontrados {len(ids)} modelos de imágenes. Despliega la lista «Modelo».")

    def _toggle_key(self):
        self.key_entry.configure(show="" if self.show_key.get() else "•")

    def _on_paste(self, _event):
        widget = self.focus_get()
        if isinstance(widget, (tk.Text, tk.Entry, ttk.Entry, ttk.Combobox)):
            return
        slot = self.active_slot
        if slot is None:
            slot = next((s for s in self.slots.values() if s.image is None), self.slots["base"])
        slot.paste()
        return "break"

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
        filename = f"accesorio_{len(self.accessories)+1:02d}_{stem}.jpg"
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
        for slot in self.slots.values():
            slot.clear()
        self.accessories.clear()
        self.accessory_list.delete(0, "end")
        self.background_text.set("")
        self.pose_text.set("")
        self.extra.delete("1.0", "end")
        self.base_is_normal = False
        self.base_description = ""
        self.update_photo_mode_ui()
        self.result_img = None
        self.result_view.set_image(None)
        self.status.configure(text="Todo limpio.")

    def update_photo_mode_ui(self):
        """When the base is a hand photo, show only the base and nails upload slots."""
        hand_mode = self.base_is_normal and any(
            word in self.base_description.lower() for word in ("mano", "uñas", "unas")
        )
        if hand_mode:
            for key, slot in self.slots.items():
                if key not in ("base", "unas"):
                    slot.grid_remove()
            self.slots["unas"].grid(row=0, column=1, padx=4, pady=4, sticky="nsew")
            self.accessories_frame.grid_remove()
            self.descriptions_frame.grid_remove()
            self.adjustments_frame.grid_remove()
            self.extra_label.grid_remove()
            self.extra.grid_remove()
            self.left_frame.rowconfigure(0, weight=1)
            self.left_frame.rowconfigure((1, 2, 3, 4, 5, 6), weight=0)
        else:
            for key, slot in self.slots.items():
                row, col = self.slot_original_positions[key]
                slot.grid(row=row, column=col, padx=4, pady=4, sticky="nsew")
            self.accessories_frame.grid()
            self.descriptions_frame.grid()
            self.adjustments_frame.grid()
            self.extra_label.grid()
            self.extra.grid()
            self.left_frame.rowconfigure((0, 1, 2), weight=1, uniform="slotrows")

    def _busy(self, on):
        if on:
            self.btn.state(["disabled"])
            self.progress.grid()
            self.progress.start(12)
        else:
            self.btn.state(["!disabled"])
            self.progress.stop()
            self.progress.grid_remove()

    # ------------------------------------------------------------------
    # PROMPT Y AJUSTES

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
        base_filename = "mano.jpg" if self.base_is_normal and any(w in self.base_description.lower() for w in ("mano", "uñas", "unas")) else ("original.jpg" if self.base_is_normal else "mono.jpg")
        order = []
        if self.base_is_normal and any(word in self.base_description.lower() for word in ("mano", "uñas", "unas")):
            lines = [
                "EDICIÓN DE UÑAS SOBRE LA MANO DE LA FOTO BASE. No generes una persona nueva ni una mano distinta.",
                "Conserva exactamente la mano original, sus dedos, articulaciones, tono y textura de piel, anatomía, pose, perspectiva, iluminación y encuadre.",
                "Modifica únicamente las uñas. No cambies la forma ni el tamaño de los dedos, no añadas ni elimines dedos y no alteres el resto de la fotografía.",
            ]
            if self.slots["unas"].image is not None:
                order.append({"filename": FILE_NAMES["unas"], "label": NAMES["unas"], "image": self.slots["unas"].image})
                lines.append("Usa la referencia específica de uñas como prioridad absoluta para reproducir colores, tonos, diseño, acabado y decoración. No copies la mano de la referencia, solo el estilo de las uñas.")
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
            if any(word in self.base_description.lower() for word in ("mano", "uñas", "unas")):
                lines.append("MODO MANO / UÑAS: la fotografía base muestra una mano. No conviertas la mano en mono chroma ni generes una persona de cuerpo entero. Conserva mano, dedos, anatomía, tono de piel, encuadre y pose originales. Edita únicamente las uñas siguiendo la referencia específica y las instrucciones de uñas; no cambies nada más de la imagen.")
            else:
                lines.append("PASO PREVIO OBLIGATORIO — CONVERTIR LA ROPA EN MONO CHROMA: sustituye las prendas de la persona por un mono enterizo verde chroma uniforme y mate. Conserva identidad, rostro, cabello, piel visible, anatomía, proporciones, postura, manos, pies, iluminación, encuadre y fondo. No conviertas la piel en verde. El mono es una base técnica temporal, no el vestuario final.")
                lines.append("PASO SIGUIENTE — APLICAR EL ESTILISMO: después de establecer la base chroma, aplica todos los cambios solicitados. El resultado final no debe mostrar el mono chroma, salvo que se haya pedido expresamente.")

        def add_ref(filename, label, image):
            number = len(order) + 2
            order.append({"filename": filename, "label": label, "image": image})
            lines.append(f"IMAGEN DE REFERENCIA {number}: {filename} — {label}.")
            return number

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

        clothing_type = self.clothing_var.get()
        clothing_detail = f"El tipo de prenda elegido es {clothing_type}. Si es Vestido, genera un vestido; si es Bikini, genera un bikini; si es Otros, interpreta libremente el conjunto apropiado según las referencias y el resto de instrucciones (por ejemplo, pantalón con top, falda o conjunto), sin pedir aclaraciones. No sustituyas un tipo expresamente elegido por otro."
        if self.avoid_cleavage_var.get():
            clothing_detail += " EVITAR ESCOTE: diseña la prenda sin escote pronunciado ni abertura que exponga el pecho; utiliza un corte cerrado o discreto, sin alterar el tamaño de pecho elegido."
        clothing_detail += " Sustituye el mono chroma por la prenda o conjunto generado y ajústalo a la anatomía real. No copies automáticamente la ropa original; genera según el tipo y las referencias seleccionadas."
        if self.base_is_normal and self.slots["ropa"].image is None and clothing_type == "Otros":
            clothing_detail += " Como no hay una foto específica de ropa y se ha seleccionado Otros, toma la ropa visible en la foto BASE como referencia principal de estilo, sin copiarla de forma obligatoria si otras referencias aportan un conjunto más claro."
        category_rule("ROPA", "ropa", detail=clothing_detail)
        hair_color = self.hair_color_var.get()
        if hair_color == "Personalizado":
            hair_color = self.hair_custom_var.get().strip() or "Automático"
        hair_detail = "Utiliza las referencias visibles de corte, longitud, color, textura y peinado. No copies la identidad de otra persona."
        if hair_color != "Automático":
            hair_detail += f" COLOR DE PELO SELECCIONADO: {hair_color}. Mantén el corte, forma, longitud y peinado de la referencia y modifica únicamente el color del cabello."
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

        prompt, order = self.build_prompt()
        base_filename = "mano.jpg" if self.base_is_normal and any(w in self.base_description.lower() for w in ("mano", "uñas", "unas")) else ("original.jpg" if self.base_is_normal else "mono.jpg")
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

    # ------------------------------------------------------------------
    # GENERACIÓN MEDIANTE API (se conserva el flujo original)

    def generate(self):
        if self.btn.instate(["disabled"]):
            return
        if genai is None:
            messagebox.showerror("Falta una librería", "Ejecuta:  pip install google-genai")
            return
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero una fotografía base (con mono chroma o ropa normal).")
            return
        key = self.key_var.get().strip()
        if not key:
            if messagebox.askyesno(
                "Falta la API key",
                "Para transformar desde la app necesitas una API key de Gemini.\n\n"
                "¿Quieres abrir la página para conseguirla?\n"
                "(Si prefieres el modo gratis, usa «Copiar instrucciones».)",
            ):
                webbrowser.open(KEY_URL)
            return

        self.cfg.update(api_key=key, model=self.model_id())
        self.cfg["ajustes"] = {
            "pecho": self.chest_var.get(),
            "figura": self.figure_var.get(),
            "tipo_prenda": self.clothing_var.get(),
            "color_pelo": self.hair_color_var.get(),
            "color_pelo_personalizado": self.hair_custom_var.get(),
            "evitar_escote": self.avoid_cleavage_var.get(),
            **{key: var.get() for key, var in self.check_vars.items()},
        }
        save_config(self.cfg)

        prompt, order = self.build_prompt()
        contents = [prompt, prepare(self.slots["base"].image)] + [
            prepare(item["image"]) for item in order
        ]
        try:
            package_dir = create_model_package()
            base_filename = "mano.jpg" if self.base_is_normal and any(w in self.base_description.lower() for w in ("mano", "uñas", "unas")) else ("original.jpg" if self.base_is_normal else "mono.jpg")
            self.slots["base"].image.convert("RGB").save(package_dir / base_filename, "JPEG", quality=100, subsampling=0)
            for item in order:
                item["image"].convert("RGB").save(package_dir / item["filename"], "JPEG", quality=100, subsampling=0)
            (package_dir / "mensaje.txt").write_text(prompt, encoding="utf-8")
        except Exception as e:
            messagebox.showerror("No se pudo guardar el paquete", f"No se han podido archivar las fotos y el prompt en Modelos.\n\n{e}")
            return
        self._busy(True)
        self.status.configure(text="Generando... (puede tardar entre 10 y 40 segundos)")
        threading.Thread(
            target=self._worker, args=(key, self.cfg["model"], contents), daemon=True
        ).start()

    def _worker(self, key, model, contents):
        try:
            client = genai.Client(api_key=key)
            resp = client.models.generate_content(model=model, contents=contents)
            img = None
            text = ""
            for cand in resp.candidates or []:
                for part in (cand.content.parts if cand.content else None) or []:
                    if getattr(part, "inline_data", None) and part.inline_data.data:
                        img = Image.open(io.BytesIO(part.inline_data.data)).convert("RGB")
                    elif getattr(part, "text", None):
                        text += part.text
            if img is None:
                raise RuntimeError(text or "El modelo no devolvió ninguna imagen.")
            self.after(0, self._show_result, img)
        except Exception as e:
            self.after(0, self._show_error, str(e))

    def _show_result(self, img):
        self.result_img = img
        self.result_view.set_image(img)
        self._busy(False)
        try:
            AUTO_DIR.mkdir(parents=True, exist_ok=True)
            path = AUTO_DIR / f"resultado_{datetime.now():%Y%m%d_%H%M%S}.jpg"
            img.save(path, "JPEG", quality=95)
            self.status.configure(text=f"¡Listo! Guardada automáticamente en {path}")
        except Exception:
            self.status.configure(text="¡Listo! Usa «Exportar...» para guardarla.")

    def _show_error(self, msg):
        self._busy(False)
        self.status.configure(text="Error.")
        kind, text = friendly_error(msg)
        if kind == "quota":
            if messagebox.askyesno(
                "No se pudo generar",
                text + "\n\n¿Quieres copiar ahora las instrucciones para usarlas gratis, a mano, en Gemini o ChatGPT?",
            ):
                self.copy_instructions()
        else:
            messagebox.showerror("No se pudo generar", f"{text}\n\nDetalle técnico:\n{msg[:400]}")

    # ------------------------------------------------------------------
    # EXPORTACIÓN

    def open_results_folder(self):
        AUTO_DIR.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(AUTO_DIR)
        except Exception:
            messagebox.showinfo("Carpeta de resultados", str(AUTO_DIR))

    def export(self):
        if self.result_img is None:
            messagebox.showinfo("Nada que exportar", "Todavía no hay ningún resultado.")
            return
        start = self.cfg.get("export_dir") or str(Path.home() / "Pictures")
        if not Path(start).exists():
            start = str(Path.home())
        folder = filedialog.askdirectory(title="Elige la carpeta donde guardar", initialdir=start)
        if not folder:
            return
        fmt_name = self.fmt_var.get()
        ext, pil_fmt = FORMATS.get(fmt_name, FORMATS["JPEG"])
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = Path(folder) / f"transformada_{stamp}{ext}"
        n = 2
        while path.exists():
            path = Path(folder) / f"transformada_{stamp}_{n}{ext}"
            n += 1
        try:
            kwargs = {"quality": 95} if pil_fmt in ("JPEG", "WEBP") else {}
            self.result_img.convert("RGB").save(path, pil_fmt, **kwargs)
        except Exception as e:
            messagebox.showerror("Error al exportar", str(e))
            return
        self.cfg.update(export_dir=folder, format=fmt_name)
        save_config(self.cfg)
        self.status.configure(text=f"Guardada en {path}")
        if messagebox.askyesno("Exportada", f"Guardada como:\n{path.name}\n\n¿Abrir la carpeta?"):
            try:
                os.startfile(folder)
            except Exception:
                pass


if __name__ == "__main__":
    App().mainloop()
