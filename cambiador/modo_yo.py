"""Editor independiente de referencias visuales para Modo YO.

Este módulo comienza por la captura y el recorte de fotografías por zona corporal.
No modifica el menú principal ni inicia generación.
"""
from __future__ import annotations

import tkinter as tk
import json
import zipfile
from io import BytesIO
from tkinter import filedialog, messagebox, simpledialog, ttk
from pathlib import Path

from PIL import Image, ImageOps, ImageTk


BODY_ZONES = (
    ("Cabeza y cabello", ("Cabeza", "Cabello")),
    ("Rostro", ("Rostro frontal", "Perfil izquierdo", "Perfil derecho")),
    ("Cuello", ("Cuello frontal", "Cuello posterior")),
    ("Torso", ("Torso frontal", "Torso posterior")),
    ("Brazo izquierdo", ("Brazo", "Antebrazo")),
    ("Brazo derecho", ("Brazo", "Antebrazo")),
    ("Mano izquierda", ("Mano", "Palma")),
    ("Mano derecha", ("Mano", "Palma")),
    ("Pierna izquierda", ("Muslo", "Pantorrilla")),
    ("Pierna derecha", ("Muslo", "Pantorrilla")),
    ("Pies", ("Pie izquierdo", "Pie derecho")),
)


class CropReferenceDialog:
    """Selector de recorte reutilizable para las fotografías del perfil YO."""

    def __init__(self, parent, image: Image.Image, title: str):
        self.original = image.copy()
        self.result = None
        self.scale = min(780 / image.width, 520 / image.height, 1.0)
        self.start = None
        self.rect = None
        self.photo = None

        self.win = tk.Toplevel(parent)
        self.win.title(f"Recortar referencia — {title}")
        self.win.geometry("900x690")
        self.win.minsize(560, 420)
        self.win.transient(parent.winfo_toplevel())
        self.win.grab_set()

        ttk.Label(
            self.win,
            text="Arrastra sobre la imagen para seleccionar la zona. Puedes ampliar o ajustar la vista.",
            wraplength=850,
        ).pack(fill="x", padx=12, pady=(10, 6))

        toolbar = ttk.Frame(self.win)
        toolbar.pack(fill="x", padx=10)
        ttk.Button(toolbar, text="−", command=lambda: self.zoom(0.8)).pack(side="left")
        ttk.Button(toolbar, text="+", command=lambda: self.zoom(1.25)).pack(side="left", padx=4)
        ttk.Button(toolbar, text="Ajustar", command=self.fit).pack(side="left")
        ttk.Button(toolbar, text="Aceptar recorte", command=self.accept).pack(side="right")

        area = ttk.Frame(self.win)
        area.pack(fill="both", expand=True, padx=10, pady=10)
        self.canvas = tk.Canvas(area, bg="#202020", highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        xbar = ttk.Scrollbar(area, orient="horizontal", command=self.canvas.xview)
        ybar = ttk.Scrollbar(area, orient="vertical", command=self.canvas.yview)
        xbar.grid(row=1, column=0, sticky="ew")
        ybar.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(xscrollcommand=xbar.set, yscrollcommand=ybar.set)
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)

        self.canvas.bind("<ButtonPress-1>", self.begin)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.draw()
        self.win.bind("<Escape>", lambda _event: self.win.destroy())
        self.win.wait_window()

    def draw(self):
        width = max(1, int(self.original.width * self.scale))
        height = max(1, int(self.original.height * self.scale))
        resized = self.original.resize((width, height), Image.Resampling.LANCZOS)
        self.photo = ImageTk.PhotoImage(resized)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo)
        self.canvas.configure(scrollregion=(0, 0, width, height))
        self.rect = None

    def fit(self):
        self.scale = min(780 / self.original.width, 520 / self.original.height, 1.0)
        self.draw()

    def zoom(self, factor):
        self.scale = max(0.1, min(5.0, self.scale * factor))
        self.draw()

    def begin(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        self.start = (x, y)
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(x, y, x, y, outline="#00e676", width=3)

    def drag(self, event):
        if self.start and self.rect:
            x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
            self.canvas.coords(self.rect, self.start[0], self.start[1], x, y)

    def accept(self):
        if not self.rect:
            messagebox.showinfo("Recorte", "Marca primero la zona que quieres conservar.", parent=self.win)
            return
        x1, y1, x2, y2 = self.canvas.coords(self.rect)
        left, right = sorted((int(x1 / self.scale), int(x2 / self.scale)))
        top, bottom = sorted((int(y1 / self.scale), int(y2 / self.scale)))
        left, top = max(0, left), max(0, top)
        right, bottom = min(self.original.width, right), min(self.original.height, bottom)
        if right - left < 8 or bottom - top < 8:
            messagebox.showinfo("Recorte pequeño", "Selecciona una zona un poco más grande.", parent=self.win)
            return
        self.result = self.original.crop((left, top, right, bottom))
        self.win.destroy()




class PersonalTrait:
    """Una peculiaridad individual con foto recortada y posición descriptiva."""

    def __init__(self, parent, zone: str):
        self.parent = parent
        self.zone = zone
        self.name = simpledialog.askstring("Nueva peculiaridad", "Nombre del detalle (por ejemplo, lunar o cicatriz):", parent=parent)
        if not self.name or not self.name.strip():
            self.name = None
            return
        path = filedialog.askopenfilename(
            parent=parent,
            title=f"Foto de {self.name.strip()}",
            filetypes=(("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"), ("Todos los archivos", "*.*")),
        )
        if not path:
            self.name = None
            return
        try:
            with Image.open(path) as opened:
                source = ImageOps.exif_transpose(opened).convert("RGB")
        except Exception as exc:
            messagebox.showerror("No se pudo abrir la imagen", str(exc), parent=parent)
            self.name = None
            return
        crop = CropReferenceDialog(parent, source, self.name.strip())
        if crop.result is None:
            self.name = None
            return
        self.image = crop.result.copy()
        self.source_path = str(Path(path))
        self.location = simpledialog.askstring(
            "Ubicación precisa",
            "Describe dónde está exactamente (por ejemplo, cara interna del antebrazo izquierdo, cerca de la muñeca):",
            parent=parent,
        ) or ""
        self.description = simpledialog.askstring(
            "Descripción",
            "Añade detalles útiles sobre forma, color o tamaño (opcional):",
            parent=parent,
        ) or ""

    def export_data(self):
        return {
            "name": self.name.strip(),
            "zone": self.zone,
            "source_path": self.source_path,
            "cropped_image": self.image.copy(),
            "location": self.location.strip(),
            "description": self.description.strip(),
        }


class ReferenceCard(ttk.LabelFrame):
    """Tarjeta de referencia: foto, recorte y descripción breve."""

    def __init__(self, master, zone: str, subzone: str):
        super().__init__(master, text=f"{zone} · {subzone}", padding=8)
        self.zone = zone
        self.subzone = subzone
        self.source_path: str | None = None
        self.image: Image.Image | None = None
        self._preview = None
        self.traits: list[PersonalTrait] = []

        self.preview = tk.Label(
            self, text="Foto pendiente", background="#e8e8e8",
            foreground="#555555", width=24, height=8, anchor="center",
        )
        self.preview.pack(fill="both", expand=True)

        buttons = ttk.Frame(self)
        buttons.pack(fill="x", pady=(6, 0))
        ttk.Button(buttons, text="Elegir foto", command=self.choose).pack(side="left", fill="x", expand=True)
        ttk.Button(buttons, text="Quitar", command=self.clear).pack(side="left", padx=(5, 0))

        self.description = tk.StringVar()
        ttk.Label(self, text="Descripción (opcional)").pack(anchor="w", pady=(6, 0))
        ttk.Entry(self, textvariable=self.description).pack(fill="x")
        ttk.Button(self, text="Añadir peculiaridad (lunar, cicatriz…)", command=self.add_trait).pack(fill="x", pady=(6, 0))
        self.traits_frame = ttk.Frame(self)
        self.traits_frame.pack(fill="x", pady=(4, 0))

    def add_trait(self):
        trait = PersonalTrait(self, f"{self.zone} / {self.subzone}")
        if not trait.name:
            return
        self.traits.append(trait)
        row = ttk.Frame(self.traits_frame)
        row.pack(fill="x", pady=2)
        thumb = trait.image.copy()
        thumb.thumbnail((48, 48), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(thumb)
        label = ttk.Label(row, image=photo, text=f" {trait.name} — {trait.location}", compound="left")
        label.image = photo
        label.pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Eliminar", command=lambda t=trait, w=row: self.remove_trait(t, w)).pack(side="right")

    def remove_trait(self, trait, row):
        if trait in self.traits:
            self.traits.remove(trait)
        row.destroy()

    def choose(self):
        path = filedialog.askopenfilename(
            parent=self,
            title=f"Elegir foto — {self.zone} / {self.subzone}",
            filetypes=(("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"), ("Todos los archivos", "*.*")),
        )
        if not path:
            return
        try:
            with Image.open(path) as opened:
                image = ImageOps.exif_transpose(opened).convert("RGB")
        except Exception as exc:
            messagebox.showerror("No se pudo abrir la imagen", str(exc), parent=self)
            return

        crop = CropReferenceDialog(self, image, f"{self.zone} / {self.subzone}")
        if crop.result is None:
            return
        self.source_path = str(Path(path))
        self.image = crop.result.copy()
        self.show_preview()

    def show_preview(self):
        if self.image is None:
            return
        thumb = self.image.copy()
        thumb.thumbnail((240, 150), Image.Resampling.LANCZOS)
        self._preview = ImageTk.PhotoImage(thumb)
        self.preview.configure(image=self._preview, text="")

    def clear(self):
        self.source_path = None
        self.image = None
        self._preview = None
        self.preview.configure(image="", text="Foto pendiente")
        self.description.set("")

    def export_data(self):
        return {
            "zone": self.zone,
            "subzone": self.subzone,
            "source_path": self.source_path,
            "cropped_image": self.image.copy() if self.image else None,
            "description": self.description.get().strip(),
            "traits": [trait.export_data() for trait in self.traits],
        }


class ModoYOEditor:
    """Ventana inicial de referencias visuales del perfil YO.

    La ventana es invocable desde la aplicación principal más adelante:
        editor = ModoYOEditor(parent)
    """

    def __init__(self, parent):
        self.parent = parent
        self.win = tk.Toplevel(parent)
        self.win.title("Modo YO — Referencias visuales")
        self.win.geometry("1120x820")
        self.win.minsize(760, 560)
        self.win.transient(parent)

        header = ttk.Frame(self.win, padding=(12, 12, 12, 6))
        header.pack(fill="x")
        ttk.Label(header, text="Modo YO", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        ttk.Label(
            header,
            text="Añade fotografías reales de cada zona. Todas pasan por el recorte antes de incorporarse al perfil.",
            wraplength=1000,
        ).pack(anchor="w", pady=(4, 0))

        self.canvas = tk.Canvas(self.win, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.win, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True, padx=(12, 0), pady=8)

        self.content = ttk.Frame(self.canvas)
        self.window_item = self.canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.content.bind("<Configure>", self._update_scroll)
        self.canvas.bind("<Configure>", self._resize_content)

        self.cards: list[ReferenceCard] = []
        for zone, subzones in BODY_ZONES:
            group = ttk.LabelFrame(self.content, text=zone, padding=8)
            group.pack(fill="x", expand=True, pady=5)
            for column, subzone in enumerate(subzones):
                card = ReferenceCard(group, zone, subzone)
                card.grid(row=0, column=column, sticky="nsew", padx=4, pady=4)
                group.columnconfigure(column, weight=1)
                self.cards.append(card)

        footer = ttk.Frame(self.win, padding=10)
        footer.pack(side="bottom", fill="x")
        ttk.Button(footer, text="Guardar YO", command=self.save_profile).pack(side="left")
        ttk.Button(footer, text="Cerrar", command=self.win.destroy).pack(side="right")
        self.win.bind("<Escape>", lambda _event: self.win.destroy())

    def _update_scroll(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _resize_content(self, event):
        self.canvas.itemconfigure(self.window_item, width=event.width)


    def save_profile(self):
        """Guarda el perfil YO y sus recursos en un archivo ZIP local."""
        path = filedialog.asksaveasfilename(
            parent=self.win,
            title="Guardar perfil YO",
            defaultextension=".yo",
            filetypes=(("Perfil YO", "*.yo"), ("Archivo ZIP", "*.zip")),
            initialfile="Mi_YO.yo",
        )
        if not path:
            return

        profile = {
            "format": "Cambiador-YO",
            "version": 1,
            "body_zones": [],
            "master_prompt": (
                "PERFIL YO — COMPLEMENTO DE IDENTIDAD PERSONAL. "
                "La fotografía BASE de la generación normal sigue siendo la autoridad "
                "para identidad, anatomía, proporciones, pose, orientación y composición. "
                "Utiliza este perfil únicamente para complementar peculiaridades personales "
                "visibles en las referencias, respetando la zona corporal y la ubicación "
                "descrita. No sustituyas ni reconstruyas la identidad a partir de estas "
                "referencias. Integra cada detalle de forma natural y coherente con la "
                "fotografía BASE."
            ),
        }
        resources = []
        try:
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                for zone_index, card in enumerate(self.cards, start=1):
                    data = card.export_data()
                    zone_entry = {
                        "zone": data["zone"],
                        "subzone": data["subzone"],
                        "description": data["description"],
                        "photo": None,
                        "traits": [],
                    }
                    if data["cropped_image"] is not None:
                        name = f"referencias/zona_{zone_index:02d}.jpg"
                        buffer = BytesIO()
                        data["cropped_image"].save(buffer, format="JPEG", quality=95)
                        archive.writestr(name, buffer.getvalue())
                        zone_entry["photo"] = name
                        resources.append(name)
                    for trait_index, trait in enumerate(data["traits"], start=1):
                        name = f"referencias/zona_{zone_index:02d}_detalle_{trait_index:02d}.jpg"
                        buffer = BytesIO()
                        trait["cropped_image"].save(buffer, format="JPEG", quality=95)
                        archive.writestr(name, buffer.getvalue())
                        trait_entry = {key: value for key, value in trait.items() if key not in ("cropped_image", "source_path")}
                        trait_entry["photo"] = name
                        zone_entry["traits"].append(trait_entry)
                        resources.append(name)
                    if zone_entry["photo"] or zone_entry["traits"]:
                        profile["body_zones"].append(zone_entry)

                profile["resources"] = resources
                archive.writestr("YO.json", json.dumps(profile, ensure_ascii=False, indent=2))
                archive.writestr("PROMPT_MAESTRO.txt", profile["master_prompt"])
        except Exception as exc:
            messagebox.showerror("No se pudo guardar YO", str(exc), parent=self.win)
            return
        messagebox.showinfo("YO guardado", "Tu perfil YO se ha guardado localmente.", parent=self.win)

    def export_references(self):
        """Devuelve los datos capturados para el futuro guardado del fichero YO."""
        return [card.export_data() for card in self.cards if card.image is not None]
