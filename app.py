"""
Transformador de mono chroma
----------------------------
Sube una foto de una persona con mono chroma (verde, azul...) y, opcionalmente,
fotos de referencia de peinado, uñas y ropa. La app envía todo a un modelo de
edición de imágenes (Google Gemini) y te devuelve la foto transformada.

Requisitos: Python 3.10+  ->  pip install -r requirements.txt
Ejecutar:   python app.py
"""
import io
import json
import os
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image

try:
    from PIL import ImageTk
except ImportError:  # no debería pasar en Windows
    ImageTk = None

try:
    from google import genai
except ImportError:
    genai = None

CONFIG_FILE = Path.home() / ".transformador_chroma.json"
DEFAULT_MODEL = "gemini-2.5-flash-image"

SLOTS = [
    ("base", "1. Foto con mono chroma (obligatoria)"),
    ("peinado", "2. Peinado"),
    ("unas", "3. Uñas"),
    ("ropa", "4. Ropa"),
]

# nombre mostrado -> (extensión, formato de Pillow)
FORMATS = {
    "JPEG": (".jpg", "JPEG"),
    "PNG": (".png", "PNG"),
    "WEBP": (".webp", "WEBP"),
}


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


class ImageView(tk.Canvas):
    """Muestra una imagen ajustada al tamaño disponible y se reescala sola."""

    def __init__(self, master, placeholder="(sin imagen)", upscale=False):
        super().__init__(master, width=50, height=50, bg="#e4e4e4", highlightthickness=0)
        self.placeholder = placeholder
        self.upscale = upscale
        self.image = None
        self._tk = None
        self._job = None
        self.bind("<Configure>", self._schedule)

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
            self.create_text(w / 2, h / 2, text=self.placeholder, fill="#666", width=max(w - 12, 20), justify="center")
            return
        iw, ih = self.image.size
        scale = min(w / iw, h / ih)
        if not self.upscale:
            scale = min(scale, 1.0)
        size = (max(1, int(iw * scale)), max(1, int(ih * scale)))
        self._tk = ImageTk.PhotoImage(self.image.resize(size, Image.LANCZOS))
        self.create_image(w / 2, h / 2, image=self._tk)


class ImageSlot(ttk.LabelFrame):
    def __init__(self, master, title):
        super().__init__(master, text=title, padding=6)
        self.path = None
        self.image = None
        self.view = ImageView(self, upscale=True)
        self.view.grid(row=0, column=0, columnspan=2, sticky="nsew")
        ttk.Button(self, text="Elegir...", command=self.choose).grid(row=1, column=0, pady=(6, 0), sticky="ew")
        ttk.Button(self, text="Quitar", command=self.clear).grid(row=1, column=1, pady=(6, 0), sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure((0, 1), weight=1)

    def choose(self):
        p = filedialog.askopenfilename(
            title="Elegir imagen",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
        )
        if not p:
            return
        try:
            img = Image.open(p)
            img.load()
            img = img.convert("RGB")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la imagen:\n{e}")
            return
        self.path, self.image = p, img
        self.view.set_image(img)

    def clear(self):
        self.path = self.image = None
        self.view.set_image(None)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Transformador de mono chroma")
        self.geometry("1150x720")
        self.minsize(820, 560)
        self.cfg = load_config()
        self.result_img = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # ---------------- Barra superior
        top = ttk.Frame(self, padding=8)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(1, weight=1)
        ttk.Label(top, text="API key de Gemini:").grid(row=0, column=0, sticky="w")
        self.key_var = tk.StringVar(value=self.cfg.get("api_key", ""))
        ttk.Entry(top, textvariable=self.key_var, show="•").grid(row=0, column=1, padx=6, sticky="ew")
        ttk.Label(top, text="Modelo:").grid(row=0, column=2, sticky="w", padx=(12, 0))
        self.model_var = tk.StringVar(value=self.cfg.get("model", DEFAULT_MODEL))
        ttk.Entry(top, textvariable=self.model_var, width=26).grid(row=0, column=3, padx=6)
        self.btn = ttk.Button(top, text="✨ Transformar", command=self.generate)
        self.btn.grid(row=0, column=4, padx=(16, 0))

        # ---------------- Cuerpo
        body = ttk.Frame(self, padding=(8, 0, 8, 8))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1, uniform="cols")
        body.columnconfigure(1, weight=1, uniform="cols")
        body.rowconfigure(0, weight=1)

        # Izquierda: 4 huecos + instrucciones extra
        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        left.columnconfigure((0, 1), weight=1, uniform="slots")
        left.rowconfigure((0, 1), weight=1, uniform="slotrows")
        self.slots = {}
        for i, (key, title) in enumerate(SLOTS):
            s = ImageSlot(left, title)
            s.grid(row=i // 2, column=i % 2, padx=4, pady=4, sticky="nsew")
            self.slots[key] = s
        ttk.Label(left, text="Instrucciones extra (opcional):").grid(row=2, column=0, columnspan=2, sticky="w", padx=4)
        self.extra = tk.Text(left, height=3, wrap="word")
        self.extra.grid(row=3, column=0, columnspan=2, sticky="ew", padx=4, pady=(0, 4))

        # Derecha: resultado + exportar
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
        ttk.Combobox(export_bar, textvariable=self.fmt_var, values=list(FORMATS), state="readonly", width=8).grid(
            row=0, column=1, padx=6
        )
        ttk.Button(export_bar, text="📁 Exportar...", command=self.export).grid(row=0, column=2, sticky="ew")

        # ---------------- Barra de estado
        self.status = ttk.Label(self, text="Listo.", padding=(10, 2), relief="sunken", anchor="w")
        self.status.grid(row=2, column=0, sticky="ew")

    # ------------------------------------------------------------------
    def build_prompt(self):
        lines = [
            "Edit the FIRST image. It shows a person wearing a solid chroma-key colored "
            "bodysuit (morphsuit) that covers their body.",
            "Keep the person's pose, body proportions, skin tone, face identity, background "
            "and lighting exactly as in the first image. Only change what is listed below.",
        ]
        idx = 2
        order = []
        if self.slots["ropa"].image:
            lines.append(
                f"- CLOTHING: replace the chroma bodysuit with the outfit shown in image {idx}. "
                "Fit it naturally to the person's body and pose."
            )
            order.append("ropa"); idx += 1
        if self.slots["peinado"].image:
            lines.append(
                f"- HAIRSTYLE: give the person the hairstyle (cut, length, color, texture) shown in image {idx}."
            )
            order.append("peinado"); idx += 1
        if self.slots["unas"].image:
            lines.append(
                f"- NAILS: apply the nail design (shape, length, color, pattern) shown in image {idx} "
                "to the person's fingernails, if they are visible."
            )
            order.append("unas"); idx += 1
        if not order:
            lines.append("- Remove the chroma bodysuit and show the person in simple neutral casual clothes.")
        else:
            lines.append(
                "If any chroma-colored areas (face-covering, hands, feet) remain after the changes, "
                "replace them with natural skin or matching clothing."
            )
        extra = self.extra.get("1.0", "end").strip()
        if extra:
            lines.append(f"Additional instructions: {extra}")
        lines.append("Output a single photorealistic image.")
        return "\n".join(lines), order

    def generate(self):
        if genai is None:
            messagebox.showerror("Falta una librería", "Ejecuta:  pip install google-genai")
            return
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero la foto con el mono chroma.")
            return
        key = self.key_var.get().strip()
        if not key:
            messagebox.showwarning("Falta la API key", "Pega tu API key de Gemini (aistudio.google.com).")
            return
        self.cfg.update(api_key=key, model=self.model_var.get().strip() or DEFAULT_MODEL)
        save_config(self.cfg)

        prompt, order = self.build_prompt()
        contents = [prompt, self.slots["base"].image] + [self.slots[k].image for k in order]
        model = self.cfg["model"]

        self.btn.state(["disabled"])
        self.status.configure(text="Generando... (puede tardar unos segundos)")
        threading.Thread(target=self._worker, args=(key, model, contents), daemon=True).start()

    def _worker(self, key, model, contents):
        try:
            client = genai.Client(api_key=key)
            resp = client.models.generate_content(model=model, contents=contents)
            img, text = None, ""
            for cand in resp.candidates or []:
                for part in cand.content.parts or []:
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
        self.status.configure(text="¡Listo! Usa «Exportar...» para guardarla.")
        self.btn.state(["!disabled"])

    def _show_error(self, msg):
        self.status.configure(text="Error.")
        self.btn.state(["!disabled"])
        messagebox.showerror("Error al generar", msg)

    # ------------------------------------------------------------------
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
                os.startfile(folder)  # solo Windows
            except Exception:
                pass


if __name__ == "__main__":
    App().mainloop()
