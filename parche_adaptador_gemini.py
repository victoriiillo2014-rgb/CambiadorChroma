from __future__ import annotations

import hashlib
import os
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox


def resource_path() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "payload" / "adaptador_gemini.py"


def find_target(exe_dir: Path) -> Path:
    if not (exe_dir / "Cambiador.exe").is_file():
        raise FileNotFoundError(
            "No encuentro Cambiador.exe en esta carpeta. "
            "Coloca el parche junto al ejecutable de Cambiador."
        )

    candidates = [
        exe_dir / "cambiador" / "adaptador_gemini.py",
        exe_dir / "_internal" / "cambiador" / "adaptador_gemini.py",
        exe_dir / "Cambiador" / "cambiador" / "adaptador_gemini.py",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate

    # Algunas distribuciones colocan los módulos en una subcarpeta distinta.
    for candidate in exe_dir.glob("*/cambiador/adaptador_gemini.py"):
        if candidate.is_file():
            return candidate

    raise FileNotFoundError(
        "No encuentro cambiador/adaptador_gemini.py junto a Cambiador.exe. "
        "Este parche está destinado a la distribución con módulos externos."
    )


def main() -> None:
    root = tk.Tk()
    root.withdraw()
    try:
        exe_dir = Path(sys.executable).resolve().parent
        target = find_target(exe_dir)
        source = resource_path()
        if not source.is_file():
            raise FileNotFoundError("El parche no contiene el módulo actualizado.")

        new_bytes = source.read_bytes()
        compile(new_bytes.decode("utf-8-sig"), str(target), "exec")

        old_bytes = target.read_bytes()
        if hashlib.sha256(old_bytes).digest() == hashlib.sha256(new_bytes).digest():
            messagebox.showinfo(
                "Parche de Cambiador",
                "El traductor de Gemini ya está actualizado. No se ha modificado nada.",
                parent=root,
            )
            return

        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = target.with_name(target.name + ".copia-" + stamp)
        shutil.copy2(target, backup)

        fd, temp_name = tempfile.mkstemp(
            prefix=target.name + ".", suffix=".tmp", dir=str(target.parent)
        )
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(new_bytes)
                stream.flush()
                os.fsync(stream.fileno())
            # Verifica el archivo temporal antes de sustituir el original.
            compile(Path(temp_name).read_text(encoding="utf-8-sig"), str(target), "exec")
            os.replace(temp_name, target)
        except Exception:
            try:
                Path(temp_name).unlink(missing_ok=True)
            finally:
                shutil.copy2(backup, target)
            raise

        messagebox.showinfo(
            "Parche de Cambiador",
            "Traductor de Gemini actualizado correctamente.\n\n"
            "Solo se ha sustituido adaptador_gemini.py.\n"
            f"Copia de seguridad: {backup.name}\n\n"
            "Cierra y vuelve a abrir Cambiador para probarlo.",
            parent=root,
        )
    except Exception as exc:
        messagebox.showerror("No se pudo aplicar el parche", str(exc), parent=root)
    finally:
        root.destroy()


if __name__ == "__main__":
    main()
