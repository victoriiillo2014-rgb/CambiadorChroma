"""Componentes reutilizables para visualizar y seleccionar imágenes."""
import tkinter as tk
import traceback
import weakref
from tkinter import filedialog, messagebox, simpledialog, ttk
from PIL import Image, ImageGrab, ImageTk, ImageOps

try:
    from tkinterdnd2 import DND_FILES
except ImportError:
    DND_FILES = None

from .constantes import *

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


class PersonSelectionDialog:
    """Permite señalar a la persona principal sin recortar ni alterar la foto completa de Fondo."""
    def __init__(self, parent, image):
        self.image = image.copy()
        self.result = None
        self.scale = min(850 / image.width, 570 / image.height, 1.0)
        self.start = None
        self.rect = None
        self.photo = None
        self.win = tk.Toplevel(parent)
        self.win.title("Seleccionar persona principal del Fondo")
        self.win.geometry("1000x760")
        self.win.minsize(600, 450)
        self.win.transient(parent)
        self.win.grab_set()
        ttk.Label(
            self.win,
            text="Arrastra un rectángulo alrededor de la persona que será la principal. "
                 "La fotografía completa del fondo se conservará; esta selección solo la identifica.",
            wraplength=900, justify="center",
        ).pack(pady=(10, 5))
        tools = ttk.Frame(self.win)
        tools.pack(fill="x", padx=10)
        ttk.Button(tools, text="−", width=4, command=lambda: self.zoom(0.8)).pack(side="left")
        ttk.Button(tools, text="+", width=4, command=lambda: self.zoom(1.25)).pack(side="left", padx=4)
        ttk.Button(tools, text="Ajustar", command=self.fit).pack(side="left", padx=4)
        ttk.Button(tools, text="CONFIRMAR PERSONA PRINCIPAL", command=self.accept).pack(side="right", padx=6)
        buttons = ttk.Frame(self.win)
        buttons.pack(side="bottom", fill="x", pady=(4, 12))
        ttk.Button(buttons, text="Cancelar", command=self.win.destroy).pack(side="left", padx=5)
        ttk.Button(buttons, text="Confirmar selección", command=self.accept).pack(side="left", padx=5)
        area = ttk.Frame(self.win)
        area.pack(fill="both", expand=True, padx=10, pady=8)
        self.canvas = tk.Canvas(area, bg="#202020", highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        xs = ttk.Scrollbar(area, orient="horizontal", command=self.canvas.xview)
        ys = ttk.Scrollbar(area, orient="vertical", command=self.canvas.yview)
        xs.grid(row=1, column=0, sticky="ew")
        ys.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)
        self.canvas.bind("<ButtonPress-1>", self.begin)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.draw()
        self.win.bind("<Escape>", lambda _e: self.win.destroy())
        parent.wait_window(self.win)

    def draw(self):
        width = max(1, int(self.image.width * self.scale))
        height = max(1, int(self.image.height * self.scale))
        self.photo = ImageTk.PhotoImage(self.image.resize((width, height), Image.LANCZOS))
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo, tags="photo")
        self.canvas.configure(scrollregion=(0, 0, width, height))
        self.rect = None
        self.start = None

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

    def accept(self):
        if not self.rect:
            messagebox.showinfo(
                "Selecciona la persona",
                "Arrastra sobre la imagen un rectángulo que encierre a la persona principal.",
                parent=self.win,
            )
            return
        x1, y1, x2, y2 = self.canvas.coords(self.rect)
        left, right = sorted((x1 / self.scale, x2 / self.scale))
        top, bottom = sorted((y1 / self.scale, y2 / self.scale))
        left, right = max(0.0, left), min(float(self.image.width), right)
        top, bottom = max(0.0, top), min(float(self.image.height), bottom)
        if right - left < 10 or bottom - top < 10:
            messagebox.showinfo(
                "Selección demasiado pequeña",
                "Marca una zona más amplia que incluya a la persona principal.",
                parent=self.win,
            )
            return
        self.result = (
            left / self.image.width,
            top / self.image.height,
            right / self.image.width,
            bottom / self.image.height,
        )
        self.win.destroy()


class MirrorSelectionDialog:
    """Permite marcar varios espejos en la foto de Fondo sin recortar la imagen."""
    def __init__(self, parent, image, initial_zones=None):
        self.image = image.copy()
        self.result = None
        self.zones = [tuple(float(v) for v in zone) for zone in (initial_zones or [])
                      if isinstance(zone, (list, tuple)) and len(zone) == 4]
        self.scale = min(900 / image.width, 600 / image.height, 1.0)
        self.start = None
        self.current_rect = None
        self.rectangles = []
        self.photo = None
        self.win = tk.Toplevel(parent)
        self.win.title("Marcar espejos del Fondo")
        self.win.geometry("1050x800")
        self.win.minsize(650, 480)
        self.win.transient(parent)
        self.win.grab_set()
        ttk.Label(self.win, text="Marca cada espejo arrastrando un rectángulo sobre él. Puedes señalar varios. "
                  "Incluye toda la superficie del espejo, sin abarcar otras superficies reflectantes. "
                  "La foto de Fondo no se recorta ni se modifica.",
                  wraplength=980, justify="center").pack(pady=(10, 6))
        tools = ttk.Frame(self.win)
        tools.pack(fill="x", padx=10)
        ttk.Button(tools, text="−", width=4, command=lambda: self.zoom(0.8)).pack(side="left")
        ttk.Button(tools, text="+", width=4, command=lambda: self.zoom(1.25)).pack(side="left", padx=4)
        ttk.Button(tools, text="Ajustar", command=self.fit).pack(side="left", padx=4)
        ttk.Button(tools, text="Deshacer último", command=self.undo).pack(side="left", padx=12)
        ttk.Button(tools, text="Borrar todos", command=self.clear).pack(side="left")
        self.count_label = ttk.Label(tools, text="")
        self.count_label.pack(side="left", padx=12)
        area = ttk.Frame(self.win)
        area.pack(fill="both", expand=True, padx=10, pady=8)
        self.canvas = tk.Canvas(area, bg="#202020", highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        xs = ttk.Scrollbar(area, orient="horizontal", command=self.canvas.xview)
        ys = ttk.Scrollbar(area, orient="vertical", command=self.canvas.yview)
        xs.grid(row=1, column=0, sticky="ew")
        ys.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)
        buttons = ttk.Frame(self.win)
        buttons.pack(side="bottom", fill="x", padx=10, pady=(0, 12))
        ttk.Button(buttons, text="Cancelar", command=self.win.destroy).pack(side="right", padx=5)
        ttk.Button(buttons, text="Aceptar zonas", command=self.accept).pack(side="right", padx=5)
        self.canvas.bind("<ButtonPress-1>", self.begin)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.end)
        self.draw()
        self.win.bind("<Escape>", lambda _e: self.win.destroy())
        parent.wait_window(self.win)

    def draw(self):
        width = max(1, int(self.image.width * self.scale))
        height = max(1, int(self.image.height * self.scale))
        self.photo = ImageTk.PhotoImage(self.image.resize((width, height), Image.LANCZOS))
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo, tags="photo")
        self.canvas.configure(scrollregion=(0, 0, width, height))
        self.rectangles = []
        for index, (x, y, w, h) in enumerate(self.zones, 1):
            rect = self.canvas.create_rectangle(x * width, y * height, (x + w) * width,
                                                (y + h) * height, outline="#00ff66", width=3)
            self.canvas.create_text(x * width + 8, y * height + 8, anchor="nw",
                                    text=f"Espejo {index}", fill="#00ff66",
                                    font=("Segoe UI", 10, "bold"))
            self.rectangles.append(rect)
        self.count_label.configure(text=f"{len(self.zones)} espejo(s) marcado(s)")
        self.start = None
        self.current_rect = None

    def fit(self):
        self.scale = min(900 / self.image.width, 600 / self.image.height, 1.0)
        self.draw()

    def zoom(self, factor):
        self.scale = max(0.1, min(5.0, self.scale * factor))
        self.draw()

    def begin(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        self.start = (x, y)
        self.current_rect = self.canvas.create_rectangle(x, y, x, y,
                                                         outline="#ffcc00", width=3, dash=(5, 3))

    def drag(self, event):
        if self.start and self.current_rect:
            x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
            self.canvas.coords(self.current_rect, self.start[0], self.start[1], x, y)

    def end(self, event):
        if not self.start or not self.current_rect:
            return
        x1, y1, x2, y2 = self.canvas.coords(self.current_rect)
        width = max(1, self.image.width * self.scale)
        height = max(1, self.image.height * self.scale)
        left, right = sorted((x1, x2))
        top, bottom = sorted((y1, y2))
        left, right = max(0.0, left), min(width, right)
        top, bottom = max(0.0, top), min(height, bottom)
        self.canvas.delete(self.current_rect)
        self.current_rect = None
        self.start = None
        if right - left < 8 or bottom - top < 8:
            return
        self.zones.append((left / width, top / height, (right-left) / width, (bottom-top) / height))
        self.draw()

    def undo(self):
        if self.zones:
            self.zones.pop()
            self.draw()

    def clear(self):
        self.zones.clear()
        self.draw()

    def accept(self):
        if not self.zones:
            messagebox.showinfo("No hay espejos marcados",
                                "Marca al menos una zona de espejo o cancela para dejar desactivada esta opción.",
                                parent=self.win)
            return
        self.result = list(self.zones)
        self.win.destroy()


class ImageSlot(ttk.LabelFrame):
    def __init__(self, master, title, app):
        super().__init__(master, text=title, padding=6)
        # Guardar la instancia Python de App directamente en __dict__.
        # No usar atributos normales de Tkinter ni winfo_toplevel(): en este
        # proyecto pueden resolver al intérprete Tcl (_tkinter.tkapp).
        self.__dict__["_app_instance"] = app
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
            widget.bind("<Enter>", lambda _e: setattr(self._controller(), "active_slot", self))
        if DND_FILES is not None:
            self.view.drop_target_register(DND_FILES)
            self.view.dnd_bind("<<Drop>>", self._drop_file)

    def _controller(self):
        # Recuperar exactamente el objeto App que se pasó al crear el slot.
        # La lectura directa de __dict__ evita el __getattr__ especial de Tkinter.
        controller = self.__dict__.get("_app_instance")
        if controller is None:
            raise RuntimeError("No se ha podido recuperar la instancia principal de Cambiador.")
        return controller

    def set_image(self, img, source_path=None):
        app = self._controller()
        if self is app.slots.get("fondo") and self.image is not img:
            if hasattr(app, "mirror_zones"):
                app.mirror_zones = []
            if hasattr(app, "mirrors_var"):
                app.mirrors_var.set(False)
        self.image = img
        self.source_path = str(source_path) if source_path else None
        self.view.set_image(img)
        if img is None:
            self.configure(text=self.base_title)
        else:
            source = Path(self.source_path).name if self.source_path else "imagen pegada"
            self.configure(text=f"{self.base_title} · {img.width}×{img.height} · {source[:22]}")
        app = self._controller()
        if self in (app.slots.get("ropa"), app.slots.get("parte_arriba"), app.slots.get("parte_abajo")):
            app.update_clothing_slot_states()
            app.update_bare_legs_option()
        if self is app.slots.get("parte_arriba"):
            # Crop pertenece a la prenda superior seleccionada: al quitarla,
            # la casilla se oculta y el modo se desactiva inmediatamente.
            app.update_crop_mode_ui()
        if self in (app.slots.get("fondo"), app.slots.get("pose"), app.slots.get("base")):
            app.update_scene_controls()
        if self is app.slots.get("fondo") and hasattr(app, "update_mirror_controls"):
            app.update_mirror_controls()

    def set_enabled(self, enabled):
        # «enabled» conserva el permiso general del modo de trabajo.
        # Si se eligen piernas descubiertas, la ranura inferior sigue disponible
        # como referencia anatómica opcional (forma, proporciones y posición).
        self.enabled = bool(enabled)
        bare_legs_reference = (
            self is self._controller().slots.get("parte_abajo")
            and bool(getattr(self._controller(), "bare_legs_var", None))
            and self._controller().bare_legs_var.get()
        )
        available = self.enabled
        state = "normal" if available else "disabled"
        for button in self.buttons:
            button.configure(state=state)
        self.view.configure(
            bg="#e4e4e4" if available else "#d5d5d5",
            cursor="hand2" if available else "arrow"
        )
        if bare_legs_reference:
            self.view.placeholder = "Referencia de piernas\n(solo anatomía y forma)"
        else:
            self.view.placeholder = (
                "Haz clic para elegir una foto\n(o pasa el ratón y Ctrl+V)"
                if self.enabled else "No disponible en este modo"
            )
        self.view._draw()

    def _drop_file(self, event):
        try:
            paths = self._controller().tk.splitlist(event.data)
            if paths:
                if self is self._controller().slots.get("base") and not self._ask_base_type():
                    return "break"
                self._load_path(paths[0])
        except Exception as e:
            messagebox.showerror("No se pudo cargar el archivo", str(e), parent=self._controller())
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
        if self is not self._controller().slots.get("base"):
            return True
        answer = messagebox.askyesnocancel(
            "Tipo de fotografía",
            "¿La foto base muestra a una persona con mono chroma?\n\nSí = mono chroma\nNo = elegir tipo de foto",
            parent=self._controller(),
        )
        if answer is None:
            return False
        if answer:
            self._controller().base_is_normal = False
            self._controller().base_description = ""
            self._controller().update_photo_mode_ui()
            self._controller().update_scene_controls()
            return True

        mode = self._controller().choose_normal_photo_mode()
        if mode is None:
            return False
        self._controller().base_is_normal = True
        self._controller().base_description = mode.lower()
        # Aplicar el modo inmediatamente, sin esperar a que se cargue la foto base.
        self._controller().update_photo_mode_ui()
        self._controller().update_scene_controls()
        return True

    def choose(self):
        if not self.enabled:
            return
        try:
            if not self._ask_base_type():
                return
        except Exception as e:
            messagebox.showerror(
                "No se pudo continuar",
                f"Ha fallado la selección del tipo de foto base:\\n{e}",
                parent=self._controller(),
            )
            return

        # En Windows, abrir el diálogo nativo de archivos dentro de la misma
        # llamada que acaba de cerrar otro diálogo modal puede dejarlo sin abrir.
        # Diferirlo al siguiente ciclo de eventos garantiza que el modal anterior
        # haya terminado de liberar el foco y la captura.
        if self is self._controller().slots.get("base"):
            self.after(150, self._open_file_dialog)
        else:
            self._open_file_dialog()

    def _open_file_dialog(self):
        try:
            app = self._controller()
            is_base = self is app.slots.get("base")
            path = app.choose_image_path(
                catalogador=not is_base,
                title="Elegir imagen",
                filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
                parent=app,
            )
            if path:
                self._load_path(path, skip_crop=bool(getattr(app, "_catalogador_last_selection", False)))
        except Exception as e:
            messagebox.showerror(
                "No se pudo elegir la imagen",
                f"El explorador de archivos no se pudo abrir o cargar la imagen:\\n{e}",
                parent=self._controller(),
            )

    def _prepare_background_person_selection(self, image):
        """Pregunta cuántas personas hay y, si son varias, identifica la principal."""
        app = self._controller()
        if self is not app.slots.get("fondo"):
            return True
        count = simpledialog.askinteger(
            "Personas en la fotografía de Fondo",
            "¿Cuántas personas aparecen en esta imagen?",
            parent=app,
            minvalue=1,
            initialvalue=1,
        )
        if count is None:
            return False
        if count == 1:
            app.background_person_count = 1
            app.background_person_selection = None
            return True
        selection = PersonSelectionDialog(app, image).result
        if selection is None:
            return False
        app.background_person_count = count
        app.background_person_selection = selection
        return True

    def _load_path(self, path, skip_crop=False):
        try:
            if self is self._controller().slots.get("ropa"):
                clothing_type = self._controller().ask_clothing_reference_type()
                if clothing_type is None:
                    return
                self._controller().clothing_var.set(clothing_type)
            elif self is self._controller().slots.get("parte_arriba"):
                garment_type = self._controller().ask_clothing_part_type("parte_arriba")
                if garment_type is None:
                    return
                self._controller().upper_clothing_var.set(garment_type)
            elif (
                self is self._controller().slots.get("parte_abajo")
                and not self._controller().bare_legs_var.get()
            ):
                garment_type = self._controller().ask_clothing_part_type("parte_abajo")
                if garment_type is None:
                    return
                self._controller().lower_clothing_var.set(garment_type)
            img = ImageOps.exif_transpose(Image.open(path))
            img.load()
            img = img.convert("RGB")
            app = self._controller()
            is_background = self is app.slots.get("fondo")
            previous_background_state = (
                getattr(app, "background_person_count", None),
                getattr(app, "background_person_selection", None),
            )
            multi_person_background = False
            if is_background:
                if not self._prepare_background_person_selection(img):
                    return
                multi_person_background = bool(
                    getattr(app, "background_person_count", 1) > 1
                )
            # La BASE y las demás referencias mantienen su recortador habitual.
            # En Fondo con varias personas se conserva la fotografía completa:
            # el rectángulo identifica a la persona principal, no recorta la escena.
            if self is self._controller().slots.get("base") or (not skip_crop and not multi_person_background):
                crop = HairCropDialog(self.winfo_toplevel(), img, self.base_title).result
                if crop is None:
                    if is_background:
                        app.background_person_count, app.background_person_selection = previous_background_state
                    return
                img = crop
            self.set_image(img, source_path=path)
            if self is self._controller().slots.get("parte_arriba"):
                self._controller().update_bare_legs_option()
            if self is self._controller().slots.get("base"):
                self._controller().update_photo_mode_ui()
        except Exception as e:
            # Mostrar el traceback completo facilita identificar errores de atributos
            # que antes quedaban ocultos detrás de un mensaje demasiado breve.
            details = traceback.format_exc()
            messagebox.showerror(
                "Error al cargar la imagen",
                f"No se pudo abrir la imagen:\n{e}\n\nDetalles técnicos:\n{details}",
                parent=self.winfo_toplevel(),
            )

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
            if self is self._controller().slots.get("ropa"):
                clothing_type = self._controller().ask_clothing_reference_type()
                if clothing_type is None:
                    return
                self._controller().clothing_var.set(clothing_type)
            elif self is self._controller().slots.get("parte_arriba"):
                garment_type = self._controller().ask_clothing_part_type("parte_arriba")
                if garment_type is None:
                    return
                self._controller().upper_clothing_var.set(garment_type)
            elif (
                self is self._controller().slots.get("parte_abajo")
                and not self._controller().bare_legs_var.get()
            ):
                garment_type = self._controller().ask_clothing_part_type("parte_abajo")
                if garment_type is None:
                    return
                self._controller().lower_clothing_var.set(garment_type)
            img = data.convert("RGB")
            app = self._controller()
            is_background = self is app.slots.get("fondo")
            previous_background_state = (
                getattr(app, "background_person_count", None),
                getattr(app, "background_person_selection", None),
            )
            multi_person_background = False
            if is_background:
                if not self._prepare_background_person_selection(img):
                    return
                multi_person_background = bool(
                    getattr(app, "background_person_count", 1) > 1
                )
            if self is not self._controller().slots.get("base") and not multi_person_background:
                crop = HairCropDialog(self.winfo_toplevel(), img, self.base_title).result
                if crop is None:
                    if is_background:
                        app.background_person_count, app.background_person_selection = previous_background_state
                    return
                img = crop
            self.set_image(img)
            if self is self._controller().slots.get("parte_arriba"):
                self._controller().update_bare_legs_option()
            if self is self._controller().slots.get("base"):
                self._controller().update_photo_mode_ui()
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
        if self is self._controller().slots.get("fondo"):
            app = self._controller()
            app.background_person_count = None
            app.background_person_selection = None
        if self is self._controller().slots.get("ropa"):
            self._controller().clothing_var.set("Otros")
        app = self._controller()
        if self in (app.slots.get("ropa"), app.slots.get("parte_arriba"), app.slots.get("parte_abajo")):
            app.update_clothing_slot_states()
            app.update_bare_legs_option()
        if self in (app.slots.get("fondo"), app.slots.get("pose"), app.slots.get("base")):
            app.update_scene_controls()
        if self is app.slots.get("fondo") and hasattr(app, "update_mirror_controls"):
            app.update_mirror_controls()
        if self is self._controller().slots.get("base"):
            self._controller().base_is_normal = False
            self._controller().base_description = ""
            self._controller().update_photo_mode_ui()
