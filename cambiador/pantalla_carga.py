"""Pantalla de carga independiente de Cambiador."""
import os
import sys
import time
import tkinter as tk
from pathlib import Path
from PIL import Image, ImageTk, ImageSequence, ImageDraw

WELCOME = "VickIA está organizando todo. Ve pensando cuál será tu próximo proyecto…"
READY = "¡Ya estoy! Quítate de en medio… ¡que salgo yo! 😄"
NAVY = "#101b36"


def _asset_root():
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return Path(__file__).resolve().parents[1]


def _make_gif_if_missing():
    root = _asset_root()
    gif_path = root / "assets" / "vickia_cambiador_loading.gif"
    if gif_path.is_file():
        return gif_path
    icon_path = root / "icono.ico"
    if not icon_path.is_file():
        return None
    try:
        icon = Image.open(icon_path).convert("RGBA").resize((112, 112), Image.Resampling.LANCZOS)
        frames = []
        # Revelado progresivo del propio icono de Cambiador, sin sustituirlo por otro símbolo.
        for fraction in (0.18, 0.38, 0.58, 0.78, 1.0, 1.0):
            frame = Image.new("RGBA", (160, 160), NAVY)
            visible_h = max(1, round(112 * fraction))
            crop = icon.crop((0, 112 - visible_h, 112, 112))
            frame.alpha_composite(crop, (24, 24 + 112 - visible_h))
            frames.append(frame.convert("RGB"))
        gif_path.parent.mkdir(parents=True, exist_ok=True)
        frames[0].save(gif_path, save_all=True, append_images=frames[1:],
                       duration=[180, 180, 180, 180, 180, 650], loop=0, optimize=True)
        return gif_path
    except Exception:
        return None


def _work_area(root):
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes
            class RECT(ctypes.Structure):
                _fields_ = [("left", wintypes.LONG), ("top", wintypes.LONG),
                            ("right", wintypes.LONG), ("bottom", wintypes.LONG)]
            rect = RECT()
            if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
                return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top
        except Exception:
            pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


def run_splash(marker):
    root = tk.Tk()
    root.withdraw()
    root.title("Cambiador")
    root.configure(background=NAVY)
    root.resizable(False, False)
    try:
        root.iconbitmap(str(_asset_root() / "icono.ico"))
    except Exception:
        pass

    panel = tk.Frame(root, bg=NAVY, padx=26, pady=20)
    panel.pack(fill="both", expand=True)
    image_label = tk.Label(panel, bg=NAVY, bd=0)
    image_label.pack(pady=(2, 12))
    text_label = tk.Label(panel, text=WELCOME, bg=NAVY, fg="white",
                          font=("Segoe UI", 11, "bold"), wraplength=440,
                          justify="center", padx=12, pady=4)
    text_label.pack(fill="x")
    text_label.lift()

    gif_path = _make_gif_if_missing()
    frames = []
    durations = []
    if gif_path:
        try:
            source = Image.open(gif_path)
            for frame in ImageSequence.Iterator(source):
                frames.append(ImageTk.PhotoImage(frame.convert("RGBA")))
                durations.append(max(80, int(frame.info.get("duration", 180))))
        except Exception:
            frames = []
    if not frames:
        fallback = Image.new("RGBA", (112, 112), NAVY)
        try:
            icon = Image.open(_asset_root() / "icono.ico").convert("RGBA").resize((112, 112))
            fallback.alpha_composite(icon)
        except Exception:
            pass
        frames = [ImageTk.PhotoImage(fallback)]
        durations = [400]

    # IMPORTANTE: asignar el primer fotograma antes de medir la ventana.
    # Si se mide con el Label vacío, Tk calcula una altura insuficiente y el mensaje
    # queda empaquetado fuera del área visible, aunque exista en el árbol de widgets.
    image_label.configure(image=frames[0])
    image_label.image = frames[0]
    root.update_idletasks()

    state = {
        "index": 0, "closed": False, "shown_at": None,
        "ready_at": None, "ready_message_shown": False,
    }

    def animate():
        if state["closed"]:
            return
        index = state["index"] % len(frames)
        image_label.configure(image=frames[index])
        state["index"] += 1
        root.after(durations[index], animate)

    def poll_close():
        if os.path.exists(marker):
            # El proceso principal escribe «ready» solo cuando toda la interfaz
            # está construida. Entonces VickIA anuncia que ya está lista.
            try:
                signal = Path(marker).read_text(encoding="utf-8").strip()
            except OSError:
                signal = ""
            if signal == "ready" and not state["ready_message_shown"]:
                text_label.configure(text=READY)
                state["ready_message_shown"] = True
                state["ready_at"] = time.monotonic()

            # Mantener la precarga al menos cinco segundos y dejar que se lea
            # el mensaje final antes de retirar la ventana.
            now = time.monotonic()
            elapsed = now - (state["shown_at"] or now)
            ready_elapsed = now - (state["ready_at"] or now)
            if elapsed < 5.0 or (state["ready_message_shown"] and ready_elapsed < 1.8):
                root.after(100, poll_close)
                return
            if not state["ready_message_shown"]:
                root.after(100, poll_close)
                return
            state["closed"] = True
            try:
                os.remove(marker)
            except OSError:
                pass
            root.destroy()
            return
        root.after(100, poll_close)

    root.update_idletasks()
    x0, y0, aw, ah = _work_area(root)
    width, height = root.winfo_reqwidth(), root.winfo_reqheight()
    # Reserva un 5 % adicional en la parte inferior del área útil como margen de seguridad.
    usable_height = max(1, int(ah * 0.95))
    x = x0 + max(0, (aw - width) // 2)
    y = y0 + max(0, (usable_height - height) // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")
    root.deiconify()
    state["shown_at"] = time.monotonic()
    root.attributes("-topmost", True)
    animate()
    poll_close()
    root.mainloop()


if __name__ == "__main__":
    run_splash(sys.argv[1] if len(sys.argv) > 1 else "")
