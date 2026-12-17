"""
Cambiador de estilo
-------------------
Prepara fotografías y un mensaje para editar imágenes manualmente en Gemini o ChatGPT.

Requisitos: Python 3.10+ y Pillow -> pip install Pillow
Ejecutar: python app.py
"""

import json
import os
import queue
import threading
from io import BytesIO
# Esta distribución independiente usa su propia configuración y comienza limpia una sola vez.
os.environ.setdefault("CAMBIADOR_APP_VERSION", "1.81b Google")
os.environ["CAMBIADOR_GOOGLE_SOLO_MONO"] = "1"
os.environ["CAMBIADOR_INDEPENDIENTE_LIMPIO"] = "1"
os.environ["CAMBIADOR_START_HIDDEN"] = "1"
import re
import shutil
import traceback
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk, colorchooser

from PIL import Image, ImageDraw, ImageGrab, ImageTk, ImageOps, ImageSequence

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    DND_FILES = None
    TkinterDnD = None

BaseTk = TkinterDnD.Tk if TkinterDnD is not None else tk.Tk

from cambiador.constantes import *
from cambiador.configuracion import app_folder, create_model_package, load_config, save_config
from cambiador.vistas_imagen import ImageView, ZoomImageView, HairCropDialog, ImageSlot
from cambiador.prompts import PromptMixin
from cambiador.referencias import ordered_package_files, attachment_reference_capacities, catalogador_clothing_subfolder
from cambiador.portapapeles import build_clipboard_payload, publish_clipboard_payload


def _timestamp_cleanup_candidates(root, cutoff):
    """Devuelve solo archivos/carpetas directos cuyo nombre sea una fecha válida."""
    root = Path(root).resolve()
    candidates = []
    for child in root.iterdir():
        if child.is_symlink() or not (child.is_dir() or child.is_file()):
            continue
        stamp = child.name if child.is_dir() else child.stem
        if not re.fullmatch(r"\d{8}_\d{6}", stamp):
            continue
        try:
            created = datetime.strptime(stamp, "%Y%m%d_%H%M%S")
        except ValueError:
            continue
        if created < cutoff:
            candidates.append(child)
    return candidates


def _busy_indicator(method):
    """Garantiza la liberación del estado de ocupado al terminar la preparación."""
    def wrapped(self, *args, **kwargs):
        try:
            self._show_busy()
            return method(self, *args, **kwargs)
        finally:
            self._hide_busy()
    wrapped.__name__ = method.__name__
    wrapped.__doc__ = method.__doc__
    return wrapped

def _main_window_palette(parent):
    """Obtiene los colores del tema nativo que ya utiliza la ventana principal."""
    root = parent._root()
    style = ttk.Style(root)
    background = style.lookup("TFrame", "background") or root.cget("background")
    foreground = style.lookup("TLabel", "foreground") or root.cget("foreground")
    entry_background = style.lookup("TEntry", "fieldbackground") or "#ffffff"
    button_background = style.lookup("TButton", "background") or background
    button_foreground = style.lookup("TButton", "foreground") or foreground
    return {
        "background": background,
        "foreground": foreground,
        "entry_background": entry_background,
        "button_background": button_background,
        "button_foreground": button_foreground,
    }


class _CambiadorQueryString(simpledialog._QueryString):
    """El mismo diálogo askstring de Tk, con los colores de la ventana principal."""
    def body(self, master):
        palette = _main_window_palette(self.parent)
        self.configure(background=palette["background"])
        master.configure(background=palette["background"])
        result = super().body(master)
        for widget in master.winfo_children():
            if isinstance(widget, tk.Label):
                widget.configure(background=palette["background"], foreground=palette["foreground"])
            elif isinstance(widget, tk.Entry):
                widget.configure(
                    background=palette["entry_background"], foreground=palette["foreground"],
                    insertbackground=palette["foreground"], relief="solid",
                )
        return result

    def buttonbox(self):
        super().buttonbox()
        palette = _main_window_palette(self.parent)
        for container in self.winfo_children():
            if isinstance(container, tk.Frame):
                container.configure(background=palette["background"])
            for widget in container.winfo_children():
                if isinstance(widget, tk.Button):
                    widget.configure(
                        background=palette["button_background"], foreground=palette["button_foreground"],
                        activebackground=palette["button_background"], activeforeground=palette["button_foreground"],
                        relief="flat", borderwidth=0, padx=12, pady=5,
                    )


def _show_cambiador_info(parent, title, message):
    """Mensaje informativo con el mismo contenido y botón, usando colores de Cambiador."""
    palette = _main_window_palette(parent)
    win = tk.Toplevel(parent)
    win.title(title)
    win.transient(parent)
    win.configure(background=palette["background"])
    win.resizable(True, True)
    frame = tk.Frame(win, background=palette["background"], padx=18, pady=14)
    frame.pack(fill="both", expand=True)
    text = tk.Message(
        frame, text=message, width=600,
        background=palette["background"], foreground=palette["foreground"],
        font=("Segoe UI", 9), justify="left",
    )
    text.pack(fill="both", expand=True, pady=(0, 12))
    buttons = tk.Frame(frame, background=palette["background"])
    buttons.pack(fill="x")
    def close():
        try:
            win.grab_release()
        except tk.TclError:
            pass
        win.destroy()
    tk.Button(
        buttons, text="Aceptar", command=close,
        background=palette["button_background"], foreground=palette["button_foreground"],
        activebackground=palette["button_background"], activeforeground=palette["button_foreground"],
        relief="flat", borderwidth=0, padx=16, pady=5,
    ).pack(side="right")
    win.bind("<Return>", lambda _event: close())
    win.bind("<Escape>", lambda _event: close())
    win.protocol("WM_DELETE_WINDOW", close)
    parent._center_window(win, parent)
    win.grab_set()
    win.wait_window()


class AnimatedLoadingWindow:
    """Pantalla modal que cubre Cambiador mientras termina el último clic."""
    def __init__(self, parent, message="Estoy trabajando. Espera un momento…"):
        self.parent = parent
        palette = _main_window_palette(parent)
        self._background = palette["background"]
        self._foreground = palette["foreground"]
        self.win = tk.Toplevel(parent)
        self.win.overrideredirect(True)
        self.win.configure(bg=self._background)
        self.win.attributes("-topmost", True)
        parent.update_idletasks()
        width = max(640, parent.winfo_width())
        height = max(420, parent.winfo_height())
        x, y = parent.winfo_rootx(), parent.winfo_rooty()
        self.win.geometry(f"{width}x{height}+{x}+{y}")
        self.frames = []
        self._after_id = None
        resource_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        gif_path = resource_root / "assets" / "vickia_cambiador_loading.gif"
        if not gif_path.is_file():
            gif_path = Path(__file__).resolve().parent / "assets" / "vickia_cambiador_loading.gif"
        try:
            if gif_path.is_file():
                with Image.open(gif_path) as source:
                    for frame in ImageSequence.Iterator(source):
                        frame = frame.convert("RGBA")
                        frame.thumbnail((148, 148), Image.Resampling.LANCZOS)
                        self.frames.append(ImageTk.PhotoImage(frame.copy()))
            else:
                # Animación de relleno progresivo usando el icono oficial de Cambiador.
                import sys
                icon_candidates = [
                    Path(getattr(sys, "_MEIPASS", app_folder())) / "icono.ico",
                    app_folder() / "icono.ico",
                    Path(__file__).resolve().with_name("icono.ico"),
                ]
                icon_path = next((candidate for candidate in icon_candidates if candidate.is_file()), None)
                if icon_path is not None:
                    with Image.open(icon_path) as source:
                        icon = source.convert("RGBA").resize((148, 148), Image.Resampling.LANCZOS)
                    for step in range(1, 9):
                        mask = Image.new("L", icon.size, 0)
                        reveal_top = int(icon.height * (1 - step / 8))
                        ImageDraw.Draw(mask).rectangle((0, reveal_top, icon.width, icon.height), fill=255)
                        r, g, b = (value // 256 for value in self.win.winfo_rgb(self._background))
                        frame = Image.new("RGBA", icon.size, (r, g, b, 255))
                        frame.paste(icon, (0, 0), mask)
                        self.frames.append(ImageTk.PhotoImage(frame))
        except Exception:
            self.frames = []
        content = tk.Frame(self.win, bg=self._background)
        content.place(relx=0.5, rely=0.5, anchor="center")
        self.image_label = tk.Label(content, bg=self._background, bd=0)
        self.image_label.pack(pady=(0, 16))
        tk.Label(
            content, text=message, bg=self._background, fg=self._foreground,
            font=("Segoe UI", 12, "bold"), wraplength=min(620, width - 80), justify="center",
        ).pack(padx=32, pady=(0, 8))
        self.win.update_idletasks()
        self.win.transient(parent)
        self.win.lift()
        self.win.grab_set()
        self.win.focus_force()
        self._animate(0)

    def _animate(self, index):
        if not self.frames or not self.win.winfo_exists():
            return
        self.image_label.configure(image=self.frames[index])
        self._after_id = self.win.after(
            75, self._animate, (index + 1) % len(self.frames)
        )

    def close(self):
        try:
            if self._after_id is not None:
                self.win.after_cancel(self._after_id)
            try:
                self.win.grab_release()
            except tk.TclError:
                pass
            self.win.destroy()
        except tk.TclError:
            pass


class TattooSlot(ImageSlot):
    """Ranura para un único tatuaje con ubicación en dos niveles."""
    def __init__(self, master, title, app):
        super().__init__(master, title, app)
        self.__dict__["_tattoo_app"] = app
        self.buttons[0].configure(text="Ver", command=self.preview)
        self.buttons[1].configure(text="Elegir foto", command=app.add_tattoos)
        self.buttons[2].configure(text="Pegar", command=app.paste_tattoo)
        self.buttons[3].configure(text="Quitar", command=app.remove_tattoo)

        ttk.Label(self, text="Zona del cuerpo:").grid(row=2, column=0, sticky="w", pady=(4, 0))
        self.location_combo = ttk.Combobox(
            self, textvariable=app.tattoo_location_var,
            values=TATTOO_LOCATION_OPTIONS, state="readonly", width=19,
        )
        self.location_combo.grid(row=2, column=1, columnspan=3, sticky="ew", pady=(4, 0))
        self.location_combo.bind("<<ComboboxSelected>>", app.on_tattoo_location_selected)

        ttk.Label(self, text="Lugar concreto:").grid(row=3, column=0, sticky="w", pady=(3, 0))
        self.detail_combo = ttk.Combobox(
            self, textvariable=app.tattoo_detail_var,
            values=(), state="disabled", width=19,
        )
        self.detail_combo.grid(row=3, column=1, columnspan=3, sticky="ew", pady=(3, 0))
        self.detail_combo.bind("<<ComboboxSelected>>", app.on_tattoo_detail_selected)
        self.reference_list = tk.Listbox(self, height=2, exportselection=False)
        self.reference_list.grid(row=4, column=0, columnspan=4, sticky="ew", pady=(4, 0))
        self.reference_list.bind("<<ListboxSelect>>", app.select_tattoo_reference)
        self.reference_list.bind("<Double-Button-1>", lambda _e: self.preview())
        self.rowconfigure(0, weight=1, minsize=90)
        self.buttons[0].configure(state="disabled")
        self.buttons[3].configure(state="disabled")

    def set_enabled(self, enabled):
        super().set_enabled(enabled)
        # No hay navegación: el tatuaje es una única referencia.
        self.buttons[0].configure(state="normal" if enabled and self.image is not None else "disabled")
        self.buttons[3].configure(state="normal" if enabled and self.image is not None else "disabled")

    def preview_or_choose(self):
        if not self.enabled:
            return
        if self.image is None:
            self._controller().add_tattoos()
        else:
            self.preview()


TATTOO_LOCATION_OPTIONS = (
    "Seleccionar zona", "Cabeza / cuero cabelludo", "Cara", "Oreja",
    "Cuello", "Hombro", "Brazo (parte superior)", "Codo", "Antebrazo",
    "Muñeca", "Manos", "Dedos de la mano", "Pecho", "Costillas / lateral",
    "Espalda", "Abdomen", "Cintura", "Cadera", "Glúteo", "Muslo",
    "Rodilla", "Pantorrilla", "Tobillo", "Pies", "Dedos de los pies",
    "Otra ubicación",
)

TATTOO_DETAIL_OPTIONS = {
    "Cabeza / cuero cabelludo": ("Lado izquierdo", "Lado derecho", "Centro / coronilla", "Nuca"),
    "Cara": ("Frente / centro", "Sien izquierda", "Sien derecha", "Mejilla izquierda", "Mejilla derecha", "Zona del ojo izquierda", "Zona del ojo derecha", "Mandíbula izquierda", "Mandíbula derecha", "Mentón"),
    "Oreja": ("Oreja izquierda", "Oreja derecha", "Ambas orejas"),
    "Cuello": ("Lado izquierdo", "Lado derecho", "Centro delantero", "Nuca / centro posterior"),
    "Hombro": ("Hombro izquierdo", "Hombro derecho", "Parte delantera izquierda", "Parte delantera derecha", "Parte posterior izquierda", "Parte posterior derecha"),
    "Brazo (parte superior)": ("Brazo izquierdo: interior", "Brazo izquierdo: exterior", "Brazo derecho: interior", "Brazo derecho: exterior"),
    "Codo": ("Codo izquierdo", "Codo derecho", "Parte interior izquierda", "Parte interior derecha"),
    "Antebrazo": ("Antebrazo izquierdo: interior", "Antebrazo izquierdo: exterior", "Antebrazo derecho: interior", "Antebrazo derecho: exterior"),
    "Muñeca": ("Muñeca izquierda: interior", "Muñeca izquierda: exterior", "Muñeca derecha: interior", "Muñeca derecha: exterior"),
    "Manos": ("Dorso de mano izquierda", "Palma de mano izquierda", "Dorso de mano derecha", "Palma de mano derecha"),
    "Dedos de la mano": ("Dedos mano izquierda", "Dedos mano derecha", "Pulgar izquierdo", "Pulgar derecho"),
    "Pecho": ("Pectoral izquierdo", "Pectoral derecho", "Centro del pecho", "Debajo del pecho izquierdo", "Debajo del pecho derecho"),
    "Costillas / lateral": ("Costillas izquierdas", "Costillas derechas", "Lateral izquierdo", "Lateral derecho"),
    "Espalda": ("Homóplato izquierdo", "Homóplato derecho", "Centro arriba", "Centro en medio", "Centro abajo", "Zona lumbar izquierda", "Zona lumbar derecha"),
    "Abdomen": ("Abdomen superior izquierdo", "Abdomen superior centro", "Abdomen superior derecho", "Abdomen inferior izquierdo", "Abdomen inferior centro", "Abdomen inferior derecho", "Ombligo / centro"),
    "Cintura": ("Cintura izquierda", "Cintura derecha", "Centro delantero", "Centro posterior"),
    "Cadera": ("Cadera izquierda", "Cadera derecha"),
    "Glúteo": ("Glúteo izquierdo", "Glúteo derecho", "Centro"),
    "Muslo": ("Muslo izquierdo: frontal", "Muslo izquierdo: lateral", "Muslo izquierdo: posterior", "Muslo derecho: frontal", "Muslo derecho: lateral", "Muslo derecho: posterior"),
    "Rodilla": ("Rodilla izquierda: frontal", "Rodilla izquierda: lateral", "Rodilla derecha: frontal", "Rodilla derecha: lateral"),
    "Pantorrilla": ("Pantorrilla izquierda: frontal", "Pantorrilla izquierda: lateral", "Pantorrilla izquierda: posterior", "Pantorrilla derecha: frontal", "Pantorrilla derecha: lateral", "Pantorrilla derecha: posterior"),
    "Tobillo": ("Tobillo izquierdo: interior", "Tobillo izquierdo: exterior", "Tobillo derecho: interior", "Tobillo derecho: exterior"),
    "Pies": ("Empeine izquierdo", "Planta izquierda", "Empeine derecho", "Planta derecha"),
    "Dedos de los pies": ("Dedos pie izquierdo", "Dedos pie derecho"),
}


# APP_VERSION se importa desde cambiador.constantes para mantener una única fuente.



class MakeupSlot(ImageSlot):
    """Ranura de maquillaje con una referencia independiente por categoría."""
    def __init__(self, master, title, app):
        super().__init__(master, title, app)
        self.buttons[1].configure(text="Subir foto", command=app.add_makeup_reference)
        self.buttons[2].configure(text="Pegar", command=app.paste_makeup_reference)
        self.buttons[3].configure(text="Quitar", command=app.remove_makeup_reference)
        self.reference_list = tk.Listbox(self, height=2, exportselection=False)
        self.reference_list.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(5, 0))
        self.reference_scroll = ttk.Scrollbar(self, orient="vertical", command=self.reference_list.yview)
        self.reference_scroll.grid(row=2, column=3, sticky="ns", pady=(5, 0))
        self.reference_list.configure(yscrollcommand=self.reference_scroll.set)
        self.reference_list.bind("<<ListboxSelect>>", lambda _e: self.show_selected())
        self.reference_list.bind("<Double-Button-1>", lambda _e: self.preview())
        self.reference_list.bind("<MouseWheel>", lambda e: self.reference_list.yview_scroll(int(-e.delta / 120), "units"))
        self.rowconfigure(0, weight=1, minsize=90)

    def choose(self):
        self._controller().add_makeup_reference()

    def paste(self):
        self._controller().paste_makeup_reference()

    def show_selected(self):
        app = self._controller()
        selection = self.reference_list.curselection()
        if selection and selection[0] < len(app.makeup_references):
            item = app.makeup_references[selection[0]]
            ImageSlot.set_image(self, item["image"], item.get("path"))
            self.configure(text=f"{self.base_title} · {item['category']}")
        elif not app.makeup_references:
            ImageSlot.set_image(self, None)

    def refresh_references(self):
        app = self._controller()
        self.reference_list.delete(0, "end")
        for index, item in enumerate(app.makeup_references, 1):
            self.reference_list.insert("end", f"{index}. {item['category']}")
        if app.makeup_references:
            selected = min(self.reference_list.size() - 1, max(0, self.reference_list.curselection()[0] if self.reference_list.curselection() else self.reference_list.size() - 1))
            self.reference_list.selection_set(selected)
            self.show_selected()
            self.configure(text=f"{self.base_title} · {len(app.makeup_references)} referencia(s)")
        else:
            ImageSlot.set_image(self, None)
            self.configure(text=self.base_title)

    def preview(self):
        if self.reference_list.curselection():
            self.show_selected()
        ImageSlot.preview(self)

    def _drop_file(self, event):
        try:
            paths = self._controller().tk.splitlist(event.data)
            if paths:
                self._controller().add_makeup_reference(path=paths[0])
        except Exception as exc:
            messagebox.showerror("No se pudo cargar el maquillaje", str(exc), parent=self._controller())
        return "break"


# ----------------------------------------------------------------------
# APLICACIÓN
# ----------------------------------------------------------------------


class StartupLoadingWindow:
    """Ventana de precarga inicial de Cambiador, independiente de la interfaz principal."""
    def __init__(self, parent):
        self.parent = parent
        palette = _main_window_palette(parent)
        self._background = palette["background"]
        self._foreground = palette["foreground"]
        self.win = tk.Toplevel(parent)
        self.win.overrideredirect(True)
        self.win.configure(bg=self._background)
        self.win.attributes("-topmost", True)
        self.frames = []
        self._after_id = None

        width, height = 410, 300
        self.win.update_idletasks()
        x = (self.win.winfo_screenwidth() - width) // 2
        y = (self.win.winfo_screenheight() - height) // 2
        self.win.geometry(f"{width}x{height}+{x}+{y}")

        resource_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        gif_candidates = [
            resource_root / "precarga.gif",
            resource_root / "assets" / "precarga.gif",
            Path(__file__).resolve().parent / "precarga.gif",
            Path(__file__).resolve().parent / "assets" / "precarga.gif",
        ]
        gif_path = next((path for path in gif_candidates if path.is_file()), None)
        try:
            if gif_path is not None:
                with Image.open(gif_path) as source:
                    for frame in ImageSequence.Iterator(source):
                        frame = frame.convert("RGBA")
                        frame.thumbnail((132, 132), Image.Resampling.LANCZOS)
                        self.frames.append(ImageTk.PhotoImage(frame.copy()))
            else:
                icon_candidates = [
                    Path(getattr(sys, "_MEIPASS", app_folder())) / "icono.ico",
                    app_folder() / "icono.ico",
                    Path(__file__).resolve().parent / "icono.ico",
                ]
                icon_path = next((path for path in icon_candidates if path.is_file()), None)
                if icon_path is not None:
                    with Image.open(icon_path) as source:
                        icon = source.convert("RGBA")
                        icon.thumbnail((132, 132), Image.Resampling.LANCZOS)
                    self.frames.append(ImageTk.PhotoImage(icon.copy()))
        except Exception:
            self.frames = []

        content = tk.Frame(self.win, bg=self._background)
        content.place(relx=0.5, rely=0.5, anchor="center")
        self.image_label = tk.Label(content, bg=self._background, bd=0)
        self.image_label.pack(pady=(0, 18))
        tk.Label(
            content,
            text="Cambiador está organizando todo. Ve pensando cuál será tu próximo proyecto…",
            bg=self._background,
            fg=self._foreground,
            font=("Segoe UI", 12, "bold"),
            wraplength=360,
            justify="center",
        ).pack(padx=24)

        self.win.update_idletasks()
        self.win.lift()
        self._animate(0)

    def _animate(self, index):
        if not self.frames or not self.win.winfo_exists():
            return
        self.image_label.configure(image=self.frames[index])
        self._after_id = self.win.after(
            75, self._animate, (index + 1) % len(self.frames)
        )

    def close(self):
        try:
            if self._after_id is not None:
                self.win.after_cancel(self._after_id)
            self.win.destroy()
        except tk.TclError:
            pass


def _minimum_startup_delay_ms(started_at, now=None):
    """Milisegundos que faltan para completar los 3 segundos mínimos de precarga."""
    current = time.monotonic() if now is None else now
    elapsed_ms = (current - started_at) * 1000
    return max(0, int(3000 - elapsed_ms))


class App(PromptMixin, BaseTk):
    def _keep_main_window_maximized(self, event=None):
        """Evita que la ventana principal quede restaurada o redimensionada."""
        if event is not None and getattr(event, "widget", self) is not self:
            return
        try:
            if self.state() == "normal":
                self.after_idle(
                    lambda: self.state("zoomed") if self.winfo_exists() else None
                )
        except tk.TclError:
            pass

    def _show_busy(self):
        self.attributes("-disabled", True)
        self.update_idletasks()
    def _hide_busy(self):
        self.attributes("-disabled", False)
        self.update_idletasks()
    def __init__(self):
        super().__init__()
        self._start_hidden = os.environ.get("CAMBIADOR_START_HIDDEN") == "1"
        self._startup_started_at = time.monotonic()
        self._startup_loading = None
        if self._start_hidden:
            self.withdraw()
            self._startup_loading = StartupLoadingWindow(self)
            # La ventana principal se prepara después de que Tkinter haya podido
            # mostrar la precarga y comenzar a animarla.
            self.after(150, self._initialize_app_safely)
        else:
            self._initialize_app()

    def _initialize_app_safely(self):
        """Evita dejar la pantalla de precarga abierta si falla la inicialización."""
        try:
            self._initialize_app()
        except Exception:
            window = getattr(self, "_startup_loading", None)
            if window is not None:
                window.close()
                self._startup_loading = None
            try:
                if self.winfo_exists():
                    self.deiconify()
                    self.lift()
            except tk.TclError:
                pass
            raise

    def _initialize_app(self):
        self.title("Cambiador")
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
        # La ventana principal de la versión independiente permanece maximizada.
        # En Windows desactivamos restaurar/maximizar y el redimensionado manual;
        # la minimización a la barra de tareas sigue disponible.
        try:
            self.state("zoomed")
        except tk.TclError:
            pass
        self._main_window_locked_maximized = True
        if sys.platform == "win32":
            try:
                import ctypes
                _hwnd = self.winfo_id()
                _gwl_style = -16
                _ws_maximizebox = 0x00010000
                _ws_thickframe = 0x00040000
                _get_style = ctypes.windll.user32.GetWindowLongW
                _set_style = ctypes.windll.user32.SetWindowLongW
                _style = _get_style(_hwnd, _gwl_style)
                _set_style(_hwnd, _gwl_style, _style & ~(_ws_maximizebox | _ws_thickframe))
                ctypes.windll.user32.SetWindowPos(
                    _hwnd, None, 0, 0, 0, 0,
                    0x0001 | 0x0002 | 0x0004 | 0x0020,
                )
            except Exception:
                pass
        self.bind("<Configure>", self._keep_main_window_maximized, add="+")
        self.cfg = load_config()
        self.image_style_var = tk.StringVar(value=self.cfg.get("estilo_imagen", "Fotorealista"))
        self.funko_name = self.cfg.get("funko_name", "")
        self.funko_type = self.cfg.get("funko_type", "")
        self.funko_series = self.cfg.get("funko_series", "Cambiador de Vic")
        self.funko_number = self.cfg.get("funko_number", "")
        self.funko_chase = bool(self.cfg.get("funko_chase", False))
        self.funko_edition = self.cfg.get("funko_edition", "Normal")
        self.funko_units = int(self.cfg.get("funko_units", 1000))
        self.funko_moments_respect_background_pose = bool(self.cfg.get("funko_moments_respect_background_pose", True))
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
        style.configure("Big.TButton", font=("Segoe UI", 9, "bold"), padding=(7, 4))
        style.configure("Top.TButton", font=("Segoe UI", 8), padding=(3, 3))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Barra superior: acción manual principal y accesos a las IA.
        top = ttk.Frame(self, padding=10)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        title = ttk.Label(top, text="CAMBIADOR", font=("Segoe UI", 16, "bold"))
        title.grid(row=0, column=0, sticky="w", pady=(0, 8))
        bar = ttk.Frame(top)
        bar.grid(row=1, column=0, sticky="ew")
        self.btn = ttk.Button(
            bar, text="📋 Generar", style="Big.TButton",
            command=self.copy_instructions,
        )
        self.btn.pack(side="left", padx=(0, 10))
        ttk.Button(bar, text="🎨 Estilo", style="Top.TButton", command=self.open_image_style_dialog).pack(side="left", padx=(0, 3))
        ttk.Button(bar, text="🌐 Gemini", style="Top.TButton",
                   command=lambda: __import__("webbrowser").open_new_tab("https://gemini.google.com/")).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Abrir Google IA", style="Top.TButton",
                   command=lambda: __import__("webbrowser").open_new_tab("https://www.google.com/webhp?hl=es")).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="🤖 ChatGPT", style="Top.TButton",
                   command=lambda: __import__("webbrowser").open_new_tab("https://chatgpt.com/")).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="👁 Vista previa", style="Top.TButton", command=self.preview_prompt).pack(side="left", padx=(0, 3))
        ttk.Button(bar, text="✨ Nuevo diseño", style="Top.TButton", command=self.clear_all).pack(side="left", padx=(0, 3))
        # Todos los accesos superiores permanecen en una única fila compacta.
        ttk.Button(bar, text="⚙ Ajustes", style="Top.TButton", command=self.open_initial_settings).pack(side="left", padx=(0, 3))
        self.catalogador_button = ttk.Button(
            bar,
            text="Catalogador OK" if self.cfg.get("catalogador_exe") and Path(self.cfg.get("catalogador_exe", "")).is_file() else "Catalogador",
            style="Top.TButton", command=self.configure_catalogador,
        )
        self.catalogador_button.pack(side="left", padx=(0, 3))
        ttk.Button(bar, text="🧩 Precargar", style="Top.TButton", command=self.precargar_diseno).pack(side="left", padx=(0, 3))
        ttk.Button(bar, text="💾 Guardar diseño", style="Top.TButton", command=self.save_design_as).pack(side="left", padx=(0, 3))
        # El espacio flexible separa los grupos y lleva Bitácora al extremo derecho.
        ttk.Frame(bar).pack(side="left", fill="x", expand=True)
        ttk.Button(bar, text="📖 Bitácora", style="Top.TButton", command=self.open_bitacora).pack(side="right")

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
        self.tattoos = []
        self.makeup_references = []
        self.makeup_counter = 0
        self.tattoo_index = 0
        self.tattoo_counter = 0
        self.tattoo_location_var = tk.StringVar()
        self.tattoo_detail_var = tk.StringVar()
        self.slots = {}
        for i, (key, slot_title) in enumerate(SLOTS):
            slot = (TattooSlot(left, slot_title, self) if key == "tatuajes" else
                    MakeupSlot(left, slot_title, self) if key == "maquillaje" else
                    ImageSlot(left, slot_title, self))
            slot.grid(row=i // 4, column=i % 4, padx=6, pady=6, sticky="nsew")
            self.slots[key] = slot
        self.slot_original_positions = {key: (i // 4, i % 4) for i, (key, _title) in enumerate(SLOTS)}

        saved = self.cfg.get("ajustes", {})
        self.crop_mode_var = tk.BooleanVar(value=bool(saved.get("modo_crop", False)))
        self.crop_mode_check = ttk.Checkbutton(
            self.slots["parte_arriba"], text="Modo crop",
            variable=self.crop_mode_var, command=self.save_crop_mode_setting,
        )
        # El control permanece oculto hasta que update_crop_mode_ui confirme
        # que hay una referencia de prenda superior compatible.

        # Opciones auxiliares de conservación de uñas, fuera del modo Solo uñas.
        self.keep_hand_nails_var = tk.BooleanVar(
            value=bool(saved.get("no_modificar_unas_manos", False))
        )
        self.keep_foot_nails_var = tk.BooleanVar(
            value=bool(saved.get("no_modificar_unas_pies", False))
        )
        self.keep_hand_nails_check = ttk.Checkbutton(
            self.slots["unas_manos"], text="No modificar las uñas de las manos",
            variable=self.keep_hand_nails_var,
            command=self.save_nail_preservation_settings,
        )
        self.keep_hand_nails_check.grid(row=2, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self.keep_foot_nails_check = ttk.Checkbutton(
            self.slots["unas_pies"], text="No modificar las uñas de los pies",
            variable=self.keep_foot_nails_var,
            command=self.save_nail_preservation_settings,
        )
        self.keep_foot_nails_check.grid(row=2, column=0, columnspan=4, sticky="w", pady=(4, 0))

        # Si hay referencia de peinado, esta casilla decide si su color se ignora.
        self.hair_ref_preserve_color_var = tk.BooleanVar(
            value=bool(saved.get("respetar_color_pelo_base", True))
        )
        self.hair_ref_preserve_color_check = ttk.Checkbutton(
            self.slots["peinado"],
            text="¿Respetamos el color de pelo de la persona original?",
            variable=self.hair_ref_preserve_color_var,
            command=self.save_hair_reference_setting,
        )
        self.hair_ref_preserve_color_check.grid(
            row=2, column=0, columnspan=4, sticky="w", pady=(4, 0)
        )

        # Integración de escena: controles agrupados debajo de las referencias.
        self.scene_use_pose_var = tk.BooleanVar(value=bool(saved.get("usar_pose_referencia", False)))
        self.scene_keep_people_var = tk.BooleanVar(value=bool(saved.get("conservar_personas_fondo", False)))
        self.scene_keep_aesthetic_var = tk.BooleanVar(value=bool(saved.get("conservar_detalles_fondo", False)))
        self.base_import_people_var = tk.BooleanVar(value=bool(saved.get("importar_personas_foto_base", False)))

        scene_frame = ttk.LabelFrame(left, text="Integración de escena (Fondo / Pose)", padding=6)
        scene_frame.grid(row=5, column=0, columnspan=4, padx=6, pady=4, sticky="ew")
        scene_frame.columnconfigure(0, weight=1, uniform="sceneopts")
        scene_frame.columnconfigure(1, weight=2, uniform="sceneopts")

        self.scene_pose_check = ttk.Label(
            scene_frame, text="Referencia POSE: automática al subir una fotografía",
            font=("Segoe UI", 9, "bold"),
        )
        self.scene_pose_check.grid(row=0, column=0, sticky="w")
        self.scene_pose_help = ttk.Label(
            scene_frame,
            text="La fotografía del apartado POSE dirige siempre la postura. Si también hay FONDO, la postura se adapta al mobiliario y a la perspectiva de esa escena.",
            wraplength=430, justify="left",
        )
        self.scene_pose_help.grid(row=1, column=0, sticky="nw", pady=(0, 4))

        self.scene_people_check = ttk.Checkbutton(scene_frame, text="Conservar personas de la escena",
            variable=self.scene_keep_people_var, command=self.save_scene_settings)
        self.scene_people_check.grid(row=0, column=1, sticky="w")
        self.scene_people_help = ttk.Label(scene_frame,
            text="Mantiene a las personas de la foto en sus posiciones y vestuario. Adapta gestos, acciones y herramientas a la persona generada.",
            wraplength=650, justify="left")
        self.scene_people_help.grid(row=1, column=1, sticky="nw", pady=(0, 5))
        self.scene_aesthetic_check = ttk.Checkbutton(scene_frame, text="Conservar detalles estéticos de la escena",
            variable=self.scene_keep_aesthetic_var, command=self.save_scene_settings)
        self.scene_aesthetic_check.grid(row=2, column=1, sticky="w")
        self.scene_aesthetic_help = ttk.Label(scene_frame,
            text="Transfiere detalles estéticos visibles del fondo a la persona generada, sin copiar la identidad ni el aspecto de las personas originales.",
            wraplength=650, justify="left")
        self.scene_aesthetic_help.grid(row=3, column=1, sticky="nw", pady=(0, 4))
        self.base_import_people_check = ttk.Checkbutton(
            scene_frame, text="Importar personas de Foto base",
            variable=self.base_import_people_var, command=self.save_scene_settings,
        )
        self.base_import_people_check.grid(row=4, column=0, sticky="w", pady=(3, 0))
        self.base_import_people_help = ttk.Label(
            scene_frame,
            text="Importa a la composición las personas adicionales de la Foto base, sin confundirlas con la persona principal. Si también usas FONDO, este control afecta solo a las personas de BASE; las personas que ya aparecen en fondo.jpg se controlan por separado.",
            wraplength=430, justify="left",
        )
        self.base_import_people_help.grid(row=5, column=0, sticky="nw", pady=(0, 4))
        self.update_scene_controls()
        self.upper_clothing_var = None
        # La variable inferior existe desde el inicio de la construcción de la
        # interfaz. Algunas rutas de inicialización/variables Tk pueden disparar
        # callbacks antes de llegar al panel de ropa.
        self.lower_clothing_var = tk.StringVar(value=LOWER_CLOTHING_TYPES[0])
        # En la primera apertura limpia de la Independiente, los selectores
        # específicos deben verse vacíos, no mostrando opciones sugeridas.
        independent_blank_settings = (
            os.environ.get("CAMBIADOR_INDEPENDIENTE_LIMPIO") == "1"
            and self.cfg.get("independiente_memoria_limpia_v2", False)
            and not saved
        )

        def sv(key, default):
            initial_value = saved.get(key, "" if independent_blank_settings else default)
            return tk.StringVar(value=initial_value)

        def combo_row(parent, row, label, var, values, width=17):
            ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 6), pady=2)
            box = ttk.Combobox(parent, textvariable=var, values=values, state="readonly", width=width)
            box.grid(row=row, column=1, sticky="ew", pady=2)
            return box

        # ---- Fila 2 · columna 1: cuerpo
        body_f = ttk.LabelFrame(left, text="Cuerpo", padding=6)
        self.body_frame = body_f
        body_f.grid(row=4, column=0, padx=6, pady=4, sticky="nsew")
        body_f.columnconfigure(1, weight=1)
        def body_sv(key, default):
            variable = sv(key, default)
            legacy_values = {
                "Sin cambios": "Sin editar",
                "Pequeño": "Reducidos",
                "Mediano": "En la media",
                "Grande": "Por encima de la media",
            }
            if variable.get() in legacy_values:
                variable.set(legacy_values[variable.get()])
            if not variable.get():
                variable.set("Sin editar")
            return variable

        self.chest_var = body_sv("pecho", BODY_ADJUSTMENT_DEFAULTS["pecho"])
        self.figure_var = body_sv("figura", BODY_ADJUSTMENT_DEFAULTS["figura"])
        self.height_var = body_sv("altura", BODY_ADJUSTMENT_DEFAULTS["altura"])
        self.build_var = body_sv("complexion", BODY_ADJUSTMENT_DEFAULTS["complexion"])
        self.intensity_var = sv("intensidad", BODY_ADJUSTMENT_DEFAULTS["intensidad"])
        legacy_intensity = {"Sutil": "Ligera", "Moderada": "Normal", "Marcada": "Fuerte"}
        if self.intensity_var.get() in legacy_intensity:
            self.intensity_var.set(legacy_intensity[self.intensity_var.get()])
        combo_row(body_f, 0, "Pecho:", self.chest_var, CHEST_OPTIONS)
        combo_row(body_f, 1, "Figura:", self.figure_var, FIGURE_OPTIONS)
        combo_row(body_f, 2, "Altura:", self.height_var, HEIGHT_OPTIONS)
        combo_row(body_f, 3, "Complexión:", self.build_var, BUILD_OPTIONS)
        ttk.Label(body_f, text="Intensidad de las correcciones:").grid(row=4, column=0, sticky="w", padx=(0, 6), pady=2)
        intensity_combo = ttk.Combobox(body_f, textvariable=self.intensity_var, values=INTENSITY_OPTIONS, state="readonly", width=17)
        intensity_combo.grid(row=4, column=1, sticky="ew", pady=2)
        self.intensity_description_label = ttk.Label(body_f, text="", wraplength=250, justify="center", anchor="center")
        self.intensity_description_label.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(0, 3))
        intensity_combo.bind("<<ComboboxSelected>>", self.update_modifier_descriptions)

        # ---- Fila 2 · columna 2: pelo
        hair_f = ttk.LabelFrame(left, text="Pelo", padding=6)
        self.hair_frame = hair_f
        hair_f.grid(row=4, column=1, padx=6, pady=4, sticky="nsew")
        hair_f.columnconfigure(1, weight=1)
        self.hair_color_var = sv("color_pelo", AUTO)
        self.hair_custom_var = sv("color_pelo_personalizado", "")
        self.hair_fantasy_var = sv("color_pelo_fantasia", "Seleccionar tono")
        self.bangs_var = sv("flequillo", AUTO)
        self.hairstyle_var = sv("peinado_estilo", AUTO)
        self.hair_length_var = sv("longitud_pelo", AUTO)
        self.nail_skin_source_var = tk.StringVar(value=saved.get("tono_piel_modo_unas", "Foto base"))
        if self.nail_skin_source_var.get() not in ("Foto base", "Fotos modelo"):
            self.nail_skin_source_var.set("Foto base")
        combo_row(hair_f, 0, "Color:", self.hair_color_var, HAIR_COLORS)
        self.hair_color_swatch = tk.Label(
            hair_f, width=3, relief="solid", borderwidth=1, background="#b8b8b8",
        )
        self.hair_color_swatch.grid(row=0, column=2, padx=(5, 0), pady=2, sticky="e")
        self.hair_fantasy_frame = ttk.Frame(hair_f)
        self.hair_fantasy_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=2)
        ttk.Label(self.hair_fantasy_frame, text="Tono fantasía:").pack(side="left", padx=(0, 6))
        ttk.Combobox(
            self.hair_fantasy_frame, textvariable=self.hair_fantasy_var,
            values=HAIR_FANTASY_COLORS, state="readonly", width=19,
        ).pack(side="left", fill="x", expand=True)
        self.hair_fantasy_swatch = tk.Label(
            self.hair_fantasy_frame, width=3, relief="solid", borderwidth=1,
            background="#b8b8b8",
        )
        self.hair_fantasy_swatch.pack(side="right", padx=(5, 0))
        self.hair_picker = self._make_color_picker(
            hair_f, 2, self.hair_custom_var, "Elegir color…", "Color personalizado del pelo")
        combo_row(hair_f, 3, "Flequillo:", self.bangs_var, BANGS_OPTIONS)
        combo_row(hair_f, 4, "Peinado:", self.hairstyle_var, HAIRSTYLE_OPTIONS)
        combo_row(hair_f, 5, "Longitud:", self.hair_length_var, HAIR_LENGTH_OPTIONS)
        self.hair_compatibility_notice = ttk.Label(
            hair_f,
            text="Aviso: estas opciones pueden entrar en conflicto con algunos detalles de la referencia de pelo. Revisa el resultado al generar.",
            wraplength=260, justify="left",
        )
        self.hair_compatibility_notice.grid(row=6, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.hair_compatibility_notice.grid_remove()
        for variable in (self.bangs_var, self.hairstyle_var, self.hair_length_var):
            variable.trace_add("write", lambda *_: self.update_hair_compatibility_notice())
        self.update_hair_compatibility_notice()

        # En Modo Solo uñas, este mismo panel sustituye los ajustes de pelo
        # por la elección de la fuente del tono de piel.
        self.nail_skin_import_frame = ttk.LabelFrame(
            hair_f, text="Importar tono de piel", padding=6,
        )
        self.nail_skin_import_frame.columnconfigure(0, weight=1)
        ttk.Radiobutton(
            self.nail_skin_import_frame, text="Foto base",
            variable=self.nail_skin_source_var, value="Foto base",
            command=self.save_nail_skin_source_setting,
        ).grid(row=0, column=0, sticky="w", pady=3)
        ttk.Radiobutton(
            self.nail_skin_import_frame, text="Fotos modelo",
            variable=self.nail_skin_source_var, value="Fotos modelo",
            command=self.save_nail_skin_source_setting,
        ).grid(row=1, column=0, sticky="w", pady=3)
        self.nail_skin_import_frame.grid(
            row=0, column=0, columnspan=3, sticky="ew",
        )
        self.nail_skin_import_frame.grid_remove()

        # ---- Fila 2 · columna 3: piel (arriba) y uñas (abajo)
        mid = ttk.Frame(left)
        mid.grid(row=4, column=2, padx=6, pady=4, sticky="nsew")
        mid.columnconfigure(0, weight=1)

        skin_f = ttk.LabelFrame(mid, text="Piel", padding=6)
        self.skin_frame = skin_f
        skin_f.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        skin_f.columnconfigure(1, weight=1)
        self.skin_tone_var = sv("tono_piel", SKIN_OPTIONS[0])
        if self.skin_tone_var.get() in ("Foto base", "Más claro", "Más oscuro", "Personalizado"):
            self.skin_tone_var.set("Automático")
        elif self.skin_tone_var.get() not in SKIN_OPTIONS:
            self.skin_tone_var.set("Automático")
        self.skin_custom_var = sv("tono_piel_personalizado", "")
        self.skin_reference_image = None
        skin_tone_combo = combo_row(skin_f, 0, "Tono:", self.skin_tone_var, SKIN_OPTIONS)
        skin_tone_combo.bind("<<ComboboxSelected>>", self.update_modifier_descriptions)
        self.skin_tone_description_label = ttk.Label(skin_f, text="", wraplength=260, justify="center", anchor="center")
        self.skin_tone_description_label.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 2))
        # Marco antiguo conservado oculto para que los diseños heredados puedan cargarse sin romperse.
        self.skin_ref_frame = ttk.Frame(skin_f)
        self.skin_ref_frame.grid(row=2, column=0, columnspan=2, sticky="w")
        self.skin_ref_frame.grid_remove()
        self.skin_ref_label = ttk.Label(self.skin_ref_frame, text="Sin foto", width=14)

        nails_f = ttk.LabelFrame(mid, text="Uñas", padding=6)
        self.nails_frame = nails_f
        nails_f.grid(row=1, column=0, sticky="ew")
        nails_f.columnconfigure(1, weight=1)
        self.nail_length_var = sv("unas_longitud", AUTO)
        self.nail_shape_var = sv("unas_forma", AUTO)
        self.nail_finish_var = sv("unas_acabado", AUTO)
        ttk.Label(nails_f, text="Solo aplicable a manos").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 3))
        nail_length_combo = combo_row(nails_f, 1, "Tamaño:", self.nail_length_var, NAIL_LENGTH_OPTIONS)
        self.nail_length_description_label = ttk.Label(nails_f, text="", wraplength=260, justify="center", anchor="center")
        self.nail_length_description_label.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 2))
        nail_shape_combo = combo_row(nails_f, 3, "Forma:", self.nail_shape_var, NAIL_SHAPE_OPTIONS)
        self.nail_shape_description_label = ttk.Label(nails_f, text="", wraplength=260, justify="center", anchor="center")
        self.nail_shape_description_label.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 2))
        nail_finish_combo = combo_row(nails_f, 5, "Acabado:", self.nail_finish_var, NAIL_FINISH_OPTIONS)
        self.nail_finish_description_label = ttk.Label(nails_f, text="", wraplength=260, justify="center", anchor="center")
        self.nail_finish_description_label.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(0, 2))
        for combo in (nail_length_combo, nail_shape_combo, nail_finish_combo):
            combo.bind("<<ComboboxSelected>>", self.update_modifier_descriptions)
        self.update_modifier_descriptions()

        # ---- Fila 2 · columna 4: accesorios (sustituye el panel de personalización de ropa)
        # Se mantienen las variables internas de ropa para no romper el prompt ni
        # la selección de tipo de prenda al importar las referencias.
        self.clothing_var = sv("tipo_prenda", "Otros")
        self.upper_clothing_var = sv("tipo_prenda_arriba", UPPER_CLOTHING_TYPES[0])
        self.upper_clothing_var.trace_add("write", lambda *_: self.update_crop_mode_ui())
        self.lower_clothing_var = sv("tipo_prenda_abajo", LOWER_CLOTHING_TYPES[0])
        self.lower_clothing_var.trace_add("write", lambda *_: self.update_reduction_checkbox())
        self.bare_legs_var = tk.BooleanVar(value=bool(saved.get("piernas_al_descubierto", False)))
        if self.upper_clothing_var.get() not in UPPER_CLOTHING_TYPES:
            self.upper_clothing_var.set(UPPER_CLOTHING_TYPES[0])
        if self.lower_clothing_var.get() not in LOWER_CLOTHING_TYPES:
            self.lower_clothing_var.set(LOWER_CLOTHING_TYPES[0])
        if self.clothing_var.get() not in CLOTHING_TYPES:
            self.clothing_var.set("Otros")
        self.garment_length_var = sv("largo_prenda", AUTO)
        self.sleeves_var = sv("mangas", AUTO)
        self.avoid_cleavage_var = tk.BooleanVar(value=bool(saved.get("evitar_escote", False)))
        self.update_crop_mode_ui()
        self.update_reduction_checkbox()

        # El espacio del panel «Ropa» queda ocupado por el panel de accesorios.
        # En el propio hueco inferior se elige entre usar una foto o dejar las piernas al descubierto.
        self.bare_legs_choice_frame = ttk.Frame(self.slots["ropa"])
        self.bare_legs_choice_frame.grid(row=2, column=0, columnspan=4, sticky="w", pady=(4, 0))
        ttk.Radiobutton(
            self.bare_legs_choice_frame, text="Foto",
            variable=self.bare_legs_var, value=False, command=self.on_bare_legs_toggle,
        ).pack(side="left")
        ttk.Radiobutton(
            self.bare_legs_choice_frame, text="Piernas al descubierto",
            variable=self.bare_legs_var, value=True, command=self.on_bare_legs_toggle,
        ).pack(side="left", padx=(10, 0))
        self.bare_legs_choice_frame.grid_remove()
        self.upper_clothing_var.trace_add("write", lambda *_: self.update_bare_legs_option())
        self.clothing_var.trace_add("write", lambda *_: self.update_bare_legs_option())
        self.update_bare_legs_option()

        # Los selectores de color solo aparecen cuando se elige «Personalizado» para el pelo.
        self.hair_color_var.trace_add("write", lambda *_: self.update_color_controls())
        self.hair_custom_var.trace_add("write", lambda *_: self.update_color_controls())
        self.hair_fantasy_var.trace_add("write", lambda *_: self.update_color_controls())
        self.skin_tone_var.trace_add("write", lambda *_: self.update_color_controls())
        self.update_color_controls()

        # ---- Fila 3: casillas, repartidas a lo ancho en cuatro columnas
        details = ttk.LabelFrame(left, text="Ajustes específicos", padding=6)
        self.details_frame = details
        details.grid(row=6, column=0, columnspan=4, padx=6, pady=4, sticky="ew")
        details.columnconfigure((0, 1, 2, 3), weight=1, uniform="checks")
        self.check_vars = {}
        self.reduction_check = None
        for i, (key, label_text) in enumerate(CHECK_OPTIONS):
            initial_checks = self.cfg.get("ajustes_iniciales", {})
            var = tk.BooleanVar(value=bool(initial_checks.get(key, CHECK_DEFAULTS.get(key, False))))
            self.check_vars[key] = var
            check = ttk.Checkbutton(details, text=label_text, variable=var)
            check.grid(row=i // 4, column=i % 4, sticky="w", pady=2)
            if key == "reducir_falda_shorts":
                self.reduction_check = check

        self.update_reduction_checkbox()

        # ---- Fila 4: instrucciones adicionales a todo el ancho
        # Se conservan las variables internas vacías para compatibilidad con
        # el generador de prompts; fondo y pose se describen aquí si hace falta.
        self.background_text = tk.StringVar(value="")
        self.pose_text = tk.StringVar(value="")


        # Accesorios: seleccionar tipo en cada alta; ubicación para piercing, relojes, pulseras, anillos y tobilleras.
        extras = ttk.LabelFrame(left, text="Accesorios", padding=5)
        self.accessories_frame = extras
        extras.grid(row=4, column=3, padx=6, pady=4, sticky="nsew")
        extras.columnconfigure(0, weight=1)
        extras.rowconfigure(0, weight=1)
        # Misma estructura visual que Tatuajes: vista previa, controles
        # equivalentes y lista de referencias, conservando el flujo propio
        # de categorías y ubicaciones de Accesorios.
        self.accessory_preview = ImageView(extras, placeholder="Vista previa del accesorio", upscale=False)
        self.accessory_preview.grid(row=0, column=0, columnspan=4, sticky="nsew")
        accessory_buttons = ttk.Frame(extras)
        accessory_buttons.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(5, 0))
        for column in range(4):
            accessory_buttons.columnconfigure(column, weight=1, uniform="accessorybuttons")
        ttk.Button(accessory_buttons, text="Ver", command=self.preview_accessory).grid(row=0, column=0, sticky="ew", padx=(0, 2))
        ttk.Button(accessory_buttons, text="Elegir foto", command=self.add_accessory).grid(row=0, column=1, sticky="ew", padx=2)
        ttk.Button(accessory_buttons, text="Pegar", command=self.paste_accessory).grid(row=0, column=2, sticky="ew", padx=2)
        ttk.Button(accessory_buttons, text="Quitar", command=self.remove_accessory).grid(row=0, column=3, sticky="ew", padx=(2, 0))
        self.accessory_list = tk.Listbox(extras, height=3, exportselection=False)
        self.accessory_list.grid(row=2, column=0, sticky="nsew", pady=(5, 0))
        self.accessory_scroll = ttk.Scrollbar(extras, orient="vertical", command=self.accessory_list.yview)
        self.accessory_scroll.grid(row=2, column=1, sticky="ns", pady=(5, 0))
        self.accessory_list.configure(yscrollcommand=self.accessory_scroll.set)
        self.accessories = []
        self.accessory_counter = 0
        self.accessory_list.bind("<<ListboxSelect>>", lambda _e: self._show_accessory_preview())
        self.accessory_list.bind("<Double-Button-1>", lambda _e: self.preview_accessory())

        extra_f = ttk.LabelFrame(left, text="Instrucciones adicionales (opcional)", padding=6)
        self.extra_frame = extra_f
        extra_f.grid(row=7, column=0, columnspan=4, padx=6, pady=4, sticky="nsew")
        extra_f.columnconfigure(0, weight=1)
        extra_f.rowconfigure(1, weight=1)
        ttk.Label(
            extra_f,
            text="(Por ejemplo, matices del fondo o de la pose)",
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.extra = tk.Text(extra_f, height=8, wrap="word")
        self.extra.grid(row=1, column=0, sticky="nsew")
        fmt_row = ttk.Frame(extra_f)
        fmt_row.grid(row=2, column=0, sticky="w", pady=(6, 0))
        ttk.Label(fmt_row, text="Preferencia de formato:").pack(side="left")
        self.output_format_var = sv("formato_salida", OUTPUT_FORMATS[0])
        ttk.Combobox(fmt_row, textvariable=self.output_format_var, values=OUTPUT_FORMATS,
                     state="readonly", width=12).pack(side="left", padx=6)
        ttk.Label(
            extra_f,
            text="El formato seleccionado es solo una preferencia orientativa. No garantiza que la IA entregue la imagen en ese formato.",
            wraplength=900, justify="left",
        ).grid(row=3, column=0, sticky="w", pady=(3, 0))
        # Una sola modalidad de instrucciones. Se conserva la variable para
        # poder leer configuraciones antiguas sin recuperar el selector eliminado.
        self.prompt_style_var = sv("estilo_mensaje", "Único")
        self.prompt_style_var.set("Único")

        # Barra de estado y fecha de la última actualización modular.
        sb = ttk.Frame(self, relief="sunken")
        sb.grid(row=2, column=0, sticky="ew")
        sb.columnconfigure(0, weight=1)
        sb.columnconfigure(1, weight=0)
        sb.columnconfigure(2, weight=1)
        status_text = ""
        if DND_FILES is not None:
            status_text += " También puedes arrastrar imágenes desde una carpeta a cada hueco."
        self.status = ttk.Label(
            sb, text=status_text,
            padding=(10, 3), anchor="w",
        )
        self.status.grid(row=0, column=0, sticky="ew")

        self.realism_hint_label = ttk.Label(
            sb,
            text="Cuantas más fotos reales utilices, más real será el resultado.",
            padding=(8, 3),
            anchor="center",
        )
        self.realism_hint_label.grid(row=0, column=1, sticky="ew")

        installed_version = APP_VERSION
        last_update_text = f"Versión: {installed_version} · Última actualización: sin registrar"
        try:
            version_data = json.loads((Path(app_folder()) / "version.json").read_text(encoding="utf-8"))
            # La versión instalada procede del ejecutable; version.json solo aporta la fecha.
            updated_at = version_data.get("updated_at")
            if updated_at:
                from datetime import datetime
                date_value = datetime.fromisoformat(updated_at).astimezone()
                last_update_text = (
                    f"Versión: {installed_version} · Última actualización: "
                    + date_value.strftime("%d/%m/%Y %H:%M")
                )
            else:
                last_update_text = f"Versión: {installed_version} · Última actualización: sin registrar"
        except (OSError, ValueError, TypeError):
            pass
        self.last_update_label = ttk.Label(
            sb, text=last_update_text, padding=(10, 3), anchor="e",
        )
        self.last_update_label.grid(row=0, column=2, sticky="e")

        self.bind("<Control-v>", self._on_paste)
        self.bind("<Control-V>", self._on_paste)
        self.update_photo_mode_ui()
        self.update_bare_legs_option()
        self.update_scene_controls()
        # La ventana principal solo aparece cuando la preparación ha terminado
        # y se han cumplido al menos 3 segundos desde que se mostró la precarga.
        if self._start_hidden:
            self.update_idletasks()
            try:
                self.state("zoomed")
            except tk.TclError:
                pass

            def finish_startup_loading():
                window = self._startup_loading
                if window is not None:
                    window.close()
                    self._startup_loading = None
                if self.winfo_exists():
                    self.deiconify()
                    self.lift()

            self.after(
                _minimum_startup_delay_ms(self._startup_started_at),
                finish_startup_loading,
            )

    def open_bitacora(self):
        """Abre la historia del proyecto con la fotografía original de la Bitácora."""
        win = tk.Toplevel(self)
        win.title("EL CAMINO HASTA TI")
        win.transient(self)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(4, weight=1)

        header = ttk.Frame(win, padding=(18, 14, 18, 8))
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(
            header, text="EL CAMINO HASTA TI",
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="center")

        # La imagen se empaqueta como recurso de la aplicación (también en PyInstaller).
        image_frame = ttk.Frame(win, padding=(18, 2, 18, 6))
        image_frame.grid(row=1, column=0, sticky="ew")
        image_frame.columnconfigure(0, weight=1)
        image_label = ttk.Label(image_frame, anchor="center")
        image_label.grid(row=0, column=0, sticky="nsew")
        image_path = Path(getattr(
            sys, "_MEIPASS", Path(__file__).resolve().parent
        )) / "assets" / "bitacora_camino.jpg"
        image_label._bitacora_photo = None

        def resize_bitacora_photo(_event=None):
            if not image_path.is_file():
                image_label.configure(text="(Fotografía de la Bitácora no disponible)")
                return
            try:
                with Image.open(image_path) as source:
                    photo = source.convert("RGB")
                    available_width = max(120, min(win.winfo_width() - 48, 560))
                    available_height = max(100, min(win.winfo_height() // 3, 340))
                    photo.thumbnail((available_width, available_height), Image.Resampling.LANCZOS)
                    rendered = ImageTk.PhotoImage(photo)
                image_label.configure(image=rendered, text="")
                image_label._bitacora_photo = rendered
                win._bitacora_photo = rendered
            except Exception:
                image_label.configure(text="No se pudo mostrar la fotografía de la Bitácora.")

        image_frame.bind("<Configure>", resize_bitacora_photo)
        win.bind("<Configure>", resize_bitacora_photo)

        ttk.Label(
            win, text="Con esta foto empezó todo…",
            font=("Segoe UI", 11, "italic"),
        ).grid(row=3, column=0, sticky="ew", pady=(2, 0))
        ttk.Label(
            win,
            text="Esa foto soy yo preparando un nuevo proyecto. Guárdame el secreto.",
            font=("Segoe UI", 9),
        ).grid(row=4, column=0, sticky="ew", pady=(2, 6))

        content = ttk.Frame(win, padding=(18, 4, 18, 8))
        content.grid(row=4, column=0, sticky="nsew")
        content.rowconfigure(0, weight=1)
        content.columnconfigure(0, weight=1)
        story = tk.Text(
            content, wrap="word", padx=18, pady=14,
            font=("Segoe UI", 10), relief="flat",
            background="#ffffff", foreground="#242424",
            spacing1=2, spacing3=5,
        )
        scrollbar = ttk.Scrollbar(content, orient="vertical", command=story.yview)
        story.configure(yscrollcommand=scrollbar.set)
        story.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        story.tag_configure("title", font=("Segoe UI", 15, "bold"), spacing1=10, spacing3=8)
        story.tag_configure("heading", font=("Segoe UI", 11, "bold"), spacing1=12, spacing3=5)
        story.tag_configure("bold", font=("Segoe UI", 10, "bold"))
        story.tag_configure("italic", font=("Segoe UI", 10, "italic"))

        sections = [
            ("title", "Los primeros pasos"),
            ("normal", "Todo empezó con una fotografía y una idea. Vi aquella imagen y pensé que podía crear una herramienta que me permitiera transformar fotografías siguiendo exactamente lo que tenía en la cabeza. Quería automatizar el proceso, pero también quería conservar el control sobre cada detalle."),
            ("normal", "Al principio trabajaba con unas pocas referencias: la foto base, el peinado, la ropa, la pose y el fondo. Pronto descubrí que aquello se quedaba corto. Fui ampliando las posibilidades hasta llegar a doce grupos de referencias:"),
            ("normal", "1. Foto base\n2. Peinado\n3. Uñas de las manos\n4. Uñas de los pies\n5. Ropa general\n6. Parte de arriba\n7. Parte de abajo\n8. Fondo\n9. Pose\n10. Calzado\n11. Maquillaje\n12. Tatuajes"),
            ("normal", "Con tantas referencias, fotografías de prueba y variantes, llegó un momento en que necesitaba poner orden en todo aquel material. Así que también se me ocurrió crear una aplicación auxiliar, Catalogador, y posteriormente integrarla con Cambiador. Gracias a ello pude subir directamente las fotografías desde las carpetas que tenía organizadas con Catalogador. Ya no tenía que ir buscando cada imagen manualmente. (Si no sabes qué es Catalogador, pregúntame cuando me veas.)"),
            ("normal", "Había empezado queriendo automatizar un proceso y terminé creando otra aplicación para organizar todo lo que iba necesitando por el camino. ¡La cosa se estaba poniendo seria!"),
            ("heading", "Cuando la IA hacía lo que le daba la gana"),
            ("normal", "Las primeras pruebas fueron toda una aventura. A veces la IA no quería aceptar que aparecieran las piernas descubiertas. Otras veces había que recortar la referencia con mucha precisión para que entendiera justo qué detalle debía mirar, incluso algo tan concreto como el ombligo."),
            ("normal", "También hubo resultados difíciles de olvidar: imágenes con tres piernas, manos con cinco dedos casi idénticos o instrucciones que se interpretaban de una forma completamente distinta a la esperada. Si pedía guantes y uñas pintadas, podía acabar pintando las uñas directamente sobre los guantes."),
            ("normal", "Y hubo que afinar instrucciones tan específicas como eliminar el vello de las axilas cuando la persona llevaba manga corta, porque la IA podía acabar haciendo gestos o cambios que nadie había pedido. Cada pequeño absurdo servía para descubrir qué había que explicar mejor."),
            ("heading", "Aprender a explicar mejor"),
            ("normal", "Poco a poco aprendí que no bastaba con decir qué quería cambiar. También tenía que explicar qué debía permanecer exactamente igual, qué fotografía mandaba sobre cada detalle y qué debía hacer la IA cuando dos referencias parecían contradecirse."),
            ("normal", "Fui separando referencias, creando recortes, delimitando zonas y estableciendo prioridades. Aprendí a distinguir entre conservar una identidad, trasladar una pose, respetar una prenda o adaptar un fondo. Cuanto más claro era el mensaje, más cerca estaba el resultado de lo que había imaginado."),
            ("heading", "Cambiador fue creciendo conmigo"),
            ("normal", "Cambiador fue incorporando nuevas categorías, selectores, herramientas de recorte, opciones de personalización, diseños guardados y mejoras en la forma de cargar, revisar y guardar los resultados. También fui puliendo las ventanas y los diálogos para que todo estuviera en su sitio y el trabajo fuera más cómodo."),
            ("normal", "Hubo que resolver detalles muy concretos de ropa y proporciones: por ejemplo, conseguir que unos shorts quedaran más pequeños sin modificar el resto de la prenda, o respetar exactamente el tipo de escote, las mangas y los cortes de una referencia."),
            ("normal", "También fui mejorando el tratamiento de escenas completas: conservar el entorno, los objetos y las personas secundarias que aparecen en una fotografía, adaptando sus gestos o herramientas cuando correspondía, sin copiar a la persona principal de la imagen original."),
            ("heading", "Un proyecto cada vez más ambicioso"),
            ("normal", "Organicé las herramientas y los módulos para que Cambiador pudiera funcionar de manera independiente y actualizarse. Esta función es un DLC, igual que Catalogador. 😜"),
            ("normal", "Cada mejora nació de probar, detectar algo que no funcionaba como quería, explicarlo de otra manera y volver a intentarlo. No se trataba de añadir cosas por añadir, sino de conseguir que cada opción tuviera sentido y que el conjunto fuera cada vez más sólido."),
            ("heading", "Y esto solo es el principio…"),
            ("normal", "Lo que empezó con una fotografía y una idea se ha convertido en un proyecto mucho más grande de lo que imaginaba."),
            ("normal", "He ido aprendiendo, diseñando, probando, equivocándome y encontrando soluciones. He creado herramientas, las he conectado y he seguido mejorándolas hasta conseguir que trabajasen como yo quería."),
            ("normal", "Pero todavía me queda un reto enorme: conseguir que Cambiador llegue a hablar un idioma 100 % IA, que entienda exactamente lo que quiero transmitir y que consiga que las instrucciones se cumplan a la primera."),
            ("normal", "¿Cuándo llegará ese día? ¡Esa es la gran pregunta! Mientras tanto, seguiré afinando, probando y enseñándole a entenderme."),
            ("bold", "Porque esto solo es el principio… ¿Quién sabe hasta dónde llegará Cambiador?")
        ]
        for tag, paragraph in sections:
            story.insert("end", paragraph + "\n\n", tag)
        story.configure(state="disabled")

        footer = ttk.Frame(win, padding=(18, 4, 18, 14))
        footer.grid(row=5, column=0, sticky="ew")
        ttk.Button(footer, text="Volver", command=win.destroy).pack(anchor="e")
        self._center_window(win, self)
        resize_bitacora_photo()
        win.focus_set()

    def _on_paste(self, _event):
        widget = self.focus_get()
        if isinstance(widget, (tk.Text, tk.Entry, ttk.Entry, ttk.Combobox)):
            return
        slot = self.active_slot
        if slot is None or slot is self.slots.get("tatuajes"):
            slot = next((s for k, s in self.slots.items() if k != "tatuajes" and s.image is None), self.slots["base"])
        slot.paste()
        return "break"

    @staticmethod
    def _center_window(win, parent):
        """Mide la ventana, respeta el área útil del monitor y la centra sin tapar la barra de tareas."""
        win.update_idletasks()
        parent.update_idletasks()
        requested_width = max(1, win.winfo_reqwidth())
        requested_height = max(1, win.winfo_reqheight())

        # Obtener el área de trabajo del monitor donde está la ventana principal.
        area = None
        if sys.platform == "win32":
            try:
                import ctypes
                from ctypes import wintypes

                class RECT(ctypes.Structure):
                    _fields_ = [("left", wintypes.LONG), ("top", wintypes.LONG),
                                ("right", wintypes.LONG), ("bottom", wintypes.LONG)]

                class MONITORINFO(ctypes.Structure):
                    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", RECT),
                                ("rcWork", RECT), ("dwFlags", wintypes.DWORD)]

                user32 = ctypes.windll.user32
                user32.MonitorFromWindow.restype = ctypes.c_void_p
                user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
                user32.GetMonitorInfoW.restype = wintypes.BOOL
                hwnd = parent.winfo_id()
                monitor = user32.MonitorFromWindow(hwnd, 2)
                info = MONITORINFO()
                info.cbSize = ctypes.sizeof(MONITORINFO)
                if monitor and user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
                    r = info.rcWork
                    area = (r.left, r.top, r.right - r.left, r.bottom - r.top)
            except Exception:
                area = None

        if area is None:
            area = (0, 0, parent.winfo_screenwidth(), parent.winfo_screenheight())

        left, top, available_width, available_height = area
        margin = 24
        max_width = max(320, available_width - margin * 2)
        max_height = max(240, available_height - margin * 2)

        # Si el contenido no cabe, reducir proporcionalmente fuentes, rellenos
        # y dimensiones de los controles antes de limitar el tamaño de la ventana.
        factor = min(1.0, max_width / requested_width, max_height / requested_height)
        if factor < 0.98:
            try:
                import tkinter.font as tkfont
                retained_fonts = []

                def scale_widget(widget):
                    try:
                        font_spec = widget.cget("font")
                        if font_spec:
                            copied_font = tkfont.Font(root=win, font=font_spec)
                            current_size = int(copied_font.actual().get("size", 10))
                            if current_size > 0:
                                copied_font.configure(size=max(7, round(current_size * factor)))
                                widget.configure(font=copied_font)
                                retained_fonts.append(copied_font)
                    except (tk.TclError, TypeError, ValueError):
                        pass

                    for option in ("padx", "pady"):
                        try:
                            value = widget.cget(option)
                            if isinstance(value, (int, float)):
                                widget.configure(**{option: max(1, round(value * factor))})
                        except (tk.TclError, TypeError, ValueError):
                            pass

                    try:
                        padding = widget.cget("padding")
                        if padding:
                            values = win.tk.splitlist(padding)
                            scaled = [max(1, round(float(value) * factor)) for value in values]
                            widget.configure(padding=tuple(scaled))
                    except (tk.TclError, TypeError, ValueError):
                        pass

                    for child in widget.winfo_children():
                        scale_widget(child)

                for child in win.winfo_children():
                    scale_widget(child)
                win._dialog_scaled_fonts = retained_fonts
                win.update_idletasks()
                requested_width = max(1, win.winfo_reqwidth())
                requested_height = max(1, win.winfo_reqheight())
            except Exception:
                pass

        width = min(requested_width, max_width)
        height = min(requested_height, max_height)

        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = max(parent.winfo_width(), 1)
        ph = max(parent.winfo_height(), 1)
        x = px + (pw - width) // 2
        y = py + (ph - height) // 2
        x = min(max(left + margin, x), left + available_width - width - margin)
        y = min(max(top + margin, y), top + available_height - height - margin)
        win.geometry(f"{width}x{height}+{x}+{y}")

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

    def _next_tattoo_number(self):
        self.tattoo_counter += 1
        return self.tattoo_counter

    def paste_tattoo(self):
        try:
            image = ImageGrab.grabclipboard()
        except Exception:
            image = None
        if not isinstance(image, Image.Image):
            messagebox.showinfo("Pegar tatuaje", "Copia primero una imagen al portapapeles.", parent=self)
            return
        try:
            image = image.convert("RGB")
            crop = HairCropDialog(self, image, "tatuaje", on_close=self.add_tattoos).result
            if crop is None:
                return
            self.tattoo_counter += 1
            self.tattoos.append({
                "filename": f"tatuaje_{self.tattoo_counter:02d}.jpg",
                "image": crop,
                "location": "",
                "zone": "",
                "detail": "",
                "source": "Portapapeles",
            })
            self.tattoo_index = len(self.tattoos) - 1
            self._show_tattoo()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo pegar o recortar la imagen:\n{e}", parent=self)

    def configure_catalogador(self):
        """Vincula Catalogador.exe y valida su repositorio de fotografías."""
        current = self.cfg.get("catalogador_exe", "")
        if current and Path(current).is_file() and (Path(current).parent / "Repositorio de fotos").is_dir():
            action = messagebox.askyesnocancel(
                "Catalogador vinculado",
                "Catalogador ya está vinculado.\n\n¿Quieres cambiar la vinculación?",
                parent=self, default="no",
            )
            if action is None or action is False:
                return
        else:
            installed = messagebox.askyesno(
                "Catalogador",
                "¿Lo tienes instalado?",
                parent=self, default="no",
            )
            if not installed:
                self.cfg["catalogador_instalado"] = False
                self.cfg.pop("catalogador_exe", None)
                if save_config(self.cfg):
                    self.catalogador_button.configure(text="Catalogador")
                    self.status.configure(text="Catalogador: no instalado. Se usará la carpeta normal de imágenes.")
                return

        selected = filedialog.askopenfilename(
            parent=self,
            title="Selecciona Catalogador.exe",
            initialdir=str(Path(current).parent) if current and Path(current).parent.is_dir() else str(Path.home()),
            filetypes=[("Catalogador", "Catalogador.exe"), ("Ejecutables", "*.exe")],
        )
        if not selected:
            return
        exe = Path(selected).resolve()
        repository = exe.parent / "Repositorio de fotos"
        if exe.name.lower() != "catalogador.exe" or not repository.is_dir():
            messagebox.showerror(
                "No se pudo vincular Catalogador",
                "Selecciona Catalogador.exe y comprueba que junto a él exista la carpeta «Repositorio de fotos».",
                parent=self,
            )
            return
        self.cfg["catalogador_instalado"] = True
        self.cfg["catalogador_exe"] = str(exe)
        if not save_config(self.cfg):
            messagebox.showerror("Catalogador", "No se pudo guardar la vinculación.", parent=self)
            return
        messagebox.showinfo("Catalogador vinculado", "Catalogador vinculado.", parent=self)
        self.catalogador_button.configure(text="Catalogador OK")
        self.status.configure(text="Catalogador vinculado correctamente.")

    def select_catalogador_reference(self, category=None, garment_type=None):
        """Abre la carpeta exacta de Catalogador para la categoría y prenda elegidas."""
        exe_value = self.cfg.get("catalogador_exe", "")
        if not self.cfg.get("catalogador_instalado") or not exe_value:
            return False, None
        exe = Path(exe_value)
        repository = exe.parent / "Repositorio de fotos"
        if not exe.is_file() or not repository.is_dir():
            messagebox.showwarning(
                "Catalogador no disponible",
                "No encuentro Catalogador.exe o su carpeta «Repositorio de fotos». Vuelve a vincularlo desde el botón Catalogador.",
                parent=self,
            )
            return False, None
        use_bank = messagebox.askyesno(
            "Banco de imágenes",
            "¿Quieres usar el banco de imágenes del Catalogador?",
            parent=self, default="no",
        )
        if not use_bank:
            return False, None
        category_folders = {
            "peinado": "peinado", "unas_manos": "unas_manos", "unas_pies": "unas_pies",
            "ropa": "ropa", "parte_arriba": "parte_arriba", "parte_abajo": "parte_abajo",
            "fondo": "fondo", "pose": "pose", "calzado": "calzado",
        }
        makeup_folders = {
            "Facial completo": repository / "maquillaje" / "facial_completo",
            "Rostro": repository / "maquillaje" / "rostro",
            "Ojos": repository / "maquillaje" / "ojos",
            "Labios": repository / "maquillaje" / "labios",
        }
        accessory_folders = {
            "Complementos de cabeza": "complementos_cabeza",
            "Complementos de pelo": "complementos_pelo",
            "Gafas": "gafas",
            "Pendientes": "pendientes",
            "Piercing": "piercing",
            "Collares": "collares",
            "Reloj": "reloj",
            "Pulseras": "pulseras",
            "Anillos": "anillos",
            "Bolsos y riñoneras": "bolsos_rinoneras",
            "Guantes": "guantes",
            "Tobilleras": "tobilleras",
            "Medias": "medias",
            "Calcetines": "calcetines",
        }
        if category in ("ropa", "parte_arriba", "parte_abajo"):
            subfolder = catalogador_clothing_subfolder(category, garment_type)
            if not subfolder:
                messagebox.showwarning(
                    "Categoría de ropa no reconocida",
                    "Elige primero el tipo de prenda para poder localizar su carpeta en Catalogador.",
                    parent=self,
                )
                return True, None
            initial_folder = repository / category_folders[category] / subfolder
            if not initial_folder.is_dir():
                messagebox.showerror(
                    "Subcategoría no encontrada",
                    f"No existe la carpeta de Catalogador para esta prenda:\n{initial_folder}",
                    parent=self,
                )
                return True, None
        elif category in category_folders:
            initial_folder = repository / category_folders[category]
        elif category in makeup_folders:
            initial_folder = makeup_folders[category]
        elif category in accessory_folders:
            initial_folder = repository / "accesorios" / accessory_folders[category]
        elif category == "tatuajes":
            initial_folder = repository / "tatuajes"
        else:
            initial_folder = repository
        if not initial_folder.is_dir():
            initial_folder = repository
        selected = filedialog.askopenfilename(
            parent=self,
            title="Elegir imagen del Catalogador",
            initialdir=str(initial_folder),
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
        )
        return True, selected or None

    def change_image_directory(self, parent=None):
        """Cambia la carpeta común usada como inicio por todos los botones Subir."""
        parent = parent or self
        current = self.cfg.get("directorios", {}).get("imagenes", str(Path.home()))
        selected = filedialog.askdirectory(
            parent=parent,
            title="Carpeta predeterminada de imágenes",
            initialdir=current if Path(current).is_dir() else str(Path.home()),
            mustexist=True,
        )
        if not selected:
            return
        self.cfg.setdefault("directorios", {})["imagenes"] = str(Path(selected).resolve())
        if not save_config(self.cfg):
            messagebox.showerror(
                "No se pudo guardar la carpeta",
                "La carpeta se ha seleccionado, pero no se pudo guardar la preferencia. "
                "Comprueba los permisos de escritura e inténtalo de nuevo.",
                parent=parent,
            )
            return
        self.status.configure(text=f"Carpeta de imágenes actualizada: {selected}")

    def open_prompts_menu(self):
        """Abre las tareas disponibles para la carpeta fija Modelos y Prompts."""
        win = tk.Toplevel(self)
        win.title("Modelos y Prompts")
        win.geometry("360x120")
        win.resizable(False, False)
        win.transient(self)
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Carpeta fija gestionada automáticamente por Cambiador.",
                  font=("Segoe UI", 10, "bold"), wraplength=320).pack(anchor="w", pady=(0, 12))
        def run_action(action):
            win.destroy()
            self.after_idle(action)
        ttk.Button(frame, text="🧹 Limpieza de paquetes antiguos",
                   command=lambda: run_action(self.cleanup_prompts)).pack(fill="x", pady=3)
        win.bind("<Escape>", lambda _event: win.destroy())
        self._center_window(win, self)
        win.grab_set()

    def _design_state(self):
        """Captura el diseño completo, con imágenes embebidas y sin depender de rutas externas."""
        from cambiador.disenos import image_to_png_bytes
        variables = {}
        for name, value in self.__dict__.items():
            if isinstance(value, tk.Variable):
                try:
                    variables[name] = value.get()
                except (tk.TclError, RuntimeError):
                    pass
        variables["checks"] = {key: var.get() for key, var in self.check_vars.items()}
        images = {}
        for key, slot in self.slots.items():
            if key not in ("tatuajes", "maquillaje") and slot.image is not None:
                images[f"slot:{key}"] = image_to_png_bytes(slot.image)
        if self.skin_reference_image is not None:
            images["skin_reference"] = image_to_png_bytes(self.skin_reference_image)

        def records(items, prefix):
            result = []
            for index, item in enumerate(items):
                record = {key: value for key, value in item.items() if key != "image"}
                image = item.get("image")
                if image is not None:
                    image_key = f"{prefix}:{index}"
                    images[image_key] = image_to_png_bytes(image)
                    record["image_key"] = image_key
                result.append(record)
            return result

        return {
            "version": 1,
            "app_version": APP_VERSION,
            "variables": variables,
            "base_is_normal": bool(self.base_is_normal),
            "base_description": self.base_description,
            "background_person_count": getattr(self, "background_person_count", None),
            "background_person_selection": (
                list(self.background_person_selection)
                if getattr(self, "background_person_selection", None) else None
            ),
            "funko": {
                "name": self.funko_name, "type": self.funko_type,
                "series": self.funko_series, "number": self.funko_number,
                "chase": self.funko_chase, "edition": self.funko_edition,
                "units": self.funko_units,
                "moments_respect_background_pose": self.funko_moments_respect_background_pose,
            },
            "extra_text": self.extra.get("1.0", "end-1c"),
            "accessories": records(self.accessories, "accessory"),
            "tattoos": records(self.tattoos, "tattoo"),
            "makeup_references": records(self.makeup_references, "makeup"),
            "accessory_counter": self.accessory_counter,
            "makeup_counter": self.makeup_counter,
            "tattoo_counter": self.tattoo_counter,
            "images": sorted(images),
        }, images

    def save_design_as(self):
        """Guarda el diseño actual con un nombre elegido por el usuario."""
        from cambiador.disenos import write_design_archive
        root_value = self.cfg.get("directorios", {}).get("disenos", str(app_folder() / "Diseños"))
        if not root_value:
            messagebox.showerror("Guardar diseño", "No hay una carpeta de Diseños configurada.", parent=self)
            return
        name = _CambiadorQueryString(
            "Guardar diseño",
            "Escribe un nombre para este diseño:",
            parent=self,
        ).result
        if name is None:
            return
        name = re.sub(r'[<>:"/\\|?*]+', "_", name).strip(" ._")
        if not name:
            messagebox.showwarning("Nombre no válido", "Escribe un nombre de diseño válido.", parent=self)
            return
        root = Path(root_value).expanduser()
        root.mkdir(parents=True, exist_ok=True)
        path = root / f"{name}.cdesign"
        if path.exists() and not messagebox.askyesno(
            "Sobrescribir diseño",
            f"Ya existe «{name}». ¿Quieres reemplazarlo?",
            parent=self, default="no",
        ):
            return
        state, images = self._design_state()
        try:
            write_design_archive(path, state, images)
            self.status.configure(text=f"Diseño guardado: {path.name}")
            messagebox.showinfo(
                "Diseño guardado",
                "Diseño guardado.",
                parent=self,
            )
        except Exception as exc:
            messagebox.showerror("No se pudo guardar el diseño", str(exc), parent=self)

    def save_current_design(self):
        """Guarda una única receta completa antes de preparar paquetes o partes."""
        from cambiador.disenos import write_design_archive
        root_value = self.cfg.get("directorios", {}).get("disenos", str(app_folder() / "Diseños"))
        if not root_value:
            raise RuntimeError("No hay una carpeta de Diseños configurada.")
        root = Path(root_value).expanduser()
        root.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = root / f"Diseno_{stamp}.cdesign"
        counter = 2
        while path.exists():
            path = root / f"Diseno_{stamp}_{counter}.cdesign"
            counter += 1
        state, images = self._design_state()
        # Se guarda en la raíz de Modelos y Prompts, fuera del paquete que se copia a Gemini.
        write_design_archive(path, state, images)
        self.last_design_path = path
        return path

    def _design_change_summary(self, state):
        """Prepara las tres secciones descriptivas del diseño, sin mostrar la BASE ni el nombre del archivo."""
        variables = state.get("variables", {})
        checks = variables.get("checks", {})
        image_keys = set(state.get("images", []))

        reference_labels = (
            ("peinado", "Peinado"),
            ("unas_manos", "Uñas de manos"),
            ("unas_pies", "Uñas de pies"),
            ("ropa", "Ropa general"),
            ("parte_arriba", "Ropa de arriba"),
            ("parte_abajo", "Ropa de abajo"),
            ("fondo", "Fondo"),
            ("pose", "Pose"),
            ("calzado", "Calzado"),
        )
        references = [
            label for key, label in reference_labels
            if f"slot:{key}" in image_keys
        ]
        if "skin_reference" in image_keys:
            references.append("Tono de piel")
        for item in state.get("accessories", []):
            label = str(item.get("kind") or item.get("label") or "Complementos").strip()
            if label and label not in references:
                references.append(label)
        for item in state.get("makeup_references", []):
            category = str(item.get("category") or "Maquillaje").strip()
            label = f"Maquillaje ({category})" if category.lower() != "maquillaje" else "Maquillaje"
            if label not in references:
                references.append(label)
        if state.get("tattoos"):
            references.append("Tatuajes")

        modifications = [
            label for key, label in CHECK_OPTIONS
            if checks.get(key)
        ]
        style = str(variables.get("image_style_var") or "Fotorealista").strip()

        extra_text = str(state.get("extra_text") or "").strip()
        additional_section = ("Instrucciones adicionales", extra_text if extra_text else "No añadiste instrucciones adicionales.")

        return (
            ("Cargaste las siguientes referencias", ", ".join(references) if references
             else "No cargaste referencias adicionales."),
            ("Y hiciste las siguientes modificaciones", ", ".join(modifications) if modifications
             else "No aplicaste modificaciones adicionales."),
            ("Para el resultado final, utilizaste el estilo", style),
            additional_section,
        )

    def _confirm_design_preview(self, state, decoded_images, filename):
        """Previsualización de Cambiador con la distribución estable de Compositor 0.8g."""
        win = tk.Toplevel(self)
        win.title("Revisar diseño antes de cargar")
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"{min(1120, sw - 80)}x{min(760, sh - 100)}")
        win.minsize(min(760, sw - 40), min(500, sh - 60))
        win.transient(self)

        # Misma arquitectura de Compositor: contenido apilado con pack;
        # el resumen crece y la botonera queda anclada abajo.
        outer = ttk.Frame(win, padding=14)
        outer.pack(fill="both", expand=True)

        ttk.Label(
            outer,
            text="Este es el diseño que tengo guardado. ¿Lo cargo?",
            font=("Segoe UI", 13, "bold"),
        ).pack(pady=(0, 10))

        # En Cambiador solo se muestra la fotografía final adjunta al diseño.
        final_key = state.get("final_photo_key", "final_photo")
        final_image = decoded_images.get(final_key) if final_key else None
        photo_holder = ttk.Frame(outer)
        photo_holder.pack(fill="x", pady=(0, 12))
        preview_images = []
        if final_image is not None:
            preview = final_image.convert("RGB").copy()
            preview.thumbnail((1040, 330), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(preview)
            preview_images.append(photo)
            ttk.Label(photo_holder, image=photo, anchor="center").pack(
                fill="both", expand=True
            )
        else:
            ttk.Label(
                photo_holder,
                text="Este diseño todavía no tiene una fotografía final adjunta.",
                anchor="center",
                justify="center",
            ).pack(fill="x", pady=12)

        # Mantener viva la referencia PhotoImage durante toda la ventana.
        win._preview_images = preview_images

        summary = ttk.LabelFrame(outer, text="Resumen del diseño", padding=10)
        summary.pack(fill="both", expand=True)
        viewer = tk.Text(
            summary,
            wrap="word",
            height=10,
            font=("Segoe UI", 9),
            relief="flat",
            borderwidth=0,
            padx=4,
            pady=4,
            highlightthickness=0,
        )
        scrollbar = ttk.Scrollbar(summary, orient="vertical", command=viewer.yview)
        viewer.configure(yscrollcommand=scrollbar.set)
        viewer.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        for heading, body in self._design_change_summary(state):
            viewer.insert("end", heading + "\n", "heading")
            viewer.insert("end", body + "\n", "body")
        viewer.tag_configure("heading", font=("Segoe UI", 9, "bold"), spacing1=3, spacing3=1)
        viewer.tag_configure("body", font=("Segoe UI", 9), spacing1=0, spacing3=4)
        viewer.configure(state="disabled")

        result = {"accepted": False}
        buttons = ttk.Frame(outer)
        buttons.pack(side="bottom", fill="x", pady=(12, 0))

        def accept():
            result["accepted"] = True
            win.destroy()

        ttk.Button(buttons, text="Cancelar", command=win.destroy).pack(
            side="right", padx=(6, 0)
        )
        ttk.Button(buttons, text="Aceptar", command=accept).pack(side="right")
        win.bind("<Escape>", lambda _event: win.destroy())
        win.bind("<Return>", lambda _event: accept())
        self._center_window(win, self)
        win.grab_set()
        win.focus_set()
        win.lift()
        win.focus_force()
        self.wait_window(win)
        return result["accepted"]

    def _cleanup_pending_package(self):
        """Elimina únicamente el paquete temporal creado por esta generación."""
        package_value = getattr(self, "_pending_package_cleanup", None)
        if not package_value:
            return
        try:
            package_dir = Path(package_value).resolve()
            output_root_value = self.cfg.get("directorios", {}).get("modelos_prompts")
            if not output_root_value:
                return
            output_root = Path(output_root_value).expanduser().resolve()
            # Solo se elimina una carpeta hija directa del directorio de salida
            # y registrada durante esta misma sesión; nunca carpetas originales.
            if package_dir.parent != output_root or not package_dir.is_dir():
                return
            shutil.rmtree(package_dir)
            self._pending_package_cleanup = None
            self.last_package_dir = None
            try:
                self.last_package_file.unlink(missing_ok=True)
            except Exception:
                pass
            self.status.configure(text="Carpeta temporal de generación eliminada; diseño conservado.")
        except Exception as exc:
            self.status.configure(text=f"No se pudo eliminar la carpeta temporal: {exc}")

    def _start_final_photo_wait(self):
        """Espera 60 segundos y ofrece guardar o personalizar el diseño generado."""
        if getattr(self, "_final_photo_wait_active", False):
            return
        # El diseño solo se crea si el usuario responde «Sí» al terminar la espera.
        design_path = None

        self._final_photo_wait_active = True

        win = tk.Toplevel(self)
        # Ventana de espera rediseñada: compacta, fija y centrada en Cambiador.
        win.title("Cambiador · Espera de generación")
        win.geometry("390x155")
        win.resizable(False, False)
        win.transient(self)
        palette = _main_window_palette(self)
        win.configure(background=palette["background"])
        frame = tk.Frame(win, bg=palette["background"], padx=20, pady=13)
        frame.pack(fill="both", expand=True)
        heading = tk.Label(
            frame, text="VICKIA", bg=palette["background"], fg=palette["foreground"],
            font=("Segoe UI", 9, "bold"),
        )
        heading.pack(pady=(0, 5))
        label = tk.Label(
            frame, text="Esperando a que termines de generar la imagen…",
            bg=palette["background"], fg=palette["foreground"], wraplength=340,
            justify="center", font=("Segoe UI", 10, "bold"),
        )
        label.pack(fill="x", pady=(0, 7))
        timer_label = tk.Label(
            frame, text="60 s", bg=palette["background"], fg=palette["foreground"],
            font=("Segoe UI", 23, "bold"),
        )
        timer_label.pack()
        progress = ttk.Progressbar(
            frame, orient="horizontal", mode="determinate",
            maximum=60, value=60, length=310,
        )
        progress.pack(fill="x", pady=(5, 0))
        tk.Label(
            frame, text="Tiempo orientativo",
            bg=palette["background"], fg=palette["foreground"], font=("Segoe UI", 8),
        ).pack(pady=(2, 0))
        state = {"seconds": 60}

        def close_phase_window():
            phase_win = getattr(self, "multi_phase_window", None)
            if phase_win is not None and phase_win.winfo_exists():
                phase_win.destroy()
            self.focus_force()

        def show_question():
            for child in frame.winfo_children():
                child.destroy()
            frame.configure(padx=18, pady=18)
            win.geometry("410x175")
            ttk.Label(
                frame,
                text="¿Quieres guardar el diseño generado?",
                wraplength=350, justify="center",
                font=("Segoe UI", 11, "bold"),
            ).pack(fill="both", expand=True, pady=(0, 12))

            buttons = ttk.Frame(frame)
            buttons.pack(fill="x")

            def decline_save():
                win.destroy()
                close_phase_window()
                self._cleanup_pending_package()
                self.status.configure(text="Modelo no guardado. La generación ha terminado.")

            ttk.Button(buttons, text="No", command=decline_save).pack(side="right", padx=(6, 0))
            ttk.Button(buttons, text="Sí", command=show_personalization).pack(side="right")

        def show_personalization():
            nonlocal design_path
            try:
                design_path = self.save_current_design()
                self.last_design_path = Path(design_path)
            except Exception as exc:
                messagebox.showerror(
                    "No se pudo guardar el diseño",
                    "No se ha podido crear el archivo del diseño. El paquete de fotografías "
                    "se conservará para que no pierdas el trabajo.\n\n"
                    f"Detalle: {exc}",
                    parent=win,
                )
                return
            for child in frame.winfo_children():
                child.destroy()
            frame.configure(padx=16, pady=16)
            win.geometry("540x500")

            ttk.Label(
                frame,
                text="Personaliza el nombre automático y, si quieres, adjunta la fotografía final del modelo.",
                wraplength=490, justify="center",
            ).pack(fill="x", pady=(0, 8))

            ttk.Label(frame, text="Texto adicional para el nombre automático (opcional):").pack(anchor="w")
            name_var = tk.StringVar()
            name_entry = ttk.Entry(frame, textvariable=name_var, width=48)
            name_entry.pack(fill="x", pady=(3, 8))

            selected_photo = {"path": None, "image": None}
            photo_view = ImageView(frame, placeholder="Pega aquí una imagen o elige un archivo")
            photo_view.pack(fill="both", expand=True, pady=(0, 5))
            photo_label = ttk.Label(frame, text="No has seleccionado ninguna fotografía.")
            photo_label.pack(anchor="w", pady=(0, 5))

            def set_selected_photo(image, path=None):
                selected_photo["path"] = path
                selected_photo["image"] = image.convert("RGB").copy()
                photo_view.set_image(selected_photo["image"])
                photo_label.configure(
                    text=Path(path).name if path else "Imagen pegada desde el portapapeles"
                )

            def choose_photo():
                selected = filedialog.askopenfilename(
                    parent=win,
                    title="Elegir la fotografía del diseño generado",
                    filetypes=[
                        ("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"),
                        ("Todos los archivos", "*.*"),
                    ],
                )
                if not selected:
                    return
                try:
                    with Image.open(selected) as source:
                        image = ImageOps.exif_transpose(source).convert("RGB").copy()
                    set_selected_photo(image, selected)
                except Exception as exc:
                    messagebox.showerror("No se pudo abrir la fotografía", str(exc), parent=win)

            def paste_photo():
                try:
                    data = ImageGrab.grabclipboard()
                except Exception:
                    data = None
                try:
                    if isinstance(data, Image.Image):
                        set_selected_photo(ImageOps.exif_transpose(data))
                    elif isinstance(data, list) and data:
                        candidate = next((item for item in data if isinstance(item, str) and Path(item).is_file()), None)
                        if not candidate:
                            raise ValueError("El portapapeles no contiene un archivo de imagen válido.")
                        with Image.open(candidate) as source:
                            image = ImageOps.exif_transpose(source).convert("RGB").copy()
                        set_selected_photo(image, candidate)
                    else:
                        messagebox.showinfo(
                            "Portapapeles vacío",
                            "Copia primero una imagen y pulsa «Pegar aquí».",
                            parent=win,
                        )
                except Exception as exc:
                    messagebox.showerror("No se pudo pegar la fotografía", str(exc), parent=win)

            photo_buttons = ttk.Frame(frame)
            photo_buttons.pack(fill="x", pady=(0, 8))
            ttk.Button(photo_buttons, text="Elegir archivo…", command=choose_photo).pack(side="left")
            ttk.Button(photo_buttons, text="Pegar aquí", command=paste_photo).pack(side="left", padx=(8, 0))

            buttons = ttk.Frame(frame)
            buttons.pack(fill="x")

            def finish(skip=False):
                nonlocal design_path
                current_path = Path(design_path)
                new_name = "" if skip else name_var.get().strip()
                if new_name:
                    new_name = re.sub(r'[<>:"/\\\\|?*]+', "_", new_name).strip(" ._")
                    if not new_name:
                        messagebox.showwarning(
                            "Nombre no válido",
                            "Escribe un nombre válido para el diseño.",
                            parent=win,
                        )
                        return
                    target = current_path.with_name(f"{current_path.stem}_{new_name}.cdesign")
                    if target != current_path and target.exists():
                        messagebox.showwarning(
                            "El nombre ya existe",
                            f"Ya existe un diseño llamado «{new_name}». Elige otro nombre.",
                            parent=win,
                        )
                        name_entry.focus_set()
                        return
                    try:
                        current_path.rename(target)
                        current_path = target
                        design_path = target
                        self.last_design_path = target
                    except Exception as exc:
                        messagebox.showerror(
                            "No se pudo cambiar el nombre",
                            f"El diseño sigue guardado con su nombre automático.\n\n{exc}",
                            parent=win,
                        )
                        return

                if not skip and selected_photo["image"] is not None:
                    try:
                        from cambiador.disenos import attach_final_photo
                        attach_final_photo(current_path, selected_photo["image"].copy())
                    except Exception as exc:
                        messagebox.showerror(
                            "No se pudo adjuntar la fotografía",
                            f"El diseño se ha conservado, pero no se pudo adjuntar la foto.\n\n{exc}",
                            parent=win,
                        )
                        return

                win.destroy()
                close_phase_window()
                self._cleanup_pending_package()
                if skip:
                    self.status.configure(
                        text=f"Diseño guardado con nombre automático: {current_path.name}"
                    )
                else:
                    details = []
                    if new_name:
                        details.append("texto adicional en el nombre automático")
                    if selected_photo["image"] is not None:
                        details.append("fotografía adjunta")
                    self.status.configure(
                        text=(
                            f"Diseño guardado ({' y '.join(details)}): {current_path.name}"
                            if details else f"Diseño guardado: {current_path.name}"
                        )
                    )

                # Confirmar al usuario cuando el guardado final (incluida la foto,
                # si se adjuntó) ha terminado correctamente.
                messagebox.showinfo(
                    "Diseño guardado",
                    "Diseño guardado.",
                    parent=self,
                )

            ttk.Button(
                buttons, text="Ahora no", command=lambda: finish(skip=True)
            ).pack(side="right", padx=(6, 0))
            ttk.Button(
                buttons, text="Aceptar", command=finish
            ).pack(side="right")
            win.protocol("WM_DELETE_WINDOW", lambda: finish(skip=True))
            win.geometry("540x500")
            self._center_window(win, self)
            name_entry.focus_set()

        def tick():
            if not win.winfo_exists():
                return
            seconds = state["seconds"]
            timer_label.configure(text=f"{seconds:02d} s")
            progress.configure(value=seconds)
            if seconds <= 0:
                show_question()
                return
            state["seconds"] -= 1
            win.after(1000, tick)

        self._center_window(win, self)
        win.grab_set()
        def release_wait_guard():
            self._final_photo_wait_active = False
        win.bind("<Destroy>", lambda event: release_wait_guard() if event.widget is win else None)
        tick()
    def precargar_diseno(self):
        """Carga un archivo .cdesign y reconstruye el diseño editable completo."""
        from cambiador.disenos import read_design_archive
        root_value = self.cfg.get("directorios", {}).get("disenos", str(app_folder() / "Diseños"))
        initialdir = root_value if root_value and Path(root_value).is_dir() else str(app_folder())
        selected = filedialog.askopenfilename(
            parent=self, title="Precargar diseño guardado", initialdir=initialdir,
            filetypes=[("Diseños de Cambiador", "*.cdesign"), ("Todos los archivos", "*.*")],
        )
        if not selected:
            return
        try:
            state, images = read_design_archive(selected)
            if state.get("version") != 1:
                raise ValueError("La versión del archivo de diseño no es compatible.")
            # Validar toda la estructura y los valores que se convertirán antes de tocar la interfaz.
            variables = state.get("variables", {})
            if not isinstance(variables, dict) or not isinstance(variables.get("checks", {}), dict):
                raise ValueError("Las variables guardadas no tienen una estructura válida.")
            for variable_name, value in variables.items():
                if variable_name == "checks":
                    continue
                variable = self.__dict__.get(variable_name)
                if isinstance(variable, tk.Variable) and not isinstance(value, (str, int, float, bool)):
                    raise ValueError(f"El valor guardado para {variable_name} no es válido.")
            if not isinstance(state.get("extra_text", ""), str):
                raise ValueError("Las instrucciones adicionales guardadas no son válidas.")
            if not isinstance(state.get("base_description", ""), str):
                raise ValueError("La descripción de la foto BASE no es válida.")
            for collection_name in ("accessories", "tattoos", "makeup_references"):
                records = state.get(collection_name, [])
                if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
                    raise ValueError(f"La colección {collection_name} no tiene un formato válido.")
                for record in records:
                    image_key = record.get("image_key")
                    if image_key is not None and (not isinstance(image_key, str) or image_key not in images):
                        raise ValueError(f"Falta una imagen de {collection_name} dentro del diseño.")
            funko = state.get("funko", {})
            if not isinstance(funko, dict):
                raise ValueError("Los datos de la figura Funko no son válidos.")
            for field_name in ("name", "type", "series", "number", "edition"):
                field_value = funko.get(field_name, "")
                if not isinstance(field_value, str):
                    raise ValueError(f"El campo Funko {field_name} no es válido.")
            try:
                if int(funko.get("units", 1000) or 1000) < 1:
                    raise ValueError("El número de unidades Funko debe ser positivo.")
                for counter_name in ("accessory_counter", "makeup_counter", "tattoo_counter"):
                    if int(state.get(counter_name, 0) or 0) < 0:
                        raise ValueError(f"El contador {counter_name} no es válido.")
                background_count = state.get("background_person_count")
                if background_count is not None and int(background_count) < 0:
                    raise ValueError("El número de personas del fondo no es válido.")
            except (TypeError, ValueError) as exc:
                raise ValueError("El diseño contiene cantidades o contadores no válidos.") from exc
            saved_person_selection = state.get("background_person_selection")
            if saved_person_selection is not None:
                if not isinstance(saved_person_selection, (list, tuple)) or len(saved_person_selection) != 4:
                    raise ValueError("La selección de persona del fondo no es válida.")
                import math
                try:
                    selection_values = tuple(float(value) for value in saved_person_selection)
                except (TypeError, ValueError) as exc:
                    raise ValueError("La selección de persona del fondo no es válida.") from exc
                if not all(math.isfinite(value) for value in selection_values):
                    raise ValueError("La selección de persona del fondo contiene coordenadas no válidas.")
            from cambiador.disenos import png_bytes_to_image
            # Decodificar todas las referencias antes de modificar el diseño actual.
            decoded_images = {key: png_bytes_to_image(data) for key, data in images.items()}
            if not self._confirm_design_preview(state, decoded_images, Path(selected).name):
                return
            # Primero se vacía el contenido anterior sin ejecutar la limpieza de preferencias.
            for slot in self.slots.values():
                slot.set_image(None)
                slot.set_enabled(True)
            for collection in (self.accessories, self.tattoos, self.makeup_references):
                collection.clear()
            self.accessory_list.delete(0, "end")
            self.accessory_preview.set_image(None)
            self.extra.delete("1.0", "end")
            for name, value in state.get("variables", {}).items():
                if name == "checks" or name not in self.__dict__:
                    continue
                variable = self.__dict__[name]
                if isinstance(variable, tk.Variable):
                    variable.set(value)
            for key, value in state.get("variables", {}).get("checks", {}).items():
                if key in self.check_vars:
                    self.check_vars[key].set(bool(value))
            self.base_is_normal = False
            self.base_description = ""
            self.background_person_count = (int(state["background_person_count"]) if state.get("background_person_count") is not None else None)
            saved_person_selection = state.get("background_person_selection")
            self.background_person_selection = (
                tuple(float(value) for value in saved_person_selection)
                if isinstance(saved_person_selection, (list, tuple)) and len(saved_person_selection) == 4
                else None
            )
            funko = state.get("funko", {})
            self.funko_name = funko.get("name", "")
            self.funko_type = funko.get("type", "")
            self.funko_series = funko.get("series", "Cambiador de Vic")
            self.funko_number = funko.get("number", "")
            self.funko_chase = bool(funko.get("chase", False))
            self.funko_edition = funko.get("edition", "Normal")
            self.funko_units = int(funko.get("units", 1000) or 1000)
            self.funko_moments_respect_background_pose = bool(funko.get("moments_respect_background_pose", True))
            self.extra.insert("1.0", state.get("extra_text", ""))
            for key, slot in self.slots.items():
                image_data = decoded_images.get(f"slot:{key}")
                if image_data is not None and key not in ("tatuajes", "maquillaje"):
                    slot.set_image(image_data)
            self.skin_reference_image = decoded_images.get("skin_reference")
            self.skin_ref_label.configure(text="Referencia cargada" if self.skin_reference_image else "Sin foto")
            def restore_records(records, image_prefix):
                restored = []
                for item in records:
                    record = dict(item)
                    image_key = record.pop("image_key", None)
                    if image_key and image_key in decoded_images:
                        record["image"] = decoded_images[image_key]
                    restored.append(record)
                return restored
            self.accessories[:] = restore_records(state.get("accessories", []), "accessory")
            for item in self.accessories:
                suffix = f' · {item.get("location", "")}' if item.get("location") else ""
                self.accessory_list.insert("end", f'{item.get("kind", "Accesorio")}: {item.get("label", "")}{suffix}')
            if self.accessories:
                self.accessory_list.selection_set(0)
                self._show_accessory_preview()
            self.tattoos[:] = restore_records(state.get("tattoos", []), "tattoo")
            self.makeup_references[:] = restore_records(state.get("makeup_references", []), "makeup")
            self.accessory_counter = int(state.get("accessory_counter", len(self.accessories)))
            self.makeup_counter = int(state.get("makeup_counter", len(self.makeup_references)))
            self.tattoo_counter = int(state.get("tattoo_counter", len(self.tattoos)))
            self.tattoo_index = 0
            self.slots["maquillaje"].refresh_references()
            self._show_tattoo()
            self.update_photo_mode_ui()
            self.update_scene_controls()
            self.update_color_controls()
            self.update_bare_legs_option()
            self.update_crop_mode_ui()
            self.update_reduction_checkbox()
            self._undo_snapshot = None
            self.status.configure(text=f"Diseño precargado: {Path(selected).name}. Puedes editarlo y generar uno nuevo.")
        except Exception as exc:
            messagebox.showerror("No se pudo precargar el diseño", f"El archivo no se ha aplicado.\n\nDetalle: {exc}", parent=self)

    def change_prompt_directory(self, parent=None):
        """La carpeta Modelos y Prompts es fija y no se puede cambiar."""
        messagebox.showinfo("Modelos y Prompts",
            f"Esta carpeta la gestiona automáticamente Cambiador:\n{app_folder() / 'Modelos_Prompts'}",
            parent=parent or self)


    def change_design_directory(self, parent=None):
        """Cambia la carpeta de archivos .cdesign sin alterar Modelos y Prompts."""
        parent = parent or self
        current = self.cfg.get("directorios", {}).get("disenos", str(app_folder() / "Diseños"))
        selected = filedialog.askdirectory(
            parent=parent,
            title="Carpeta para guardar y precargar diseños",
            initialdir=current if Path(current).is_dir() else str(app_folder()),
            mustexist=True,
        )
        if not selected:
            return
        self.cfg.setdefault("directorios", {})["disenos"] = str(Path(selected).resolve())
        if not save_config(self.cfg):
            messagebox.showerror(
                "No se pudo guardar la carpeta",
                "La carpeta se ha seleccionado, pero no se pudo guardar la preferencia. "
                "Comprueba los permisos de escritura e inténtalo de nuevo.",
                parent=parent,
            )
            return
        self.status.configure(text=f"Carpeta de diseños actualizada: {selected}")

    def cleanup_prompts(self, parent=None):
        """Elimina únicamente paquetes de prompts antiguos con nombre de fecha válido."""
        parent = parent or self
        root_value = self.cfg.get("directorios", {}).get("modelos_prompts")
        if not root_value:
            messagebox.showwarning("Limpieza de prompts", "No hay una carpeta de prompts configurada.", parent=parent)
            return
        root = Path(root_value).expanduser().resolve()
        if not root.is_dir():
            messagebox.showerror("Limpieza de prompts", f"No existe la carpeta configurada:\n{root}", parent=parent)
            return

        win = tk.Toplevel(parent)
        win.title("Limpieza de prompts")
        win.geometry("390x190")
        win.resizable(False, False)
        win.transient(parent)
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="¿Qué antigüedad quieres conservar?").pack(anchor="w", pady=(0, 8))
        retention = tk.StringVar(value="Últimas 24 horas")
        choices = ttk.Combobox(
            frame, textvariable=retention, state="readonly",
            values=("Últimas 24 horas", "Últimos 7 días", "Últimos 30 días", "Últimos 3 meses"),
        )
        choices.pack(fill="x", pady=(0, 14))
        buttons = ttk.Frame(frame)
        buttons.pack(anchor="e")

        def confirm_cleanup():
            selected = retention.get()
            retention_days = {"Últimas 24 horas": 1, "Últimos 7 días": 7, "Últimos 30 días": 30, "Últimos 3 meses": 90}.get(selected)
            if retention_days is None:
                return
            cutoff = datetime.now() - timedelta(days=retention_days)
            candidates = _timestamp_cleanup_candidates(root, cutoff)

            if not candidates:
                win.destroy()
                messagebox.showinfo("Limpieza de prompts", "No hay archivos ni carpetas antiguos que eliminar.", parent=parent)
                return
            question = (
                f"Se eliminarán {len(candidates)} elemento(s) con fecha anterior a "
                f"{cutoff.strftime('%d/%m/%Y %H:%M:%S')}.\n\n"
                "Solo se borrarán archivos o carpetas directamente dentro de la carpeta de prompts "
                "cuyo nombre (o nombre base, si es un archivo) tenga el formato AAAAMMDD_HHMMSS. "
                "Los demás archivos y carpetas no se tocarán.\n\n¿Quieres continuar?"
            )
            if not messagebox.askyesno("Confirmar limpieza de prompts", question, parent=win):
                return
            deleted = 0
            errors = []
            for folder in candidates:
                try:
                    resolved = folder.resolve()
                    if resolved.parent != root or folder.is_symlink():
                        continue
                    if folder.is_dir():
                        shutil.rmtree(folder)
                    else:
                        folder.unlink()
                    deleted += 1
                except OSError as exc:
                    errors.append(f"{folder.name}: {exc}")
            win.destroy()
            if errors:
                messagebox.showwarning(
                    "Limpieza parcialmente completada",
                    f"Se eliminaron {deleted} elemento(s).\n\nNo se pudieron eliminar:\n" + "\n".join(errors),
                    parent=self,
                )
            else:
                messagebox.showinfo(
                    "Limpieza de prompts",
                    "Ya lo he hecho, acepta para volver a la ventana principal.",
                    parent=self,
                )
            self.status.configure(text=f"Limpieza de prompts: {deleted} elemento(s) eliminado(s).")

        ttk.Button(buttons, text="Cancelar", command=win.destroy).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Continuar", command=confirm_cleanup).pack(side="left")
        self._center_window(win, parent)
        win.grab_set()
        win.bind("<Escape>", lambda _event: win.destroy())

    def choose_image_path(self, catalogador=True, **kwargs):
        """Abre un selector: banco Catalogador si se solicita, o carpeta normal."""
        catalogador_category = kwargs.pop("catalogador_category", None)
        catalogador_garment_type = kwargs.pop("catalogador_garment_type", None)
        self._catalogador_last_selection = False

        # Mantener un filtro de imágenes común en todos los selectores que pasan
        # por este método. Incluir WEBP explícitamente en ambas capitalizaciones
        # para que también aparezca en el filtro nativo de Windows.
        filetypes = kwargs.get("filetypes")
        if filetypes:
            normalized = []
            for label, pattern in filetypes:
                if str(label).strip().lower() in ("imágenes", "imagenes"):
                    pattern = "*.png *.jpg *.jpeg *.webp *.WEBP *.bmp"
                normalized.append((label, pattern))
            kwargs["filetypes"] = normalized

        if catalogador:
            use_bank, catalogador_path = self.select_catalogador_reference(catalogador_category, catalogador_garment_type)
            if use_bank:
                self._catalogador_last_selection = bool(catalogador_path)
                return catalogador_path or ""
        initialdir = self.cfg.get("directorios", {}).get("imagenes")
        if not initialdir or not Path(initialdir).is_dir():
            from cambiador.configuracion import windows_pictures_directory
            initialdir = str(windows_pictures_directory())
        return filedialog.askopenfilename(initialdir=initialdir, **kwargs)

    def add_tattoos(self):
        path = self.choose_image_path(
            title="Elegir referencia de tatuaje",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            img = ImageOps.exif_transpose(Image.open(path))
            img.load()
            img = img.convert("RGB")
            crop = img if getattr(self, "_catalogador_last_selection", False) else HairCropDialog(self, img, "tatuaje", on_close=self.add_tattoos).result
            if crop is None:
                return
            img = crop
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir o recortar {Path(path).name}:\n{e}", parent=self)
            return
        self.tattoo_counter += 1
        self.tattoos.append({
            "filename": f"tatuaje_{self.tattoo_counter:02d}.jpg",
            "image": img,
            "location": "",
            "zone": "",
            "detail": "",
            "source": Path(path).name,
        })
        self.tattoo_index = len(self.tattoos) - 1
        self._show_tattoo()

    def on_tattoo_location_selected(self, _event=None):
        zone = self.tattoo_location_var.get()
        slot = self.slots["tatuajes"]
        options = TATTOO_DETAIL_OPTIONS.get(zone, ())
        self.tattoo_detail_var.set("Seleccionar lugar")
        slot.detail_combo.configure(values=options, state="readonly" if options else "disabled")
        if zone == "Otra ubicación":
            custom = simpledialog.askstring(
                "Ubicación del tatuaje", "Especifica la zona y el lugar:", parent=self
            )
            if custom and custom.strip():
                custom = custom.strip()
                self.tattoo_detail_var.set(custom)
                slot.detail_combo.configure(values=(custom,), state="readonly")
            else:
                self.tattoo_location_var.set("Seleccionar zona")
        self._save_tattoo_location()

    def on_tattoo_detail_selected(self, _event=None):
        self._save_tattoo_location()

    def _save_tattoo_location(self):
        if not self.tattoos:
            return
        zone = self.tattoo_location_var.get().strip()
        detail = self.tattoo_detail_var.get().strip()
        if zone in ("Seleccionar zona", "Otra ubicación"):
            zone = ""
        if detail == "Seleccionar lugar":
            detail = ""
        item = self.tattoos[self.tattoo_index]
        item["zone"] = zone
        item["detail"] = detail
        item["location"] = f"{zone} — {detail}".strip(" —") if zone and detail else (detail or zone)

    def select_tattoo_reference(self, _event=None):
        selection = self.slots["tatuajes"].reference_list.curselection()
        if selection:
            self.tattoo_index = selection[0]
            self._show_tattoo()

    def _show_tattoo(self):
        slot = self.slots["tatuajes"]
        slot.reference_list.delete(0, "end")
        for index, item in enumerate(self.tattoos, 1):
            zone = item.get("zone") or item.get("location") or "Sin ubicación"
            slot.reference_list.insert("end", f"{index}. {item.get('source', 'Tatuaje')} · {zone}")
        if not self.tattoos:
            self.tattoo_index = 0
            self.tattoo_location_var.set("Seleccionar zona")
            self.tattoo_detail_var.set("Seleccionar lugar")
            slot.detail_combo.configure(values=(), state="disabled")
            slot.set_image(None)
            slot.buttons[0].configure(state="disabled")
            slot.buttons[3].configure(state="disabled")
            return
        self.tattoo_index = max(0, min(self.tattoo_index, len(self.tattoos) - 1))
        slot.reference_list.selection_set(self.tattoo_index)
        slot.reference_list.activate(self.tattoo_index)
        item = self.tattoos[self.tattoo_index]
        slot.set_image(item["image"])
        zone = item.get("zone", "")
        detail = item.get("detail", "")
        old_location = item.get("location", "")
        if not zone and old_location:
            zone = old_location if old_location in TATTOO_DETAIL_OPTIONS else "Otra ubicación"
            detail = old_location if zone == "Otra ubicación" else ""
            item["zone"], item["detail"] = zone, detail
        self.tattoo_location_var.set(zone or "Seleccionar zona")
        options = TATTOO_DETAIL_OPTIONS.get(zone, ())
        if zone == "Otra ubicación" and detail:
            slot.detail_combo.configure(values=(detail,), state="readonly")
        else:
            slot.detail_combo.configure(values=options, state="readonly" if options else "disabled")
        self.tattoo_detail_var.set(detail or "Seleccionar lugar")
        item["location"] = f"{zone} — {detail}".strip(" —") if zone and detail else (detail or zone)
        slot.buttons[0].configure(state="normal" if slot.enabled else "disabled")
        slot.buttons[3].configure(state="normal" if slot.enabled else "disabled")

    def navigate_tattoo(self, step):
        # Compatibilidad con estados antiguos: ya no hay varias referencias.
        self._show_tattoo()

    def remove_tattoo(self):
        if self.tattoos:
            del self.tattoos[self.tattoo_index]
        self.tattoo_index = min(self.tattoo_index, max(0, len(self.tattoos) - 1))
        self._show_tattoo()

    def available_makeup_categories(self):
        selected = {item["category"] for item in self.makeup_references}
        # Facial completo es exclusivo y solo admite una referencia.
        if "Facial completo" in selected:
            return []
        # Si ya hay zonas individuales, no se puede volver a elegir
        # Facial completo ni repetir una categoría ya cubierta.
        return [
            category for category in MAKEUP_CATEGORIES
            if category not in selected
            and (not selected or category != "Facial completo")
        ]

    def _choose_makeup_category(self):
        available = self.available_makeup_categories()
        if not available:
            messagebox.showinfo("Maquillaje completo",
                "Ya hay una referencia de maquillaje facial completo. Quita esa referencia para añadir otras categorías.",
                parent=self)
            return None
        win = tk.Toplevel(self)
        win.title("Categoría de maquillaje")
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text="¿Qué tipo de maquillaje aparece en la fotografía?").grid(
            row=0, column=0, padx=16, pady=(14, 6), sticky="w")
        value = tk.StringVar(value=available[0])
        combo = ttk.Combobox(win, textvariable=value, values=available, state="readonly", width=27)
        combo.grid(row=1, column=0, padx=16, pady=4, sticky="ew")
        result = {"value": None}
        def finish():
            result["value"] = value.get()
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=2, column=0, padx=16, pady=(4, 14), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=win.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=finish).pack(side="right")
        win.bind("<Return>", lambda _e: finish())
        win.bind("<Escape>", lambda _e: win.destroy())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def _store_makeup_reference(self, category, image, path=None):
        if not category or image is None:
            return
        selected = {item["category"] for item in self.makeup_references}
        if category in selected:
            messagebox.showwarning(
                "Categoría ya utilizada",
                f"Ya has añadido una fotografía para «{category}». Elimina esa referencia si quieres sustituirla.",
                parent=self,
            )
            return
        if category == "Facial completo" and selected:
            messagebox.showwarning(
                "Referencias incompatibles",
                "Quita primero las referencias por zonas para utilizar maquillaje facial completo.",
                parent=self,
            )
            return
        if category != "Facial completo" and "Facial completo" in selected:
            messagebox.showwarning(
                "Referencias incompatibles",
                "Quita primero la referencia de maquillaje facial completo para utilizar zonas individuales.",
                parent=self,
            )
            return
        self.makeup_counter += 1
        self.makeup_references.append({
            "category": category,
            "filename": f"maquillaje_ref_{self.makeup_counter:03d}.jpg",
            "image": image.convert("RGB"),
            "path": str(path) if path else None,
        })
        self.slots["maquillaje"].refresh_references()
        self.status.configure(text=f"Referencia de maquillaje añadida: {category}")

    def add_makeup_reference(self, path=None):
        if path is not None:
            self._catalogador_last_selection = False
        category = self._choose_makeup_category()
        if not category:
            return
        if path is None:
            path = self.choose_image_path(
                title=f"Elegir referencia de maquillaje: {category}",
                catalogador_category=category,
                filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
                parent=self)
        if not path:
            return
        try:
            image = ImageOps.exif_transpose(Image.open(path))
            image.load()
            image = image.convert("RGB")
            crop = image if getattr(self, "_catalogador_last_selection", False) else HairCropDialog(self, image, f"maquillaje · {category}", on_close=self.add_makeup_reference).result
            if crop is not None:
                self._store_makeup_reference(category, crop, path)
        except Exception as exc:
            messagebox.showerror("No se pudo cargar el maquillaje", f"Detalle: {exc}", parent=self)

    def paste_makeup_reference(self):
        category = self._choose_makeup_category()
        if not category:
            return
        try:
            data = ImageGrab.grabclipboard()
        except Exception:
            data = None
        try:
            if isinstance(data, Image.Image):
                image, path = data.convert("RGB"), None
            elif isinstance(data, list) and data:
                path = data[0]
                image = ImageOps.exif_transpose(Image.open(path))
                image.load()
                image = image.convert("RGB")
            else:
                messagebox.showinfo("Portapapeles vacío",
                    "Copia primero una imagen o un archivo de imagen y vuelve a pulsar «Pegar».", parent=self)
                return
            crop = HairCropDialog(self, image, f"maquillaje · {category}", on_close=self.add_makeup_reference).result
            if crop is not None:
                self._store_makeup_reference(category, crop, path)
        except Exception as exc:
            messagebox.showerror("No se pudo pegar el maquillaje", f"Detalle: {exc}", parent=self)

    def remove_makeup_reference(self):
        slot = self.slots["maquillaje"]
        selection = slot.reference_list.curselection()
        if not selection:
            return
        del self.makeup_references[selection[0]]
        slot.refresh_references()
        self.status.configure(text="Referencia de maquillaje eliminada.")

    def _choose_accessory_type(self):
        win = tk.Toplevel(self)
        win.title("Añadir accesorio")
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text="¿Qué vas a subir?").grid(row=0, column=0, padx=12, pady=(12, 4), sticky="w")
        value = tk.StringVar(value="Pendientes")
        choices = [
            "Complementos de cabeza", "Complementos de pelo", "Gafas", "Pendientes",
            "Piercing", "Collares", "Pulseras", "Reloj", "Anillos",
            "Bolsos y riñoneras", "Guantes", "Calcetines", "Medias", "Tobilleras",
        ]
        existing = {item.get("kind") for item in getattr(self, "accessories", [])}
        if "Reloj" in existing:
            choices.remove("Reloj")
        # Evitar referencias incompatibles o duplicadas: al quitar la referencia,
        # la categoría vuelve a estar disponible automáticamente.
        if existing.intersection({"Complementos de cabeza", "Complementos de pelo"}):
            choices = [x for x in choices if x not in ("Complementos de cabeza", "Complementos de pelo")]
        for exclusive in ("Collares", "Bolsos y riñoneras", "Guantes"):
            if exclusive in existing and exclusive in choices:
                choices.remove(exclusive)
        if existing.intersection({"Calcetines", "Medias", "Tobilleras"}):
            choices = [x for x in choices if x not in ("Calcetines", "Medias", "Tobilleras")]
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


    def _choose_accessory_position(self, kind):
        if kind == "Reloj":
            title = "Posición del reloj"
            question = "¿En qué muñeca quieres colocar el reloj?"
            choices = ["Izquierda", "Derecha"]
        elif kind == "Anillos":
            title = "Posición de los anillos"
            question = "¿En qué mano quieres colocar los anillos?"
            choices = ["Izquierda", "Derecha"]
        elif kind == "Pulseras":
            title = "Posición de la pulsera"
            question = "¿En qué muñeca quieres colocar esta pulsera?"
            choices = ["Izquierda", "Derecha", "Ambas"]
        else:
            title = "Posición de la tobillera"
            question = "¿En qué tobillo quieres colocar esta tobillera?"
            choices = ["Izquierda", "Derecha", "Ambas"]

        win = tk.Toplevel(self)
        win.title(title)
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text=question).grid(row=0, column=0, padx=14, pady=(12, 5), sticky="w")
        value = tk.StringVar(value="")
        combo = ttk.Combobox(win, textvariable=value, values=choices, state="readonly", width=22)
        combo.grid(row=1, column=0, padx=14, pady=4, sticky="ew")
        result = {"value": None}

        def accept():
            if value.get() not in choices:
                messagebox.showwarning("Falta elegir la posición", "Selecciona izquierda, derecha o ambas antes de cargar la fotografía.", parent=win)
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

    def _choose_piercing_position(self):
        win = tk.Toplevel(self)
        win.title("Ubicación del piercing")
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text="¿En qué zona del cuerpo va el piercing?").grid(
            row=0, column=0, padx=14, pady=(12, 5), sticky="w")
        site = tk.StringVar(value="Nariz")
        side = tk.StringVar(value="Centro")
        ttk.Combobox(
            win, textvariable=site,
            values=["Nariz", "Ceja", "Labio", "Lengua", "Oreja", "Ombligo", "Otra zona"],
            state="readonly", width=22,
        ).grid(row=1, column=0, padx=14, pady=4, sticky="ew")
        ttk.Label(win, text="Lado o posición:").grid(
            row=2, column=0, padx=14, pady=(6, 2), sticky="w")
        ttk.Combobox(
            win, textvariable=side,
            values=["Izquierda", "Derecha", "Centro", "Ambos lados"],
            state="readonly", width=22,
        ).grid(row=3, column=0, padx=14, pady=4, sticky="ew")
        result = {"value": None}
        def accept():
            result["value"] = f"{site.get()} · {side.get().lower()}"
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=4, column=0, padx=14, pady=(5, 12), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=win.destroy).pack(side="right", padx=(0, 6))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _e: accept())
        win.bind("<Escape>", lambda _e: win.destroy())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def add_accessory(self):
        kind = self._choose_accessory_type()
        if not kind:
            return
        if kind == "Reloj" and any(item.get("kind") == "Reloj" for item in self.accessories):
            messagebox.showinfo("Reloj ya añadido", "Solo se permite un reloj por modelo. Quita el reloj actual si quieres sustituir su referencia.", parent=self)
            return
        label = kind
        location = ""
        if kind in ("Reloj", "Pulseras", "Tobilleras", "Anillos"):
            location = self._choose_accessory_position(kind)
            if not location:
                return
        if kind == "Piercing":
            location = self._choose_piercing_position()
            if not location:
                return
        path = self.choose_image_path(
            title=f"Elegir referencia: {kind}",
            catalogador_category=kind,
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            img = ImageOps.exif_transpose(Image.open(path))
            img.load()
            img = img.convert("RGB")
            crop = img if getattr(self, "_catalogador_last_selection", False) else HairCropDialog(self, img, f"accesorio: {kind}", on_close=self.add_accessory).result
            if crop is None:
                return
            img = crop
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir o recortar la imagen:\n{e}")
            return
        self._store_accessory_image(kind, location, img)

    def _store_accessory_image(self, kind, location, img):
        """Añade una referencia a la lista y actualiza la vista previa."""
        import re, unicodedata
        label = kind
        stem = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode("ascii").lower()
        stem = re.sub(r"[^a-z0-9]+", "_", stem).strip("_") or "accesorio"
        self.accessory_counter += 1
        filename = f"accesorio_{self.accessory_counter:02d}_{stem}.jpg"
        item = {"kind": kind, "label": label.strip(), "location": location.strip(), "filename": filename, "image": img}
        self.accessories.append(item)
        suffix = f" · {location.strip()}" if location else ""
        self.accessory_list.insert("end", f"{kind}: {label.strip()}{suffix}")
        self.accessory_list.selection_clear(0, "end")
        self.accessory_list.selection_set("end")
        self.accessory_list.activate("end")
        self._show_accessory_preview()
        self.update_photo_mode_ui()

    def paste_accessory(self):
        """Pega una imagen del portapapeles con el mismo flujo de categoría/ubicación."""
        kind = self._choose_accessory_type()
        if not kind:
            return
        location = ""
        if kind in ("Reloj", "Pulseras", "Tobilleras", "Anillos"):
            location = self._choose_accessory_position(kind)
            if not location:
                return
        elif kind == "Piercing":
            location = self._choose_piercing_position()
            if not location:
                return
        try:
            pasted = ImageGrab.grabclipboard()
            if isinstance(pasted, list):
                pasted = next((Image.open(path) for path in pasted if Path(path).is_file()), None)
            if not isinstance(pasted, Image.Image):
                messagebox.showinfo("Pegar accesorio", "Copia primero una imagen al portapapeles.", parent=self)
                return
            pasted.load()
            image = ImageOps.exif_transpose(pasted).convert("RGB")
            crop = HairCropDialog(self, image, f"accesorio: {kind}", on_close=self.add_accessory).result
            if crop is None:
                return
            self._store_accessory_image(kind, location, crop)
        except Exception as exc:
            messagebox.showerror("No se pudo pegar el accesorio", f"Detalle: {exc}", parent=self)

    def remove_accessory(self):
        selection = self.accessory_list.curselection()
        if selection:
            del self.accessories[selection[0]]
            self.accessory_list.delete(selection[0])
            if self.accessories:
                new_index = min(selection[0], len(self.accessories) - 1)
                self.accessory_list.selection_set(new_index)
                self.accessory_list.activate(new_index)
            self._show_accessory_preview()
            self.update_photo_mode_ui()

    def _show_accessory_preview(self):
        selection = self.accessory_list.curselection()
        if selection and selection[0] < len(self.accessories):
            self.accessory_preview.set_image(self.accessories[selection[0]]["image"])
        else:
            self.accessory_preview.set_image(None)

    def preview_accessory(self):
        selection = self.accessory_list.curselection()
        if not selection:
            return
        item = self.accessories[selection[0]]
        win = tk.Toplevel(self)
        win.title(f"Vista ampliada — {item['label']}")
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        window_width = min(1050, max(520, screen_width - 80))
        window_height = min(820, max(420, screen_height - 100))
        win.geometry(f"{window_width}x{window_height}")
        win.minsize(min(520, screen_width - 40), min(420, screen_height - 60))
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
        self._center_window(win, self)

    def _snapshot_before_clear(self):
        names = (
            "chest_var", "figure_var", "height_var", "build_var", "intensity_var",
            "hair_color_var", "hair_custom_var", "hair_fantasy_var", "bangs_var", "hairstyle_var",
            "hair_length_var", "hair_ref_preserve_color_var", "skin_tone_var", "skin_custom_var", "nail_length_var",
            "nail_shape_var", "nail_finish_var", "clothing_var", "garment_length_var",
            "sleeves_var", "upper_clothing_var", "lower_clothing_var", "bare_legs_var",
            "avoid_cleavage_var", "output_format_var", "prompt_style_var",
            "scene_use_pose_var", "scene_keep_people_var", "scene_keep_aesthetic_var",
            "base_import_people_var",
        )
        values = {name: getattr(self, name).get() for name in names}
        values["checks"] = {key: var.get() for key, var in self.check_vars.items()}
        values["extra"] = self.extra.get("1.0", "end")
        values["images"] = {key: slot.image for key, slot in self.slots.items() if key not in ("tatuajes", "maquillaje")}
        values["makeup_references"] = [dict(item) for item in self.makeup_references]
        self._save_tattoo_location()
        values["accessories"] = list(self.accessories)
        values["tattoos"] = [dict(item) for item in self.tattoos]
        values["tattoo_index"] = self.tattoo_index
        values["tattoo_counter"] = self.tattoo_counter
        values["skin_reference_image"] = self.skin_reference_image
        values["base_is_normal"] = self.base_is_normal
        values["base_description"] = self.base_description
        return values

    def undo_clear(self):
        if not self._undo_snapshot:
            messagebox.showinfo("Deshacer", "No hay ninguna limpieza reciente que se pueda deshacer.", parent=self)
            return
        state = self._undo_snapshot
        special = {"checks", "extra", "images", "makeup_references", "accessories", "tattoos", "tattoo_index",
                    "tattoo_counter", "skin_reference_image", "base_is_normal", "base_description"}
        for name, value in state.items():
            if name not in special:
                getattr(self, name).set(value)
        for key, value in state["checks"].items():
            self.check_vars[key].set(value)
        self.extra.delete("1.0", "end")
        self.extra.insert("1.0", state["extra"])
        for key, img in state["images"].items():
            self.slots[key].set_image(img)
        self.makeup_references[:] = [dict(item) for item in state.get("makeup_references", [])]
        self.slots["maquillaje"].refresh_references()
        self.accessories[:] = state["accessories"]
        self.accessory_list.delete(0, "end")
        for item in self.accessories:
            suffix = f' · {item["location"]}' if item.get("location") else ""
            self.accessory_list.insert("end", f'{item["kind"]}: {item["label"]}{suffix}')
        self.tattoos[:] = [dict(item) for item in state.get("tattoos", [])]
        self.tattoo_index = state.get("tattoo_index", 0)
        self.tattoo_counter = state.get("tattoo_counter", len(self.tattoos))
        self._show_tattoo()
        self.skin_reference_image = state["skin_reference_image"]
        self.skin_ref_label.configure(text="Referencia cargada" if self.skin_reference_image else "Sin foto")
        # Los estados deshechos nunca pueden reactivar modos de foto normal en Google.
        google_mono_only = os.environ.get("CAMBIADOR_GOOGLE_SOLO_MONO") == "1"
        self.base_is_normal = bool(state["base_is_normal"]) and not google_mono_only
        self.base_description = "" if google_mono_only else state["base_description"]
        self.update_photo_mode_ui()
        self.update_scene_controls()
        self.update_color_controls()
        self.update_bare_legs_option()
        self._undo_snapshot = None
        self.status.configure(text="Se ha recuperado el estado anterior a la última limpieza.")

    def _profile_values(self):
        names = (
            "chest_var", "figure_var", "height_var", "build_var", "intensity_var",
            "hair_color_var", "hair_custom_var", "hair_fantasy_var", "bangs_var", "hairstyle_var",
            "hair_length_var", "hair_ref_preserve_color_var", "skin_tone_var", "skin_custom_var", "nail_length_var",
            "nail_shape_var", "nail_finish_var", "clothing_var", "garment_length_var",
            "sleeves_var", "upper_clothing_var", "lower_clothing_var", "bare_legs_var",
            "avoid_cleavage_var", "output_format_var", "prompt_style_var",
            "scene_use_pose_var", "scene_keep_people_var", "scene_keep_aesthetic_var",
            "base_import_people_var",
            "background_text", "pose_text",
        )
        return {
            "variables": {name: getattr(self, name).get() for name in names},
            "checks": {key: var.get() for key, var in self.check_vars.items()},
            "extra": self.extra.get("1.0", "end").strip(),
        }
    def manage_profile(self):
        choice = messagebox.askyesnocancel(            "Perfiles de configuración",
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
                    # Ignorar los campos antiguos de fondo/pose de perfiles
                    # anteriores: ahora se escriben en Instrucciones adicionales.
                    if name in ("background_text", "pose_text"):
                        continue
                    if hasattr(self, name):
                        getattr(self, name).set(value)
                for key, value in data.get("checks", {}).items():
                    if key in self.check_vars:
                        self.check_vars[key].set(bool(value))
                self.extra.delete("1.0", "end")
                self.extra.insert("1.0", data.get("extra", ""))
                self.update_color_controls()
                self.update_scene_controls()
                self.save_scene_settings()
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
        clothes_from_parts = (self.slots["parte_arriba"].image is not None and
                               self.slots["parte_abajo"].image is not None)
        if self.slots["ropa"].image is None and not clothes_from_parts:
            missing.append("Ropa: no hay foto específica; se usarán las instrucciones y referencias disponibles.")
        if self.slots["pose"].image is None:
            missing.append("Pose: no hay foto de referencia; puedes indicar matices en Instrucciones adicionales.")
        if self.slots["fondo"].image is None:
            missing.append("Fondo: no hay foto de referencia; puedes indicar matices en Instrucciones adicionales.")
        win = tk.Toplevel(self)
        win.title("Vista previa del mensaje completo")
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        window_width = min(1000, max(650, screen_width - 80))
        window_height = min(760, max(480, screen_height - 100))
        win.geometry(f"{window_width}x{window_height}")
        win.minsize(min(650, screen_width - 40), min(480, screen_height - 60))
        win.transient(self)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(1, weight=1)
        selected = [label for key, label in CHECK_OPTIONS if self.check_vars[key].get()]
        if self.chest_var.get() != CHEST_OPTIONS[0]: selected.append(f"Pecho: {self.chest_var.get()}")
        if self.figure_var.get() != FIGURE_OPTIONS[0]: selected.append(f"Figura: {self.figure_var.get()}")
        if self.height_var.get() != HEIGHT_OPTIONS[0]: selected.append(f"Altura: {self.height_var.get()}")
        if self.build_var.get() != BUILD_OPTIONS[0]: selected.append(f"Complexión: {self.build_var.get()}")
        summary = f"Mensaje: {len(prompt):,} caracteres · Referencias adicionales: {len(refs)} · Fotos cargadas: {sum(1 for key, slot in self.slots.items() if key not in ('maquillaje', 'tatuajes') and slot.image is not None) + len(self.makeup_references) + len(self.accessories) + len(self.tattoos) + (1 if self.skin_reference_image is not None else 0)}"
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
        self._center_window(win, self)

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

    def open_image_style_dialog(self):
        """Selector independiente de estilo visual para la generación."""
        win = tk.Toplevel(self)
        win.title("Estilo de imagen")
        win.transient(self)
        win.resizable(False, False)
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Elige el estilo visual de la próxima generación:",
                  font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 10))
        choices = ("Fotorealista", "Anime", "Funko", "Pixar", "Pixel Art", "LEGO", "GTA")
        selected = tk.StringVar(value=self.image_style_var.get() if self.image_style_var.get() in choices else "Fotorealista")
        for choice in choices:
            ttk.Radiobutton(frame, text=choice, value=choice, variable=selected).pack(anchor="w", pady=2)
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(14, 0))
        def accept():
            self.image_style_var.set(selected.get())
            self.cfg["estilo_imagen"] = selected.get()
            save_config(self.cfg)
            self.status.configure(text=f"Estilo de imagen seleccionado: {selected.get()}")
            win.destroy()
        ttk.Button(buttons, text="Cancelar", command=win.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Aceptar", command=accept).pack(side="right")
        self._center_window(win, self)
        win.grab_set()
        win.bind("<Escape>", lambda _event: win.destroy())

    def open_initial_settings(self):
        """Ventana unificada de modificadores y carpetas de trabajo."""
        win = tk.Toplevel(self)
        win.title("Ajustes")
        win.geometry("1040x740")
        win.resizable(False, False)
        win.transient(self)

        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(
            frame,
            text="Modificadores iniciales",
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w", pady=(0, 5))
        ttk.Label(
            frame,
            text="Los 12 modificadores solo se guardan al pulsar «Guardar ajustes» y son los únicos que se conservan al empezar un diseño nuevo.",
            wraplength=930,
        ).pack(anchor="w", pady=(0, 8))

        options_frame = ttk.LabelFrame(frame, text="Modificadores", padding=10)
        options_frame.pack(fill="x", pady=(0, 12))
        options_frame.columnconfigure((0, 1), weight=1, uniform="modifiercols")
        saved_defaults = self.cfg.get("ajustes_iniciales", {})
        variables = {}
        for i, (key, label_text) in enumerate(CHECK_OPTIONS):
            var = tk.BooleanVar(value=bool(saved_defaults.get(key, CHECK_DEFAULTS.get(key, False))))
            variables[key] = var
            ttk.Checkbutton(options_frame, text=label_text, variable=var).grid(
                row=i // 2, column=i % 2, sticky="w", padx=5, pady=3
            )
        original_values = {key: bool(var.get()) for key, var in variables.items()}

        mono_type_var = tk.StringVar(value=self.cfg.get("vestido_tipo_mono", "Largo"))
        mono_color_var = tk.StringVar(value=self.cfg.get("vestido_color_chroma", "Verde chroma"))
        original_mono_values = {
            "vestido_tipo_mono": mono_type_var.get(),
            "vestido_color_chroma": mono_color_var.get(),
        }
        mono_defaults_frame = ttk.LabelFrame(frame, text="Mono chroma predeterminado", padding=10)
        mono_defaults_frame.pack(fill="x", pady=(0, 12))
        mono_defaults_frame.columnconfigure(1, weight=1)
        ttk.Label(mono_defaults_frame, text="Tipo de mono predeterminado:").grid(
            row=0, column=0, sticky="w", padx=5, pady=3
        )
        ttk.Combobox(
            mono_defaults_frame, textvariable=mono_type_var,
            values=("Corto", "Largo"), state="readonly", width=22,
        ).grid(row=0, column=1, sticky="w", padx=5, pady=3)
        ttk.Label(mono_defaults_frame, text="Color de mono predeterminado:").grid(
            row=1, column=0, sticky="w", padx=5, pady=3
        )
        ttk.Combobox(
            mono_defaults_frame, textvariable=mono_color_var,
            values=("Verde chroma", "Blanco neutro", "Azul croma", "Rosa / magenta"),
            state="readonly", width=22,
        ).grid(row=1, column=1, sticky="w", padx=5, pady=3)

        folders_frame = ttk.LabelFrame(frame, text="Carpetas", padding=10)
        folders_frame.pack(fill="x")
        folders_frame.columnconfigure(1, weight=1)
        path_labels = {}

        def folder_values():
            dirs = self.cfg.get("directorios", {})
            from cambiador.configuracion import windows_pictures_directory
            return {
                "Modelos y Prompts": str(dirs.get("modelos_prompts") or app_folder() / "Modelos_Prompts"),
                "Imágenes": str(dirs.get("imagenes") or windows_pictures_directory()),
                "Diseños": str(dirs.get("disenos") or app_folder() / "Diseños"),
            }

        def refresh_paths():
            for name, value in folder_values().items():
                path_labels[name].configure(text=value)

        folder_actions = {
            "Imágenes": self.change_image_directory,
            "Diseños": self.change_design_directory,
        }
        for row, name in enumerate(("Modelos y Prompts", "Imágenes", "Diseños")):
            ttk.Label(folders_frame, text=f"{name}:").grid(
                row=row, column=0, sticky="nw", padx=(4, 10), pady=5
            )
            path_label = ttk.Label(
                folders_frame, text=folder_values()[name],
                wraplength=650, justify="left",
            )
            path_label.grid(row=row, column=1, sticky="ew", padx=4, pady=5)
            path_labels[name] = path_label
            if name in folder_actions:
                ttk.Button(
                    folders_frame, text="Cambiar",
                    command=lambda action=folder_actions[name]: (action(win), refresh_paths()),
                ).grid(row=row, column=2, sticky="e", padx=(8, 3), pady=3)
            if name == "Modelos y Prompts":
                ttk.Button(
                    folders_frame, text="Limpieza",
                    command=lambda: self.cleanup_prompts(win),
                ).grid(row=row, column=3, sticky="e", padx=(3, 4), pady=3)

        # En Google, la carpeta de resultados se muestra junto a las demás
        # rutas para que quede visible y sea fácil de localizar en Ajustes.
        google_output_var = tk.StringVar(
            value=str(self.cfg.get("google_resultados_dir", "") or "")
        )
        ttk.Label(folders_frame, text="Resultados Google:").grid(
            row=3, column=0, sticky="nw", padx=(4, 10), pady=5
        )
        google_output_entry = ttk.Entry(folders_frame, textvariable=google_output_var)
        google_output_entry.grid(row=3, column=1, sticky="ew", padx=4, pady=5)

        def choose_google_output_folder():
            selected = filedialog.askdirectory(
                parent=win,
                title="Elige dónde guardar los resultados de Google",
                initialdir=(
                    google_output_var.get()
                    or self.cfg.get("directorios", {}).get("imagenes")
                    or str(Path.home())
                ),
                mustexist=True,
            )
            if selected:
                google_output_var.set(selected)

        ttk.Button(
            folders_frame, text="Elegir",
            command=choose_google_output_folder,
        ).grid(row=3, column=2, sticky="e", padx=(8, 3), pady=3)
        ttk.Label(
            frame,
            text="Modelos y Prompts es una carpeta fija. Imágenes, Diseños y Resultados Google mantienen sus opciones.",
            wraplength=930,
        ).pack(anchor="w", pady=(10, 4))

        google_frame = ttk.LabelFrame(frame, text="Generación directa con Google", padding=10)
        google_frame.pack(fill="x", pady=(10, 0))
        google_frame.columnconfigure(1, weight=1)
        ttk.Label(
            google_frame,
            text="Clave API de Google:",
        ).grid(row=0, column=0, sticky="w", padx=(3, 10), pady=4)
        try:
            from cambiador.google_secret import get_google_api_key
            stored_google_key = get_google_api_key()
            google_key_status_text = "Clave configurada en el almacén seguro de Windows." if stored_google_key else "No hay ninguna clave configurada."
        except Exception as exc:
            stored_google_key = ""
            google_key_status_text = f"Almacén seguro no disponible: {exc}"
        google_key_var = tk.StringVar(value=stored_google_key)
        google_key_entry = ttk.Entry(google_frame, textvariable=google_key_var, show="•")
        google_key_entry.grid(row=0, column=1, sticky="ew", padx=3, pady=4)
        show_google_key_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            google_frame,
            text="Mostrar",
            variable=show_google_key_var,
            command=lambda: google_key_entry.configure(show="" if show_google_key_var.get() else "•"),
        ).grid(row=0, column=2, sticky="w", padx=5, pady=4)
        google_key_status = ttk.Label(google_frame, text=google_key_status_text)
        google_key_status.grid(row=1, column=0, columnspan=3, sticky="w", padx=3, pady=(2, 5))

        def save_google_key_from_settings():
            try:
                from cambiador.google_secret import save_google_api_key
                save_google_api_key(google_key_var.get())
                google_key_status.configure(text="Clave guardada de forma segura en las credenciales de Windows.")
                self.status.configure(text="Clave de Google guardada de forma segura.")
            except Exception as exc:
                messagebox.showerror("No se pudo guardar la clave", str(exc), parent=win)

        def delete_google_key_from_settings():
            if not messagebox.askyesno("Eliminar clave", "¿Quieres eliminar la clave de Google guardada en Windows?", parent=win):
                return
            try:
                from cambiador.google_secret import delete_google_api_key
                delete_google_api_key()
                google_key_var.set("")
                google_key_status.configure(text="Clave eliminada del almacén seguro de Windows.")
                self.status.configure(text="Clave de Google eliminada.")
            except Exception as exc:
                messagebox.showerror("No se pudo eliminar la clave", str(exc), parent=win)

        google_key_buttons = ttk.Frame(google_frame)
        google_key_buttons.grid(row=0, column=3, rowspan=2, sticky="e", padx=(8, 3))
        ttk.Button(google_key_buttons, text="Guardar clave", command=save_google_key_from_settings).pack(side="left", padx=(0, 5))
        ttk.Button(google_key_buttons, text="Eliminar", command=delete_google_key_from_settings).pack(side="left")
        ttk.Label(
            google_frame,
            text="La clave no se guarda en la configuración ni se incluye en el ZIP; se almacena en el Administrador de credenciales de Windows.",
            wraplength=850,
        ).grid(row=2, column=0, columnspan=4, sticky="w", padx=3, pady=(4, 0))

        original_google_output = google_output_var.get().strip()

        buttons = ttk.Frame(frame)
        buttons.pack(anchor="e", pady=(10, 0))

        def save_initial_settings(close_window=True):
            nonlocal original_google_output
            # Guardado explícito y transaccional: no cambia la configuración
            # activa hasta que el archivo se haya escrito correctamente.
            candidate = dict(self.cfg)
            candidate["ajustes_iniciales"] = {
                key: bool(var.get()) for key, var in variables.items()
            }
            candidate["vestido_tipo_mono"] = mono_type_var.get()
            candidate["vestido_color_chroma"] = mono_color_var.get()
            candidate["google_resultados_dir"] = google_output_var.get().strip()
            if not save_config(candidate):
                messagebox.showerror(
                    "No se pudieron guardar los ajustes",
                    "Comprueba los permisos de escritura e inténtalo de nuevo.",
                    parent=win,
                )
                return False
            self.cfg["ajustes_iniciales"] = dict(candidate["ajustes_iniciales"])
            self.cfg["vestido_tipo_mono"] = candidate["vestido_tipo_mono"]
            self.cfg["vestido_color_chroma"] = candidate["vestido_color_chroma"]
            self.cfg["google_resultados_dir"] = candidate["google_resultados_dir"]
            original_google_output = candidate["google_resultados_dir"]
            original_values.update(candidate["ajustes_iniciales"])
            original_mono_values.update({
                "vestido_tipo_mono": candidate["vestido_tipo_mono"],
                "vestido_color_chroma": candidate["vestido_color_chroma"],
            })
            self.status.configure(text="Ajustes guardados.")
            if close_window:
                win.destroy()
            return True

        def close_settings():
            current_values = {key: bool(var.get()) for key, var in variables.items()}
            current_mono_values = {
                "vestido_tipo_mono": mono_type_var.get(),
                "vestido_color_chroma": mono_color_var.get(),
            }
            if (
                current_values != original_values
                or current_mono_values != original_mono_values
                or google_output_var.get().strip() != original_google_output
            ):
                choice = messagebox.askyesnocancel(
                    "Cambios sin guardar",
                    "Hay cambios sin guardar. ¿Quieres guardar los cambios antes de cerrar?",
                    parent=win,
                )
                if choice is None:
                    return
                if choice:
                    if not save_initial_settings(close_window=False):
                        return
            win.destroy()

        ttk.Button(buttons, text="Cerrar", command=close_settings).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Guardar ajustes", command=save_initial_settings).pack(side="left")
        self._center_window(win, self)
        win.grab_set()
        win.protocol("WM_DELETE_WINDOW", close_settings)
        win.bind("<Escape>", lambda _event: close_settings())

    def clear_all(self):
        """Comienza un diseño nuevo, tras confirmar la operación."""
        if not messagebox.askyesno(
            "Nuevo diseño",
            "¿Seguro que quieres empezar un diseño nuevo?\n\nSe borrará el trabajo actual.",
            parent=self,
            default="no",
        ):
            return
        # Leer el JSON en este momento para respetar los ajustes iniciales
        # que el usuario haya editado manualmente desde el último inicio.
        try:
            self.cfg = load_config()
        except Exception as exc:
            messagebox.showerror(
                "No se pudieron leer los ajustes iniciales",
                "No se ha iniciado el diseño nuevo para evitar perder la configuración.\n\n"
                f"Detalle: {exc}",
                parent=self,
            )
            return
        saved_initial_settings = dict(self.cfg.get("ajustes_iniciales", {}))
        self._undo_snapshot = self._snapshot_before_clear()
        # Vaciar todas las fotografías, incluso si algún hueco estaba desactivado.
        for slot in self.slots.values():
            slot.set_enabled(True)
            slot.set_image(None)

        # Restablecer el tipo de foto base y el tipo de ropa.
        self.base_is_normal = False
        self.base_description = ""
        self.clothing_var.set("Otros")
        self.upper_clothing_var.set(UPPER_CLOTHING_TYPES[0])
        self.lower_clothing_var.set(LOWER_CLOTHING_TYPES[0])
        self.bare_legs_var.set(False)
        self.crop_mode_var.set(False)
        self.nail_skin_source_var.set("Foto base")
        self.save_nail_skin_source_setting()
        self.scene_use_pose_var.set(False)
        self.scene_keep_people_var.set(False)
        self.scene_keep_aesthetic_var.set(False)
        self.base_import_people_var.set(False)
        self.update_scene_controls()

        # Cuerpo.
        self.chest_var.set(CHEST_OPTIONS[0])
        self.figure_var.set(FIGURE_OPTIONS[0])
        self.height_var.set(HEIGHT_OPTIONS[0])
        self.build_var.set(BUILD_OPTIONS[0])
        self.intensity_var.set(BODY_ADJUSTMENT_DEFAULTS["intensidad"])
        # Los modificadores temporales vuelven a los 12 valores guardados
        # explícitamente (no a los cambios sin guardar que hubiera en pantalla).
        for key, var in self.check_vars.items():
            var.set(bool(saved_initial_settings.get(key, CHECK_DEFAULTS.get(key, False))))

        # Pelo.
        self.hair_color_var.set(AUTO)
        self.hair_ref_preserve_color_var.set(True)
        self.save_hair_reference_setting()
        self.hair_custom_var.set("")
        self.hair_fantasy_var.set("Seleccionar tono")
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
        self.keep_hand_nails_var.set(False)
        self.keep_foot_nails_var.set(False)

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
        self.accessory_preview.set_image(None)
        self.tattoos.clear()
        self.makeup_references.clear()
        self.slots["maquillaje"].refresh_references()
        self.tattoo_index = 0
        self.tattoo_counter = 0
        self._show_tattoo()

        # Formato y estilo del mensaje.
        self.output_format_var.set(OUTPUT_FORMATS[0])
        self.prompt_style_var.set("Único")

        # Restablecer los ajustes de trabajo guardados y restaurar explícitamente
        # los 12 modificadores permanentes, tal como estaban marcados.
        self.cfg["ajustes"] = {}
        self.cfg["ajustes_iniciales"] = saved_initial_settings
        save_config(self.cfg)

        self.update_photo_mode_ui()
        self.update_color_controls()
        self.active_slot = None
        self.save_scene_settings()
        self.status.configure(text="Diseño nuevo iniciado.")

    def save_scene_settings(self):
        """Guarda inmediatamente las opciones de integración de escena."""
        ajustes = self.cfg.setdefault("ajustes", {})
        ajustes["usar_pose_referencia"] = bool(self.scene_use_pose_var.get())
        ajustes["conservar_personas_fondo"] = bool(self.scene_keep_people_var.get())
        ajustes["conservar_detalles_fondo"] = bool(self.scene_keep_aesthetic_var.get())
        ajustes["importar_personas_foto_base"] = bool(self.base_import_people_var.get())
        save_config(self.cfg)

    def update_hair_compatibility_notice(self):
        """Muestra el aviso solo si se ha elegido flequillo, peinado o longitud."""
        variables = (
            getattr(self, "bangs_var", None),
            getattr(self, "hairstyle_var", None),
            getattr(self, "hair_length_var", None),
        )
        selected = any(
            variable is not None and variable.get() not in ("", AUTO)
            for variable in variables
        )
        notice = getattr(self, "hair_compatibility_notice", None)
        if notice is not None:
            if selected:
                notice.grid()
            else:
                notice.grid_remove()

    def update_scene_controls(self):
        """Activa cada opción solo cuando existe su referencia."""
        slots = getattr(self, "slots", {})
        has_background = bool(slots.get("fondo") and slots["fondo"].image is not None)
        has_pose = bool(slots.get("pose") and slots["pose"].image is not None)
        has_base = bool(slots.get("base") and slots["base"].image is not None)
        base_people_widget = getattr(self, "base_import_people_check", None)
        if base_people_widget is not None:
            base_people_enabled = has_base and not (self.base_is_normal and self.base_description.lower() == "solo uñas")
            base_people_widget.configure(state="normal" if base_people_enabled else "disabled")
        for widget in (getattr(self, "scene_people_check", None), getattr(self, "scene_aesthetic_check", None)):
            if widget is not None:
                widget.configure(state="normal" if has_background else "disabled")
        widget = getattr(self, "scene_pose_check", None)
        if widget is not None:
            widget.configure(state="normal" if has_pose else "disabled")

    def update_reduction_checkbox(self):
        """Activa la reducción solo cuando la prenda inferior es falda o shorts."""
        if (
            not hasattr(self, "reduction_check")
            or self.reduction_check is None
            or not hasattr(self, "lower_clothing_var")
        ):
            return
        eligible = self.lower_clothing_var.get() in ("Falda", "Shorts", "Pantalón corto")
        self.reduction_check.configure(state="normal" if eligible else "disabled")
        if not eligible and self.check_vars["reducir_falda_shorts"].get():
            self.check_vars["reducir_falda_shorts"].set(False)

    def save_nail_skin_source_setting(self):
        """Guarda la fuente elegida para el tono de piel del Modo Solo uñas."""
        self.cfg.setdefault("ajustes", {})["tono_piel_modo_unas"] = self.nail_skin_source_var.get()
        save_config(self.cfg)

    def save_nail_preservation_settings(self):
        """Persiste las opciones auxiliares y actualiza la disponibilidad de referencias."""
        ajustes = self.cfg.setdefault("ajustes", {})
        ajustes["no_modificar_unas_manos"] = bool(self.keep_hand_nails_var.get())
        ajustes["no_modificar_unas_pies"] = bool(self.keep_foot_nails_var.get())
        save_config(self.cfg)
        self.update_photo_mode_ui()

    def save_hair_reference_setting(self):
        """Guarda la preferencia de conservar el color de cabello de BASE."""
        self.cfg.setdefault("ajustes", {})["respetar_color_pelo_base"] = bool(
            self.hair_ref_preserve_color_var.get()
        )
        save_config(self.cfg)

    def save_crop_mode_setting(self):
        """Guarda el modificador crop sin alterar el resto de ajustes."""
        self.cfg.setdefault("ajustes", {})["modo_crop"] = bool(self.crop_mode_var.get())
        save_config(self.cfg)

    def update_crop_mode_ui(self):
        """Muestra el modo crop solo para camiseta, top o sudadera."""
        if not hasattr(self, "crop_mode_check") or self.upper_clothing_var is None:
            return
        mode = self.base_description.lower() if self.base_is_normal else "chroma"
        upper_slot = getattr(self, "slots", {}).get("parte_arriba")
        eligible = (
            mode != "solo uñas"
            and self.upper_clothing_var.get() in ("Camiseta", "Top", "Sudadera")
            and upper_slot is not None
            and upper_slot.image is not None
        )
        if eligible:
            self.crop_mode_check.grid()
            self.crop_mode_check.configure(state="normal")
        else:
            self.crop_mode_check.grid_remove()
            if self.crop_mode_var.get():
                self.crop_mode_var.set(False)
                self.save_crop_mode_setting()

    def update_bare_legs_option(self):
        """Muestra piernas descubiertas para Body o traje de baño en Ropa general."""
        if not hasattr(self, "bare_legs_choice_frame"):
            return
        mode = self.base_description.lower() if self.base_is_normal else "chroma"
        full_mode = mode in ("chroma", "con ropa")
        eligible_general_garment = (self.clothing_var.get() in ("Body", "Traje de baño")
                                    and self.slots["ropa"].image is not None)
        if full_mode and eligible_general_garment:
            self.bare_legs_choice_frame.grid()
        else:
            self.bare_legs_choice_frame.grid_remove()
            if self.bare_legs_var.get():
                self.bare_legs_var.set(False)
                self.save_bare_legs_setting()
        self.update_clothing_slot_states()

    def update_clothing_slot_states(self):
        """Hace excluyentes Ropa general y las referencias separadas de arriba/abajo."""
        mode = self.base_description.lower() if self.base_is_normal else "chroma"
        if mode not in ("chroma", "con ropa"):
            for key in ("ropa", "parte_arriba", "parte_abajo"):
                self.slots[key].set_enabled(False)
            return
        general_has = self.slots["ropa"].image is not None
        upper_has = self.slots["parte_arriba"].image is not None
        lower_has = self.slots["parte_abajo"].image is not None
        self.slots["ropa"].set_enabled(not (upper_has or lower_has))
        self.slots["parte_arriba"].set_enabled(not general_has)
        self.slots["parte_abajo"].set_enabled(not general_has)

    def on_bare_legs_toggle(self):
        """Alterna entre usar foto inferior y dejar las piernas al descubierto."""
        self.save_bare_legs_setting()
        self.update_bare_legs_option()

    def save_bare_legs_setting(self):
        """Guarda la preferencia sin borrar el resto de ajustes."""
        self.cfg.setdefault("ajustes", {})["piernas_al_descubierto"] = bool(self.bare_legs_var.get())
        save_config(self.cfg)

    def update_modifier_descriptions(self, _event=None):
        """Muestra solo la descripción española y la centra en el espacio de cada modificador."""
        pairs = (
            (getattr(self, "skin_tone_description_label", None), self.skin_tone_var.get(), SKIN_TONE_DESCRIPTIONS),
            (getattr(self, "intensity_description_label", None), self.intensity_var.get(), INTENSITY_DESCRIPTIONS),
            (getattr(self, "nail_length_description_label", None), self.nail_length_var.get(), NAIL_LENGTH_DESCRIPTIONS),
            (getattr(self, "nail_shape_description_label", None), self.nail_shape_var.get(), NAIL_SHAPE_DESCRIPTIONS),
            (getattr(self, "nail_finish_description_label", None), self.nail_finish_var.get(), NAIL_FINISH_DESCRIPTIONS),
        )
        for label, value, descriptions in pairs:
            if label is not None:
                label.configure(
                    text=descriptions.get(value, ""),
                    justify="center",
                    anchor="center",
                )

    def on_skin_tone_selected(self, _event=None):
        """Compatibilidad con llamadas antiguas; los tonos ya no usan foto personalizada."""
        self.update_modifier_descriptions()
        self.update_color_controls()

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


    def _begin_generation_wait(self):
        """Muestra el GIF y el mensaje mientras se preparan las referencias y ventanas."""
        import time
        current = getattr(self, "_generation_wait_window", None)
        if current is not None:
            try:
                if current.winfo_exists():
                    current.destroy()
            except tk.TclError:
                pass
        win = tk.Toplevel(self)
        self._generation_wait_window = win
        self._generation_wait_started = time.monotonic()
        win.title("Cambiador")
        win.resizable(False, False)
        win.transient(self)
        frame = ttk.Frame(win, padding=18)
        frame.pack(fill="both", expand=True)
        image_label = ttk.Label(frame)
        image_label.pack(pady=(0, 10))
        ttk.Label(
            frame,
            text="Cambiador está preparando la generación. Enseguida tendrás el resultado listo…",
            wraplength=420, justify="center",
            font=("Segoe UI", 10, "bold"),
        ).pack(fill="x")
        self._generation_wait_frames = []
        try:
            from PIL import ImageSequence
            gif_path = Path(getattr(sys, "_MEIPASS", app_folder())) / "assets" / "vickia_cambiador_loading.gif"
            if gif_path.is_file():
                with Image.open(gif_path) as source:
                    for frame_image in ImageSequence.Iterator(source):
                        self._generation_wait_frames.append(
                            ImageTk.PhotoImage(frame_image.convert("RGBA").copy())
                        )
        except Exception:
            self._generation_wait_frames = []
        if self._generation_wait_frames:
            state = {"index": 0}
            def animate():
                if not win.winfo_exists():
                    return
                index = state["index"] % len(self._generation_wait_frames)
                image_label.configure(image=self._generation_wait_frames[index])
                state["index"] += 1
                win.after(180, animate)
            animate()
        self._center_window(win, self)
        win.lift()
        win.update_idletasks()
        self.update()
        # Cierre de seguridad si alguna validación interrumpe el flujo antes de crear la ventana final.
        win.after(60000, self._close_generation_wait)

    def _close_generation_wait(self, force=False):
        """Cierra la espera al estar lista la siguiente ventana."""
        import time
        win = getattr(self, "_generation_wait_window", None)
        if win is None:
            return
        try:
            if not win.winfo_exists():
                self._generation_wait_window = None
                return
        except tk.TclError:
            self._generation_wait_window = None
            return
        elapsed = time.monotonic() - getattr(self, "_generation_wait_started", time.monotonic())
        remaining = 5.0 - elapsed
        if not force and remaining > 0:
            win.after(max(50, int(remaining * 1000)), self._close_generation_wait)
            return
        try:
            win.destroy()
        except tk.TclError:
            pass
        self._generation_wait_window = None
        self._generation_wait_frames = []

    def copy_instructions(self):
        """Prepara el diseño y envía la generación directamente a Google."""
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero una fotografía BASE con mono chroma.", parent=self)
            getattr(self, "_close_generation_wait", lambda: None)()
            return
        if os.environ.get("CAMBIADOR_GOOGLE_SOLO_MONO") == "1" and self.base_is_normal:
            messagebox.showwarning(
                "Esta versión Google utiliza solo mono chroma",
                "La versión Google funciona exclusivamente con una fotografía BASE de mono chroma. "
                "No incluye los modos Con ropa, Solo uñas ni los escenarios de VickIA.",
                parent=self,
            )
            getattr(self, "_close_generation_wait", lambda: None)()
            return
        try:
            from cambiador.google_secret import get_google_api_key
            self._google_api_key = get_google_api_key()
        except Exception as exc:
            messagebox.showerror(
                "Clave de Google no disponible",
                f"No se puede acceder al almacén seguro de Windows.\n\nDetalle: {exc}",
                parent=self,
            )
            return
        if not self._google_api_key:
            messagebox.showwarning(
                "Configura tu clave de Google",
                "Antes de generar, abre Ajustes e introduce tu clave API de Google. "
                "Se guardará de forma segura en las credenciales de Windows.",
                parent=self,
            )
            return
        getattr(self, "_begin_generation_wait", lambda: None)()
        style_var = getattr(self, "image_style_var", None)
        if style_var is not None and style_var.get() == "Funko":
            name = simpledialog.askstring(
                "Figura Funko", "¿Qué nombre quieres en la franja inferior frontal?",
                initialvalue=self.funko_name, parent=self,
            )
            if name is None:
                getattr(self, "_close_generation_wait", lambda: None)()
                return
            series = simpledialog.askstring(
                "Figura Funko", "¿Qué nombre quieres para la serie de la caja?",
                initialvalue=self.funko_series or "Cambiador de Vic", parent=self,
            )
            if series is None:
                getattr(self, "_close_generation_wait", lambda: None)()
                return

            edition_options = (
                "Normal", "Chase", "Glow in the Dark", "Flocked", "Metallic",
                "Diamond Collection", "Special Edition", "Limited Edition Numbered",
                "Funko Pop! Moments",
            )
            edition_descriptions = {
                "Normal": "Figura estándar, sin acabado ni pegatina especial.",
                "Chase": "Pegatina Chase clásica; aspecto de edición Chase.",
                "Glow in the Dark": "Acabado fosforescente que brilla en la oscuridad.",
                "Flocked": "Textura aterciopelada y suave en las superficies indicadas.",
                "Metallic": "Acabado metálico reflectante en la figura.",
                "Diamond Collection": "Brillo tipo purpurina fina en los elementos indicados.",
                "Special Edition": "Pegatina especial de edición exclusiva.",
                "Limited Edition Numbered": "Pegatina numerada; se indicará el número total de unidades.",
                "Funko Pop! Moments": "Diorama panorámico: la figura sustituye a la persona de la foto de fondo.",
            }
            edition_win = tk.Toplevel(self)
            edition_win.title("Edición de la figura Funko")
            edition_win.transient(self)
            edition_win.resizable(False, False)
            ttk.Label(
                edition_win, text="Selecciona una sola edición:",
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor="w", padx=16, pady=(14, 8))
            edition_var = tk.StringVar(
                value=self.funko_edition if self.funko_edition in edition_options else "Normal"
            )
            options_frame = ttk.Frame(edition_win)
            options_frame.pack(fill="both", expand=True, padx=16, pady=2)
            options_frame.columnconfigure(1, weight=1)
            for row, edition in enumerate(edition_options):
                ttk.Radiobutton(
                    options_frame, text=edition, variable=edition_var, value=edition,
                ).grid(row=row, column=0, sticky="nw", padx=(0, 12), pady=5)
                ttk.Label(
                    options_frame, text=edition_descriptions[edition],
                    wraplength=350, justify="left",
                ).grid(row=row, column=1, sticky="w", pady=5)
            edition_result = {"value": None}
            edition_buttons = ttk.Frame(edition_win)
            edition_buttons.pack(fill="x", padx=16, pady=(10, 14))
            def accept_edition():
                edition_result["value"] = edition_var.get()
                edition_win.destroy()
            ttk.Button(edition_buttons, text="Cancelar", command=edition_win.destroy).pack(side="right", padx=(6, 0))
            ttk.Button(edition_buttons, text="Aceptar", command=accept_edition).pack(side="right")
            edition_win.geometry("640x520")
            self._center_window(edition_win, self)
            edition_win.grab_set()
            self.wait_window(edition_win)
            if edition_result["value"] is None:
                getattr(self, "_close_generation_wait", lambda: None)()
                return

            self.funko_edition = edition_result["value"]
            self.funko_chase = self.funko_edition == "Chase"
            if self.funko_edition == "Funko Pop! Moments":
                if self.slots["fondo"].image is None:
                    messagebox.showwarning(
                        "Falta la fotografía de fondo",
                        "Para Funko Pop! Moments, carga primero una fotografía en la ranura «Fondo».",
                        parent=self,
                    )
                    getattr(self, "_close_generation_wait", lambda: None)()
                    return
                collection_number = simpledialog.askstring(
                    "Funko Pop! Moments",
                    "Número de colección (dos cifras):",
                    initialvalue=str(self.funko_number or ""),
                    parent=self,
                )
                if collection_number is None:
                    getattr(self, "_close_generation_wait", lambda: None)()
                    return
                collection_number = collection_number.strip()
                if collection_number and not re.fullmatch(r"\d{2}", collection_number):
                    messagebox.showwarning(
                        "Número no válido",
                        "El número de colección debe tener exactamente dos cifras (00–99).",
                        parent=self,
                    )
                    getattr(self, "_close_generation_wait", lambda: None)()
                    return
                self.funko_number = collection_number
                self.funko_moments_respect_background_pose = messagebox.askyesno(
                    "Funko Pop! Moments",
                    "¿Quieres respetar la pose de la persona que aparece en la fotografía de fondo?",
                    parent=self,
                )
                self.cfg["funko_moments_respect_background_pose"] = self.funko_moments_respect_background_pose
            elif self.funko_edition == "Limited Edition Numbered":
                units = simpledialog.askinteger(
                    "Edición limitada numerada",
                    "¿Cuántas unidades tendrá esta edición?",
                    initialvalue=self.funko_units or 1000,
                    minvalue=1,
                    parent=self,
                )
                if units is None:
                    getattr(self, "_close_generation_wait", lambda: None)()
                    return
                self.funko_units = units
                kind = simpledialog.askstring(
                    "Figura Funko", "¿Qué tipo de Funko quieres debajo del logotipo POP!?",
                    initialvalue=self.funko_type, parent=self,
                )
                if kind is None:
                    getattr(self, "_close_generation_wait", lambda: None)()
                    return
                self.funko_type = kind.strip() or ""
            else:
                kind = simpledialog.askstring(
                    "Figura Funko", "¿Qué tipo de Funko quieres debajo del logotipo POP!?",
                    initialvalue=self.funko_type, parent=self,
                )
                if kind is None:
                    getattr(self, "_close_generation_wait", lambda: None)()
                    return
                self.funko_type = kind.strip() or ""

            self.funko_name = name.strip()
            self.funko_series = series.strip() or "Cambiador de Vic"
            self.cfg["funko_name"] = self.funko_name
            self.cfg["funko_type"] = self.funko_type
            self.cfg["funko_series"] = self.funko_series
            self.cfg["funko_number"] = self.funko_number
            self.cfg["funko_chase"] = self.funko_chase
            self.cfg["funko_edition"] = self.funko_edition
            self.cfg["funko_units"] = self.funko_units
            self.cfg["estilo_imagen"] = "Funko"
            save_config(self.cfg)
        try:
            _prompt, references = self.build_prompt()
        except Exception as e:
            messagebox.showerror("No se pudo preparar la generación", f"Detalle: {e}", parent=self)
            getattr(self, "_close_generation_wait", lambda: None)()
            return

        moments_pose_from_background = (
            self.selected_image_style() == "Funko"
            and getattr(self, "funko_edition", "Normal") == "Funko Pop! Moments"
            and bool(getattr(self, "funko_moments_respect_background_pose", True))
        )
        pose_expected = self._pose_reference_active() and not moments_pose_from_background
        pose_count = sum(item.get("filename") == "pose.jpg" for item in references)
        if pose_expected and pose_count != 1:
            messagebox.showerror(
                "Referencia de pose no incluida",
                "La fotografía del apartado POSE está cargada, pero pose.jpg no aparece exactamente una vez "
                "en el paquete. No se preparará "
                "la generación para evitar enviar instrucciones sin su fotografía.",
                parent=self,
            )
            getattr(self, "_close_generation_wait", lambda: None)()
            return

        try:
            design_path = self.save_current_design()
            self.status.configure(text=f"Diseño guardado: {design_path.name}")
        except Exception as e:
            messagebox.showerror("No se pudo guardar el diseño", f"No se ha preparado la generación para evitar perder la configuración completa.\n\nDetalle: {e}", parent=self)
            getattr(self, "_close_generation_wait", lambda: None)()
            return

        # Las BASE con ropa se preparan en dos envíos consecutivos:
        # primero se genera el mono chroma y después se compone sobre ese resultado.
        # Solo uñas y el flujo Mono actual mantienen su comportamiento original.
        if self.base_is_normal and self.base_description.lower() == "con ropa":
            return self._copy_clothed_base_two_step(references)

        reference_count = len(references)
        total_photo_count = reference_count + 1
        hand_mode = self.base_is_normal and self.base_description.lower() == "solo uñas"
        first_capacity, continuation_capacity = attachment_reference_capacities()
        if reference_count <= first_capacity:
            return self._copy_instructions_single()
        if hand_mode:
            messagebox.showerror(
                "Demasiados adjuntos para Solo uñas",
                f"Este modo necesita enviar {reference_count + 3} archivos y el máximo es 10. "
                "No se dividirá automáticamente para evitar alterar su flujo especial.",
                parent=self,
            )
            getattr(self, "_close_generation_wait", lambda: None)()
            return

        remaining = reference_count - first_capacity
        part_count = 1 + (remaining + continuation_capacity - 1) // continuation_capacity
        self.status.configure(
            text=f"Google ejecutará automáticamente las {part_count} partes, manteniendo el orden de las referencias."
        )
        return self._copy_instructions_split(references, pose_expected=pose_expected)

    @_busy_indicator
    def _copy_instructions_split(self, full_order, pose_expected):
        """Prepara todas las partes manteniendo cada referencia con su bloque de instrucciones."""
        self.cfg["estilo_imagen"] = self.image_style_var.get()
        self.cfg["ajustes"] = {
            "pecho": self.chest_var.get(),
            "figura": self.figure_var.get(),
            "tipo_prenda": self.clothing_var.get(),
            "tipo_prenda_arriba": self.upper_clothing_var.get(),
            "tipo_prenda_abajo": self.lower_clothing_var.get(),
            "piernas_al_descubierto": self.bare_legs_var.get(),
            "modo_crop": self.crop_mode_var.get(),
            "tono_piel_modo_unas": self.nail_skin_source_var.get(),
            "altura": self.height_var.get(),
            "complexion": self.build_var.get(),
            "tono_piel": self.skin_tone_var.get(),
            "tono_piel_personalizado": self.skin_custom_var.get(),
            "color_pelo": self.hair_color_var.get(),
            "color_pelo_personalizado": self.hair_custom_var.get(),
            "color_pelo_fantasia": self.hair_fantasy_var.get(),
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
            "usar_pose_referencia": bool(self.scene_use_pose_var.get()),
            "conservar_personas_fondo": bool(self.scene_keep_people_var.get()),
            "conservar_detalles_fondo": bool(self.scene_keep_aesthetic_var.get()),
            **{key: var.get() for key, var in self.check_vars.items()},
        }
        save_config(self.cfg)

        try:
            self.status.configure(text="Comprobando el reparto y el orden de todas las fotografías…")
            self.update_idletasks()
            parts = self.build_prompts_multi_phase(full_order)
            if len(parts) < 2:
                raise RuntimeError("La generación no necesita dividirse en varias partes.")
            from collections import Counter

            expected = [item["filename"] for item in full_order]
            expected_counts = Counter(expected)
            if len(expected) != len(expected_counts):
                raise RuntimeError("La selección original contiene nombres de fotografía duplicados.")

            part_names = [
                [item["filename"] for item in order]
                for _prompt, order in parts
            ]
            actual_counts = Counter(name for names in part_names for name in names)
            if actual_counts != expected_counts:
                missing = list((expected_counts - actual_counts).elements())
                unexpected = list((actual_counts - expected_counts).elements())
                raise RuntimeError(
                    "La comprobación previa del reparto ha fallado. "
                    f"Fotografías que faltan: {missing or 'ninguna'}. "
                    f"Fotografías inesperadas o duplicadas: {unexpected or 'ninguna'}. "
                    f"Reparto detectado: {part_names}"
                )

            if pose_expected and (
                not parts or part_names[0].count("pose.jpg") != 1
                or actual_counts["pose.jpg"] != 1
            ):
                raise RuntimeError(
                    "POSE debe enviarse exactamente una vez y en la primera parte, "
                    "como hacía el reparto probado de Cambiador."
                )
            first_capacity, continuation_capacity = attachment_reference_capacities()
            for index, (_prompt, order) in enumerate(parts):
                reference_limit = first_capacity if index == 0 else continuation_capacity
                if len(order) > reference_limit:
                    raise RuntimeError(
                        f"La parte {index + 1} supera su capacidad calculada de {reference_limit} referencias."
                    )
                attached_files = len(order) + (4 if index == 0 else 3)
                if attached_files > 10:
                    raise RuntimeError(
                        f"La parte {index + 1} necesitaría {attached_files} archivos; el máximo permitido es 10."
                    )

            self.status.configure(text="Verificando que todas las fotografías y documentos están guardados…")
            self.update_idletasks()
            package_dir = create_model_package(self.cfg)
            self._pending_package_cleanup = package_dir
            phase_dirs = []
            for part_number, (prompt, order) in enumerate(parts, start=1):
                phase_dir = package_dir / f"Parte_{part_number}"
                phase_dir.mkdir(parents=True, exist_ok=False)
                phase_dirs.append(phase_dir)
                self.write_general_visual_rules_files(phase_dir)
                if part_number == 1:
                    base_filename = (
                        "original.jpg" if self.base_is_normal and self.base_description.lower() == "solo uñas"
                        else ("original.jpg" if self.base_is_normal else "mono.jpg")
                    )
                    self.slots["base"].image.convert("RGB").save(
                        phase_dir / base_filename, "JPEG", quality=100, subsampling=0, optimize=True
                    )
                for item in order:
                    item["image"].convert("RGB").save(
                        phase_dir / item["filename"], "JPEG", quality=100, subsampling=0, optimize=True
                    )
                (phase_dir / "mensaje.txt").write_text(prompt, encoding="utf-8")

            # Segunda barrera: comprobar el paquete físico completo antes de llamar a Google.
            for part_number, (_prompt, order) in enumerate(parts, start=1):
                phase_dir = package_dir / f"Parte_{part_number}"
                required = [
                    "Texto_1_Reglas_generales.txt",
                    "Complemento_Integridad_Visual.txt",
                    "mensaje.txt",
                    *[item["filename"] for item in order],
                ]
                if part_number == 1:
                    required.append(base_filename)
                missing_files = [
                    name for name in required
                    if not (phase_dir / name).is_file() or (phase_dir / name).stat().st_size <= 0
                ]
                if missing_files:
                    raise RuntimeError(
                        f"La verificación física de la parte {part_number} ha detectado "
                        f"archivos ausentes o vacíos: {missing_files}"
                    )
                if len({item["filename"] for item in order}) != len(order):
                    raise RuntimeError(
                        f"La parte {part_number} contiene fotografías repetidas dentro del mismo envío."
                    )
        except Exception as e:
            self._cleanup_pending_package()
            messagebox.showerror(
                "No se pudo preparar la generación",
                "No se han podido preparar todas las partes de fotografías y prompts.\n\n"
                f"Detalle: {e}",
                parent=self,
            )
            return

        self.last_package_dir = str(package_dir)
        try:
            self.last_package_file.write_text(self.last_package_dir, encoding="utf-8")
        except Exception:
            pass
        self._pending_package_cleanup = None
        if not self._confirm_google_attachments(parts, base_filename, package_dir):
            self.status.configure(text="Generación cancelada antes de enviar a Google.")
            return
        self.status.configure(text=f"Enviando {len(parts)} parte(s) a Google…")
        self._run_google_generation(parts, self.slots["base"].image, package_dir)

    def _copy_phase_to_clipboard(self, phase_dir, prompt, references, step_number):
        """Copia el prompt y las fotografías de una parte en el orden exacto del mensaje."""
        try:
            if os.name == "nt":
                files = []
                rules_path = phase_dir / "Texto_1_Reglas_generales.txt"
                complement_path = phase_dir / "Complemento_Integridad_Visual.txt"
                if not rules_path.is_file():
                    raise OSError("Falta Texto_1_Reglas_generales.txt en esta parte.")
                if not complement_path.is_file():
                    raise OSError("Falta Complemento_Integridad_Visual.txt en esta parte.")
                files.extend((str(rules_path), str(complement_path)))
                if step_number == 1:
                    base_path = next(
                        (phase_dir / name for name in ("original.jpg", "mono.jpg")
                         if (phase_dir / name).is_file()),
                        None,
                    )
                    if base_path is None:
                        raise OSError("Falta la fotografía BASE de la primera parte.")
                    files.append(str(base_path))
                for item in references:
                    reference_path = phase_dir / item["filename"]
                    if not reference_path.is_file():
                        raise OSError(f"Falta la fotografía de referencia {item['filename']}.")
                    if str(reference_path) in files:
                        raise OSError(f"La fotografía {item['filename']} aparece duplicada en el envío.")
                    files.append(str(reference_path))
                message_path = phase_dir / "mensaje.txt"
                if not message_path.is_file():
                    raise OSError("Falta mensaje.txt en esta parte.")
                files.append(str(message_path))
                if len(files) > 10:
                    raise OSError(
                        f"Esta parte contiene {len(files)} adjuntos; el máximo permitido es 10. "
                        "No se copiará un envío incompleto o fuera de límite."
                    )
                if len(files) != len(set(files)):
                    raise OSError("Esta parte contiene archivos duplicados en el envío.")
                file_data, text_data = build_clipboard_payload(files, prompt)
                publish_clipboard_payload(file_data, text_data)
            else:
                self.clipboard_clear()
                self.clipboard_append(prompt)
                self.update()

            copy_label = getattr(self, "_multi_phase_copy_labels", {}).get(step_number)
            if copy_label is not None and copy_label.winfo_exists():
                copy_label.configure(text=f"Parte {step_number} copiada correctamente.")
            self.status.configure(text=f"Parte {step_number} copiada al portapapeles: {phase_dir}")
            if step_number == getattr(self, "_multi_phase_total_parts", 2):
                self.after(500, self._start_final_photo_wait)
        except Exception as e:
            messagebox.showerror(
                "No se pudo copiar la parte",
                f"Los archivos siguen guardados en esta carpeta:\n{phase_dir}\n\nDetalle: {e}",
                parent=self,
            )

    def _show_multi_phase_window(
        self, package_dir, phase_dirs, parts, step_labels=None,
        window_title=None, intro_text=None,
    ):
        """Ventana con un botón por fase y continuación secuencial hasta la última."""
        self._multi_phase_total_parts = len(parts)
        win = tk.Toplevel(self)
        self.multi_phase_window = win
        height = min(680, 230 + len(parts) * 42)
        win.title(window_title or "Copiar generación — Cambiador")
        win.geometry(f"500x{height}")
        win.minsize(440, min(320, height))
        win.resizable(True, True)
        win.transient(self)

        ttk.Label(
            win, text=f"Generación preparada en {len(parts)} partes",
            font=("Segoe UI", 13, "bold"),
        ).pack(padx=18, pady=(16, 5))

        ttk.Label(
            win,
            text=(intro_text or (
                "Cada parte incluye el Texto 1 completo y las instrucciones específicas que corresponden a esa fase. "
                "Copia y envía la parte 1 en la conversación de la IA. Cuando recibas la imagen intermedia, copia y envía "
                "la siguiente parte en esa misma conversación. Repite el proceso en orden hasta llegar a la última parte. "
                "No adjuntes de nuevo la foto original en las continuaciones: la IA debe revisar y utilizar su último "
                "resultado generado como punto de partida."
            )),
            wraplength=455, justify="center",
        ).pack(padx=18, pady=(0, 12))

        list_frame = ttk.Frame(win)
        list_frame.pack(fill="both", expand=True, padx=24, pady=4)
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)
        list_canvas = tk.Canvas(
            list_frame, highlightthickness=0, height=min(360, len(parts) * 38),
            background=_main_window_palette(self)["background"],
        )
        list_scroll = ttk.Scrollbar(list_frame, orient="vertical", command=list_canvas.yview)
        list_canvas.configure(yscrollcommand=list_scroll.set)
        list_canvas.grid(row=0, column=0, sticky="nsew")
        list_scroll.grid(row=0, column=1, sticky="ns")
        buttons_frame = ttk.Frame(list_canvas)
        buttons_window = list_canvas.create_window((0, 0), window=buttons_frame, anchor="nw")

        def update_list_region(_event=None):
            list_canvas.configure(scrollregion=list_canvas.bbox("all"))

        def fit_buttons_width(event):
            list_canvas.itemconfigure(buttons_window, width=event.width)

        buttons_frame.bind("<Configure>", update_list_region)
        list_canvas.bind("<Configure>", fit_buttons_width)
        list_canvas.bind("<MouseWheel>", lambda event: list_canvas.yview_scroll(int(-event.delta / 120), "units"))
        self._multi_phase_copy_labels = {}
        for index, (_prompt, _order) in enumerate(parts):
            ttk.Button(
                buttons_frame,
                text=(step_labels[index] if step_labels and index < len(step_labels) else f"Copiar parte {index + 1}"),
                command=lambda i=index: self._copy_phase_to_clipboard(
                    phase_dirs[i], parts[i][0], parts[i][1], i + 1
                ),
            ).pack(fill="x", pady=3)
            copy_label = ttk.Label(buttons_frame, text="", anchor="center", justify="center")
            copy_label.pack(fill="x", pady=(0, 5))
            self._multi_phase_copy_labels[index + 1] = copy_label

        ttk.Button(win, text="Cerrar", command=win.destroy).pack(padx=24, pady=(10, 14), anchor="center")
        win.bind("<Escape>", lambda _event: win.destroy())
        self._center_window(win, self)
        win.grab_set()
        win.focus_set()

    def _ask_vestido_chroma_options(self):
        """Permite elegir el mono corto/largo y su color chroma para el paso Vestido."""
        win = tk.Toplevel(self)
        win.title("Preparación del mono chroma")
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text="Elige cómo quieres preparar a la persona antes de la composición:",
                  wraplength=430, justify="left").grid(
            row=0, column=0, columnspan=2, padx=18, pady=(16, 10), sticky="w")
        mono_var = tk.StringVar(value=self.cfg.get("vestido_tipo_mono", "Largo"))
        color_var = tk.StringVar(value=self.cfg.get("vestido_color_chroma", "Verde chroma"))
        scene_var = tk.StringVar(value=self.cfg.get("vestido_escenario", "Vestidor"))
        ttk.Label(win, text="Tipo de mono").grid(row=1, column=0, padx=18, pady=(4, 2), sticky="w")
        mono_frame = ttk.Frame(win)
        mono_frame.grid(row=2, column=0, columnspan=2, padx=18, sticky="w")
        ttk.Radiobutton(mono_frame, text="Corto · manga corta y short (según la imagen de referencia)",
                        variable=mono_var, value="Corto").pack(anchor="w", pady=2)
        ttk.Radiobutton(
            mono_frame,
            text="Largo · mono ajustado de una pieza; manos y pies libres, descalza",
            variable=mono_var, value="Largo",
        ).pack(anchor="w", pady=2)
        ttk.Label(win, text="Color chroma").grid(row=3, column=0, padx=18, pady=(12, 2), sticky="w")
        ttk.Combobox(win, textvariable=color_var,
                     values=("Verde chroma", "Blanco neutro", "Azul croma", "Rosa / magenta"),
                     state="readonly", width=25).grid(row=4, column=0, padx=18, pady=(2, 8), sticky="w")
        ttk.Label(win, text="Escenario de presentación").grid(row=5, column=0, padx=18, pady=(8, 2), sticky="w")
        scene_frame = ttk.Frame(win)
        scene_frame.grid(row=6, column=0, columnspan=2, padx=18, sticky="w")
        ttk.Radiobutton(scene_frame, text="Vestidor · VickIA asesora; chaqueta naranja y shorts colgados",
                        variable=scene_var, value="Vestidor").pack(anchor="w", pady=2)
        ttk.Radiobutton(scene_frame, text="Peluquería · VickIA peluquera y clienta en el sillón",
                        variable=scene_var, value="Peluquería").pack(anchor="w", pady=2)
        ttk.Radiobutton(scene_frame, text="Uñas · VickIA manicurista en la mesa de manicura",
                        variable=scene_var, value="Uñas").pack(anchor="w", pady=2)
        ttk.Label(win, text="El color se aplica solo al mono. Cada escenario utiliza su propia fotografía oficial y su propia pose.",
                  wraplength=430, justify="left").grid(
            row=7, column=0, columnspan=2, padx=18, pady=(8, 10), sticky="w")
        result = {"value": None}
        def accept():
            if mono_var.get() not in ("Corto", "Largo"):
                return
            if color_var.get() not in ("Verde chroma", "Blanco neutro", "Azul croma", "Rosa / magenta"):
                return
            if scene_var.get() not in ("Vestidor", "Peluquería", "Uñas"):
                return
            result["value"] = {"tipo": mono_var.get(), "color": color_var.get(), "escenario": scene_var.get()}
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=8, column=0, columnspan=2, padx=18, pady=(0, 14), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=win.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _event: accept())
        win.bind("<Escape>", lambda _event: win.destroy())
        self._center_window(win, self)
        self.wait_window(win)
        if result["value"] is None:
            return None
        self.cfg["vestido_tipo_mono"] = result["value"]["tipo"]
        self.cfg["vestido_color_chroma"] = result["value"]["color"]
        self.cfg["vestido_escenario"] = result["value"]["escenario"]
        if not save_config(self.cfg):
            messagebox.showerror("No se pudieron guardar las opciones",
                                 "No se han podido guardar las opciones de preparación. Comprueba los permisos de la carpeta de configuración.",
                                 parent=self)
            return None
        return result["value"]

    @_busy_indicator
    def _copy_clothed_base_two_step(self, full_order):
        """Prepara primero una BASE chroma/Vestidor y después la composición completa."""
        # Este flujo se activa para la BASE normal cuyo modo real es «Con ropa».
        # clothing_var contiene el tipo de prenda (camiseta, vestido, etc.), no el modo de foto.
        is_vestido = (
            self.base_is_normal
            and str(self.base_description).strip().lower() == "con ropa"
        )
        vestido_options = self._ask_vestido_chroma_options() if is_vestido else None
        if is_vestido and vestido_options is None:
            return
        vestidor_source = None
        vestidor_image = None
        if is_vestido:
            roots = [
                Path(getattr(sys, "_MEIPASS", app_folder())),
                app_folder(),
                Path(__file__).resolve().parent,
            ]
            scene_assets = {
                "Vestidor": ("Vestidor_VickIA.jpg", "asesora de vestuario"),
                "Peluquería": ("Peluqueria_VickIA.jpg", "peluquera"),
                "Uñas": ("Unas_VickIA.jpg", "manicurista"),
            }
            scene_filename, vickia_role = scene_assets[vestido_options["escenario"]]
            vestidor_source = next(
                (root / "assets" / scene_filename for root in roots
                 if (root / "assets" / scene_filename).is_file()),
                None,
            )
            if vestidor_source is None:
                messagebox.showerror(
                    "Falta la imagen del escenario",
                    f"No se encuentra assets/{scene_filename}. Reinstala Cambiador o comprueba que el paquete incluya las tres imágenes oficiales.",
                    parent=self,
                )
                return
            try:
                with Image.open(vestidor_source) as source:
                    vestidor_image = ImageOps.exif_transpose(source).convert("RGB").copy()
            except Exception as exc:
                messagebox.showerror("No se pudo cargar Vestidor", str(exc), parent=self)
                return
        self.cfg["estilo_imagen"] = self.image_style_var.get()
        self.cfg["ajustes"] = {
            "pecho": self.chest_var.get(),
            "figura": self.figure_var.get(),
            "tipo_prenda": self.clothing_var.get(),
            "tipo_prenda_arriba": self.upper_clothing_var.get(),
            "tipo_prenda_abajo": self.lower_clothing_var.get(),
            "piernas_al_descubierto": self.bare_legs_var.get(),
            "modo_crop": self.crop_mode_var.get(),
            "tono_piel_modo_unas": self.nail_skin_source_var.get(),
            "altura": self.height_var.get(),
            "complexion": self.build_var.get(),
            "tono_piel": self.skin_tone_var.get(),
            "tono_piel_personalizado": self.skin_custom_var.get(),
            "color_pelo": self.hair_color_var.get(),
            "color_pelo_personalizado": self.hair_custom_var.get(),
            "color_pelo_fantasia": self.hair_fantasy_var.get(),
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
            "usar_pose_referencia": bool(self.scene_use_pose_var.get()),
            "conservar_personas_fondo": bool(self.scene_keep_people_var.get()),
            "conservar_detalles_fondo": bool(self.scene_keep_aesthetic_var.get()),
            **{key: var.get() for key, var in self.check_vars.items()},
        }
        save_config(self.cfg)

        original_is_normal = self.base_is_normal
        original_description = self.base_description
        try:
            # Construye el flujo de composición exactamente como el modo Mono.
            self.base_is_normal = False
            self.base_description = ""
            use_original_base_background = (
                is_vestido
                and self.slots["fondo"].image is None
                and not self.background_text.get().strip()
            )
            # En Vickie, la identidad procede de la persona con el mono de la imagen recién generada.
            # La BASE original se adjunta aparte para consultar su fondo, nunca como identidad principal.
            use_original_base_as_primary = False
            composition_parts = self.build_prompts_multi_phase(
                full_order,
                max_attachments=10,
                first_fixed_attachments=3,
                continuation_fixed_attachments=3,
                # Se reserva exactamente un adjunto por bloque para volver a incluir la BASE original.
                first_reserved_attachments=1,
                continuation_reserved_attachments=1,
            )
        except Exception as e:
            getattr(self, "_close_generation_wait", lambda: None)()
            messagebox.showerror(
                "No se pudo preparar la composición",
                f"No se han podido construir los bloques de composición.\n\nDetalle: {e}",
                parent=self,
            )
            return
        finally:
            self.base_is_normal = original_is_normal
            self.base_description = original_description

        # Listas dinámicas de rasgos que Gemini debe consultar o excluir de la BASE original.
        changed_features = []
        changed_keys = set()
        reference_features = {
            'peinado.jpg': ('peinado y cabello', 'cabello'),
            'uñas_manos.jpg': ('uñas de las manos', 'uñas'),
            'uñas_pies.jpg': ('uñas de los pies', 'uñas'),
            'ropa.jpg': ('vestuario general', 'ropa'),
            'parte_arriba.jpg': ('prenda superior', 'ropa'),
            'parte_abajo.jpg': ('prenda inferior', 'ropa'),
            'fondo.jpg': ('escenario y fondo', 'fondo'),
            'pose.jpg': ('postura corporal y orientación', 'pose'),
            'calzado.jpg': ('calzado', 'calzado'),
            'maquillaje.jpg': ('maquillaje', 'maquillaje'),
            'tono_piel_referencia.jpg': ('tono y subtono de piel', 'piel'),
        }
        for reference in full_order:
            filename = str(reference.get('filename', ''))
            mapped = reference_features.get(filename)
            if mapped:
                changed_features.append(mapped[0])
                changed_keys.add(mapped[1])
            elif filename.startswith(('maquillaje_ref_', 'accesorio_', 'tatuaje_')):
                changed_features.append(str(reference.get('label') or filename))
        setting_features = (
            ('chest_var', 'Sin cambios', 'volumen y forma del pecho', 'pecho'),
            ('figure_var', 'Sin cambios', 'silueta de cintura y caderas', 'figura'),
            ('height_var', 'Sin cambios', 'altura y proporciones verticales', 'altura'),
            ('build_var', 'Sin cambios', 'complexión y volumen corporal', 'complexion'),
            ('skin_tone_var', 'Automático', 'tono y subtono de piel', 'piel'),
            ('hair_color_var', 'Automático', 'color del cabello', 'cabello'),
            ('bangs_var', 'Automático', 'flequillo', 'cabello'),
            ('hairstyle_var', 'Automático', 'forma del peinado', 'cabello'),
            ('hair_length_var', 'Automático', 'longitud del cabello', 'cabello'),
            ('bangs_var', 'Automático', 'flequillo', 'cabello'),
            ('hair_custom_var', '', 'color personalizado del cabello', 'cabello'),
            ('skin_custom_var', '', 'tono de piel personalizado', 'piel'),
            ('nail_length_var', 'Automático', 'longitud de uñas', 'uñas'),
            ('garment_length_var', 'Automático', 'longitud de la prenda', 'ropa'),
            ('sleeves_var', 'Automático', 'tipo y longitud de mangas', 'ropa'),
            ('nail_shape_var', 'Automático', 'forma de uñas', 'uñas'),
            ('nail_finish_var', 'Automático', 'acabado de uñas', 'uñas'),
        )
        if getattr(self, 'bare_legs_var', None) is not None and self.bare_legs_var.get():
            changed_features.append('piernas al descubierto')
            changed_keys.add('ropa')
        if getattr(self, 'avoid_cleavage_var', None) is not None and self.avoid_cleavage_var.get():
            changed_features.append('cobertura del escote')
            changed_keys.add('ropa')
        if getattr(self, 'crop_mode_var', None) is not None and self.crop_mode_var.get():
            changed_features.append('modo crop de la prenda superior')
            changed_keys.add('ropa')
        for variable_name, default_value, description, key in setting_features:
            variable = getattr(self, variable_name, None)
            if variable is not None and variable.get() != default_value:
                changed_features.append(description)
                changed_keys.add(key)
        check_features = {
            'sin_bulto': 'ocultación del volumen genital masculino',
            'sin_vello': 'vello corporal visible',
            'sin_vello_facial': 'vello facial',
            'piel_suave': 'textura superficial de la piel',
            'maquillaje_natural': 'maquillaje facial',
            'importar_sonrisa': 'sonrisa y expresión de la boca',
            'importar_mirada': 'dirección de la mirada',
            'importar_inclinacion_actitud': 'inclinación y actitud corporal',
            'importar_cejas': 'expresión de las cejas',
            'importar_apertura_ojos': 'apertura de los ojos',
            'importar_mejillas': 'expresión de las mejillas',
            'reducir_falda_shorts': 'longitud de falda o shorts',
        }
        for key, variable in self.check_vars.items():
            if variable.get() and key in check_features:
                changed_features.append(check_features[key])
                changed_keys.add(key)
        if self.slots['peinado'].image is not None:
            changed_keys.add('cabello')
        if self.slots['unas_manos'].image is not None or self.slots['unas_pies'].image is not None:
            changed_keys.add('uñas')
        if self.skin_reference_image is not None:
            changed_keys.add('piel')
            changed_features.append('tono y subtono de piel (referencia fotográfica)')
        if self.slots['pose'].image is not None:
            changed_keys.add('pose')
        if self.background_text.get().strip():
            changed_features.append('escenario descrito mediante instrucciones de texto')
            changed_keys.add('fondo')
        if self.pose_text.get().strip():
            changed_features.append('postura descrita mediante instrucciones de texto')
            changed_keys.add('pose')
        preserve_features = [
            'identidad, edad aparente y estructura facial propia: forma del rostro, ojos, nariz, labios y mandíbula',
            'rasgos faciales individuales que no se hayan seleccionado para modificar',
            'tono y subtono natural de piel, con sus matices y marcas propias',
            'complexión general y volumen corporal natural',
            'proporción natural de cintura y caderas',
            'altura y proporciones verticales originales',
            'forma y volumen natural del pecho',
            'anatomía corporal real: brazos, piernas, manos y pies',
            'estructura anatómica de manos y pies, incluidos dedos y articulaciones',
            'anatomía genital masculina y volumen natural de la entrepierna',
        ]
        if 'piel' in changed_keys:
            preserve_features = [x for x in preserve_features if not x.startswith('tono y subtono')]
        if 'complexion' in changed_keys:
            preserve_features = [x for x in preserve_features if not x.startswith('complexión general')]
        if 'figura' in changed_keys:
            preserve_features = [x for x in preserve_features if not x.startswith('proporción natural')]
        if 'altura' in changed_keys:
            preserve_features = [x for x in preserve_features if not x.startswith('altura y proporciones')]
        if 'pecho' in changed_keys:
            preserve_features = [x for x in preserve_features if not x.startswith('forma y volumen natural del pecho')]
        if 'sin_bulto' in changed_keys:
            preserve_features = [x for x in preserve_features if not x.startswith('anatomía genital masculina')]
        if 'cabello' not in changed_keys:
            preserve_features.append('cabello original')
        if 'sin_vello_facial' not in changed_keys:
            preserve_features.append('vello facial original')
        if 'sin_vello' not in changed_keys:
            preserve_features.append('vello corporal original')
        changed_features = list(dict.fromkeys(changed_features))
        preserve_features = list(dict.fromkeys(preserve_features))
        preserve_text = '\n'.join('- ' + x for x in preserve_features)
        changed_text = ('\n'.join('- ' + x for x in changed_features)
                        if changed_features else '- Ningún rasgo físico o anatómico está seleccionado para cambiar.')
        # Paso previo: cada escenario tiene su imagen y pose de presentación propias.
        preparation_order = []
        if is_vestido:
            scene = vestido_options["escenario"]
            if scene == "Vestidor":
                scene_instructions = (
                    "Reproduce el vestidor luminoso rosa, malva y morado, con percheros, bolsos, zapatos, tocador y puf. "
                    "La ropa que llena los percheros, estanterías y zonas de exposición del FONDO debe ser variada, "
                    "aleatoria e inventada libremente para decorar el vestidor; no tiene que coincidir con ninguna "
                    "fotografía de referencia ni con el conjunto que se va a presentar. Evita repetir siempre las "
                    "mismas prendas o colores. "
                    "VickIA aparece de pie como asesora de vestuario, reconocible por sus gafas, flequillo y cabello "
                    "castaño, con su camiseta negra identificativa VickIA, pantalones vaqueros y zapatillas. "
                    "VickIA sostiene y presenta claramente delante de ella, en una percha, la prenda o conjunto "
                    "exacto de las fotografías de referencia de ropa. La prenda de la percha debe ser el foco de "
                    "presentación y no debe sustituirse por su chaqueta naranja ni por sus shorts habituales. "
                    "La clienta aparece sentada en el puf, con postura relajada de presentación y pies descalzos visibles. "
                )
                pose_instructions = "La clienta está sentada en el puf, con torso erguido y manos descansando sobre las piernas. "
            elif scene == "Peluquería":
                scene_instructions = (
                    "Reproduce el salón de peluquería rosa y malva, el sillón de peluquería rosa, espejo iluminado, "
                    "tocador, productos, flores y carros auxiliares. VickIA aparece de pie junto al sillón como peluquera, "
                    "con camiseta negra identificativa VickIA, cinturón de herramientas de peluquería con peines y cepillos, "
                    "y un cepillo de peluquería en la mano. "
                    "La clienta está sentada en el sillón con el mono visible y los pies descalzos. "
                )
                pose_instructions = (
                    "Replica la pose de la referencia para la clienta sentada en el sillón, espalda apoyada, piernas hacia delante, "
                    "manos descansando naturalmente en los reposabrazos y pies descalzos visibles cerca del suelo. "
                    "REFLEJO DEL ESPEJO: el reflejo debe basarse en la pose real de la persona de original.jpg; "
                    "muestra a esa misma clienta con la misma postura, orientación de cabeza, torso, brazos, manos y piernas, "
                    "aplicando únicamente la inversión izquierda/derecha propia del espejo. No inventes una segunda pose, "
                    "no muestres una persona distinta y no contradigas la postura de original.jpg. "
                )
            else:
                scene_instructions = (
                    "Reproduce el salón de uñas rosa y malva, mesa blanca de manicura, apoyamanos, lámpara UV, esmaltes, "
                    "herramientas y plantas junto a las ventanas. VickIA aparece sentada frente a la clienta como manicurista, "
                    "con camiseta negra identificativa VickIA, atendiendo sus uñas con un pincel fino. "
                )
                pose_instructions = (
                    "Replica la pose de la referencia: clienta sentada de lado en la silla rosa, antebrazos y manos apoyados "
                    "sobre la mesa y el cojín de manicura, mientras VickIA trabaja sobre sus uñas. "
                )
            preparation_prompt = (
                f"PASO PREVIO DE CON ROPA — ESCENARIO {scene.upper()} CON VICKIA COMO {vickia_role.upper()}. "
                "JERARQUÍA DE IDENTIDAD INNEGOCIABLE: IMAGEN 1 = original.jpg = CLIENTA/PROTAGONISTA. "
                "IMAGEN 2 = fotografía del escenario = VICKIA + DECORADO + DISTRIBUCIÓN DE LA ESCENA. "
                "Son dos personas distintas y nunca deben intercambiarse ni fusionarse. "
                "REGLA PRINCIPAL: la persona protagonista de la imagen generada TIENE QUE SER LA MISMA PERSONA "
                "DE original.jpg. No generes una clienta nueva ni uses a VickIA/la modelo de la segunda imagen "
                "como plantilla, sustituta o referencia física de la clienta. Si hay cualquier conflicto entre "
                "la apariencia de ambas personas, prevalece SIEMPRE y SIN EXCEPCIONES original.jpg. "
                "COPIA FIEL DE BASE: conserva de original.jpg, sin reinterpretar ni embellecer, su cara completa "
                "(forma del rostro, ojos, cejas, nariz, boca, mandíbula), identidad reconocible, edad aparente, "
                "expresión, gafas y demás rasgos; conserva también EXACTAMENTE su peinado y cabello original "
                "en esta fase, su línea de nacimiento, color, textura, longitud y volumen. Conserva su cuerpo "
                "real completo: constitución, silueta, anchura de hombros, pecho, cintura, caderas, brazos, "
                "muslos, piernas, manos, pies y proporciones. Conserva el tono, subtono y color natural de la piel "
                "en todas las zonas visibles, así como pecas, lunares, manchas, cicatrices, marcas, arrugas, "
                "líneas de expresión, poros, textura, asimetrías e imperfecciones. Conserva también íntegramente "
                "la anatomía de ambas manos y ambos pies, cada dedo, articulación, uñas de manos y pies, cutículas, "
                "forma, longitud, color, acabado y estado natural de cada uña; no las embellezcas, rediseñes, "
                "alargues, acortes ni sustituyas. No suavices, borres, aclares, oscurezcas ni sustituyas ninguno "
                "de esos rasgos. No adelgaces, ensanches, rejuvenezcas ni remodeles el cuerpo. La clienta debe "
                "ser reconocible como la persona de BASE incluso al comparar ambas fotos. "
                "ALCANCE DE LA SEGUNDA IMAGEN: úsala únicamente para reproducir el decorado, los muebles, "
                "los objetos, la iluminación ambiental, la composición espacial y la identidad/vestuario de VickIA. "
                "La modelo/clienta que aparezca en esa fotografía es SOLO una guía de colocación y debe ser "
                "eliminada y reemplazada por la persona de original.jpg. NO tomes de ella la cara, pelo, edad, "
                "piel, cuerpo, silueta, proporciones ni ningún rasgo físico de la clienta. "
                f"Sustituye el fondo original por el escenario {scene_filename}, sin mezclar escenarios. "
                + scene_instructions
                + "VickIA es una SEGUNDA PERSONA, distinta de la clienta. Mantén a VickIA reconocible con sus "
                "gafas, flequillo y cabello castaño, vestida de negro como en la referencia. La clienta es "
                "exclusivamente la persona de original.jpg. No intercambies sus caras, cuerpos, cabellos ni ropas. "
                "La pose y colocación de la clienta se toman de las instrucciones específicas de este escenario; "
                "la referencia del escenario no puede cambiar su identidad ni su anatomía. "
                + (
                    "En la zona superior, coloca el mensaje «Estoy a punto de conocer a VickIA» "
                    "con la misma ubicación, composición y estilo del rótulo luminoso de la fotografía original "
                    "del Vestidor: en la parte alta, integrado en la pared y claramente legible. "
                    "Además, dibuja sobre la pared el nombre «VickIA» como un rótulo/logotipo decorativo, "
                    "con una apariencia equivalente al distintivo «VickIA» de la camiseta de VickIA; "
                    "debe leerse claramente y formar parte de la decoración de la pared. "
                    "En la parte inferior, dentro de una banda decorativa rosa/morada con corazones, incluye "
                    "exactamente: «Mirad lo que me hizo ponerme para empezar la transformación. 😉». "
                    "No añadas ningún otro mensaje, título, etiqueta ni texto. "
                    if scene == "Vestidor" else
                    "Incluye en la parte superior el rótulo «Estoy a punto de conocer a VickIA» y en una franja inferior "
                    "el texto exacto «Mirad cómo VickIA me hizo posar… 😉», con corazones y estilo rosa/morado. "
                    "Mantén ambos textos despejados, grandes y legibles, sin tapar a las personas. "
                )
                + pose_instructions
                + f"Sustituye toda la ropa de la clienta por {('un MAILLOT DEPORTIVO TÉCNICO DE COMPETICIÓN, de una sola pieza, con manga corta y corte tipo short; las perneras cortas que terminan en la parte superior del muslo y dejan las piernas al descubierto desde ese borde' if vestido_options['tipo'] == 'Corto' else 'un MONO DEPORTIVO TÉCNICO DE COMPETICIÓN LARGO, ajustado y de una sola pieza continua, con mangas hasta las muñecas y perneras hasta los tobillos; no es una camiseta y un pantalón separados')}, "
                + f"en color {vestido_options['color'].lower()}, tejido técnico elástico, opaco, mate y de compresión. Debe quedar EXTREMADAMENTE CEÑIDO, como una segunda piel: pegado al torso, cintura, caderas, brazos y piernas, sin holguras, bolsas, pliegues ni volumen sobrante. "
                "Es ropa deportiva funcional para entrenar y practicar deporte, no una prenda de moda ni un disfraz. El tejido se adapta a la anatomía real de BASE sin modificarla, estilizarla, adelgazarla ni cambiar sus proporciones. El color elegido pertenece exclusivamente al tejido del maillot/mono y nunca tiñe la piel. "
                "Las manos deben quedar completamente libres y visibles desde las muñecas: las mangas terminan en las muñecas, "
                "sin guantes ni extensiones que cubran las manos o los dedos. Los pies deben quedar completamente libres y desnudos, "
                "sin zapatos, zapatillas, botas, sandalias, chanclas, calcetines, medias ni cubrepiés; las perneras terminan en los tobillos. "
                "Dedos separados y uñas naturales visibles cuando el encuadre lo permita. No copies la ropa ni los accesorios de la clienta de la fotografía de referencia. "
                "REALISMO FOTOGRÁFICO OBLIGATORIO: piel con poros y microtextura, tejido con trama, costuras y pliegues "
                "naturales, sombras direccionales suaves, manos y pies anatómicamente correctos, sin dedos fusionados, "
                "sin acabado CGI, sin piel plastificada ni retoque de belleza. "
                "No realices todavía el vestido ni la composición final. Devuelve una sola imagen vertical completa, "
                "fotorrealista, con la clienta claramente reconocible, VickIA visible y el escenario elegido fielmente reproducido. "
                "Esta imagen será la BASE de continuidad para la composición posterior."
            )
            preparation_order = [{
                "filename": "Escenario_preparacion.jpg",
                "label": f"Escenario {scene} con VickIA — fondo, pose y presentación",
                "image": vestidor_image,
            }]
            # Adjuntar las prendas elegidas también en la primera fase del Vestidor.
            clothing_reference_names = {"ropa.jpg", "parte_arriba.jpg", "parte_abajo.jpg"}
            preparation_clothing_refs = [
                item for item in full_order
                if str(item.get("filename", "")) in clothing_reference_names
            ]
            if scene == "Vestidor" and preparation_clothing_refs:
                clothing_lines = [
                    "REFERENCIAS DE ROPA QUE VICKIA DEBE MOSTRAR EN SU PERCHA — NO SON ROPA DECORATIVA DEL FONDO:"
                ]
                for ref_index, item in enumerate(preparation_clothing_refs, start=3):
                    filename = str(item["filename"])
                    label = str(item.get("label") or filename)
                    clothing_lines.append(
                        f"IMAGEN {ref_index} = {filename} — {label}. "
                        "Reproduce fielmente esta prenda y haz que VickIA la sostenga y la enseñe claramente "
                        "en la percha que tiene en las manos."
                    )
                clothing_lines.append(
                    "Las prendas de referencia deben aparecer únicamente en la percha que VickIA sostiene y enseña; "
                    "no las conviertas en ropa aleatoria del fondo. Si hay ropa completa, muéstrala como conjunto; "
                    "si hay prenda superior o inferior, enseña exactamente esa pieza. "
                    "NO vistas con esas prendas a VickIA ni a la clienta en esta fase. "
                    "La clienta conserva exclusivamente el mono chroma indicado en este paso. "
                    "El resto de la ropa del fondo del vestidor es decoración aleatoria inventada y no debe "
                    "copiar ni reemplazar las prendas de referencia. No alteres la identidad de VickIA ni la "
                    "composición general del vestidor."
                )
                preparation_prompt += "\n\n" + "\n".join(clothing_lines)
                preparation_order.extend(preparation_clothing_refs)
        else:
            preparation_prompt = (
                "PREPARACIÓN PREVIA — GENERAR LA BASE EN MONO CHROMA. "
                "Utiliza original.jpg como única fotografía de partida. "
                "Realiza exclusivamente la preparación técnica de la persona: sustituye TODA la ropa "
                "que lleve por un mono enterizo verde chroma uniforme, opaco y mate, como el mono chroma "
                "estándar de Cambiador. Incluye todas las prendas y capas superpuestas: vestido, pantalón, "
                "falda, camisa, camiseta, blusa, chaqueta, abrigo, jersey, conjuntos y cualquier otra prenda. "
                "No dejes fragmentos de la ropa original ni inventes prendas nuevas. "
                "Conserva exactamente el pelo y sus accesorios, pero prepara SIEMPRE a la persona descalza: elimina zapatos, zapatillas, botas, sandalias, chanclas, calcetines y medias, sin dejar restos. Muestra ambos pies completos y anatómicamente correctos, con dedos separados y uñas naturales cuando el encuadre lo permita. "
                "CONSERVACIÓN OBLIGATORIA: la persona debe seguir siendo inequívocamente la misma. "
                "Conserva su identidad, rostro, rasgos faciales, expresión, gafas, tono y textura de piel, "
                "cabello, anatomía completa, silueta, proporciones, volumen corporal, postura, orientación, posición "
                "de brazos y piernas, manos, dedos, articulaciones, piernas, pies, iluminación, perspectiva, encuadre, "
                "recorte y fondo. Conserva exactamente las uñas originales de ambas manos y ambos pies: forma, "
                "longitud, color, acabado, cutículas y estado natural, sin embellecerlas ni rediseñarlas. "
                "No inventes, elimines ni reconstruyas rasgos anatómicos. No embellezcas, estilices, rejuvenezcas, "
                "adelgaces, ensanches ni remodeles el cuerpo. "
                "El verde pertenece únicamente al mono: nunca colorees la piel, el pelo, el calzado ni el fondo. "
                "Adapta el mono a la postura y anatomía reales, sin modificar el cuerpo para ajustarlo a la prenda. "
                "No apliques ninguna referencia de ropa ni ningún otro cambio de la composición final en esta fase. "
                "Devuelve una única imagen completa, fotorrealista y con el mismo encuadre de la fotografía original. "
                "Esta imagen será la BASE chroma para el siguiente bloque; no es todavía la composición final."
            )

        try:
            preparation_prompt = self.add_general_visual_rules_instruction(preparation_prompt)
            package_dir = create_model_package(self.cfg)
            self._pending_package_cleanup = package_dir
            phase_dirs = []
            parts = []

            preparation_dir = package_dir / "Paso_previo_chroma"
            preparation_dir.mkdir(parents=True, exist_ok=False)
            phase_dirs.append(preparation_dir)
            self.write_general_visual_rules_files(preparation_dir)
            self.slots["base"].image.convert("RGB").save(
                preparation_dir / "original.jpg",
                "JPEG", quality=100, subsampling=0, optimize=True,
            )
            if is_vestido:
                vestidor_image.save(
                    preparation_dir / "Escenario_preparacion.jpg",
                    "JPEG", quality=95, subsampling=0, optimize=True,
                )
                # Guardar también todas las referencias incluidas en la primera fase
                # (ropa completa, parte superior e inferior), además del escenario.
                for item in preparation_order:
                    reference_path = preparation_dir / item["filename"]
                    if not reference_path.is_file():
                        item["image"].convert("RGB").save(
                            reference_path, "JPEG", quality=100,
                            subsampling=0, optimize=True,
                        )
            (preparation_dir / "mensaje.txt").write_text(
                preparation_prompt, encoding="utf-8"
            )
            parts.append((preparation_prompt, preparation_order))

            for index, (composition_prompt, order) in enumerate(composition_parts, start=1):
                if index == 1:
                    # La salida del paso previo ocupa el lugar de mono.jpg/imagen 1.
                    composition_prompt = "\n\n".join(
                        line for line in composition_prompt.splitlines()
                        if not line.startswith("FOTO BASE:")
                    )
                    composition_prompt = composition_prompt.replace(
                        "mono.jpg", "imagen 1 (resultado generado en el paso previo: BASE con mono chroma)"
                    ).replace(
                        "original.jpg", "imagen 1 (resultado generado en el paso previo: BASE con mono chroma)"
                    )
                    if len(order) > 6 or len(order) + 4 > 10:
                        raise RuntimeError(
                            f"La composición {index} supera el máximo de 10 adjuntos "
                            "o el límite de 8 referencias."
                        )
                    filenames = [item["filename"] for item in order]
                    if len(filenames) != len(set(filenames)):
                        raise RuntimeError(
                            f"La composición {index} contiene una referencia duplicada."
                        )

                if is_vestido:
                    # La BASE original se vuelve a adjuntar en cada bloque de composición.
                    # Su fondo solo se utiliza cuando no hay una referencia FONDO seleccionada.
                    original_base_number = len(order) + 2
                    order.append({
                        'filename': 'base_original_fondo.jpg',
                        'label': 'BASE original — referencia del fondo; no sustituye la identidad de la persona del mono',
                        'image': self.slots['base'].image,
                    })
                    if use_original_base_background:
                        original_base_instruction = (
                            f'BASE ORIGINAL — IMAGEN {original_base_number} (base_original_fondo.jpg): '
                            'no hay una referencia FONDO seleccionada. Consulta esta fotografía para recuperar '
                            'su escenario, fondo, objetos, distribución, perspectiva, encuadre e iluminación. '
                            'No la utilices para sustituir la identidad de la persona identificada en la imagen '
                            'recién generada. La postura y las demás categorías se rigen por las referencias y '
                            'reglas específicas del flujo normal de Cambiador.\n\n'
                        )
                    else:
                        original_base_instruction = (
                            f'BASE ORIGINAL — IMAGEN {original_base_number} (base_original_fondo.jpg): '
                            'esta fotografía se adjunta como referencia complementaria. Si existe una referencia '
                            'FONDO seleccionada o una instrucción textual de fondo, esa fuente conserva la autoridad '
                            'sobre el escenario y prevalece sobre esta BASE original. No utilices esta copia para '
                            'sustituir la identidad de la persona identificada en la imagen recién generada. '
                            'Consúltala únicamente para los elementos visuales de la BASE original que correspondan '
                            'según las reglas normales de Cambiador, sin contradecir ninguna referencia específica.\n\n'
                        )
                else:
                    original_base_instruction = ""

                if is_vestido:
                    composition_prompt = (
                        'CONTINUACIÓN TÉCNICA DE LA PREPARACIÓN PREVIA — NO CONTINUAR SU ESCENA. '
                        'La imagen generada con VickIA es únicamente una preparación visual para obtener a la '
                        'misma persona de la fotografía BASE original llevando el mono. La composición del '
                        'vestidor, la peluquería o la mesa de uñas era solo una simulación y debe DESAPARECER '
                        'POR COMPLETO en la composición definitiva. Elimina totalmente a VickIA: no debe aparecer '
                        'como persona, asesora, peluquera, manicurista ni de ninguna otra forma. No conserves el '
                        'vestidor, sus muebles, perchas, prendas colgadas ni ningún elemento del escenario de preparación. '
                        'Reconstruye la composición final desde cero usando el FONDO seleccionado como escenario; '
                        'si no se seleccionó FONDO, utiliza exclusivamente el escenario de la fotografía BASE original adjunta. '
                        'La protagonista final es la misma persona identificada en la imagen recién generada, '
                        'no VickIA ni la modelo de la fotografía de escenario. Si se han adjuntado referencias de '
                        'ropa (ropa.jpg, parte_arriba.jpg o parte_abajo.jpg), utiliza esas prendas para VESTIR '
                        'a la protagonista en el resultado final, respetando fielmente sus diseños. La instrucción '
                        'de mostrar esas prendas colgadas en una percha solo correspondía a la simulación previa '
                        'y NO se aplica a esta composición final. No repitas la preparación ni dejes el mono como '
                        'vestuario final.\n\n'
                        + composition_prompt
                    )
                else:
                    composition_prompt = (
                        'CONTINUACIÓN TÉCNICA DE LA PREPARACIÓN PREVIA — NO CONTINUAR SU ESCENA. '
                        'Identifica a la protagonista que lleva el mono chroma en la imagen generada en la fase anterior. '
                        'Esa imagen se utiliza únicamente como referencia temporal para continuar la transformación '
                        'de ESA MISMA persona y conservar los cambios técnicos ya realizados. La composición del '
                        'vestidor, la peluquería o la mesa de uñas era solo una simulación de preparación y debe '
                        'DESAPARECER POR COMPLETO en esta imagen final. Elimina totalmente a VickIA: no debe aparecer '
                        'como persona, asesora, peluquera, manicurista ni de ninguna otra forma. No conserves el '
                        'vestidor, sus muebles, perchas, prendas colgadas ni ningún elemento del escenario de preparación. '
                        'Reconstruye la composición final desde cero usando el FONDO seleccionado como escenario; '
                        'si no se seleccionó FONDO, utiliza exclusivamente el escenario de la fotografía BASE original. '
                        'La protagonista final es únicamente la persona de la BASE, con su identidad reconocible y '
                        'los cambios seleccionados. Si se han adjuntado referencias de ropa (ropa.jpg, parte_arriba.jpg '
                        'o parte_abajo.jpg), utiliza esas prendas para VESTIR a la protagonista en el resultado final, '
                        'respetando fielmente sus diseños. La instrucción de mostrar esas prendas colgadas en una percha '
                        'solo correspondía a la simulación previa y NO se aplica a esta composición final. '
                        'No repitas la preparación chroma ni dejes el mono chroma como vestuario final.\n\n'
                        + composition_prompt
                    )
                if (
                    not is_vestido
                    and self.slots["fondo"].image is None
                    and self.slots["pose"].image is None
                    and not self.background_text.get().strip()
                    and not self.pose_text.get().strip()
                ):
                    composition_prompt = (
                        'SIN REFERENCIAS FONDO NI POSE — PRIORIDAD DE LA FOTO BASE ORIGINAL: '
                        'al no haberse seleccionado FONDO ni POSE, utiliza como referencia principal '
                        'la fotografía BASE original adjunta como fondo_base_original.jpg: su identidad, rostro, '
                        'encuadre, orientación, postura, posición corporal y escenario. Los rasgos físicos y '
                        'anatómicos se rigen exclusivamente por las listas de conservación y exclusión siguientes. '
                        'Esta BASE se adjunta de nuevo en cada parte de composición y sigue siendo la referencia '
                        'principal de la protagonista. La imagen generada en la fase previa y las continuaciones '
                        'solo aportan continuidad del trabajo; no sustituyen la BASE original. Aplica la exclusión '
                        'de los rasgos seleccionados para modificación. No inventes un fondo o una pose nuevos.\n\n'
                        + composition_prompt
                    )
                # La BASE original se repite en cada parte para que no se pierda su función.
                if is_vestido:
                    base_reference_instruction = original_base_instruction
                elif use_original_base_as_primary:
                    primary_reference_number = len(order) + 2
                    order.append({
                        'filename': 'fondo_base_original.jpg',
                        'label': 'BASE original — referencia visual principal de identidad, pose y escenario',
                        'image': self.slots['base'].image,
                    })
                    base_reference_instruction = (
                        f'FOTOGRAFÍA BASE ORIGINAL — IMAGEN {primary_reference_number} '
                        '(fondo_base_original.jpg): al no haberse seleccionado FONDO ni POSE, esta fotografía '
                        'es la REFERENCIA VISUAL PRINCIPAL de la clienta en TODAS las partes de composición. '
                        'Conserva de ella identidad reconocible, rostro, orientación, postura, posición, encuadre '
                        'y escenario original. Los rasgos físicos y anatómicos se rigen exclusivamente por las listas '
                        'de conservación y exclusión siguientes. La imagen generada en la fase previa y las imágenes '
                        'generadas en partes anteriores mantienen la continuidad del trabajo, pero NO sustituyen esta '
                        'BASE original como referencia principal de la protagonista.\n'
                        'Conserva sin cambios únicamente los rasgos indicados aquí:\n'
                        f'{preserve_text}\n\n'
                        'NO recuperes de esta BASE los rasgos seleccionados para modificación; ignóralos expresamente '
                        'y aplica en su lugar las instrucciones y referencias de Cambiador:\n'
                        f'{changed_text}\n\n'
                        'Si está marcada «Silueta lisa en la entrepierna (sin bulto)» («Ocultar bulto»), no reproduzcas '
                        'el volumen genital original. Si no está marcada, conserva el volumen y la anatomía genital '
                        'masculina de la BASE. No inventes otra pose ni otro fondo.\n\n'
                    )
                else:
                    anatomical_reference_number = len(order) + 2
                    order.append({
                        'filename': 'base_anatomica_original.jpg',
                        'label': 'BASE original — referencia anatómica exclusiva de rasgos que deben conservarse',
                        'image': self.slots['base'].image,
                    })
                    base_reference_instruction = (
                        f'REFERENCIA ANATÓMICA BASE — IMAGEN {anatomical_reference_number} '
                        '(base_anatomica_original.jpg). Consulta esta fotografía EXCLUSIVAMENTE para estos '
                        'rasgos que Cambiador ha determinado que deben conservarse sin cambios:\n'
                        f'{preserve_text}\n\n'
                        'NO consultes ni recuperes de la BASE original ninguna característica seleccionada para '
                        'modificación. Ignora expresamente estos rasgos porque deben cambiarse según las instrucciones '
                        'y referencias específicas de Cambiador:\n'
                        f'{changed_text}\n\n'
                        'Si está marcada la casilla «Silueta lisa en la entrepierna (sin bulto)» («Ocultar bulto»), '
                        'no reproduzcas el volumen genital original. Si no está marcada, conserva el volumen y la anatomía genital masculina que muestra la BASE. Aplica la misma lógica a '
                        'cada control: solo cambia lo seleccionado y conserva lo demás. La BASE original NO sustituye '
                        'a la persona ni a la imagen generada anteriormente; es únicamente una fuente anatómica selectiva.\n\n'
                    )
                if is_vestido:
                    identity_instruction = (
                        'De la imagen recién generada, coge la persona que lleva el mono ajustado. '
                        'Esa persona es la misma que aparece en la fotografía BASE original. Utilízala '
                        'como referencia de identidad para la transformación definitiva. La BASE original '
                        'se adjunta de nuevo para consultar su fondo cuando corresponda, pero no sustituye '
                        'a esa persona como referencia de identidad.\n\n'
                        if index == 1 else
                        'De la imagen generada en la parte anterior, conserva a la misma persona y su identidad '
                        'ya establecida. La fotografía BASE original vuelve a adjuntarse para consultar su fondo '
                        'cuando corresponda, pero no sustituye a la persona que ya se está transformando.\n\n'
                    )
                    composition_prompt = identity_instruction + base_reference_instruction + composition_prompt
                else:
                    composition_prompt = base_reference_instruction + composition_prompt
                if len(order) > 7 or len(order) + 3 > 10:
                    raise RuntimeError(
                        f'La composición {index} supera el máximo de 10 adjuntos al incluir la BASE anatómica.'
                    )
                filenames = [item['filename'] for item in order]
                if len(filenames) != len(set(filenames)):
                    raise RuntimeError(f'La composición {index} contiene una referencia duplicada.')
                phase_dir = package_dir / f"Composicion_{index}"
                phase_dir.mkdir(parents=True, exist_ok=False)
                phase_dirs.append(phase_dir)
                self.write_general_visual_rules_files(phase_dir)
                for item in order:
                    item["image"].convert("RGB").save(
                        phase_dir / item["filename"],
                        "JPEG", quality=100, subsampling=0, optimize=True,
                    )
                (phase_dir / "mensaje.txt").write_text(
                    composition_prompt, encoding="utf-8"
                )
                parts.append((composition_prompt, order))

        except Exception as e:
            getattr(self, "_close_generation_wait", lambda: None)()
            details = traceback.format_exc()
            log_path = Path.home() / "Cambiador_error_generacion_1_16_independiente.txt"
            try:
                log_path.write_text(details, encoding="utf-8")
            except Exception:
                log_path = None
            # Conservar el paquete parcial para no perder los archivos que sí se guardaron.
            package_note = ""
            if "package_dir" in locals() and package_dir.exists():
                package_note = f"\n\nSe conserva el paquete parcial en:\n{package_dir}"
            log_note = f"\n\nRegistro técnico completo:\n{log_path}" if log_path else ""
            messagebox.showerror(
                "No se pudo crear el paquete de dos pasos",
                "No se han podido guardar la preparación y la composición completa. "
                "El error se ha registrado para localizar la operación que falla.\n\n"
                f"Detalle: {e}" + package_note + log_note,
                parent=self,
            )
            return

        self.last_package_dir = str(package_dir)
        try:
            self.last_package_file.write_text(self.last_package_dir, encoding="utf-8")
        except Exception:
            pass
        self.status.configure(
            text=f"Preparación chroma y {len(composition_parts)} bloque(s) listas para Google: {package_dir}"
        )
        self._run_google_generation(parts, self.slots["base"].image, package_dir)
        return
        labels = [
            "Copiar transformación con Vestidor" if is_vestido else "Copiar preparación chroma"
        ] + [
            "Copiar composición" if index == 1 else f"Copiar continuación {index}"
            for index in range(1, len(composition_parts) + 1)
        ]
        if is_vestido:
            intro = (
                "Primero copia «Transformación con Vestidor» y envíala en una conversación nueva de la IA. "
                "Cuando recibas la imagen de la persona con el mono azul en el vestidor VickIA, sin cambiar "
                "de conversación, copia «Composición». La imagen recién generada será la BASE de continuidad; "
                "las referencias originales adjuntas en cada bloque conservan su función exclusiva. "
                "Envía las continuaciones en orden y en esa misma conversación."
            )
        else:
            intro = (
                "Primero copia «Preparación chroma» y envíala en una conversación nueva de la IA. "
                "Cuando recibas la imagen con el mono chroma, sin cambiar de conversación, copia «Composición». "
                "La IA debe utilizar la imagen que acaba de generar como BASE de identidad y continuidad del bloque de composición. "
                "La fotografía BASE original se adjunta automáticamente en cada bloque como referencia complementaria del fondo; "
                "no la utilices para sustituir la identidad de la persona del mono ni vuelvas a seleccionar manualmente las referencias. "
                "Si hay continuaciones adicionales por el número de referencias, envíalas en orden y en esa misma conversación."
            )
        self._show_multi_phase_window(
            package_dir, phase_dirs, parts,
            step_labels=labels,
            window_title="Preparación chroma y composición — Cambiador",
            intro_text=intro,
        )

    @_busy_indicator
    def _copy_instructions_single(self):
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero una fotografía base (con mono chroma o ropa normal).")
            return

        self.cfg["estilo_imagen"] = self.image_style_var.get()
        self.cfg["ajustes"] = {
            "pecho": self.chest_var.get(),
            "figura": self.figure_var.get(),
            "tipo_prenda": self.clothing_var.get(),
            "tipo_prenda_arriba": self.upper_clothing_var.get(),
            "tipo_prenda_abajo": self.lower_clothing_var.get(),
            "piernas_al_descubierto": self.bare_legs_var.get(),
            "modo_crop": self.crop_mode_var.get(),
            "tono_piel_modo_unas": self.nail_skin_source_var.get(),
            "altura": self.height_var.get(),
            "complexion": self.build_var.get(),
            "tono_piel": self.skin_tone_var.get(),
            "tono_piel_personalizado": self.skin_custom_var.get(),
            "color_pelo": self.hair_color_var.get(),
            "color_pelo_personalizado": self.hair_custom_var.get(),
            "color_pelo_fantasia": self.hair_fantasy_var.get(),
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
            "usar_pose_referencia": bool(self.scene_use_pose_var.get()),
            "conservar_personas_fondo": bool(self.scene_keep_people_var.get()),
            "conservar_detalles_fondo": bool(self.scene_keep_aesthetic_var.get()),
            **{key: var.get() for key, var in self.check_vars.items()},
        }
        save_config(self.cfg)
        prompt, order = self.build_prompt()
        if len(order) + 4 > 10:
            raise RuntimeError("El paquete único supera el máximo de 10 archivos contando Texto 1, Complemento, mensaje.txt y la foto BASE.")
        base_filename = "original.jpg" if self.base_is_normal and self.base_description.lower() == "solo uñas" else ("original.jpg" if self.base_is_normal else "mono.jpg")
        listing = "\n".join(
            ["  1. Texto_1_Reglas_generales.txt — reglas generales obligatorias",
             "  2. Complemento_Integridad_Visual.txt — ocho capas de inspección",
             f"  3. {base_filename} — foto BASE original"]
            + [f'  {i}. {item["filename"]} — {item["label"]}' for i, item in enumerate(order, 4)]
            + [f"  {len(order) + 4}. mensaje.txt — Texto 2, prompt principal"]
        )
        try:
            package_dir = create_model_package(self.cfg)
            self._pending_package_cleanup = package_dir
            self.write_general_visual_rules_files(package_dir)
            self.slots["base"].image.convert("RGB").save(
                package_dir / base_filename, "JPEG", quality=100, subsampling=0, optimize=True
            )
            for item in order:
                item["image"].convert("RGB").save(
                    package_dir / item["filename"], "JPEG", quality=100, subsampling=0, optimize=True
                )
            (package_dir / "mensaje.txt").write_text(prompt, encoding="utf-8")
        except Exception as e:
            self._cleanup_pending_package()
            messagebox.showerror(
                "No se pudo crear el paquete",
                "No se han podido guardar las fotografías.\n\n"
                f"Detalle: {e}\n\nComprueba que tienes permisos para escribir "
                "en la carpeta donde está el programa.",
            )
            return
        self.last_package_dir = str(package_dir)
        try:
            self.last_package_file.write_text(self.last_package_dir, encoding="utf-8")
        except Exception:
            pass
        self._pending_package_cleanup = None
        if not self._confirm_google_attachments(
            [(prompt, order)], base_filename, package_dir
        ):
            self.status.configure(text="Generación cancelada antes de enviar a Google.")
            return
        self.status.configure(text=f"Enviando generación a Google: {package_dir.name}")
        self._run_google_generation([(prompt, order)], self.slots["base"].image, package_dir)
        return
        try:
            if os.name == "nt":
                files = [
                    str(package_dir / "Texto_1_Reglas_generales.txt"),
                    str(package_dir / "Complemento_Integridad_Visual.txt"),
                ]
                base_path = package_dir / base_filename
                files.append(str(base_path))
                scene_path = package_dir / "Escenario_preparacion.jpg"
                if scene_path.is_file() and str(scene_path) not in files:
                    files.append(str(scene_path))
                for item in order:
                    reference_path = package_dir / item["filename"]
                    if str(reference_path) not in files:
                        files.append(str(reference_path))
                message_path = package_dir / "mensaje.txt"
                files.append(str(message_path))
                file_data, text_data = build_clipboard_payload(files, prompt)
                publish_clipboard_payload(file_data, text_data)
            else:
                self.clipboard_clear()
                self.clipboard_append(prompt)
                self.update()

        except Exception as e:
            messagebox.showerror("Error con el portapapeles", f"Se preparó la carpeta, pero no se pudo copiar su contenido al portapapeles:\n{e}")
            return
        self.last_package_dir = str(package_dir)
        try:
            self.last_package_file.write_text(self.last_package_dir, encoding="utf-8")
        except Exception:
            pass
        self.status.configure(text=f"Paquete preparado en: {package_dir}")
        _show_cambiador_info(
            self,
            "Paquete preparado",
            "Se ha generado y copiado el paquete con Texto 1, el Complemento, las fotografías y mensaje.txt (Texto 2).\n\n"
            "IMPORTANTE: comprueba que Texto_1_Reglas_generales.txt, Complemento_Integridad_Visual.txt y las fotografías aparecen como archivos adjuntos en el chat de la IA. Después pega el prompt (Texto 2). Pegar solo el texto NO envía los documentos ni las fotografías.\n\n"
            f"Carpeta: {package_dir}\n\n"
            f"Contenido: {listing}",
        )
        self.after(500, self._start_final_photo_wait)


    def _confirm_google_attachments(self, parts, base_filename, package_dir=None):
        """Permite revisar únicamente las prioridades de composición que recibirá Google."""
        if not parts:
            messagebox.showerror(
                "No hay instrucciones preparadas",
                "No se enviará nada a Google porque no hay partes preparadas.",
                parent=self,
            )
            return False

        lines = [
            "REVISA CÓMO SE CONSTRUIRÁ LA IMAGEN ANTES DE GASTAR UNA GENERACIÓN",
            "",
            "Este resumen reproduce el bloque de prioridades incluido en el prompt de cada parte.",
            "Indica de dónde tomará cada atributo y qué debe conservar. No es un inventario de archivos.",
            "",
        ]

        for index, (prompt, references) in enumerate(parts, start=1):
            marker = "BLOQUE MAESTRO DE PRIORIDADES DE CAMBIADOR"
            start_at = prompt.find(marker)
            if start_at < 0:
                messagebox.showerror(
                    "No se pudo verificar la composición",
                    f"El prompt de la parte {index} no contiene el bloque maestro de prioridades. "
                    "No se enviará nada a Google.",
                    parent=self,
                )
                return False
            end_marker = "COMPROBACIÓN FINAL:"
            end_at = prompt.find(end_marker, start_at)
            if end_at < 0:
                messagebox.showerror(
                    "No se pudo verificar la composición",
                    f"El bloque de prioridades de la parte {index} está incompleto. "
                    "No se enviará nada a Google.",
                    parent=self,
                )
                return False
            block_end = prompt.find("\n", end_at)
            priority_text = prompt[start_at:block_end if block_end >= 0 else len(prompt)].strip()
            lines.append(f"PARTE {index} DE {len(parts)} — ORIGEN Y PRIORIDAD DE CADA ELEMENTO")
            lines.append("")
            lines.append(priority_text)
            lines.append("")

            # Mostrar únicamente los modificadores realmente activos, extraídos del prompt
            # que se acaba de construir. Así se incluyen cuerpo, uñas, piel y casillas,
            # sin listar opciones desactivadas ni inventar un resumen paralelo.
            modifier_start = prompt.find("CAMBIOS QUE QUIERO PROBAR SOBRE MI PROPIO CUERPO:")
            if modifier_start >= 0:
                modifier_end = prompt.find("REGLA CAMBIOS INVERSA", modifier_start)
                if modifier_end < 0:
                    messagebox.showerror(
                        "No se pudieron verificar los modificadores",
                        f"El bloque de modificadores de la parte {index} está incompleto. "
                        "No se enviará nada a Google.",
                        parent=self,
                    )
                    return False
                active_modifier_lines = [
                    line.strip()
                    for line in prompt[modifier_start:modifier_end].splitlines()
                    if line.strip()
                    and "TEXTURA NATURAL DE PIEL:" not in line
                ]
            else:
                active_modifier_lines = []

            # Las casillas de integración de escena y de importación facial también
            # se reflejan solo cuando están activadas en el prompt final.
            active_checkbox_lines = []
            active_modifier_markers = (
                "AJUSTES SELECCIONADOS PARA LAS UÑAS DE LAS MANOS",
                "COLOR DE PELO SELECCIONADO:",
                "AJUSTES DE CABELLO:",
                "EVITAR ESCOTE:",
                "MAQUILLAJE NATURAL FEMENINO:",
                "REDUCCIÓN DE FALDA / SHORTS:",
                "MODO CROP:",
                "INSTRUCCIONES ADICIONALES DEL USUARIO",
                "REFERENCIA EXCLUSIVA DE MAQUILLAJE",
                "MAQUILLAJE —",
                "TATUAJE:",
            )
            for prompt_line in prompt.splitlines():
                clean_line = prompt_line.strip()
                if (
                    "(casilla activada)" in clean_line
                    or "ACTIVADO:" in clean_line
                    or clean_line.startswith("- IMPORTAR ")
                    or clean_line.startswith("- REFUERZO DE POSE")
                    or any(marker in clean_line for marker in active_modifier_markers)
                ) and clean_line not in active_checkbox_lines:
                    active_checkbox_lines.append(clean_line)

            if active_modifier_lines or active_checkbox_lines:
                lines.append("MODIFICADORES Y CASILLAS ACTIVADOS — INSTRUCCIONES REALES DEL PROMPT")
                lines.append("")
                lines.extend(active_modifier_lines)
                lines.extend(active_checkbox_lines)
                lines.append("")

            # Verificación física silenciosa: se conserva, pero no se muestra un listado de adjuntos.
            if package_dir is not None:
                phase_dir = Path(package_dir) / f"Parte_{index}" if len(parts) > 1 else Path(package_dir)
                for item in references:
                    filename = str(item.get("filename", "archivo sin nombre"))
                    reference_path = phase_dir / filename
                    if not reference_path.is_file() or reference_path.stat().st_size <= 0:
                        messagebox.showerror(
                            "No se pudo verificar la composición",
                            f"No se enviará nada. La referencia necesaria {filename} de la parte {index} "
                            "no está guardada correctamente.",
                            parent=self,
                        )
                        return False
                required_text = (
                    "Texto_1_Reglas_generales.txt",
                    "Complemento_Integridad_Visual.txt",
                    "mensaje.txt",
                )
                missing_text = [
                    name for name in required_text
                    if not (phase_dir / name).is_file() or (phase_dir / name).stat().st_size <= 0
                ]
                if missing_text:
                    messagebox.showerror(
                        "No se pudo verificar la composición",
                        f"No se enviará nada. En la parte {index} faltan instrucciones necesarias.",
                        parent=self,
                    )
                    return False
                if index == 1:
                    base_path = phase_dir / base_filename
                    if not base_path.is_file() or base_path.stat().st_size <= 0:
                        messagebox.showerror(
                            "No se pudo verificar la composición",
                            "No se enviará nada porque la foto BASE no está guardada correctamente.",
                            parent=self,
                        )
                        return False

        lines.extend((
            "Comprueba que el origen indicado para cada atributo coincide con lo que has seleccionado.",
            "Si algo no es correcto, pulsa «Cancelar generación». Google no recibirá la petición y no gastarás ninguna generación.",
        ))

        win = tk.Toplevel(self)
        win.title("Revisar prioridades de composición — Cambiador")
        win.transient(self)
        win.geometry("760x620")
        win.minsize(560, 420)
        win.configure(background=_main_window_palette(self)["background"])
        outer = ttk.Frame(win, padding=14)
        outer.pack(fill="both", expand=True)
        ttk.Label(
            outer, text="Así se construirá la imagen según el prompt",
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w", pady=(0, 8))
        body = ttk.Frame(outer)
        body.pack(fill="both", expand=True)
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        listing = tk.Text(body, wrap="word", height=24, padx=10, pady=8)
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=listing.yview)
        listing.configure(yscrollcommand=scrollbar.set)
        listing.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        listing.insert("1.0", "\n".join(lines))
        listing.configure(state="disabled")
        buttons = ttk.Frame(outer)
        buttons.pack(fill="x", pady=(12, 0))
        result = {"confirmed": False}

        def close(confirmed=False):
            result["confirmed"] = confirmed
            try:
                win.grab_release()
            except tk.TclError:
                pass
            win.destroy()

        ttk.Button(
            buttons, text="Cancelar generación",
            command=lambda: close(False),
        ).pack(side="left")
        ttk.Button(
            buttons, text="Sí, enviar a Google",
            command=lambda: close(True),
        ).pack(side="right")
        win.protocol("WM_DELETE_WINDOW", lambda: close(False))
        win.bind("<Escape>", lambda _event: close(False))
        self._center_window(win, self)
        win.grab_set()
        win.focus_force()
        win.wait_window()
        return result["confirmed"]

    def _run_google_generation(self, parts, initial_image, package_dir=None):
        """Envía las fases en orden a Google y solo muestra la imagen final."""
        api_key = getattr(self, "_google_api_key", "")
        if not api_key:
            messagebox.showwarning(
                "Clave de Google no configurada",
                "Introduce tu clave API desde Ajustes antes de generar.",
                parent=self,
            )
            return
        try:
            general_rules = self.general_visual_rules_text()
            if not parts:
                raise RuntimeError("No hay ninguna fase preparada para generar.")
            if package_dir is not None:
                self.last_package_dir = str(package_dir)
                self._pending_package_cleanup = None
                try:
                    self.last_package_file.write_text(self.last_package_dir, encoding="utf-8")
                except Exception:
                    pass
        except Exception as exc:
            messagebox.showerror("No se pudo preparar Google", str(exc), parent=self)
            return

        self._close_generation_wait(force=True)
        total_parts = len(parts)
        events = queue.Queue()
        progress_win = tk.Toplevel(self)
        progress_win.title("Cambiador · Generando con Google")
        progress_win.geometry("470x190")
        progress_win.resizable(False, False)
        progress_win.transient(self)
        frame = ttk.Frame(progress_win, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(
            frame, text="Generación directa con Google",
            font=("Segoe UI", 12, "bold"),
        ).pack(pady=(0, 10))
        status_var = tk.StringVar(value="Preparando las referencias…")
        ttk.Label(
            frame, textvariable=status_var, wraplength=420, justify="center",
        ).pack(fill="x", pady=(0, 10))
        progress = ttk.Progressbar(
            frame, orient="horizontal", mode="determinate",
            maximum=total_parts, value=0, length=410,
        )
        progress.pack(fill="x", pady=(0, 8))
        part_var = tk.StringVar(value=f"0 de {total_parts} partes")
        ttk.Label(frame, textvariable=part_var).pack()
        progress_win.protocol("WM_DELETE_WINDOW", progress_win.iconify)
        self._center_window(progress_win, self)
        progress_win.grab_set()
        progress_win.lift()

        def generate_in_background():
            previous_image = None
            try:
                from cambiador.google_generator import generate_image
                for index, (prompt, references) in enumerate(parts, start=1):
                    events.put(("status", index, f"Google está generando la parte {index} de {total_parts}…"))
                    source_image = initial_image if index == 1 else previous_image
                    if source_image is None:
                        raise RuntimeError(f"No existe la imagen de continuidad para la parte {index}.")
                    ordered_images = [source_image] + [
                        item["image"] for item in references
                    ]
                    complete_prompt = (
                        "DOCUMENTOS OBLIGATORIOS DE REGLAS GENERALES Y COMPLEMENTO. "
                        "Aplícalos íntegramente y respeta la prioridad de las instrucciones específicas "
                        "que aparecen después.\n\n"
                        + general_rules
                        + "\n\nINSTRUCCIONES ESPECÍFICAS DE ESTA FASE:\n\n"
                        + prompt
                    )
                    image_bytes = generate_image(api_key, complete_prompt, ordered_images)
                    with Image.open(BytesIO(image_bytes)) as generated:
                        previous_image = ImageOps.exif_transpose(generated).convert("RGB").copy()
                    events.put(("progress", index, f"Parte {index} completada."))
                if previous_image is None:
                    raise RuntimeError("Google no ha devuelto ninguna imagen.")
                events.put(("done", previous_image))
            except Exception as exc:
                events.put(("error", str(exc)))

        def finish_with_image(final_image):
            try:
                from cambiador.configuracion import windows_pictures_directory
                configured_output = str(
                    self.cfg.get("google_resultados_dir", "") or ""
                ).strip()
                if configured_output:
                    output_dir = Path(configured_output).expanduser()
                else:
                    image_root = Path(
                        self.cfg.get("directorios", {}).get("imagenes")
                        or windows_pictures_directory()
                    ).expanduser()
                    output_dir = image_root / "Cambiador" / "Resultados Google"
                output_dir.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = output_dir / f"Google_{stamp}.png"
                counter = 2
                while output_path.exists():
                    output_path = output_dir / f"Google_{stamp}_{counter}.png"
                    counter += 1
                final_image.save(output_path, format="PNG")
                self.status.configure(text=f"Google terminó correctamente: {output_path.name}")
                self._show_google_result(final_image, output_path)
            except Exception as exc:
                messagebox.showerror(
                    "Imagen generada, pero no guardada",
                    f"Google ha generado la imagen, pero no se pudo guardar.\n\nDetalle: {exc}",
                    parent=self,
                )

        def poll_events():
            try:
                if not progress_win.winfo_exists():
                    return
            except tk.TclError:
                return
            try:
                while True:
                    event = events.get_nowait()
                    kind = event[0]
                    if kind == "status":
                        index, message = event[1], event[2]
                        status_var.set(message)
                        part_var.set(f"Generando parte {index} de {total_parts}")
                    elif kind == "progress":
                        index, message = event[1], event[2]
                        progress.configure(value=index)
                        status_var.set(message)
                        part_var.set(f"{index} de {total_parts} partes")
                    elif kind == "done":
                        final_image = event[1]
                        try:
                            progress_win.grab_release()
                        except tk.TclError:
                            pass
                        progress_win.destroy()
                        finish_with_image(final_image)
                        return
                    elif kind == "error":
                        try:
                            progress_win.grab_release()
                        except tk.TclError:
                            pass
                        progress_win.destroy()
                        self.status.configure(text="La generación de Google no se ha completado.")
                        messagebox.showerror(
                            "Error al generar con Google",
                            f"Google no ha podido completar la generación.\n\nDetalle: {event[1]}",
                            parent=self,
                        )
                        return
            except queue.Empty:
                pass
            self.after(120, poll_events)

        threading.Thread(
            target=generate_in_background,
            name="CambiadorGoogleGeneration",
            daemon=True,
        ).start()
        self.status.configure(text="Generación enviada a Google.")
        self.after(120, poll_events)

    def _show_google_result(self, final_image, output_path):
        """Muestra el resultado final sin enseñar imágenes intermedias."""
        win = tk.Toplevel(self)
        win.title("Cambiador · Resultado de Google")
        win.transient(self)
        win.geometry("900x760")
        win.minsize(520, 420)
        outer = ttk.Frame(win, padding=12)
        outer.pack(fill="both", expand=True)
        ttk.Label(
            outer, text="Imagen final generada por Google",
            font=("Segoe UI", 12, "bold"),
        ).pack(pady=(0, 8))
        preview = final_image.copy()
        preview.thumbnail((850, 620), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(preview)
        image_label = ttk.Label(outer, image=photo)
        image_label.pack(fill="both", expand=True)
        image_label.image = photo
        ttk.Label(
            outer, text=str(output_path), wraplength=850,
        ).pack(fill="x", pady=(8, 6))

        def open_path(path):
            try:
                if os.name == "nt":
                    os.startfile(str(path))
                elif sys.platform == "darwin":
                    import subprocess
                    subprocess.Popen(["open", str(path)])
                else:
                    import subprocess
                    subprocess.Popen(["xdg-open", str(path)])
            except Exception as exc:
                messagebox.showerror("No se pudo abrir", str(exc), parent=win)

        def save_copy():
            destination = filedialog.asksaveasfilename(
                parent=win,
                title="Guardar una copia de la imagen",
                initialfile=Path(output_path).name,
                defaultextension=".png",
                filetypes=(("Imagen PNG", "*.png"),),
            )
            if destination:
                try:
                    final_image.save(destination, format="PNG")
                    self.status.configure(text=f"Copia guardada: {destination}")
                except Exception as exc:
                    messagebox.showerror("No se pudo guardar la copia", str(exc), parent=win)

        buttons = ttk.Frame(outer)
        buttons.pack(fill="x", pady=(4, 0))
        ttk.Button(buttons, text="Abrir imagen", command=lambda: open_path(output_path)).pack(side="left", padx=(0, 6))
        ttk.Button(buttons, text="Abrir carpeta", command=lambda: open_path(Path(output_path).parent)).pack(side="left", padx=6)
        ttk.Button(buttons, text="Guardar copia", command=save_copy).pack(side="left", padx=6)
        ttk.Button(buttons, text="Cerrar", command=win.destroy).pack(side="right")
        self._center_window(win, self)


def _report_startup_error(exc_type, exc_value, exc_tb):
    """Deja constancia visible de cualquier fallo de arranque o callback."""
    details = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    # En la versión empaquetada, guardar el informe junto al ejecutable.
    app_dir = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
    log_path = app_dir / "Cambiador_error_arranque.txt"
    try:
        log_path.write_text(details, encoding="utf-8")
    except Exception:
        # Si la carpeta de instalación está protegida, usar la carpeta del usuario.
        log_path = Path.home() / "Cambiador_error_arranque.txt"
        try:
            log_path.write_text(details, encoding="utf-8")
        except Exception:
            log_path = None
    try:
        message = (
            "Cambiador ha encontrado un error y no puede continuar.\n\n"
            + str(exc_value)
        )
        if log_path is not None:
            message += f"\n\nSe ha guardado el detalle completo en:\n{log_path}"
        messagebox.showerror("Error al iniciar Cambiador", message)
    except Exception:
        pass


if __name__ == "__main__":
    try:
        application = App()
        application.report_callback_exception = _report_startup_error
        application.mainloop()
    except Exception:
        _report_startup_error(*__import__("sys").exc_info())

# Build 1.80: marca de compilación independiente de prueba.
