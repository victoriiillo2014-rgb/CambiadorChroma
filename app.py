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
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

try:
    from google import genai
except ImportError:  # se avisa al generar
    genai = None

CONFIG_FILE = Path.home() / ".transformador_chroma.json"
DEFAULT_MODEL = "gemini-2.5-flash-image"
THUMB = (200, 200)
RESULT_SIZE = (420, 520)

SLOTS = [
    ("base", "1. Foto con mono chroma (obligatoria)"),
    ("peinado", "2. Peinado"),
    ("unas", "3. Uñas"),
    ("ropa", "4. Ropa"),
]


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


class ImageSlot(ttk.LabelFrame):
    def __init__(self, master, title):
        super().__init__(master, text=title, padding=6)
        self.path = None
        self.image = None
        self._tk = None
        self.preview = ttk.Label(self, text="(sin imagen)", anchor="center")
        self.preview.grid(row=0, column=0, columnspan=2, sticky="nsew")
        ttk.Button(self, text="Elegir...", command=self.choose).grid(row=1, column=0, pady=(6, 0), sticky="ew")
        ttk.Button(self, text="Quitar", command=self.clear).grid(row=1, column=1, pady=(6, 0), sticky="ew")
        self.columnconfigure((0, 1), weight=1)
        self.preview.configure(width=28)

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
        th = img.copy()
        th.thumbnail(THUMB)
        self._tk = ImageTk.PhotoImage(th)
        self.preview.configure(image=self._tk, text="")

    def clear(self):
        self.path = self.image = self._tk = None
        self.preview.configure(image="", text="(sin imagen)")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Transformador de mono chroma")
        self.geometry("1050x760")
        self.cfg = load_config()
        self.result_img = None
        self._result_tk = None

        # --- Ajustes (API key y modelo)
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="API key de Gemini:").grid(row=0, column=0, sticky="w")
        self.key_var = tk.StringVar(value=self.cfg.get("api_key", ""))
        ttk.Entry(top, textvariable=self.key_var, show="•", width=48).grid(row=0, column=1, padx=6)
        ttk.Label(top, text="Modelo:").grid(row=0, column=2, sticky="w", padx=(12, 0))
        self.model_var = tk.StringVar(value=self.cfg.get("model", DEFAULT_MODEL))
        ttk.Entry(top, textvariable=self.model_var, width=28).grid(row=0, column=3, padx=6)

        body = ttk.Frame(self, padding=8)
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body)
        left.pack(side="left", fill="y")
        self.slots = {}
        for i, (key, title) in enumerate(SLOTS):
            s = ImageSlot(left, title)
            s.grid(row=i // 2, column=i % 2, padx=6, pady=6, sticky="nsew")
            self.slots[key] = s

        ttk.Label(left, text="Instrucciones extra (opcional):").grid(row=2, column=0, columnspan=2, sticky="w", padx=6)
        self.extra = tk.Text(left, height=4, width=52, wrap="word")
        self.extra.grid(row=3, column=0, columnspan=2, padx=6, pady=(0, 6))

        self.btn = ttk.Button(left, text="✨ Transformar", command=self.generate)
        self.btn.grid(row=4, column=0, columnspan=2, sticky="ew", padx=6, pady=6)
        self.status = ttk.Label(left, text="Listo.")
        self.status.grid(row=5, column=0, columnspan=2, sticky="w", padx=6)

        right = ttk.LabelFrame(body, text="Resultado", padding=8)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))
        self.result_label = ttk.Label(right, text="Aquí aparecerá la imagen.", anchor="center")
        self.result_label.pack(fill="both", expand=True)
        ttk.Button(right, text="Guardar resultado...", command=self.save_result).pack(pady=(8, 0))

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
        th = img.copy()
        th.thumbnail(RESULT_SIZE)
        self._result_tk = ImageTk.PhotoImage(th)
        self.result_label.configure(image=self._result_tk, text="")
        self.status.configure(text="¡Listo!")
        self.btn.state(["!disabled"])

    def _show_error(self, msg):
        self.status.configure(text="Error.")
        self.btn.state(["!disabled"])
        messagebox.showerror("Error al generar", msg)

    def save_result(self):
        if self.result_img is None:
            messagebox.showinfo("Nada que guardar", "Todavía no hay resultado.")
            return
        p = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg")])
        if p:
            self.result_img.save(p)


if __name__ == "__main__":
    App().mainloop()
