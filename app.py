
"""
Transformador de mono chroma
----------------------------
Sube una foto de una persona con mono chroma (verde, azul...) y, opcionalmente,
fotos de referencia (peinado, uñas, ropa, fondo, pose). La app las envía a un
modelo de edición de imágenes (Google Gemini) y te devuelve la foto transformada.

Modo gratis: «Copiar instrucciones» te deja el texto listo para pegarlo a mano
en gemini.google.com junto con tus fotos.

Requisitos: Python 3.10+  ->  pip install -r requirements.txt
Ejecutar:   python app.py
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
    "base": "foto con el mono chroma",
    "ropa": "ropa",
    "peinado": "peinado",
    "unas": "uñas",
    "fondo": "fondo",
    "pose": "pose",
}

# Nombres de los archivos que se guardarán en la carpeta Modelos.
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
    "Sin cambios",
    "Cintura más marcada",
    "Caderas más anchas",
    "Reloj de arena",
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
    """
    Devuelve la carpeta donde está el programa.

    Si está convertido en EXE, utiliza la carpeta del ejecutable.
    Si se ejecuta como Python, utiliza la carpeta de app.py.
    """
    import sys

    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    return Path(__file__).resolve().parent


def create_model_package():
    """
    Crea una carpeta nueva dentro de Modelos, junto al programa.

    Cada paquete contiene las fotografías seleccionadas y el mensaje
    correspondiente para Gemini.
    """
    models_dir = app_folder() / "Modelos"
    models_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    package_dir = models_dir / stamp

    # Evita sobrescribir una carpeta si se crean dos paquetes
    # durante el mismo segundo.
    counter = 2
    while package_dir.exists():
        package_dir = models_dir / f"{stamp}_{counter}"
        counter += 1

    package_dir.mkdir(parents=True, exist_ok=False)
    return package_dir


# ----------------------------------------------------------------------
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
    """De la lista de modelos de la cuenta, se queda con los que generan imágenes."""
    out = []
    for n in names:
        n = n.replace("models/", "")
        low = n.lower()
        if "image" in low and not low.startswith("imagen") and n not in out:
            out.append(n)
    return sorted(out)


def prepare(img):
    """Copia reducida de la imagen para enviarla al modelo."""
    img = img.copy()
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    return img


def friendly_error(msg):
    """Convierte errores técnicos en mensajes claros. Devuelve (tipo, texto)."""
    m = msg.lower()

    if "resource_exhausted" in m or "429" in m or "quota" in m:
        return "quota", (
            "Esta clave de Google no tiene cuota para generar imágenes.\n\n"
            "Los modelos de imágenes de Gemini no están en el nivel gratuito. "
            "Para usarlos desde la app hay que activar la facturación en "
            "aistudio.google.com/apikey (se paga unos céntimos por imagen)."
        )

    if (
        "api key" in m
        or "api_key" in m
        or "permission_denied" in m
        or "unauthenticated" in m
    ):
        return "key", (
            "La API key no es válida o no tiene permisos. "
            "Revisa que la hayas copiado completa."
        )

    if "not found" in m or "404" in m:
        return "model", (
            "Ese modelo no existe o no está disponible para tu clave. "
            "Prueba otro en el campo «Modelo»."
        )

    if (
        "safety" in m
        or "blocked" in m
        or "prohibited" in m
        or "no devolvió ninguna imagen" in m
    ):
        return "safety", (
            "El modelo no ha generado la imagen (filtros de seguridad u otro motivo). "
            "Prueba con menos ajustes, otras fotos o instrucciones más simples."
        )

    if (
        "getaddrinfo" in m
        or "connect" in m
        or "timed out" in m
        or "timeout" in m
    ):
        return "net", (
            "No hay conexión con Google. Comprueba tu internet y vuelve a intentarlo."
        )

    return "other", "Ha ocurrido un error al generar la imagen."


# ----------------------------------------------------------------------
class ImageView(tk.Canvas):
    """Muestra una imagen ajustada al espacio disponible y se reescala sola."""

    def __init__(self, master, placeholder="(sin imagen)", upscale=False, on_click=None):
        super().__init__(
            master,
            width=50,
            height=50,
            bg="#e4e4e4",
            highlightthickness=0,
        )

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

        w = self.winfo_width()
        h = self.winfo_height()

        if w < 10 or h < 10:
            return

        if self.image is None:
            self.create_text(
                w / 2,
                h / 2,
                text=self.placeholder,
                fill="#666",
                width=max(w - 12, 20),
                justify="center",
            )
            return

        iw, ih = self.image.size
        scale = min(w / iw, h / ih)

        if not self.upscale:
            scale = min(scale, 1.0)

        size = (
            max(1, int(iw * scale)),
            max(1, int(ih * scale)),
        )

        self._tk = ImageTk.PhotoImage(
            self.image.resize(size, Image.LANCZOS)
        )

        self.create_image(
            w / 2,
            h / 2,
            image=self._tk,
        )


class ImageSlot(ttk.LabelFrame):

    def __init__(self, master, title, app):
        super().__init__(master, text=title, padding=6)

        self.app = app
        self.image = None

        self.view = ImageView(
            self,
            placeholder="Haz clic para elegir una foto\n(o pasa el ratón y Ctrl+V)",
            upscale=True,
            on_click=self.choose,
        )

        self.view.grid(
            row=0,
            column=0,
            columnspan=3,
            sticky="nsew",
        )

        ttk.Button(
            self,
            text="Elegir",
            command=self.choose,
        ).grid(row=1, column=0, pady=(6, 0), sticky="ew")

        ttk.Button(
            self,
            text="Pegar",
            command=self.paste,
        ).grid(row=1, column=1, pady=(6, 0), sticky="ew")

        ttk.Button(
            self,
            text="Quitar",
            command=self.clear,
        ).grid(row=1, column=2, pady=(6, 0), sticky="ew")

        self.rowconfigure(0, weight=1)
        self.columnconfigure((0, 1, 2), weight=1)

        for w in (self, self.view):
            w.bind(
                "<Enter>",
                lambda _e: setattr(self.app, "active_slot", self),
            )

    def set_image(self, img):
        self.image = img
        self.view.set_image(img)

    def choose(self):
        p = filedialog.askopenfilename(
            title="Elegir imagen",
            filetypes=[
                ("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"),
                ("Todos", "*.*"),
            ],
        )

        if p:
            self._load_path(p)

    def _load_path(self, p):
        try:
            img = Image.open(p)
            img.load()
            self.set_image(img.convert("RGB"))
        except Exception as e:
            messagebox.showerror(
                "Error",
                f"No se pudo abrir la imagen:\n{e}",
            )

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
                "Primero copia una imagen (por ejemplo, clic derecho → "
                "«Copiar imagen» en el navegador o Ctrl+C sobre un archivo) "
                "y vuelve a pulsar «Pegar».",
            )

    def clear(self):
        self.set_image(None)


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
        style.configure(
            "Big.TButton",
            font=("Segoe UI", 11, "bold"),
            padding=(14, 6),
        )

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # ---------------- Barra superior

        top = ttk.Frame(self, padding=8)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(2, weight=1)

        # Claves guardadas (perfiles)
        self.keys = dict(self.cfg.get("keys", {}))

        if not self.keys and self.cfg.get("api_key"):
            self.keys = {"Principal": self.cfg["api_key"]}

        ttk.Label(top, text="Clave:").grid(
            row=0,
            column=0,
            sticky="w",
        )

        self.profile_var = tk.StringVar(
            value=self.cfg.get(
                "key_name",
                next(iter(self.keys), ""),
            )
        )

        self.profile_box = ttk.Combobox(
            top,
            textvariable=self.profile_var,
            values=list(self.keys),
            state="readonly",
            width=14,
        )

        self.profile_box.grid(row=0, column=1, padx=6)
        self.profile_box.bind(
            "<<ComboboxSelected>>",
            self._select_profile,
        )

        self.key_var = tk.StringVar(
            value=self.keys.get(
                self.profile_var.get(),
                self.cfg.get("api_key", ""),
            )
        )

        self.key_entry = ttk.Entry(
            top,
            textvariable=self.key_var,
            show="•",
        )

        self.key_entry.grid(
            row=0,
            column=2,
            padx=(0, 6),
            sticky="ew",
        )

        self.show_key = tk.BooleanVar(value=False)

        ttk.Checkbutton(
            top,
            text="Ver",
            variable=self.show_key,
            command=self._toggle_key,
        ).grid(row=0, column=3)

        ttk.Button(
            top,
            text="Guardar clave",
            command=self.save_key_profile,
        ).grid(row=0, column=4, padx=(6, 0))

        ttk.Button(
            top,
            text="Borrar",
            command=self.delete_key_profile,
        ).grid(row=0, column=5, padx=6)

        ttk.Button(
            top,
            text="Conseguir clave",
            command=lambda: webbrowser.open(KEY_URL),
        ).grid(row=0, column=6)

        # Modelos
        self.model_choices = dict(MODEL_CHOICES)
        saved_id = self.cfg.get("model", DEFAULT_MODEL)

        label = next(
            (k for k, v in self.model_choices.items() if v == saved_id),
            saved_id,
        )

        ttk.Label(top, text="Modelo:").grid(
            row=1,
            column=0,
            sticky="w",
            pady=(6, 0),
        )

        self.model_var = tk.StringVar(value=label)

        self.model_box = ttk.Combobox(
            top,
            textvariable=self.model_var,
            values=list(self.model_choices),
        )

        self.model_box.grid(
            row=1,
            column=1,
            columnspan=2,
            padx=6,
            pady=(6, 0),
            sticky="ew",
        )

        ttk.Button(
            top,
            text="🔍 Buscar modelos de imágenes de mi clave",
            command=self.refresh_models,
        ).grid(
            row=1,
            column=3,
            columnspan=4,
            sticky="w",
            pady=(6, 0),
        )

        bar = ttk.Frame(top)
        bar.grid(
            row=2,
            column=0,
            columnspan=7,
            sticky="w",
            pady=(8, 0),
        )

        self.btn = ttk.Button(
            bar,
            text="✨ Transformar",
            style="Big.TButton",
            command=self.generate,
        )
        self.btn.pack(side="left")

        ttk.Button(
            bar,
            text="📋 Copiar instrucciones (modo gratis)",
            command=self.copy_instructions,
        ).pack(side="left", padx=8)

        ttk.Button(
            bar,
            text="🗑 Limpiar todo",
            command=self.clear_all,
        ).pack(side="left")

        # ---------------- Cuerpo

        body = ttk.Frame(self, padding=(8, 0, 8, 8))
        body.grid(row=1, column=0, sticky="nsew")

        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body)
        left.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 6),
        )

        left.columnconfigure(
            (0, 1, 2),
            weight=1,
            uniform="slots",
        )

        left.rowconfigure(
            (0, 1),
            weight=1,
            uniform="slotrows",
        )

        self.slots = {}

        for i, (key, title) in enumerate(SLOTS):
            s = ImageSlot(left, title, self)

            s.grid(
                row=i // 3,
                column=i % 3,
                padx=4,
                pady=4,
                sticky="nsew",
            )

            self.slots[key] = s

        adj = ttk.LabelFrame(
            left,
            text="Ajustes de cuerpo y aspecto (opcional)",
            padding=6,
        )

        adj.grid(
            row=2,
            column=0,
            columnspan=3,
            sticky="ew",
            padx=4,
            pady=(2, 4),
        )

        saved = self.cfg.get("ajustes", {})

        self.chest_var = tk.StringVar(
            value=saved.get("pecho", CHEST_OPTIONS[0])
        )

        self.figure_var = tk.StringVar(
            value=saved.get("figura", FIGURE_OPTIONS[0])
        )

        ttk.Label(adj, text="Pecho:").grid(
            row=0,
            column=0,
            sticky="w",
        )

        ttk.Combobox(
            adj,
            textvariable=self.chest_var,
            values=CHEST_OPTIONS,
            state="readonly",
            width=14,
        ).grid(
            row=0,
            column=1,
            padx=(4, 16),
            sticky="w",
        )

        ttk.Label(adj, text="Figura:").grid(
            row=0,
            column=2,
            sticky="w",
        )

        ttk.Combobox(
            adj,
            textvariable=self.figure_var,
            values=FIGURE_OPTIONS,
            state="readonly",
            width=20,
        ).grid(
            row=0,
            column=3,
            padx=4,
            sticky="w",
        )

        self.check_vars = {}

        for i, (key, label) in enumerate(CHECK_OPTIONS):
            v = tk.BooleanVar(
                value=bool(saved.get(key, False))
            )

            self.check_vars[key] = v

            ttk.Checkbutton(
                adj,
                text=label,
                variable=v,
            ).grid(
                row=1 + i // 2,
                column=(i % 2) * 2,
                columnspan=2,
                sticky="w",
                pady=(4, 0) if i < 2 else 0,
            )

        ttk.Label(
            left,
            text="Instrucciones extra (opcional):",
        ).grid(
            row=3,
            column=0,
            columnspan=3,
            sticky="w",
            padx=4,
        )

        self.extra = tk.Text(
            left,
            height=3,
            wrap="word",
        )

        self.extra.grid(
            row=4,
            column=0,
            columnspan=3,
            sticky="ew",
            padx=4,
            pady=(0, 4),
        )

        right = ttk.LabelFrame(
            body,
            text="Resultado",
            padding=8,
        )

        right.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(6, 0),
        )

        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)

        self.result_view = ImageView(
            right,
            placeholder="Aquí aparecerá la imagen.",
            upscale=True,
        )

        self.result_view.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        export_bar = ttk.Frame(right)
        export_bar.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(8, 0),
        )

        export_bar.columnconfigure(2, weight=1)

        ttk.Label(
            export_bar,
            text="Formato:",
        ).grid(row=0, column=0, sticky="w")

        self.fmt_var = tk.StringVar(
            value=self.cfg.get("format", "JPEG")
        )

        ttk.Combobox(
            export_bar,
            textvariable=self.fmt_var,
            values=list(FORMATS),
            state="readonly",
            width=8,
        ).grid(
            row=0,
            column=1,
            padx=6,
        )

        ttk.Button(
            export_bar,
            text="📁 Exportar...",
            command=self.export,
        ).grid(
            row=0,
            column=2,
            sticky="ew",
        )

        ttk.Button(
            export_bar,
            text="Abrir carpeta de resultados",
            command=self.open_results_folder,
        ).grid(
            row=1,
            column=0,
            columnspan=3,
            sticky="ew",
            pady=(6, 0),
        )

        # ---------------- Barra de estado

        sb = ttk.Frame(self, relief="sunken")
        sb.grid(row=2, column=0, sticky="ew")
        sb.columnconfigure(0, weight=1)

        self.status = ttk.Label(
            sb,
            text=(
                "Consejo: pasa el ratón sobre un hueco y pulsa Ctrl+V "
                "para pegar una imagen copiada."
            ),
            padding=(10, 2),
            anchor="w",
        )

        self.status.grid(
            row=0,
            column=0,
            sticky="ew",
        )

        self.progress = ttk.Progressbar(
            sb,
            mode="indeterminate",
            length=160,
        )

        self.progress.grid(
            row=0,
            column=1,
            padx=8,
        )

        self.progress.grid_remove()

        # ---------------- Atajos

        self.bind(
            "<Control-Return>",
            lambda _e: self.generate(),
        )

        self.bind("<Control-v>", self._on_paste)
        self.bind("<Control-V>", self._on_paste)

    # ------------------------------------------------------------------
    def model_id(self):
        v = self.model_var.get().strip()
        return self.model_choices.get(v, v or DEFAULT_MODEL)

    def _select_profile(self, _event=None):
        name = self.profile_var.get()

        if name in self.keys:
            self.key_var.set(self.keys[name])
            self.cfg["key_name"] = name
            save_config(self.cfg)

    def save_key_profile(self):
        key = self.key_var.get().strip()

        if not key:
            messagebox.showinfo(
                "Guardar clave",
                "Primero pega la clave en el campo.",
            )
            return

        name = simpledialog.askstring(
            "Guardar clave",
            "Ponle un nombre a esta clave (por ejemplo: Personal):",
            initialvalue=self.profile_var.get() or "Principal",
            parent=self,
        )

        if not name or not name.strip():
            return

        name = name.strip()
        self.keys[name] = key
        self.profile_var.set(name)

        self.profile_box.configure(
            values=list(self.keys)
        )

        self.cfg.update(
            keys=self.keys,
            key_name=name,
        )

        save_config(self.cfg)
        self.status.configure(
            text=f"Clave «{name}» guardada."
        )

    def delete_key_profile(self):
        name = self.profile_var.get()

        if name not in self.keys:
            return

        if not messagebox.askyesno(
            "Borrar clave",
            f"¿Borrar la clave guardada «{name}» de este ordenador?",
        ):
            return

        del self.keys[name]

        self.profile_var.set(
            next(iter(self.keys), "")
        )

        self.profile_box.configure(
            values=list(self.keys)
        )

        self.key_var.set(
            self.keys.get(self.profile_var.get(), "")
        )

        self.cfg.update(
            keys=self.keys,
            key_name=self.profile_var.get(),
        )

        if not self.keys:
            self.cfg.pop("api_key", None)

        save_config(self.cfg)

    def refresh_models(self):
        if genai is None:
            messagebox.showerror(
                "Falta una librería",
                "Ejecuta:  pip install google-genai",
            )
            return

        key = self.key_var.get().strip()

        if not key:
            messagebox.showinfo(
                "Buscar modelos",
                "Primero pega tu clave de Gemini.",
            )
            return

        self.status.configure(
            text="Buscando modelos de imágenes disponibles..."
        )

        def work():
            try:
                client = genai.Client(api_key=key)
                ids = image_model_ids(
                    [m.name for m in client.models.list()]
                )
                self.after(
                    0,
                    self._models_found,
                    ids,
                )
            except Exception as e:
                self.after(
                    0,
                    self._show_error,
                    str(e),
                )

        threading.Thread(
            target=work,
            daemon=True,
        ).start()

    def _models_found(self, ids):
        if not ids:
            self.status.configure(
                text="No se han encontrado modelos de imágenes para esta clave."
            )
            return

        known = {
            v: k for k, v in MODEL_CHOICES.items()
        }

        for mid in ids:
            self.model_choices.setdefault(
                known.get(mid, mid),
                mid,
            )

        self.model_box.configure(
            values=list(self.model_choices)
        )

        self.status.configure(
            text=(
                f"Encontrados {len(ids)} modelos de imágenes. "
                "Despliega la lista «Modelo»."
            )
        )

    def _toggle_key(self):
        self.key_entry.configure(
            show="" if self.show_key.get() else "•"
        )

    def _on_paste(self, _event):
        w = self.focus_get()

        if isinstance(
            w,
            (tk.Text, tk.Entry, ttk.Entry, ttk.Combobox),
        ):
            return

        slot = self.active_slot

        if slot is None:
            slot = next(
                (
                    s for s in self.slots.values()
                    if s.image is None
                ),
                self.slots["base"],
            )

        slot.paste()
        return "break"

    def clear_all(self):
        for s in self.slots.values():
            s.clear()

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
    def adjustment_lines(self):
        out = []

        sizes = {
            "Pequeño": "small",
            "Mediano": "medium",
            "Grande": "large",
        }

        chest = self.chest_var.get()

        if chest in sizes:
            out.append(
                f"- BUST: give the person a natural-looking "
                f"{sizes[chest]} bust, shaped realistically under the clothing."
            )

        figs = {
            "Cintura más marcada": "a more defined, narrower waist",
            "Caderas más anchas": "wider, fuller hips",
            "Reloj de arena": (
                "an hourglass figure "
                "(defined waist with fuller hips)"
            ),
        }

        figure = self.figure_var.get()

        if figure in figs:
            out.append(
                f"- FIGURE: give the person {figs[figure]}, "
                "realistic and proportionate."
            )

        v = self.check_vars

        if v["sin_bulto"].get():
            out.append(
                "- SILHOUETTE: make the groin area under the clothing "
                "look smooth and flat, with no visible bulge."
            )

        if v["sin_vello"].get():
            out.append(
                "- BODY HAIR: remove visible hair from the arms, legs "
                "and other visible skin, leaving smooth natural-looking skin."
            )

        if v["sin_vello_facial"].get():
            out.append(
                "- FACIAL HAIR: make the person clean-shaven, "
                "with no beard or stubble."
            )

        if v["piel_suave"].get():
            out.append(
                "- SKIN: make the skin look soft, smooth and even, "
                "while keeping it realistic."
            )

        if v["maquillaje"].get():
            out.append(
                "- MAKEUP: add subtle, natural-looking makeup."
            )

        if v["hombros"].get():
            out.append(
                "- SHOULDERS: make the shoulders slightly narrower and softer."
            )

        return out

    def build_prompt(self):
        adj = self.adjustment_lines()

        has = {
            k: self.slots[k].image is not None
            for k in self.slots
        }

        lines = [
            (
                "Edit the FIRST image. It shows a person wearing a solid "
                "chroma-key colored bodysuit (morphsuit) that covers their body."
            ),
            (
                "Keep the person's face identity and skin tone exactly as in the first image"
                + (
                    ", and keep the body proportions except for the body adjustments listed below."
                    if adj
                    else ", and keep the body proportions exactly as well."
                )
            ),
        ]

        if not has["pose"]:
            lines.append("Keep the person's original pose.")

        if not has["fondo"]:
            lines.append("Keep the original background and lighting.")

        lines.append("Only change what is listed below.")

        idx = 2
        order = []

        if has["ropa"]:
            lines.append(
                f"- CLOTHING: replace the chroma bodysuit with the outfit shown in image {idx}. "
                "Fit it naturally to the person's body and pose."
            )
            order.append("ropa")
            idx += 1
        else:
            lines.append(
                "- CLOTHING: replace the chroma bodysuit with simple, neutral, casual clothes."
            )

        if has["peinado"]:
            lines.append(
                f"- HAIRSTYLE: give the person the hairstyle "
                f"(cut, length, color, texture) shown in image {idx}."
            )
            order.append("peinado")
            idx += 1

        if has["unas"]:
            lines.append(
                f"- NAILS: apply the nail design "
                f"(shape, length, color, pattern) shown in image {idx} "
                "to the person's fingernails, if they are visible."
            )
            order.append("unas")
            idx += 1

        if has["fondo"]:
            lines.append(
                f"- BACKGROUND: place the person in the setting shown in image {idx}, "
                "using that scene as the background. Adjust the lighting, shadows "
                "and color on the person so it looks natural and photorealistic. "
                f"Do not copy any people that appear in image {idx}."
            )
            order.append("fondo")
            idx += 1

        if has["pose"]:
            lines.append(
                f"- POSE: change the person's body pose to match the pose in image {idx} "
                "(body position, arms, legs, head angle). Use that image only as a pose reference: "
                "do not copy that person's face, body, clothes or background."
            )
            order.append("pose")
            idx += 1

        if adj:
            lines.extend(adj)
            lines.append(
                "Everything must remain fully clothed, tasteful and non-explicit: "
                "the clothing stays on and covers the body naturally."
            )

        lines.append(
            "If any chroma-colored areas (face-covering, hands, feet) remain after the changes, "
            "replace them with natural skin or matching clothing."
        )

        extra = self.extra.get("1.0", "end").strip()

        if extra:
            lines.append(
                f"Additional instructions: {extra}"
            )

        lines.append(
            "Output a single photorealistic image."
        )

        return "\n".join(lines), order

    # ------------------------------------------------------------------
    def copy_instructions(self):
        """
        Modo gratuito:
        - Copia las instrucciones para Gemini.
        - Crea una carpeta dentro de Modelos junto al programa.
        - Guarda las fotos seleccionadas en el mismo orden que el mensaje.
        - Guarda también el mensaje en un archivo TXT.
        """

        if not self.slots["base"].image:
            messagebox.showwarning(
                "Falta la foto",
                "Sube primero la foto con el mono chroma.",
            )
            return

        prompt, order = self.build_prompt()

        # La primera foto siempre es la del mono.
        # Las demás siguen exactamente el orden de las referencias
        # numeradas en las instrucciones de Gemini.
        selected_order = ["base"] + order

        listing = "\n".join(
            f"  {i}. {NAMES[k]}"
            for i, k in enumerate(selected_order, 1)
        )

        try:
            # Crear carpeta Modelos junto al programa.
            package_dir = create_model_package()

            # Guardar las fotos en el orden correcto.
            for key in selected_order:
                img = self.slots[key].image
                filename = FILE_NAMES[key]
                filepath = package_dir / filename

                # Guardar como JPEG para facilitar la subida a Gemini.
                img.convert("RGB").save(
                    filepath,
                    "JPEG",
                    quality=95,
                )

            # Guardar también las instrucciones en un TXT.
            message_file = package_dir / "mensaje.txt"

            message_file.write_text(
                prompt,
                encoding="utf-8",
            )

        except Exception as e:
            messagebox.showerror(
                "No se pudo crear el paquete",
                "No se han podido guardar las fotografías.\n\n"
                f"Detalle: {e}\n\n"
                "Comprueba que tienes permisos para escribir "
                "en la carpeta donde está el programa.",
            )
            return

        # Copiar las instrucciones al portapapeles.
        try:
            self.clipboard_clear()
            self.clipboard_append(prompt)
            self.update()
        except Exception as e:
            messagebox.showerror(
                "Error con el portapapeles",
                f"No se pudieron copiar las instrucciones:\n{e}",
            )
            return

        self.status.configure(
            text=f"Paquete preparado en: {package_dir}"
        )

        messagebox.showinfo(
            "Paquete preparado",
            "Las instrucciones están copiadas al portapapeles.\n\n"
            "También he guardado todas las fotografías en esta carpeta:\n\n"
            f"{package_dir}\n\n"
            "Sube las fotos a Gemini EN ESTE ORDEN:\n\n"
            f"{listing}\n\n"
            "Después pega el texto con Ctrl+V y envía.",
        )

        # Ofrecer abrir directamente la carpeta creada.
        if messagebox.askyesno(
            "Abrir carpeta",
            "¿Quieres abrir ahora la carpeta con las fotografías?",
        ):
            try:
                os.startfile(package_dir)
            except Exception:
                messagebox.showinfo(
                    "Carpeta del paquete",
                    str(package_dir),
                )

    # ------------------------------------------------------------------
    def generate(self):
        if self.btn.instate(["disabled"]):
            return

        if genai is None:
            messagebox.showerror(
                "Falta una librería",
                "Ejecuta:  pip install google-genai",
            )
            return

        if not self.slots["base"].image:
            messagebox.showwarning(
                "Falta la foto",
                "Sube primero la foto con el mono chroma.",
            )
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

        self.cfg.update(
            api_key=key,
            model=self.model_id(),
        )

        self.cfg["ajustes"] = {
            "pecho": self.chest_var.get(),
            "figura": self.figure_var.get(),
            **{
                k: v.get()
                for k, v in self.check_vars.items()
            },
        }

        save_config(self.cfg)

        prompt, order = self.build_prompt()

        contents = [
            prompt,
            prepare(self.slots["base"].image),
        ] + [
            prepare(self.slots[k].image)
            for k in order
        ]

        self._busy(True)

        self.status.configure(
            text="Generando... (puede tardar entre 10 y 40 segundos)"
        )

        threading.Thread(
            target=self._worker,
            args=(key, self.cfg["model"], contents),
            daemon=True,
        ).start()

    def _worker(self, key, model, contents):
        try:
            client = genai.Client(api_key=key)

            resp = client.models.generate_content(
                model=model,
                contents=contents,
            )

            img = None
            text = ""

            for cand in resp.candidates or []:
                for part in (
                    cand.content.parts
                    if cand.content
                    else None
                ) or []:

                    if (
                        getattr(part, "inline_data", None)
                        and part.inline_data.data
                    ):
                        img = Image.open(
                            io.BytesIO(part.inline_data.data)
                        ).convert("RGB")

                    elif getattr(part, "text", None):
                        text += part.text

            if img is None:
                raise RuntimeError(
                    text or "El modelo no devolvió ninguna imagen."
                )

            self.after(
                0,
                self._show_result,
                img,
            )

        except Exception as e:
            self.after(
                0,
                self._show_error,
                str(e),
            )

    def _show_result(self, img):
        self.result_img = img
        self.result_view.set_image(img)
        self._busy(False)

        # Autoguardado: nunca se pierde un resultado.
        try:
            AUTO_DIR.mkdir(
                parents=True,
                exist_ok=True,
            )

            path = AUTO_DIR / (
                f"resultado_{datetime.now():%Y%m%d_%H%M%S}.jpg"
            )

            img.save(
                path,
                "JPEG",
                quality=95,
            )

            self.status.configure(
                text=f"¡Listo! Guardada automáticamente en {path}"
            )

        except Exception:
            self.status.configure(
                text="¡Listo! Usa «Exportar...» para guardarla."
            )

    def _show_error(self, msg):
        self._busy(False)
        self.status.configure(text="Error.")

        kind, text = friendly_error(msg)

        if kind == "quota":
            if messagebox.askyesno(
                "No se pudo generar",
                text
                + "\n\n¿Quieres copiar ahora las instrucciones "
                "para usarlas gratis, a mano, en gemini.google.com?",
            ):
                self.copy_instructions()

        else:
            messagebox.showerror(
                "No se pudo generar",
                f"{text}\n\nDetalle técnico:\n{msg[:400]}",
            )

    # ------------------------------------------------------------------
    def open_results_folder(self):
        AUTO_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        try:
            os.startfile(AUTO_DIR)
        except Exception:
            messagebox.showinfo(
                "Carpeta de resultados",
                str(AUTO_DIR),
            )

    def export(self):
        if self.result_img is None:
            messagebox.showinfo(
                "Nada que exportar",
                "Todavía no hay ningún resultado.",
            )
            return

        start = self.cfg.get("export_dir") or str(
            Path.home() / "Pictures"
        )

        if not Path(start).exists():
            start = str(Path.home())

        folder = filedialog.askdirectory(
            title="Elige la carpeta donde guardar",
            initialdir=start,
        )

        if not folder:
            return

        fmt_name = self.fmt_var.get()

        ext, pil_fmt = FORMATS.get(
            fmt_name,
            FORMATS["JPEG"],
        )

        stamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        path = Path(folder) / f"transformada_{stamp}{ext}"

        n = 2

        while path.exists():
            path = Path(folder) / f"transformada_{stamp}_{n}{ext}"
            n += 1

        try:
            kwargs = (
                {"quality": 95}
                if pil_fmt in ("JPEG", "WEBP")
                else {}
            )

            self.result_img.convert("RGB").save(
                path,
                pil_fmt,
                **kwargs,
            )

        except Exception as e:
            messagebox.showerror(
                "Error al exportar",
                str(e),
            )
            return

        self.cfg.update(
            export_dir=folder,
            format=fmt_name,
        )

        save_config(self.cfg)

        self.status.configure(
            text=f"Guardada en {path}"
        )

        if messagebox.askyesno(
            "Exportada",
            f"Guardada como:\n{path.name}\n\n¿Abrir la carpeta?",
        ):
            try:
                os.startfile(folder)
            except Exception:
                pass


# ----------------------------------------------------------------------
if __name__ == "__main__":
    App().mainloop()
