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
    ("base", "1. Mono chroma (obligatoria)"),
    ("peinado", "2. Peinado"),
    ("unas", "3. Uñas"),
    ("ropa", "4. Ropa"),
    ("fondo", "5. Fondo"),
    ("pose", "6. Pose"),
]

NAMES = {
    "base": "mono.jpg — foto BASE original",
    "ropa": "ropa.jpg — referencia de vestuario",
    "peinado": "peinado.jpg — referencia de peinado",
    "unas": "uñas.jpg — referencia de uñas",
    "fondo": "fondo.jpg — referencia de fondo",
    "pose": "pose.jpg — referencia de pose corporal",
}

FILE_NAMES = {
    "base": "mono.jpg",
    "ropa": "ropa.jpg",
    "peinado": "peinado.jpg",
    "unas": "uñas.jpg",
    "fondo": "fondo.jpg",
    "pose": "pose.jpg",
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
            self, placeholder="Haz clic para elegir una foto\n(o pasa el ratón y Ctrl+V)",
            upscale=True, on_click=self.choose,
        )
        self.view.grid(row=0, column=0, columnspan=3, sticky="nsew")
        ttk.Button(self, text="Elegir", command=self.choose).grid(row=1, column=0, pady=(6, 0), sticky="ew")
        ttk.Button(self, text="Pegar", command=self.paste).grid(row=1, column=1, pady=(6, 0), sticky="ew")
        ttk.Button(self, text="Quitar", command=self.clear).grid(row=1, column=2, pady=(6, 0), sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure((0, 1, 2), weight=1)
        for widget in (self, self.view):
            widget.bind("<Enter>", lambda _e: setattr(self.app, "active_slot", self))

    def set_image(self, img):
        self.image = img
        self.view.set_image(img)

    def choose(self):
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
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la imagen:\n{e}")

    def paste(self):
        try:
            data = ImageGrab.grabclipboard()
        except Exception:
            data = None
        if isinstance(data, Image.Image):
            self.set_image(data.convert("RGB"))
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
        self.geometry("1250x720")
        self.minsize(900, 560)
        self.cfg = load_config()
        self.result_img = None
        self.active_slot = None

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
        ttk.Button(bar, text="📋 Copiar instrucciones (modo gratis)",
                   command=self.copy_instructions).pack(side="left", padx=8)
        ttk.Button(bar, text="🗑 Limpiar todo", command=self.clear_all).pack(side="left")

        # Cuerpo principal
        body = ttk.Frame(self, padding=(8, 0, 8, 8))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)
        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        left.columnconfigure((0, 1, 2), weight=1, uniform="slots")
        left.rowconfigure((0, 1), weight=1, uniform="slotrows")
        self.slots = {}
        for i, (key, title) in enumerate(SLOTS):
            slot = ImageSlot(left, title, self)
            slot.grid(row=i // 3, column=i % 3, padx=4, pady=4, sticky="nsew")
            self.slots[key] = slot

        adj = ttk.LabelFrame(left, text="Ajustes de cuerpo y aspecto (opcional)", padding=6)
        adj.grid(row=2, column=0, columnspan=3, sticky="ew", padx=4, pady=(2, 4))
        saved = self.cfg.get("ajustes", {})
        self.chest_var = tk.StringVar(value=saved.get("pecho", CHEST_OPTIONS[0]))
        self.figure_var = tk.StringVar(value=saved.get("figura", FIGURE_OPTIONS[0]))
        ttk.Label(adj, text="Pecho:").grid(row=0, column=0, sticky="w")
        ttk.Combobox(adj, textvariable=self.chest_var, values=CHEST_OPTIONS,
                     state="readonly", width=14).grid(row=0, column=1, padx=(4, 16), sticky="w")
        ttk.Label(adj, text="Figura:").grid(row=0, column=2, sticky="w")
        ttk.Combobox(adj, textvariable=self.figure_var, values=FIGURE_OPTIONS,
                     state="readonly", width=20).grid(row=0, column=3, padx=4, sticky="w")
        self.check_vars = {}
        for i, (key, label_text) in enumerate(CHECK_OPTIONS):
            var = tk.BooleanVar(value=bool(saved.get(key, False)))
            self.check_vars[key] = var
            ttk.Checkbutton(adj, text=label_text, variable=var).grid(
                row=1 + i // 2, column=(i % 2) * 2, columnspan=2, sticky="w",
                pady=(4, 0) if i < 2 else 0,
            )

        ttk.Label(left, text="Instrucciones extra (opcional):").grid(
            row=3, column=0, columnspan=3, sticky="w", padx=4)
        self.extra = tk.Text(left, height=3, wrap="word")
        self.extra.grid(row=4, column=0, columnspan=3, sticky="ew", padx=4, pady=(0, 4))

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
            sb, text="Consejo: pasa el ratón sobre un hueco y pulsa Ctrl+V para pegar una imagen copiada.",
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

    def clear_all(self):
        for slot in self.slots.values():
            slot.clear()
        self.extra.delete("1.0", "end")
        self.result_img = None
        self.result_view.set_image(None)
        self.status.configure(text="Todo limpio.")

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
        out = []
        sizes = {"Pequeño": "small", "Mediano": "medium", "Grande": "large"}
        chest = self.chest_var.get()
        if chest in sizes:
            out.append(
                f"- BUST: give the person a natural-looking {sizes[chest]} bust, "
                "shaped realistically under the clothing."
            )
        figures = {
            "Cintura más marcada": "a more defined, narrower waist",
            "Caderas más anchas": "wider, fuller hips",
            "Reloj de arena": "an hourglass figure (defined waist with fuller hips)",
        }
        figure = self.figure_var.get()
        if figure in figures:
            out.append(f"- FIGURE: give the person {figures[figure]}, realistic and proportionate.")
        v = self.check_vars
        if v["sin_bulto"].get():
            out.append("- SILHOUETTE: make the groin area under the clothing look smooth and flat, with no visible bulge.")
        if v["sin_vello"].get():
            out.append("- BODY HAIR: remove visible hair from the arms, legs and other visible skin, leaving smooth natural-looking skin.")
        if v["sin_vello_facial"].get():
            out.append("- FACIAL HAIR: make the person clean-shaven, with no beard or stubble.")
        if v["piel_suave"].get():
            out.append("- SKIN: make the skin look soft, smooth and even, while keeping it realistic.")
        if v["maquillaje"].get():
            out.append("- MAKEUP: add subtle, natural-looking makeup.")
        if v["hombros"].get():
            out.append("- SHOULDERS: make the shoulders slightly narrower and softer.")
        return out

    def build_prompt(self):
        """Construye el prompt y devuelve el orden de las fotos de referencia."""
        adj = self.adjustment_lines()
        has = {key: self.slots[key].image is not None for key in self.slots}
        base = self.slots["base"].image
        base_width, base_height = base.size

        lines = [
            "IMAGE EDITING TASK — USE THE FILES BY THEIR EXACT FILENAMES.",
            (
                "BASE IMAGE: mono.jpg. This is the original photograph to edit and the "
                "absolute primary reference. Apply the requested edits directly to mono.jpg; "
                "do not recreate the scene or person from scratch."
            ),
            (
                f"OUTPUT QUALITY AND SIZE: the BASE image mono.jpg is {base_width} × {base_height} pixels. "
                "The final image must be at least as large and as detailed as this BASE image whenever "
                "the image generator permits. Preserve the BASE image's pixel dimensions "
                f"({base_width} × {base_height}) or use a higher resolution. Never intentionally "
                "downscale, shrink, blur, compress into a thumbnail, or reduce image quality. "
                "Preserve its original aspect ratio and orientation; do not crop or change framing "
                "unless a requested pose or edit makes a minimal adjustment genuinely necessary. "
                "Use the highest resolution and quality available."
            ),
            (
                "The file mono.jpg is the BASE photograph, not a style reference. Keep the person's "
                "facial identity and skin tone as in mono.jpg. Preserve all body proportions except "
                "for the explicit body adjustments selected in this app."
                if adj else
                "The file mono.jpg is the BASE photograph, not a style reference. Keep the person's "
                "facial identity, skin tone and body proportions as in mono.jpg."
            ),
            (
                "Use each additional file only for the specific purpose stated below. Do not mix up "
                "the references or copy unrelated features from them. The numbered upload order is: "
                "1. mono.jpg (BASE), followed only by the optional files listed in this prompt."
            ),
        ]

        if not has["pose"]:
            lines.append("Keep the person's original pose from mono.jpg.")
        if not has["fondo"]:
            lines.append("Keep the original background and lighting from mono.jpg.")
        lines.append("Only make the changes explicitly requested below; do not add unrequested objects, accessories or alterations.")

        idx = 2
        order = []

        if has["ropa"]:
            lines.append(
                f"- CLOTHING — ropa.jpg (uploaded image {idx}): use this image only as the clothing/outfit "
                "reference. Replace the chroma bodysuit with this outfit and fit it naturally to the "
                "person's body and pose. Do not copy its person's face, hair, background or pose."
            )
            order.append("ropa")
            idx += 1
        else:
            lines.append("- CLOTHING: replace the chroma bodysuit with simple, neutral, casual clothes.")

        if has["peinado"]:
            lines.append(
                f"- HAIRSTYLE — peinado.jpg (uploaded image {idx}): use this image only as the hairstyle "
                "(cut, length, color and texture) reference. Do not copy its clothes, face, pose or background."
            )
            order.append("peinado")
            idx += 1

        if has["unas"]:
            lines.append(
                f"- NAILS — uñas.jpg (uploaded image {idx}): use this image only for the nail design "
                "(shape, length, color and pattern) and apply it to the person's fingernails if visible."
            )
            order.append("unas")
            idx += 1

        if has["fondo"]:
            lines.append(
                f"- BACKGROUND — fondo.jpg (uploaded image {idx}): use this image only as the setting/background. "
                "Do not copy any people or subjects appearing in it. Match lighting, shadows, perspective "
                "and color so the person looks naturally integrated into the scene."
            )
            order.append("fondo")
            idx += 1

        if has["pose"]:
            lines.append(
                f"- BODY POSE — pose.jpg (uploaded image {idx}): use this image only as a reference for "
                "body position, arms, legs and head angle. Do not copy that person's face, identity, body "
                "shape, clothes or background."
            )
            order.append("pose")
            idx += 1

        if adj:
            lines.extend(adj)
            lines.append(
                "Keep the result fully clothed, tasteful and non-explicit. Clothing must remain on "
                "and cover the body naturally."
            )

        lines.append(
            "Remove all chroma-key colored areas that remain visible (including face covering, hands or feet, "
            "if present), replacing them with natural skin or matching clothing as appropriate."
        )
        lines.append(
            "REALISM: preserve believable human anatomy, hands, fingers, skin texture, fabric texture, "
            "lighting and natural shadows. Avoid distorted limbs, extra fingers, malformed features, "
            "artificial edges or plastic-looking skin."
        )
        extra = self.extra.get("1.0", "end").strip()
        if extra:
            lines.append(f"ADDITIONAL USER INSTRUCTIONS (follow these as well): {extra}")
        lines.append(
            "Return one finished, photorealistic image. Prioritize fidelity to the BASE image and "
            "the highest output resolution and image quality available."
        )
        return "\n".join(lines), order

    # ------------------------------------------------------------------
    # MODO GRATUITO: PAQUETE DE FOTOS + MENSAJE

    def copy_instructions(self):
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero la foto con el mono chroma.")
            return

        prompt, order = self.build_prompt()
        selected_order = ["base"] + order
        listing = "\n".join(
            f"  {i}. {NAMES[key]}" for i, key in enumerate(selected_order, 1)
        )

        try:
            package_dir = create_model_package()
            for key in selected_order:
                img = self.slots[key].image
                filepath = package_dir / FILE_NAMES[key]
                # Sin reducir dimensiones. JPEG de máxima calidad y sin submuestreo de color.
                img.convert("RGB").save(
                    filepath, "JPEG", quality=100, subsampling=0, optimize=True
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
        except Exception as e:
            messagebox.showerror("Error con el portapapeles", f"No se pudieron copiar las instrucciones:\n{e}")
            return

        self.status.configure(text=f"Paquete preparado en: {package_dir}")
        messagebox.showinfo(
            "Paquete preparado",
            "Las instrucciones están copiadas al portapapeles.\n\n"
            "Las fotografías y el mensaje también están guardados en:\n\n"
            f"{package_dir}\n\n"
            "Sube las fotos a Gemini EN ESTE ORDEN:\n\n"
            f"{listing}\n\n"
            "Después pega el texto con Ctrl+V y envíalo.",
        )
        if messagebox.askyesno("Abrir carpeta", "¿Quieres abrir ahora la carpeta con las fotografías?"):
            try:
                os.startfile(package_dir)
            except Exception:
                messagebox.showinfo("Carpeta del paquete", str(package_dir))

    # ------------------------------------------------------------------
    # GENERACIÓN MEDIANTE API (se conserva el flujo original)

    def generate(self):
        if self.btn.instate(["disabled"]):
            return
        if genai is None:
            messagebox.showerror("Falta una librería", "Ejecuta:  pip install google-genai")
            return
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero la foto con el mono chroma.")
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
            **{key: var.get() for key, var in self.check_vars.items()},
        }
        save_config(self.cfg)

        prompt, order = self.build_prompt()
        contents = [prompt, prepare(self.slots["base"].image)] + [
            prepare(self.slots[key].image) for key in order
        ]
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
                text + "\n\n¿Quieres copiar ahora las instrucciones para usarlas gratis, a mano, en gemini.google.com?",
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
