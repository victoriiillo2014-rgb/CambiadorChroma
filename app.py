"""
Cambiador de estilo
-------------------
Prepara fotografías y un mensaje para editar imágenes manualmente en Gemini o ChatGPT.

Requisitos: Python 3.10+ y Pillow -> pip install Pillow
Ejecutar: python app.py
"""

import json
import queue
import threading
import hashlib
import subprocess
import os
# Esta distribución independiente usa su propia configuración y comienza limpia una sola vez.
os.environ.setdefault("CAMBIADOR_APP_VERSION", "1.90d")
# Cambiador 1.90d: tres envíos secuenciales con referencias y modificadores en su fase correspondiente.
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
from cambiador.referencias import ordered_package_files, attachment_reference_capacities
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
    """Ventana de progreso independiente y no modal; nunca bloquea Windows."""
    def __init__(self, parent, message="Estoy trabajando. Espera un momento…"):
        self.parent = parent
        palette = _main_window_palette(parent)
        self._background = palette["background"]
        self._foreground = palette["foreground"]
        self.win = tk.Toplevel(parent)
        self.win.title("Cambiador — proceso en curso")
        self.win.configure(bg=self._background)
        self.win.resizable(False, False)
        parent.update_idletasks()
        width, height = 560, 340
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 2)
        self.win.geometry(f"{width}x{height}+{x}+{y}")
        # La X minimiza la ventana: el análisis continúa y puede restaurarse desde la barra.
        self.win.protocol("WM_DELETE_WINDOW", self.win.iconify)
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
                icon_candidates = [
                    Path(getattr(sys, "_MEIPASS", app_folder())) / "icono.ico",
                    app_folder() / "icono.ico",
                    Path(__file__).resolve().parent / "icono.ico",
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
        content = tk.Frame(self.win, bg=self._background, padx=24, pady=20)
        content.pack(fill="both", expand=True)
        self.image_label = tk.Label(content, bg=self._background, bd=0)
        self.image_label.pack(pady=(4, 16))
        self.message_label = tk.Label(
            content, text=message, bg=self._background, fg=self._foreground,
            font=("Segoe UI", 12, "bold"), wraplength=480, justify="center",
        )
        self.message_label.pack(fill="x", padx=12, pady=(0, 12))
        ttk.Label(content, text="Puedes minimizar esta ventana y seguir usando Windows.").pack()
        self._animate(0)

    def exists(self):
        try:
            return bool(self.win.winfo_exists())
        except tk.TclError:
            return False

    def set_message(self, message):
        try:
            if self.exists():
                self.message_label.configure(text=message)
        except tk.TclError:
            pass

    def _animate(self, index):
        try:
            if not self.frames or not self.exists():
                return
            self.image_label.configure(image=self.frames[index])
            self._after_id = self.win.after(
                75, self._animate, (index + 1) % len(self.frames)
            )
        except tk.TclError:
            self._after_id = None

    def close(self):
        try:
            if self._after_id is not None and self.exists():
                self.win.after_cancel(self._after_id)
            if self.exists():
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
            text="VickIA está organizando todo. Ve pensando cuál será tu próximo proyecto…",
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
        # La ventana solo aparece cuando llega el primer mensaje real de progreso.
        # No se reinicia si otra acción entra en el bucle de eventos durante el análisis.
        if getattr(self, "_identity_preparation_active", False):
            return
        if not hasattr(self, "_busy_window"):
            self._busy_window = None

    def _set_busy_message(self, message):
        window = getattr(self, "_busy_window", None)
        if window is None or not window.exists():
            self._busy_window = AnimatedLoadingWindow(self, message)
        else:
            window.set_message(message)

    def _hide_busy(self):
        # Una acción reentrante no debe cerrar la ventana de progreso del análisis activo.
        if getattr(self, "_identity_preparation_active", False):
            return
        window = getattr(self, "_busy_window", None)
        self._busy_window = None
        if window is not None:
            window.close()

    def _prepare_identity_for_generation(self, full_order, include_hairstyle=True, include_visual_maps=True, continuation=False):
        """Analiza BASE y prepara PEINADO en un worker sin bloquear la interfaz."""
        from cambiador.preparador_identidad import (
            PreparationError, analyze_base_and_hair,
        )

        if getattr(self, "_identity_preparation_active", False):
            messagebox.showwarning(
                "Análisis en curso",
                "La preparación de identidad y cabello ya está trabajando. Espera a que termine.",
                parent=self,
            )
            return False

        self._identity_preparation_active = True
        self._identity_analysis = None
        self._prepared_base_image = None
        self._identity_is_continuation = continuation
        # Las imágenes se copian en el hilo de Tk; el worker recibe copias independientes.
        base_image = getattr(self, "_generation_base_image", self.slots["base"].image).copy()
        selected_hairstyle = getattr(self, "_generation_hairstyle_reference", None)
        if selected_hairstyle is None:
            selected_hairstyle = self.slots["peinado"].image
        if not include_hairstyle:
            selected_hairstyle = None
        hairstyle_image = selected_hairstyle.copy() if selected_hairstyle is not None else None
        selected_pose = None if continuation else getattr(self, "_generation_pose_reference", None)
        if selected_pose is None and not continuation:
            selected_pose = self.slots["pose"].image
        pose_image = selected_pose.copy() if include_visual_maps and selected_pose is not None else None
        selected_background = getattr(self, "_generation_background_reference", None)
        if selected_background is None:
            selected_background = self.slots["fondo"].image
        from cambiador.preparador_escenarios import build_scenario_plan
        scenario_plan = build_scenario_plan(
            has_pose=pose_image is not None,
            has_background=include_visual_maps and selected_background is not None,
        )
        background_image = (
            selected_background.copy()
            if include_visual_maps and scenario_plan.use_background_reference and selected_background is not None
            else None
        )
        messages = queue.Queue()
        outcome = {}

        def analyze():
            try:
                outcome["result"] = analyze_base_and_hair(
                    base_image,
                    hairstyle_image,
                    progress=lambda message: messages.put(("progress", message)),
                    pose_reference=pose_image,
                    background_reference=background_image,
                    include_visual_maps=include_visual_maps,
                    exclude_base_hair=continuation,
                )
            except Exception as exc:
                outcome["error"] = exc
            finally:
                messages.put(("finished", None))

        try:
            self._set_busy_message("Iniciando el análisis local de identidad y cabello…")
            worker = threading.Thread(
                target=analyze,
                name="Cambiador-analisis-identidad",
                daemon=True,
            )
            worker.start()

            finished = tk.BooleanVar(master=self, value=False)

            def process_messages():
                try:
                    while True:
                        kind, payload = messages.get_nowait()
                        if kind == "progress":
                            stage = getattr(self, "_progress_package_label", "Preparando generación")
                            self._set_busy_message(f"Cambiador — {stage} — {payload}")
                        elif kind == "finished":
                            finished.set(True)
                            return
                except queue.Empty:
                    pass
                try:
                    self.after(80, process_messages)
                except tk.TclError:
                    finished.set(True)

            self.after(40, process_messages)
            # wait_variable mantiene activo el bucle de eventos de Tk: la ventana
            # principal y las demás aplicaciones siguen siendo accesibles.
            self.wait_variable(finished)

            if "error" in outcome:
                raise outcome["error"]

            result = outcome["result"]
            # Si hay FONDO, nunca se adjunta su original nítido sin consentimiento.
            # POSE manda sobre FONDO cuando ambas existen; sin POSE, FONDO sigue
            # siendo la fuente de postura y solo se excluye su identidad facial.
            if include_visual_maps and scenario_plan.anonymize_background_person:
                prepared_background = result.get("prepared_background_reference")
                if prepared_background is None:
                    has_pose = pose_image is not None
                    if has_pose:
                        warning = (
                            "Cambiador no ha podido validar la segmentación de la persona de FONDO. "
                            "Si continúas, se adjuntará la fotografía original nítida. "
                            "Gemini deberá ignorar por completo a esa persona como fuente "
                            "humana: la postura saldrá exclusivamente de POSE y "
                            "FONDO servirá solo como escenario y se adaptará a la postura de POSE. "
                            "Puede ser necesario retocar manualmente la zona después."
                        )
                    else:
                        warning = (
                            "Cambiador no dispone de un método fiable para anonimizar a la persona de FONDO. "
                            "Si continúas, se adjuntará la fotografía original nítida. "
                            "Como no hay POSE, Gemini deberá tomar de esa persona "
                            "únicamente la postura corporal; ignorará su identidad, "
                            "rostro, rasgos y tono/subtono de piel. FONDO también aporta "
                            "el escenario. Puede ser necesario retocar manualmente la zona después."
                        )
                    proceed = messagebox.askyesno(
                        "La persona de FONDO sigue visible",
                        warning + "\n\n¿Quieres CONTINUAR con el paquete completo (Sí) o CANCELAR para corregir FONDO manualmente (No)?",
                        parent=self,
                        icon="warning",
                    )
                    if not proceed:
                        self._identity_analysis = None
                        return False
                    result["instruction"] += (
                        "\n\nAVISO IMPORTANTE SOBRE FONDO SIN DESENFOCAR: "
                        "La fotografía fondo.jpg se adjunta ORIGINAL y nítida porque "
                        "Cambiador no ha podido anonimizar a la persona. No afirmes que "
                        "está desenfocada ni intentes reconstruir esa zona como si lo estuviera. "
                        + (
                            "Como existe POSE, ignora por completo a la persona de FONDO "
                            "como referencia humana: no copies su postura, gestos, orientación "
                            "ni colocación corporal. Usa exclusivamente pose.jpg para la postura. "
                            "FONDO se adapta a ella como escenario. "
                            if has_pose else
                            "Al no existir POSE, extrae de la persona de FONDO únicamente "
                            "la postura corporal; descarta por completo su identidad, cara, "
                            "rasgos, expresión y tono/subtono de piel. BASE conserva la identidad. "
                        )
                        + "La persona visible puede requerir retoque manual posterior."
                    )
            self._prepared_base_image = result["prepared_base_image"] if include_visual_maps else None
            if include_visual_maps:
                prepared_background = result.get("prepared_background_reference")
                if prepared_background is not None:
                    background_item = next(
                        (item for item in full_order if item.get("filename") == "fondo.jpg"),
                        None,
                    )
                    if background_item is not None:
                        background_item["image"] = prepared_background
                        background_item["label"] = (
                            "Escenario FONDO con la persona original anonimizada; "
                            "la IA generativa externa reconstruirá la zona oculta"
                        )
                skin_item = {
                    "filename": "piel_base.jpg",
                    "label": "Guía técnica auxiliar enmascarada de identidad facial y piel original de BASE; no usar como composición",
                    "image": result["prepared_base_image"],
                }
                existing_skin = next((item for item in full_order if item.get("filename") == "piel_base.jpg"), None)
                if existing_skin is None:
                    full_order.append(skin_item)
                else:
                    existing_skin.update(skin_item)
                if continuation:
                    result["instruction"] = result["instruction"].replace(
                        "No hay referencia PEINADO: conserva el cabello de BASE tal como aparece, incluida su caída natural, raya, dirección, longitud, volumen, mechones y contorno. No inventes ni rediseñes nada.",
                        "Conserva exactamente el cabello que ya aparece en la imagen intermedia; no restaures ni rediseñes el cabello original de BASE."
                    )
                    result["instruction"] += (
                        "\n- piel_base.jpg es una guía auxiliar de rostro y piel; en esta continuación no incluye el cabello. "
                        "El cabello que aparece en IMAGEN 1 es la autoridad y debe conservarse exactamente. "
                        "No vuelvas al peinado original de BASE ni rediseñes el cabello ya generado."
                    )
                pose_item = next((item for item in full_order if item.get("filename") == "pose.jpg"), None)
                if pose_image is not None and pose_item is not None:
                    # La fotografía POSE es la única referencia de postura que se adjunta.
                    pose_item["image"] = pose_image.copy()
                    pose_item["label"] = "Fotografía original POSE — autoridad exclusiva para la postura corporal"
            prepared = result["prepared_hairstyle_reference"]
            if hairstyle_image is not None:
                matching = [
                    item for item in full_order
                    if str(item.get("filename", "")).casefold() in ("peinado.jpg", "peinado_continuacion.jpg")
                ]
                if matching:
                    # No sustituir la foto completa: conserva el contexto de caída
                    # y añade dos guías complementarias con funciones separadas.
                    matching[0]["image"] = hairstyle_image.copy()
                    matching[0]["label"] = "Fotografía original PEINADO — contexto completo de caída y distribución del cabello"
                elif continuation:
                    full_order.append({
                        "filename": "peinado_continuacion.jpg",
                        "label": "Fotografía original completa PEINADO para continuidad",
                        "image": hairstyle_image.copy(),
                    })
                else:
                    raise PreparationError(
                        "PREPARACIÓN DE LA REFERENCIA PEINADO",
                        "Hay una foto PEINADO seleccionada, pero no aparece en la lista de adjuntos.",
                    )
                from cambiador.preparador_peinado import prepare_hairstyle_face_grid_reference
                generated_face = {
                    "filename": "peinado_rostro_rejilla.jpg",
                    "label": "Guía PEINADO: rostro pixelizado con cuadrícula regular no identificativa; el cabello permanece intacto",
                    "image": prepare_hairstyle_face_grid_reference(hairstyle_image),
                }
                for generated in (generated_face,):
                    existing = next(
                        (item for item in full_order if item.get("filename") == generated["filename"]),
                        None,
                    )
                    if existing is None:
                        full_order.append(generated)
                    else:
                        existing.update(generated)
                result["instruction"] += (
                    "\n- peinado.jpg es la referencia principal y conserva la fotografía original completa, con todo el contexto de caída y distribución. "
                    "peinado_rostro_rejilla.jpg es el apoyo facial pixelizado para adaptar el cabello a la orientación y geometría aproximada de la cabeza; "
                    "no aporta identidad ni autoriza a copiar rasgos de la persona de PEINADO. La cuadrícula no afecta al pelo ni a la línea de nacimiento."
                )
                if continuation:
                    result["instruction"] += (
                        " Conserva el cabello ya generado en la imagen intermedia; no recuperes el cabello original de BASE."
                    )
            self._identity_analysis = result
            return True

        except PreparationError as exc:
            self._identity_analysis = None
            messagebox.showerror(
                "No se pudo analizar la persona BASE",
                f"{exc}\n\nNo se enviará el paquete para evitar una preparación incompleta.",
                parent=self,
            )
            return False
        except Exception as exc:
            self._identity_analysis = None
            messagebox.showerror(
                "Error durante el análisis de la persona BASE",
                f"Fallo inesperado ({type(exc).__name__}): {exc}\n\n"
                "No se enviará el paquete para evitar una preparación incompleta.",
                parent=self,
            )
            return False
        finally:
            self._identity_preparation_active = False


    def _identity_instruction(self, base_only=False):
        result = getattr(self, "_identity_analysis", None)
        if not result:
            return ""
        instruction = result["instruction"]
        if not base_only and result.get("prepared_base_image") is not None:
            if getattr(self, "_identity_is_continuation", False):
                prefix = (
                    "CONTINUACIÓN: IMAGEN 1 ES EL RESULTADO INTERMEDIO DE LA PARTE ANTERIOR y es la base de composición que debes continuar. "
                    "piel_base.jpg es únicamente una guía auxiliar de identidad facial y tono de piel original de BASE; no la uses como lienzo ni sustituyas con ella la imagen intermedia.\n\n"
                )
            else:
                prefix = (
                    "IMPORTANTE: original.jpg / mono.jpg es la fotografía BASE completa y original. Es la autoridad de composición, escena, postura y contexto visual cuando no hay otras referencias. piel_base.jpg es únicamente una guía técnica auxiliar enmascarada para reforzar identidad facial y piel; no sustituye a BASE, no es un lienzo y sus zonas grises no contienen información.\n\n"
                )
            instruction = prefix + instruction
        if base_only:
            marker = "- Cabello analizado en "
            if marker in instruction:
                instruction = instruction.split(marker, 1)[0]
            instruction = instruction.replace(
                "Consérvalos exactamente salvo que el usuario haya seleccionado "
                "expresamente un cambio de tono/subtono; en ese caso aplica solo ese cambio y no copies el tono "
                "de ninguna otra persona o referencia.",
                "En este paso previo VickIA conserva exactamente el tono y subtono originales de BASE; "
                "cualquier cambio de piel seleccionado se aplica únicamente en el flujo normal posterior."
            )
            instruction += (
                "En este paso previo VickIA conserva exactamente el cabello original de BASE; "
                "no se aplica todavía ninguna referencia PEINADO.\n"
            )
        return "\n\n" + instruction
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
        title = ttk.Label(top, text="CAMBIADOR, by VickIA", font=("Segoe UI", 16, "bold"))
        title.grid(row=0, column=0, sticky="w", pady=(0, 8))
        bar = ttk.Frame(top)
        bar.grid(row=1, column=0, sticky="ew")
        # Orden de trabajo: empezar, recuperar, generar y guardar; después, accesos auxiliares.
        ttk.Button(bar, text="✨ Nuevo diseño", style="Top.TButton", command=self.clear_all).pack(side="left", padx=(0, 3))
        ttk.Button(bar, text="🧩 Precargar", style="Top.TButton", command=self.precargar_diseno).pack(side="left", padx=(0, 3))
        self.btn = ttk.Button(
            bar, text="📋 Generar", style="Big.TButton",
            command=self.copy_instructions,
        )
        self.btn.pack(side="left", padx=(0, 10))
        ttk.Button(bar, text="💾 Guardar diseño", style="Top.TButton", command=self.save_design_as).pack(side="left", padx=(0, 3))
        ttk.Button(bar, text="Abrir Google IA", style="Top.TButton",
                   command=lambda: __import__("webbrowser").open_new_tab("https://www.google.com/webhp?hl=es")).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="🎨 Estilo", style="Top.TButton", command=self.open_image_style_dialog).pack(side="left", padx=(0, 3))
        ttk.Button(bar, text="🖼 Referencias actuales", style="Top.TButton",
                   command=self.open_current_references).pack(side="left", padx=(0, 3))
        self.catalogador_button = ttk.Button(
            bar,
            text="Catalogador OK" if self.cfg.get("catalogador_exe") and Path(self.cfg.get("catalogador_exe", "")).is_file() else "Catalogador",
            style="Top.TButton", command=self.configure_catalogador,
        )
        self.catalogador_button.pack(side="left", padx=(0, 3))
        self.recortadora_button = ttk.Button(
            bar,
            text="Recortadora OK" if self.cfg.get("recortadora_exe") and Path(self.cfg.get("recortadora_exe", "")).is_file() else "Recortadora",
            style="Top.TButton", command=self.configure_recortadora,
        )
        self.recortadora_button.pack(side="left", padx=(0, 3))
        ttk.Button(bar, text="⚙ Ajustes", style="Top.TButton", command=self.open_initial_settings).pack(side="left", padx=(0, 3))
        # Bitácora permanece en el extremo derecho.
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

        # Compatibilidad con diseños antiguos: ya no se necesitan casillas
        # «No modificar uñas». Sin referencia, las uñas originales se conservan
        # automáticamente; las referencias específicas solo modifican las uñas.
        self.keep_hand_nails_var = tk.BooleanVar(value=False)
        self.keep_foot_nails_var = tk.BooleanVar(value=False)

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
            text="POSE determina la postura completa. Si también hay FONDO, el escenario y su perspectiva se adaptan a POSE; nunca se modifica la postura para encajarla en muebles, escalones u obstáculos.",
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

        # En solicitudes limitadas a uñas, este mismo panel sustituye los ajustes de pelo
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
        # El estado inicial limpio sirve de referencia para detectar cambios sin guardar.
        self._saved_design_fingerprint = self._design_fingerprint()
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

    def configure_recortadora(self):
        """Vincula Recortadora Convertible.exe o abre directamente la aplicación ya vinculada."""
        current = self.cfg.get("recortadora_exe", "")
        if current and Path(current).is_file() and Path(current).name.casefold() == "recortadora convertible.exe":
            try:
                subprocess.Popen([str(Path(current).resolve())], cwd=str(Path(current).resolve().parent))
                self.status.configure(text="Recortadora Convertible abierta. Cambiador sigue disponible.")
            except Exception as exc:
                messagebox.showerror("No se pudo abrir Recortadora", str(exc), parent=self)
            return

        installed = messagebox.askyesno(
            "Recortadora",
            "¿Tienes instalada Recortadora Convertible?",
            parent=self, default="no",
        )
        if not installed:
            self.cfg["recortadora_instalada"] = False
            self.cfg.pop("recortadora_exe", None)
            if save_config(self.cfg):
                self.recortadora_button.configure(text="Recortadora")
                self.status.configure(text="Recortadora: no vinculada.")
            return

        selected = filedialog.askopenfilename(
            parent=self,
            title="Selecciona Recortadora Convertible.exe",
            initialdir=str(Path(current).parent) if current and Path(current).parent.is_dir() else str(Path.home()),
            filetypes=[("Recortadora Convertible", "Recortadora Convertible.exe"), ("Ejecutables", "*.exe")],
        )
        if not selected:
            return
        exe = Path(selected).resolve()
        if not exe.is_file() or exe.name.casefold() != "recortadora convertible.exe":
            messagebox.showerror(
                "No se pudo vincular Recortadora",
                "Selecciona el archivo exacto «Recortadora Convertible.exe».",
                parent=self,
            )
            return
        self.cfg["recortadora_instalada"] = True
        self.cfg["recortadora_exe"] = str(exe)
        if not save_config(self.cfg):
            messagebox.showerror("Recortadora", "No se pudo guardar la vinculación.", parent=self)
            return
        self.recortadora_button.configure(text="Recortadora OK")
        self.status.configure(text="Recortadora vinculada. Pulsa «Recortadora OK» para abrirla.")
        messagebox.showinfo(
            "Recortadora vinculada",
            "Recortadora Convertible se ha vinculado correctamente.",
            parent=self,
        )

    def _current_reference_items(self):
        """Devuelve exclusivamente las imágenes que están cargadas en el diseño actual."""
        items = []
        for key, slot in self.slots.items():
            if key in ("tatuajes", "maquillaje"):
                continue
            image = getattr(slot, "image", None)
            if image is not None:
                title = dict(SLOTS).get(key, key.replace("_", " ").title())
                items.append((title, image))
        if self.skin_reference_image is not None:
            items.append(("Referencia auxiliar de piel", self.skin_reference_image))
        for index, item in enumerate(self.accessories, 1):
            if item.get("image") is not None:
                label = item.get("label") or item.get("kind") or f"Accesorio {index}"
                items.append((f"Accesorio · {label}", item["image"]))
        for index, item in enumerate(self.tattoos, 1):
            if item.get("image") is not None:
                label = item.get("detail") or item.get("location") or f"Tatuaje {index}"
                items.append((f"Tatuaje · {label}", item["image"]))
        for index, item in enumerate(self.makeup_references, 1):
            if item.get("image") is not None:
                label = item.get("label") or f"Maquillaje {index}"
                items.append((f"Maquillaje · {label}", item["image"]))
        return items

    def _copy_current_reference(self, image, label):
        """Copia la imagen de referencia como imagen de Windows, lista para pegar."""
        try:
            from cambiador.portapapeles import publish_image_to_clipboard
            publish_image_to_clipboard(image)
            self.status.configure(text=f"Referencia copiada: {label}. Ya puedes pegarla en Google IA.")
        except Exception as exc:
            messagebox.showerror("No se pudo copiar la referencia", str(exc), parent=self)

    def open_current_references(self):
        """Muestra en una ventana compacta únicamente las referencias cargadas."""
        items = self._current_reference_items()
        win = tk.Toplevel(self)
        win.title("Referencias actuales")
        win.transient(self)
        rows_needed = max(1, (len(items) + 2) // 3)
        window_height = max(240, min(520, 150 + rows_needed * 145))
        win.minsize(430, 240)
        win.geometry(f"500x{window_height}")
        win.columnconfigure(0, weight=1)
        win.rowconfigure(1, weight=1)

        ttk.Label(
            win,
            text="Aquí tienes las fotos por si Google necesita ayuda",
            font=("Segoe UI", 10, "bold"),
            anchor="center",
            wraplength=460,
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))

        body = ttk.Frame(win, padding=(10, 0, 10, 4))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)
        canvas = tk.Canvas(body, highlightthickness=0, borderwidth=0)
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        grid = ttk.Frame(canvas)
        window_id = canvas.create_window((0, 0), window=grid, anchor="nw")

        def sync_grid(_event=None):
            canvas.itemconfigure(window_id, width=canvas.winfo_width())
            canvas.configure(scrollregion=canvas.bbox("all"))

        grid.bind("<Configure>", sync_grid)
        canvas.bind("<Configure>", sync_grid)

        if not items:
            ttk.Label(grid, text="No hay referencias subidas en este diseño.").grid(
                row=0, column=0, padx=12, pady=18, sticky="w"
            )
        else:
            for index, (label, image) in enumerate(items):
                row, column = divmod(index, 3)
                card = ttk.LabelFrame(grid, text=label, padding=5)
                card.grid(row=row, column=column, padx=4, pady=4, sticky="nsew")
                thumbnail = image.copy().convert("RGB")
                thumbnail.thumbnail((132, 96), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(thumbnail, master=win)
                preview = ttk.Label(card, image=photo, anchor="center")
                preview.image = photo
                preview.pack(fill="both", expand=True, pady=(0, 4))
                ttk.Button(
                    card, text="Copiar",
                    command=lambda ref_image=image, ref_label=label: self._copy_current_reference(ref_image, ref_label),
                ).pack(fill="x")
            for column in range(3):
                grid.columnconfigure(column, weight=1, uniform="reference_cards")

        footer = ttk.Frame(win, padding=(10, 6, 10, 10))
        footer.grid(row=2, column=0, sticky="ew")
        ttk.Button(footer, text="Volver", command=win.destroy).pack(anchor="center")
        win.bind("<Escape>", lambda _event: win.destroy())
        self._center_window(win, self)

    def _catalogador_destination(self, exe_value=None):
        """Obtiene la carpeta de destino correspondiente en Catalogador."""
        exe_value = exe_value or self.cfg.get("catalogador_exe", "")
        if not exe_value:
            raise FileNotFoundError("Catalogador no está vinculado.")
        exe = Path(exe_value).expanduser()
        if not exe.is_file():
            raise FileNotFoundError("No se encuentra Catalogador.exe.")
        repository = exe.parent / "Repositorio de fotos"
        if not repository.is_dir():
            raise FileNotFoundError(
                "No se encuentra la carpeta «Repositorio de fotos» junto a Catalogador.exe."
            )
        return repository.resolve()

    def select_catalogador_reference(self, category=None, subcategory=None):
        """Abre la subcarpeta exacta indicada por la configuración real de Catalogador."""
        exe_value = self.cfg.get("catalogador_exe", "")
        if not self.cfg.get("catalogador_instalado") or not exe_value:
            return False, None
        try:
            repository = self._catalogador_destination(exe_value)
        except Exception as exc:
            messagebox.showwarning(
                "Catalogador no disponible",
                f"No se puede leer la carpeta de destino de Catalogador 1.03f.\n\n{exc}",
                parent=self,
            )
            return True, None
        if not messagebox.askyesno(
            "Banco de imágenes",
            "¿Quieres elegir la fotografía desde el banco de imágenes de Catalogador?",
            parent=self, default="no",
        ):
            return False, None

        wardrobe_folders = {
            "ropa": {
                "Vestido": "vestido", "Conjunto de dos prendas": "conjunto_dos_prendas",
                "Traje de baño": "traje_de_bano", "Conjunto deportivo": "conjunto_deportivo",
                "Mono": "mono", "Body": "body", "Otros": "otros",
            },
            "parte_arriba": {
                "Camiseta": "camiseta", "Top": "top", "Polo": "polo", "Blusa": "blusa",
                "Camisa": "camisa", "Body": "body", "Chaleco": "chaleco", "Jersey": "jersey",
                "Sudadera": "sudadera", "Chaqueta": "chaqueta", "Abrigo": "abrigo", "Otra": "otra",
            },
            "parte_abajo": {
                "Shorts": "shorts", "Pantalón corto": "pantalon_corto", "Falda": "falda",
                "Pantalón": "pantalon", "Leggings": "leggings", "Mallas": "mallas", "Otra": "otra",
            },
        }
        if category in wardrobe_folders:
            subfolder = wardrobe_folders[category].get(subcategory)
            if not subfolder:
                messagebox.showwarning(
                    "Falta el tipo de prenda",
                    "Selecciona primero el tipo de prenda para abrir su subcategoría exacta en Catalogador.",
                    parent=self,
                )
                return True, None
            initial_folder = repository / category / subfolder
        elif category in ("Facial completo", "Rostro", "Ojos", "Labios"):
            makeup_key = {
                "Facial completo": "facial_completo", "Rostro": "rostro",
                "Ojos": "ojos", "Labios": "labios",
            }[category]
            initial_folder = repository / "maquillaje" / makeup_key
        elif category in (
            "Complementos de cabeza", "Complementos de pelo", "Gafas", "Pendientes",
            "Piercing", "Collares", "Reloj", "Pulseras", "Anillos", "Bolsos y riñoneras",
            "Cinturones", "Guantes", "Tobilleras", "Medias", "Calcetines", "Tatuaje",
        ):
            accessory_key = {
                "Complementos de cabeza": "complementos_cabeza",
                "Complementos de pelo": "complementos_pelo",
                "Gafas": "gafas", "Pendientes": "pendientes", "Piercing": "piercing",
                "Collares": "collares", "Reloj": "reloj", "Pulseras": "pulseras",
                "Anillos": "anillos", "Bolsos y riñoneras": "bolsos_rinoneras", "Cinturones": "cinturones",
                "Guantes": "guantes", "Tobilleras": "tobilleras",
                "Medias": "medias", "Calcetines": "calcetines", "Tatuaje": "tatuaje",
            }[category]
            initial_folder = repository / "accesorios" / accessory_key
        elif category == "tatuajes":
            initial_folder = repository / "tatuajes"
        elif category in ("peinado", "unas_manos", "unas_pies", "fondo", "pose", "calzado"):
            initial_folder = repository / category
            if category == "fondo":
                count = int(getattr(self, "background_person_count", 1) or 1)
                initial_folder /= "varias_personas" if count > 1 else "una_persona"
        else:
            messagebox.showwarning(
                "Categoría de Catalogador no reconocida",
                f"No hay una subcategoría configurada para «{category}». No se abrirá la carpeta raíz del catálogo.",
                parent=self,
            )
            return True, None

        if not initial_folder.is_dir():
            messagebox.showwarning(
                "Subcategoría no disponible",
                f"No existe la carpeta configurada para esta selección:\n{initial_folder}\n\n"
                "Comprueba la estructura del catálogo en Catalogador 1.03f. No se abrirá una carpeta genérica.",
                parent=self,
            )
            return True, None
        selected = filedialog.askopenfilename(
            parent=self, title="Elegir imagen del Catalogador", initialdir=str(initial_folder),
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

    def _design_fingerprint(self):
        """Calcula una huella estable del contenido editable y de todas sus imágenes."""
        state, images = self._design_state()
        digest = hashlib.sha256(
            json.dumps(state, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
        )
        for name in sorted(images):
            digest.update(name.encode("utf-8"))
            digest.update(images[name])
        return digest.hexdigest()

    def _has_unsaved_design_changes(self):
        """Compara el diseño visible con el último estado guardado o precargado."""
        saved = getattr(self, "_saved_design_fingerprint", None)
        if saved is None:
            return True
        try:
            return self._design_fingerprint() != saved
        except Exception:
            # Ante cualquier duda se protege el trabajo y se pregunta antes de borrarlo.
            return True

    def save_design_as(self):
        """Guarda el diseño actual con un nombre elegido por el usuario."""
        from cambiador.disenos import write_design_archive
        root_value = self.cfg.get("directorios", {}).get("disenos", str(app_folder() / "Diseños"))
        if not root_value:
            messagebox.showerror("Guardar diseño", "No hay una carpeta de Diseños configurada.", parent=self)
            return False
        name = _CambiadorQueryString(
            "Guardar diseño",
            "Escribe un nombre para este diseño:",
            parent=self,
        ).result
        if name is None:
            return False
        name = re.sub(r'[<>:"/\\|?*]+', "_", name).strip(" ._")
        if not name:
            messagebox.showwarning("Nombre no válido", "Escribe un nombre de diseño válido.", parent=self)
            return False
        root = Path(root_value).expanduser()
        try:
            root.mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            messagebox.showerror("No se pudo guardar el diseño", str(exc), parent=self)
            return False
        path = root / f"{name}.cdesign"
        if path.exists() and not messagebox.askyesno(
            "Sobrescribir diseño",
            f"Ya existe «{name}». ¿Quieres reemplazarlo?",
            parent=self, default="no",
        ):
            return False
        state, images = self._design_state()
        try:
            write_design_archive(path, state, images)
            self._saved_design_fingerprint = self._design_fingerprint()
            self.status.configure(text=f"Diseño guardado: {path.name}")
            messagebox.showinfo(
                "Diseño guardado",
                "Diseño guardado.",
                parent=self,
            )
            return True
        except Exception as exc:
            messagebox.showerror("No se pudo guardar el diseño", str(exc), parent=self)
            return False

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
            self.base_is_normal = bool(state.get("base_is_normal", False))
            self.base_description = state.get("base_description", "")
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
            self._saved_design_fingerprint = self._design_fingerprint()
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
        catalogador_subcategory = kwargs.pop("catalogador_subcategory", None)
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
            use_bank, catalogador_path = self.select_catalogador_reference(
                catalogador_category, catalogador_subcategory
            )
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
        self.base_is_normal = state["base_is_normal"]
        self.base_description = state["base_description"]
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
        win.geometry("1040x720")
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

        ttk.Label(
            frame,
            text="Modelos y Prompts es una carpeta fija gestionada automáticamente. Imágenes y Diseños mantienen sus opciones actuales.",
            wraplength=930,
        ).pack(anchor="w", pady=(10, 4))

        buttons = ttk.Frame(frame)
        buttons.pack(anchor="e", pady=(10, 0))

        def save_initial_settings(close_window=True):
            # Guardado explícito y transaccional: no cambia la configuración
            # activa hasta que el archivo se haya escrito correctamente.
            candidate = dict(self.cfg)
            candidate["ajustes_iniciales"] = {
                key: bool(var.get()) for key, var in variables.items()
            }
            candidate["vestido_tipo_mono"] = mono_type_var.get()
            candidate["vestido_color_chroma"] = mono_color_var.get()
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
            if current_values != original_values or current_mono_values != original_mono_values:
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

    def _confirm_unsaved_design_before_new(self):
        """Presenta acciones explícitas para guardar, descartar o cancelar."""
        win = tk.Toplevel(self)
        win.title("Cambios sin guardar")
        win.transient(self)
        win.resizable(False, False)
        result = tk.StringVar(master=win, value="cancel")
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(
            frame,
            text="Hay cambios sin guardar. ¿Quieres guardar el diseño actual antes de empezar uno nuevo?",
            wraplength=390,
            justify="center",
        ).pack(fill="x", pady=(0, 14))

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x")

        def finish(choice):
            result.set(choice)
            win.destroy()

        ttk.Button(
            buttons, text="Guardar y empezar nuevo",
            command=lambda: finish("save"),
        ).pack(fill="x", pady=2)
        ttk.Button(
            buttons, text="Empezar sin guardar",
            command=lambda: finish("discard"),
        ).pack(fill="x", pady=2)
        ttk.Button(
            buttons, text="Cancelar",
            command=lambda: finish("cancel"),
        ).pack(fill="x", pady=(6, 0))
        win.protocol("WM_DELETE_WINDOW", lambda: finish("cancel"))
        win.bind("<Escape>", lambda _event: finish("cancel"))
        self._center_window(win, self)
        win.grab_set()
        self.wait_variable(result)
        return result.get()

    def clear_all(self):
        """Comienza un diseño nuevo y protege los cambios que aún no se han guardado."""
        if self._has_unsaved_design_changes():
            choice = self._confirm_unsaved_design_before_new()
            if choice == "cancel":
                return
            if choice == "save" and not self.save_design_as():
                # Si el usuario cancela el guardado o este falla, se conserva el diseño actual.
                return
        # Si no hay cambios pendientes, se inicia el diseño nuevo sin un aviso innecesario.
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
        self._saved_design_fingerprint = self._design_fingerprint()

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
            base_people_enabled = has_base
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
        """Guarda la fuente elegida para el tono de piel en esta configuración."""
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
            self.upper_clothing_var.get() in ("Camiseta", "Top", "Sudadera")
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
        progress_message = (
            "Cambiador está preparando el flujo normal y sus mapas técnicos..."
            if getattr(self, "_skip_vickia_preparation", True)
            else "Cambiador está preparando el paso previo VickIA..."
        )
        ttk.Label(
            frame,
            text=progress_message,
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
        """Genera un paquete único o varias partes sin superar 10 archivos por parte."""
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero la fotografía de PERSONA.", parent=self)
            getattr(self, "_close_generation_wait", lambda: None)()
            return
        # Copias maestras: las referencias pueden desaparecer temporalmente al dividir paquetes.
        self._generation_base_image = self.slots["base"].image.copy()
        self._generation_hairstyle_reference = self.slots["peinado"].image.copy() if self.slots["peinado"].image is not None else None
        self._generation_pose_reference = self.slots["pose"].image.copy() if self.slots["pose"].image is not None else None
        self._generation_background_reference = self.slots["fondo"].image.copy() if self.slots["fondo"].image is not None else None
        self._generation_has_hairstyle = self._generation_hairstyle_reference is not None
        self._skip_vickia_preparation = not messagebox.askyesno(
            "Modo VickIA?",
            "¿Quieres activar el protocolo de preparación VickIA antes de generar?",
            parent=self,
        )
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

        # PERSONA conserva la preparación técnica de fotos con ropa, pero no ofrece
        # una elección de modalidad. Las peticiones limitadas a uñas se resuelven
        # automáticamente cuando solo hay referencias/ajustes de uñas.
        hand_mode = self._is_persona_nail_only_request()
        hair_mode = (
            (self.base_is_normal and self.base_description.lower() == "solo peinado")
            or self._is_persona_hair_only_request()
        )
        # Si el usuario confirma «Modo VickIA», el paso previo debe ejecutarse
        # independientemente de la etiqueta histórica de vestuario de la BASE.
        # La ruta normal se prepara después dentro de _copy_clothed_base_two_step.
        if not getattr(self, "_skip_vickia_preparation", False):
            return self._copy_clothed_base_two_step(references)

        reference_count = len(references)
        generated_identity_references = 1 + int(self.slots["peinado"].image is not None)
        total_photo_count = reference_count + generated_identity_references + 1
        first_capacity, continuation_capacity = attachment_reference_capacities(
            first_fixed_attachments=3,
            first_reserved_attachments=0,
            continuation_fixed_attachments=1,
            continuation_reserved_attachments=0,
        )
        reference_descriptors = " ".join(
            str(item.get("filename", "")) + " " + str(item.get("label", ""))
            for item in references
        ).casefold()
        has_later_phase_references = any(
            token in reference_descriptors
            for token in (
                "ropa", "prenda", "vestuario", "calzado", "zapato",
                "uñas", "unas_", "nail", "tono_piel", "accesorio", "complemento",
                "tatuaje", "maquillaje", "extra",
            )
        )
        phase2_defaults = {
            "chest_var": (CHEST_OPTIONS[0],),
            "figure_var": (FIGURE_OPTIONS[0],),
            "height_var": (HEIGHT_OPTIONS[0],),
            "build_var": (BUILD_OPTIONS[0],),
            "skin_tone_var": (SKIN_OPTIONS[0],),
            "clothing_var": ("Otros",),
            "upper_clothing_var": (UPPER_CLOTHING_TYPES[0],),
            "lower_clothing_var": (LOWER_CLOTHING_TYPES[0],),
            "garment_length_var": (AUTO,),
            "sleeves_var": (AUTO,),
        }
        has_phase2_modifiers = any(
            hasattr(self, name) and getattr(self, name).get() not in defaults
            for name, defaults in phase2_defaults.items()
        ) or bool(
            self.nail_description()
            or self.bare_legs_var.get()
            or self.avoid_cleavage_var.get()
            or self.crop_mode_var.get()
            or any(
                self.check_vars.get(key) is not None and self.check_vars[key].get()
                for key in ("sin_bulto", "sin_vello", "sin_vello_facial", "piel_suave", "reducir_falda_shorts")
            )
        )
        extra_widget = getattr(self, "extra", None)
        has_phase3_modifiers = bool(
            (self.check_vars.get("maquillaje_natural") is not None and self.check_vars["maquillaje_natural"].get())
            or (extra_widget is not None and extra_widget.get("1.0", "end").strip())
        )
        requires_multi_phase = has_later_phase_references or has_phase2_modifiers or has_phase3_modifiers
        if total_photo_count <= first_capacity and not requires_multi_phase:
            return self._copy_instructions_single()
        accepted = messagebox.askokcancel(
            "Generación en varias partes",
            f"Hay {total_photo_count} fotografías contando BASE y las referencias auxiliares de identidad. "
            "Cambiador organizará los envíos en las fases que correspondan: PERSONA, VESTUARIO Y UÑAS "
            "y DETALLES VARIOS, sin superar el máximo de 10 archivos por envío.\n\n"
            "El primer envío incluye Texto_1_Reglas_generales.txt, Complemento_Integridad_Visual.txt, "
            "mensaje.txt, BASE y las referencias de PERSONA. Los siguientes continúan sobre la imagen generada "
            "y adjuntan únicamente las referencias y ajustes de su fase.\n\n"
            "FORMATO DE IMAGEN: Gemini genera normalmente las imágenes en WEBP y Google IA en JPG. "
            "Ambos formatos están contemplados, así que puedes continuar con la herramienta elegida sin convertir manualmente la imagen.\n\n"
            "¿Quieres preparar los envíos?",
            parent=self,
        )
        if not accepted:
            getattr(self, "_close_generation_wait", lambda: None)()
            return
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
            self._progress_package_label = "Preparando paquete común"
            self._set_busy_message("Preparando paquete común — analizando rostro e identidad de BASE…")
            if not self._prepare_identity_for_generation(full_order, include_visual_maps=True):
                return
            # piel_base.jpg y peinado_rostro_rejilla.jpg se incorporan una sola vez
            # en PERSONA. No se generan ni adjuntan mapas o esqueletos de postura.
            parts = self.build_prompts_multi_phase(
                full_order,
                first_reserved_attachments=0,
                # Las continuaciones usan la imagen intermedia y no repiten
                # PEINADO, su rejilla, POSE, FONDO ni piel_base.jpg.
                continuation_reserved_attachments=0,
            )
            refreshed_parts = []
            for phase_index, (prompt, order) in enumerate(parts, start=1):
                if phase_index == 1:
                    # El análisis facial, piel_base.jpg y las REALITY RULES se
                    # preparan una sola vez y se adjuntan en PERSONA.
                    prompt = prompt + self._identity_instruction()
                else:
                    # La imagen 1 de cada continuación es el resultado REAL de la
                    # fase anterior. No volver a analizar BASE ni reintroducir sus
                    # referencias auxiliares: eso rompería la continuidad visual.
                    prompt += (
                        "\n\nCONTINUIDAD DE REALITY RULES: sigue aplicando íntegramente "
                        "todas las REALITY RULES y reglas de fidelidad recibidas en la parte 1: PERSONA. "
                        "No las sustituyas ni las relajes. Conserva identidad, rostro, tono y subtono "
                        "de piel, anatomía, proporciones, pose y escena ya resueltos en la imagen 1. "
                        "Edita únicamente las categorías seleccionadas en esta parte y conserva "
                        "todo lo demás sin cambios."
                    )
                refreshed_parts.append((prompt, order))
            parts = refreshed_parts
            if len(parts) < 2:
                raise RuntimeError("La generación no necesita dividirse en varias partes.")
            flattened = [item["filename"] for _prompt, order in parts for item in order if item.get("filename") not in {"piel_base.jpg", "peinado_continuacion.jpg", "peinado_rostro_rejilla.jpg"}]
            generated_reference_names = {"piel_base.jpg", "peinado_continuacion.jpg", "peinado_rostro_rejilla.jpg"}
            expected = [item["filename"] for item in full_order if item.get("filename") not in generated_reference_names]
            # La referencia pose.jpg puede adelantarse deliberadamente a la parte 1.
            # Validamos que se conserven todas las referencias, sin exigir el orden previo.
            if sorted(flattened) != sorted(expected):
                raise RuntimeError(
                    "La distribución no conserva exactamente las referencias originales. "
                    f"Esperadas: {expected}; obtenidas: {flattened}"
                )
            if pose_expected and (
                not parts or not any(item.get("filename") == "pose.jpg" for item in parts[0][1])
            ):
                raise RuntimeError(
                    "La referencia de pose está activada, pero pose.jpg no está incluida en la parte 1."
                )
            if pose_expected and flattened.count("pose.jpg") != 1:
                raise RuntimeError(
                    "La referencia de pose está activada, pero pose.jpg no se conserva exactamente "
                    "una vez al repartir las fotografías entre las partes."
                )
            # Igual que en el planificador: las referencias técnicas ya forman
            # parte de cada order y no deben descontarse de nuevo como reservas.
            first_capacity, continuation_capacity = attachment_reference_capacities(
                first_reserved_attachments=0,
                continuation_reserved_attachments=0,
            )
            for index, (_prompt, order) in enumerate(parts):
                reference_limit = first_capacity if index == 0 else continuation_capacity
                if len(order) > reference_limit:
                    raise RuntimeError(
                        f"La parte {index + 1} supera su capacidad calculada de {reference_limit} referencias."
                    )
                attached_files = len(order) + (4 if index == 0 else 2)
                if attached_files > 10:
                    raise RuntimeError(
                        f"La parte {index + 1} necesitaría {attached_files} archivos; el máximo permitido es 10."
                    )

            package_dir = create_model_package(self.cfg)
            self._pending_package_cleanup = package_dir
            phase_dirs = []
            for part_number, (prompt, order) in enumerate(parts, start=1):
                phase_dir = package_dir / f"Parte_{part_number}"
                phase_dir.mkdir(parents=True, exist_ok=False)
                phase_dirs.append(phase_dir)
                if part_number == 1:
                    self.write_general_visual_rules_files(phase_dir)
                if part_number == 1:
                    base_filename = (
                        "original.jpg" if self.base_is_normal or self._is_persona_nail_only_request() else "mono.jpg"
                    )
                    self.slots["base"].image.convert("RGB").save(
                        phase_dir / base_filename, "JPEG", quality=100, subsampling=0, optimize=True
                    )
                for item in order:
                    item["image"].convert("RGB").save(
                        phase_dir / item["filename"], "JPEG", quality=100, subsampling=0, optimize=True
                    )
                (phase_dir / "mensaje.txt").write_text(prompt, encoding="utf-8")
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
        self.status.configure(text=f"{len(parts)} partes preparadas en: {package_dir}")
        phase_names = getattr(self, "_last_multi_phase_names", [])
        step_labels = []
        for index, (_prompt, order) in enumerate(parts):
            phase_name = phase_names[index] if index < len(phase_names) else f"PARTE {index + 1}"
            names = [str(item.get("filename", "")).casefold() for item in order]
            labels = [str(item.get("label", "")).casefold() for item in order]
            joined = " ".join(names + labels)
            if phase_name == "PERSONA":
                categories = ["BASE"]
                if "piel_base.jpg" in joined:
                    categories.append("PIEL BASE")
                if "peinado" in joined:
                    categories.append("PEINADO")
                if "peinado_rostro_rejilla.jpg" in joined:
                    categories.append("REJILLA PEINADO")
                for token, label in (("pose", "POSE"), ("fondo", "FONDO"), ("expres", "EXPRESIÓN")):
                    if token in joined and label not in categories:
                        categories.append(label)
            elif phase_name == "VESTUARIO":
                categories = []
                if any(token in joined for token in ("ropa", "prenda", "vestuario")):
                    categories.append("ROPA")
                if any(token in joined for token in ("calzado", "zapato", "footwear")):
                    categories.append("CALZADO")
                if any(token in joined for token in ("uñas", "unas_", "nail")) or self.nail_description():
                    categories.append("UÑAS")
                if any(token in joined for token in ("complementos de pelo", "complementos_pelo", "accesorio_cabello")):
                    categories.append("COMPLEMENTOS DE PELO")
                if not categories:
                    categories = ["MODIFICADORES CORPORALES"]
            else:
                categories = []
                if any(token in joined for token in ("accesorio", "complemento", "gafas", "collar", "pulsera", "anillo", "bolso")):
                    categories.append("ACCESORIOS")
                if (
                    any(token in joined for token in ("maquillaje", "makeup"))
                    or (self.check_vars.get("maquillaje_natural") is not None and self.check_vars["maquillaje_natural"].get())
                ):
                    categories.append("MAQUILLAJE")
                if any(token in joined for token in ("tatuaje", "tattoo")):
                    categories.append("TATUAJES")
                if any(token in joined for token in ("extra",)):
                    categories.append("OTROS EXTRAS")
                if not categories:
                    categories = ["OTROS EXTRAS"]
            detail = ", ".join(categories)
            display_phase_name = {
                "PERSONA": "PERSONA",
                "VESTUARIO": "VESTUARIO Y UÑAS",
                "DETALLES": "DETALLES VARIOS",
            }.get(phase_name, phase_name)
            step_labels.append(f"Copiar PARTE {index + 1}: {display_phase_name} ({detail})")
        self._show_multi_phase_window(package_dir, phase_dirs, parts, step_labels=step_labels)

    def _copy_phase_to_clipboard(self, phase_dir, prompt, references, step_number, manual_step_numbers=(1,)):
        """Copia el prompt y las fotografías de una parte en el orden exacto del mensaje."""
        try:
            if os.name == "nt":
                files = []
                rules_paths = (
                    phase_dir / "Texto_1_Reglas_generales.txt",
                    phase_dir / "Complemento_Integridad_Visual.txt",
                )
                if step_number in manual_step_numbers:
                    for rules_path in rules_paths:
                        if not rules_path.is_file():
                            raise OSError(f"Falta el documento obligatorio {rules_path.name} en PERSONA.")
                        files.append(str(rules_path))
                elif any(rules_path.is_file() for rules_path in rules_paths):
                    raise OSError("Las partes 2 y 3 no deben repetir los TXT de reglas de PERSONA.")
                message_path = phase_dir / "mensaje.txt"
                if not message_path.is_file():
                    raise OSError("Falta mensaje.txt en esta parte.")
                if step_number in manual_step_numbers:
                    files.append(str(message_path))
                base_path = next(
                    (phase_dir / name for name in ("original.jpg", "mono.jpg")
                     if (phase_dir / name).is_file()),
                    None,
                )
                if base_path is not None:
                    files.append(str(base_path))
                elif step_number in manual_step_numbers:
                    raise OSError("Falta la fotografía BASE del paso inicial.")
                for item in references:
                    reference_path = phase_dir / item["filename"]
                    if not reference_path.is_file():
                        raise OSError(f"Falta la fotografía de referencia {item['filename']}.")
                    if str(reference_path) in files:
                        raise OSError(f"La fotografía {item['filename']} aparece duplicada en el envío.")
                    files.append(str(reference_path))
                if step_number not in manual_step_numbers:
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
        window_title=None, intro_text=None, manual_step_numbers=(1,),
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
                "La parte 1: PERSONA incluye Texto_1_Reglas_generales.txt y Complemento_Integridad_Visual.txt. La parte 2: VESTUARIO Y UÑAS aplica modificadores corporales, ropa, calzado, uñas y complementos de pelo. La parte 3: DETALLES VARIOS aplica accesorios, maquillaje, tatuajes y otros extras. Las partes posteriores no repiten los dos TXT de reglas y mantienen su cumplimiento. "
                "Envía cada parte en orden y continúa en la misma conversación. Si cambias de conversación, adjunta como primera imagen el resultado real de la fase anterior. "
                "No uses la BASE original como sustituto de la imagen intermedia: cada fase posterior debe continuar desde el resultado anterior."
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
                    phase_dirs[i], parts[i][0], parts[i][1], i + 1,
                    manual_step_numbers=manual_step_numbers,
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
        """Prepara VickIA de forma independiente y después el flujo normal desde BASE original."""
        # Este método solo se invoca cuando el usuario ha confirmado Modo VickIA.
        # Por tanto, siempre debe preparar un escenario VickIA, aunque la etiqueta
        # histórica de la BASE ya no sea «Con ropa».
        is_vestido = True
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

        self._progress_package_label = "Preparando paquete VickIA"
        self._set_busy_message("Preparando paquete VickIA — analizando rostro e identidad de BASE…")
        # Preparar identidad, mapas técnicos y guías de PEINADO exactamente
        # igual que en el flujo normal. Estas referencias se incorporan a
        # full_order y el planificador las cuenta como adjuntos reales: no se
        # deben volver a reservar huecos artificiales.
        if not self._prepare_identity_for_generation(
            full_order, include_hairstyle=True, include_visual_maps=True
        ):
            return

        self._set_busy_message("Preparando paquete VickIA — organizando escenario, referencias e instrucciones…")
        # VickIA es un paso previo independiente. El flujo normal posterior
        # reutiliza el mismo plan de adjuntos que ya funciona sin VickIA.
        original_skip_vickia = getattr(self, "_skip_vickia_preparation", True)
        try:
            self._skip_vickia_preparation = True
            composition_parts = self.build_prompts_multi_phase(
                full_order,
                first_reserved_attachments=0,
                continuation_reserved_attachments=0,
            )
        except Exception as e:
            getattr(self, "_close_generation_wait", lambda: None)()
            messagebox.showerror(
                "No se pudo preparar el flujo normal",
                f"No se han podido construir las partes normales de generación.\n\nDetalle: {e}",
                parent=self,
            )
            return
        finally:
            self._skip_vickia_preparation = original_skip_vickia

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
            preserve_features.append(
                'cabello original de BASE: caída exacta de cada mechón, dirección, recorrido, raya, nacimiento, '
                'silueta, forma, longitud, volumen, textura y distribución visibles; no inventar, añadir, '
                'completar, estilizar, ordenar ni rediseñar ningún detalle capilar que BASE no muestre'
            )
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
        preparation_order = (
            [{
                "filename": "Escenario_preparacion.jpg",
                "label": f"Fotografía oficial del escenario {vestido_options['escenario']} con VickIA",
                "image": vestidor_image,
            }]
            if is_vestido else []
        )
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
                    "La persona BASE aparece sentada en el puf, con postura relajada de presentación y pies descalzos visibles. "
                )
                pose_instructions = "La persona BASE está sentada en el puf, con torso erguido y manos descansando sobre las piernas. "
            elif scene == "Peluquería":
                scene_instructions = (
                    "Reproduce el salón de peluquería rosa y malva, el sillón de peluquería rosa, espejo iluminado, "
                    "tocador, productos, flores y carros auxiliares. VickIA aparece de pie junto al sillón como peluquera, "
                    "con camiseta negra identificativa VickIA, cinturón de herramientas de peluquería con peines y cepillos, "
                    "y un cepillo de peluquería en la mano. "
                    "La persona BASE está sentada en el sillón con el mono visible y los pies descalzos. "
                )
                pose_instructions = (
                    "Replica la pose de la referencia para la persona BASE sentada en el sillón, espalda apoyada, piernas hacia delante, "
                    "manos descansando naturalmente en los reposabrazos y pies descalzos visibles cerca del suelo. "
                    "REFLEJO DEL ESPEJO: el reflejo debe basarse en la pose real de la persona de original.jpg; "
                    "muestra a esa misma persona BASE con la misma postura, orientación de cabeza, torso, brazos, manos y piernas, "
                    "aplicando únicamente la inversión izquierda/derecha propia del espejo. No inventes una segunda pose, "
                    "no muestres una persona distinta y no contradigas la postura de original.jpg. "
                )
            else:
                scene_instructions = (
                    "Reproduce el salón de uñas rosa y malva, mesa blanca de manicura, apoyamanos, lámpara UV, esmaltes, "
                    "herramientas y plantas junto a las ventanas. VickIA aparece sentada frente a la persona BASE como manicurista, "
                    "con camiseta negra identificativa VickIA, atendiendo sus uñas con un pincel fino. "
                )
                pose_instructions = (
                    "Replica la pose de la referencia: persona BASE sentada de lado en la silla rosa, antebrazos y manos apoyados "
                    "sobre la mesa y el cojín de manicura, mientras VickIA trabaja sobre sus uñas. "
                )
            preparation_prompt = (
                f"PASO PREVIO DE CON ROPA — ESCENARIO {scene.upper()} CON VICKIA COMO {vickia_role.upper()}. "
                "JERARQUÍA DE IDENTIDAD: IMAGEN 1 = original.jpg = PERSONA BASE. "
                "IMAGEN 2 = FOTOGRAFÍA MAESTRA LIMPIA DEL ESCENARIO: VICKIA + DECORADO + ASIENTO/PUESTO VACÍO. "
                "La imagen 2 ya está preparada sin ninguna persona BASE. No busques una persona que sustituir, "
                "no identifiques a nadie por la ropa y no elimines ni reconstruyas ninguna figura. "
                "OPERACIÓN OBLIGATORIA: INCORPORAR A LA PERSONA BASE EN EL PUESTO VACÍO. "
                "Añade a la persona de IMAGEN 1 en el asiento o puesto vacío que aparece en IMAGEN 2. "
                "La persona incorporada debe ser exactamente la de BASE: conserva su identidad, rostro, edad aparente, "
                "expresión, gafas, cabello, caída natural de cada mechón, nacimiento, raya, longitud, volumen, textura, "
                "tono y subtono de piel, complexión, silueta, proporciones, anatomía, manos, pies y uñas. "
                "No inventes, completes, estilices ni rediseñes ningún rasgo que BASE no muestre. "
                "No uses a VickIA como plantilla física de BASE ni mezcles rasgos entre ambas. "
                "VICKIA ES UNA FIGURA FIJA Y DEBE PERMANECER: conserva exactamente su identidad, rostro, gafas, "
                "flequillo, cabello, tono de piel, cuerpo, camiseta identificativa, ropa, herramientas, postura, "
                "posición, escala y todos los detalles visibles. No la elimines, sustituyas, tapes ni rediseñes. "
                "Conserva también el decorado, mobiliario, iluminación, objetos, perspectiva y encuadre del escenario. "
                f"Usa como escenario la fotografía maestra limpia {scene_filename}; no mezcles escenarios. "
                + scene_instructions
                + "COLOCACIÓN DE BASE: "
                + (
                    "sienta a BASE en el puf vacío junto a VickIA, con torso erguido y manos descansando sobre las piernas. "
                    if scene == "Vestidor" else
                    "sienta a BASE en el sillón rosa vacío de peluquería, con espalda apoyada, piernas hacia delante "
                    "y manos descansando naturalmente en los reposabrazos. El espejo debe reflejar a esa misma persona "
                    "BASE, con la misma pose y orientación, invirtiendo únicamente izquierda y derecha. "
                    if scene == "Peluquería" else
                    "sienta a BASE en la silla rosa vacía frente a VickIA, con antebrazos y manos apoyados sobre la mesa "
                    "y el cojín de manicura, manteniendo una interacción natural con el puesto. "
                )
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
                + f"Viste a la persona BASE con {('un MAILLOT DEPORTIVO TÉCNICO DE COMPETICIÓN, de una sola pieza, con manga corta y corte tipo short; las perneras cortas terminan en la parte superior del muslo y dejan las piernas al descubierto desde ese borde' if vestido_options['tipo'] == 'Corto' else 'un MONO DEPORTIVO TÉCNICO DE COMPETICIÓN LARGO, ajustado y de una sola pieza continua, con mangas hasta las muñecas y perneras hasta los tobillos; no es una camiseta y un pantalón separados')}, "
                + f"en color {vestido_options['color'].lower()}, tejido técnico elástico, opaco, mate y de compresión. Debe quedar EXTREMADAMENTE CEÑIDO, como una segunda piel, sin holguras ni volumen sobrante. "
                "El mono se aplica exclusivamente a BASE y no modifica su anatomía ni su tono de piel. "
                "Las manos deben quedar completamente libres y visibles desde las muñecas, sin guantes. "
                "Los pies deben quedar completamente libres y desnudos, sin calzado ni calcetines. "
                "No copies ropa ni accesorios de ninguna persona de referencia. "
                "REALISMO FOTOGRÁFICO OBLIGATORIO: piel con poros y microtextura, tejido con trama y costuras naturales, "
                "sombras coherentes y anatomía correcta, sin dedos fusionados, sin acabado CGI ni piel plastificada. "
                "Devuelve una sola imagen vertical completa y fotorrealista, con VickIA intacta y BASE incorporada "
                "en el puesto vacío correspondiente. Esta imagen pertenece únicamente al paso previo VickIA; "
                "el flujo normal posterior comenzará de nuevo desde la BASE original."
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
                    "NO vistas con esas prendas a VickIA ni a la persona BASE en esta fase. "
                    "La persona BASE conserva exclusivamente el mono chroma indicado en este paso. "
                    "El resto de la ropa del fondo del vestidor es decoración aleatoria inventada y no debe "
                    "copiar ni reemplazar las prendas de referencia. No alteres la identidad de VickIA ni la "
                    "composición general del vestidor."
                )
                preparation_prompt += "\n\n" + "\n".join(clothing_lines)
                preparation_order.extend(preparation_clothing_refs)

            # Mostrar en la tablet/libro únicamente las referencias propias del escenario.
            # Las referencias se presentan en esta fase, pero se aplican en la composición posterior.
            if scene == "Peluquería":
                presentation_reference_names = {"peinado.jpg"}
                presentation_heading = (
                    "REFERENCIA DE PEINADO PARA MOSTRAR EN LA TABLET/LIBRO DEL TOCADOR:"
                )
                presentation_instruction = (
                    "Muestra esta fotografía exacta, completa y reconocible en la pantalla de la tablet "
                    "o en una página abierta del libro de referencias del tocador, orientada hacia la cámara. "
                    "Debe verse claramente que es la referencia que VickIA está consultando. "
                    "En esta fase NO apliques el peinado ni modifiques el cabello de la persona BASE: conserva "
                    "exactamente su cabello original. La referencia se aplicará únicamente en la composición posterior."
                )
            elif scene == "Uñas":
                presentation_reference_names = {"uñas_manos.jpg", "uñas_pies.jpg"}
                presentation_heading = (
                    "REFERENCIAS DE UÑAS PARA MOSTRAR EN LA TABLET/LIBRO DE LA MESA DE MANICURA:"
                )
                presentation_instruction = (
                    "Muestra todas las fotografías seleccionadas, completas y reconocibles, en la tablet "
                    "o en el libro de referencias que VickIA consulta sobre la mesa. Si hay dos referencias, "
                    "uñas de manos y uñas de pies, deben aparecer ambas en páginas contiguas o paneles "
                    "claramente diferenciados; no omitas ninguna. En esta fase NO apliques los diseños ni "
                    "modifiques las uñas de la persona BASE: conserva exactamente sus uñas originales. "
                    "Las referencias se aplicarán únicamente en la composición posterior."
                )
            else:
                presentation_reference_names = set()
                presentation_heading = ""
                presentation_instruction = ""

            presentation_references = [
                item for item in full_order
                if str(item.get("filename", "")) in presentation_reference_names
            ]
            if presentation_references:
                presentation_lines = [presentation_heading]
                for ref_index, item in enumerate(presentation_references, start=3):
                    filename = str(item.get("filename", ""))
                    label = str(item.get("label") or filename)
                    presentation_lines.append(
                        f"IMAGEN {ref_index} = {filename} — {label}. "
                        "Esta es una referencia visual que debe aparecer físicamente representada "
                        "en la tablet/libro de VickIA."
                    )
                presentation_lines.append(presentation_instruction)
                preparation_prompt += "\n\n" + "\n".join(presentation_lines)
                preparation_order.extend(presentation_references)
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
                "Esta imagen es el resultado independiente del paso previo VickIA. El flujo normal posterior comenzará de nuevo desde la fotografía BASE original."
            )

        try:
            preparation_prompt = self.add_general_visual_rules_instruction(preparation_prompt)
            preparation_prompt += self._identity_instruction(base_only=True)
            package_dir = create_model_package(self.cfg)
            self._pending_package_cleanup = package_dir
            phase_dirs = []
            parts = []

            preparation_dir = package_dir / "Paso_previo_chroma"
            preparation_dir.mkdir(parents=True, exist_ok=False)
            phase_dirs.append(preparation_dir)
            self.write_general_visual_rules_files(preparation_dir, include_vickia=is_vestido)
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

            # Después del paso previo VickIA, el flujo normal comienza una sola vez
            # desde BASE original; las partes siguientes continúan sobre el resultado
            # generado y nunca utilizan la imagen del paso previo VickIA.
            for index, (normal_prompt, order) in enumerate(composition_parts, start=1):
                package_label = "Preparando paquete común" if index == 1 else f"Preparando paquete común {index}"
                self._progress_package_label = package_label
                self._set_busy_message(f"{package_label} — preparando las referencias de esta parte…")
                # La identidad y las dos referencias de PEINADO se preparan y adjuntan
                # una sola vez en PERSONA. Las partes siguientes continúan sobre la imagen
                # generada y no vuelven a analizar ni adjuntar PEINADO, su rejilla o piel_base.
                if index == 1:
                    normal_prompt += self._identity_instruction()
                else:
                    normal_prompt += (
                        "\n\nCONTINUIDAD DE REALITY RULES: sigue aplicando íntegramente "
                        "todas las REALITY RULES y reglas de fidelidad recibidas en la parte 1: PERSONA. "
                        "No las sustituyas ni las relajes. Conserva identidad, rostro, tono y subtono "
                        "de piel, anatomía, proporciones, pose y escena ya resueltos en la imagen generada "
                        "en la parte anterior. Edita únicamente las categorías seleccionadas en esta parte "
                        "y conserva todo lo demás sin cambios. No vuelvas a adjuntar PEINADO ni sus referencias auxiliares."
                    )
                filenames = [str(item["filename"]) for item in order]
                if len(filenames) != len(set(filenames)):
                    raise RuntimeError(f"La parte normal {index} contiene referencias duplicadas.")
                phase_dir = package_dir / f"Flujo_normal_{index}"
                phase_dir.mkdir(parents=True, exist_ok=False)
                phase_dirs.append(phase_dir)
                # Los dos TXT de reglas se adjuntan al paso previo VickIA y al
                # primer envío PERSONA del flujo normal. Las continuaciones heredan
                # las reglas mediante instrucciones explícitas, sin volver a adjuntarlos.
                if index == 1:
                    self.write_general_visual_rules_files(phase_dir)
                    self.slots["base"].image.convert("RGB").save(
                        phase_dir / "original.jpg",
                        "JPEG", quality=100, subsampling=0, optimize=True,
                    )
                for item in order:
                    item["image"].convert("RGB").save(
                        phase_dir / item["filename"],
                        "JPEG", quality=100, subsampling=0, optimize=True,
                    )
                (phase_dir / "mensaje.txt").write_text(normal_prompt, encoding="utf-8")
                parts.append((normal_prompt, order))

        except Exception as e:
            getattr(self, "_close_generation_wait", lambda: None)()
            details = traceback.format_exc()
            log_path = Path.home() / "Cambiador_error_generacion_1_82a_independiente.txt"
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
                "No se pudo preparar PERSONA",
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
            text=f"PERSONA: paso previo independiente + {len(composition_parts)} parte(s) del flujo normal: {package_dir}"
        )
        # En VickIA se reutiliza el mismo criterio descriptivo que en el modo normal:
        # cada botón enumera las categorías reales incluidas en sus adjuntos.
        first_categories = ["BASE"]
        if is_vestido:
            first_categories.append("ESCENARIO VICKIA")
            if preparation_clothing_refs:
                first_categories.append("ROPA")
            if presentation_references:
                first_categories.append("PEINADO" if scene == "Peluquería" else "UÑAS")
        else:
            first_categories.append("PREPARACIÓN CHROMA")
        labels = [
            "Copiar PERSONA — paso previo VickIA (" + ", ".join(first_categories) + ")"
            if is_vestido else
            "Copiar PERSONA — preparación chroma (" + ", ".join(first_categories) + ")"
        ]
        phase_names = getattr(self, "_last_multi_phase_names", [])
        for index, (_prompt, order) in enumerate(composition_parts):
            phase_name = phase_names[index] if index < len(phase_names) else f"PARTE {index + 1}"
            names = [str(item.get("filename", "")).casefold() for item in order]
            item_labels = [str(item.get("label", "")).casefold() for item in order]
            joined = " ".join(names + item_labels)
            if phase_name == "PERSONA":
                categories = ["BASE"]
                if "piel_base.jpg" in joined:
                    categories.append("PIEL BASE")
                if "peinado" in joined:
                    categories.append("PEINADO")
                if "peinado_rostro_rejilla.jpg" in joined:
                    categories.append("REJILLA PEINADO")
                for token, label in (("pose", "POSE"), ("fondo", "FONDO"), ("expres", "EXPRESIÓN")):
                    if token in joined and label not in categories:
                        categories.append(label)
            elif phase_name == "VESTUARIO":
                categories = []
                if any(token in joined for token in ("ropa", "prenda", "vestuario")):
                    categories.append("ROPA")
                if any(token in joined for token in ("calzado", "zapato", "footwear")):
                    categories.append("CALZADO")
                if any(token in joined for token in ("uñas", "unas_", "nail")) or self.nail_description():
                    categories.append("UÑAS")
                if any(token in joined for token in ("complementos de pelo", "complementos_pelo", "accesorio_cabello")):
                    categories.append("COMPLEMENTOS DE PELO")
                if not categories:
                    categories = ["MODIFICADORES CORPORALES"]
            else:
                categories = []
                if any(token in joined for token in ("accesorio", "complemento", "gafas", "collar", "pulsera", "anillo", "bolso")):
                    categories.append("ACCESORIOS")
                if (
                    any(token in joined for token in ("maquillaje", "makeup"))
                    or (self.check_vars.get("maquillaje_natural") is not None and self.check_vars["maquillaje_natural"].get())
                ):
                    categories.append("MAQUILLAJE")
                if any(token in joined for token in ("tatuaje", "tattoo")):
                    categories.append("TATUAJES")
                if any(token in joined for token in ("extra",)):
                    categories.append("OTROS EXTRAS")
                if not categories:
                    categories = ["OTROS EXTRAS"]
            detail = ", ".join(categories)
            display_phase_name = {
                "PERSONA": "PERSONA",
                "VESTUARIO": "VESTUARIO Y UÑAS",
                "DETALLES": "DETALLES VARIOS",
            }.get(phase_name, phase_name)
            labels.append(f"Copiar PARTE {index + 1}: {display_phase_name} ({detail})")
        if is_vestido:
            intro = (
                "Primero copia «PERSONA — paso previo VickIA» y envíalo en una conversación independiente para realizar únicamente la composición previa de VickIA. "
                "Cuando termine ese paso, VickIA desaparece del proceso: NO adjuntes su resultado al flujo normal, no lo uses como BASE ni como referencia de identidad. "
                "Después utiliza los botones descriptivos de las tres partes del flujo normal: PERSONA (BASE, PIEL BASE, PEINADO, rejilla, POSE y FONDO), VESTUARIO Y UÑAS (modificadores, ROPA, CALZADO, uñas y complementos de pelo) y DETALLES VARIOS (ACCESORIOS, MAQUILLAJE, TATUAJES y otros extras). Comienza una generación nueva con la fotografía BASE completa original. Cambiador adjunta piel_base.jpg como guía auxiliar enmascarada de identidad y piel, sin sustituir la fotografía original. "
                "El flujo normal es exactamente el mismo que se utiliza cuando no se activa VickIA; no contiene personajes, escenarios, imágenes ni instrucciones de VickIA. "
                "Los botones de las partes normales reutilizan el mismo criterio descriptivo que el modo normal; continúa únicamente con los resultados de esas partes normales, nunca con la imagen del paso previo VickIA."
            )
        else:
            intro = (
                "Primero copia «PERSONA — preparación chroma» y envíala en una conversación nueva de la IA. "
                "Cuando recibas la imagen con el mono chroma, copia «PERSONA — composición». Lo recomendable es seguir en la misma conversación; "
                "si cambias de conversación, adjunta esa imagen como primera imagen del bloque de composición (puedes llamarla resultado_preparacion_chroma.jpg). "
                "La imagen de preparación es la BASE de identidad y continuidad. La fotografía BASE original se adjunta automáticamente en cada bloque "
                "como referencia complementaria del fondo; no la uses para sustituir la identidad de la persona del mono ni vuelvas a seleccionar manualmente las referencias. "
                "Si hay continuaciones adicionales, envíalas en orden y adjunta siempre el último resultado como primera imagen al cambiar de conversación."
            )
        self._show_multi_phase_window(
            package_dir, phase_dirs, parts,
            step_labels=labels,
            window_title="PERSONA — VickIA independiente y flujo normal",
            intro_text=intro,
            manual_step_numbers=(1, 2),
        )

    @_busy_indicator
    def _copy_instructions_single(self):
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero la fotografía de PERSONA.")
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
        self._progress_package_label = "Preparando paquete común"
        self._set_busy_message("Preparando paquete común — analizando rostro e identidad de BASE…")
        if not self._prepare_identity_for_generation(order):
            return
        prompt += self._identity_instruction()
        if len(order) + 4 > 10:
            raise RuntimeError("El paquete único supera el máximo de 10 archivos contando los dos TXT de reglas, mensaje.txt y la foto BASE.")
        base_filename = "original.jpg" if self.base_is_normal or self._is_persona_nail_only_request() else "mono.jpg"
        listing = "\n".join(
            [
                "  1. Texto_1_Reglas_generales.txt — reglas generales",
                "  2. Complemento_Integridad_Visual.txt — complemento de integridad visual",
                "  3. mensaje.txt — encargo concreto de esta generación",
                f"  4. {base_filename} — fotografía BASE completa original",
            ]
            + [f'  {i}. {item["filename"]} — {item["label"]}' for i, item in enumerate(order, 5)]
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
        try:
            if os.name == "nt":
                files = [
                    str(package_dir / "Texto_1_Reglas_generales.txt"),
                    str(package_dir / "Complemento_Integridad_Visual.txt"),
                    str(package_dir / "mensaje.txt"),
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
                if len(files) > 10:
                    raise RuntimeError(
                        f"El envío contiene {len(files)} adjuntos, incluido el escenario de preparación; "
                        "el máximo permitido es 10."
                    )
                if len(files) != len(set(files)):
                    raise RuntimeError("El envío contiene archivos duplicados.")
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
            "Se ha generado y copiado el paquete con Texto_1_Reglas_generales.txt, Complemento_Integridad_Visual.txt, las fotografías y mensaje.txt (encargo concreto).\n\n"
            "IMPORTANTE: comprueba que los dos TXT de reglas y las fotografías aparecen como archivos adjuntos en el chat de la IA. Después pega el encargo de mensaje.txt. Pegar solo el texto NO envía los documentos ni las fotografías.\n\n"
            f"Carpeta: {package_dir}\n\n"
            f"Contenido: {listing}",
        )
        self.after(500, self._start_final_photo_wait)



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

# Build 1.87: fidelidad de PEINADO, referencias actuales y barra superior reorganizada.
