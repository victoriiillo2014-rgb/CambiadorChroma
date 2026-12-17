from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
import zipfile


APP_EXE = "Cambiador.exe"
BACKUP_NAME = "Respaldo_antes_parche_1.86"


def resource_payload() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "payload" / "Cambiador-1.86-parche.zip"


def app_is_running() -> bool:
    if os.name != "nt":
        return False
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    result = subprocess.run(
        ["tasklist", "/FI", f"IMAGENAME eq {APP_EXE}", "/NH"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=creationflags,
        check=False,
    )
    return APP_EXE.casefold() in result.stdout.casefold()


def copy_path(source: Path, destination: Path) -> None:
    if source.is_dir():
        shutil.copytree(source, destination, dirs_exist_ok=True)
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


def install_patch(app_dir: Path) -> Path:
    payload = resource_payload()
    if not payload.is_file():
        raise FileNotFoundError("No se encuentra el paquete de actualización incluido en el parche.")

    with tempfile.TemporaryDirectory(prefix="cambiador_186_parche_") as temporary:
        temp_root = Path(temporary)
        if not zipfile.is_zipfile(payload):
            raise ValueError("El paquete incluido está dañado: no es un ZIP válido.")

        with zipfile.ZipFile(payload) as archive:
            bad_member = archive.testzip()
            if bad_member:
                raise ValueError(f"El paquete está dañado en: {bad_member}")
            names = set(archive.namelist())
            if not any(Path(name).name.casefold() == APP_EXE.casefold() for name in names):
                raise ValueError("El paquete no contiene Cambiador.exe.")
            if not any(name.replace("\\", "/").startswith("_internal/") for name in names):
                raise ValueError("El paquete no contiene la carpeta interna de Cambiador.")
            archive.extractall(temp_root)

        backup = app_dir / BACKUP_NAME
        if backup.exists():
            raise FileExistsError(
                f"Ya existe {BACKUP_NAME}. No se sobrescribirá ninguna copia anterior. "
                "Renómbrala o muévela antes de volver a ejecutar el parche."
            )

        source_items = list(temp_root.iterdir())
        if not source_items:
            raise ValueError("El paquete de actualización está vacío.")

        backup.mkdir()
        replaced: list[str] = []
        try:
            for source in source_items:
                destination = app_dir / source.name
                if destination.exists():
                    copy_path(destination, backup / source.name)
                if destination.is_dir():
                    shutil.rmtree(destination)
                elif destination.exists():
                    destination.unlink()
                copy_path(source, destination)
                replaced.append(source.name)
        except Exception:
            for name in reversed(replaced):
                destination = app_dir / name
                if destination.is_dir():
                    shutil.rmtree(destination, ignore_errors=True)
                elif destination.exists():
                    destination.unlink()
            for saved in backup.iterdir():
                copy_path(saved, app_dir / saved.name)
            raise

        if not (app_dir / APP_EXE).is_file():
            raise RuntimeError("La instalación terminó sin Cambiador.exe. Se ha conservado la copia de respaldo.")
        if not (app_dir / "_internal").is_dir():
            raise RuntimeError("La instalación terminó sin la carpeta interna. Se ha conservado la copia de respaldo.")
        return backup


def main() -> None:
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    try:
        if app_is_running():
            messagebox.showwarning(
                "Cambiador está abierto",
                "Cierra Cambiador por completo y vuelve a ejecutar este parche.\n\n"
                "No se ha modificado ningún archivo.",
                parent=root,
            )
            return

        app_dir = Path(sys.executable).resolve().parent
        if not (app_dir / APP_EXE).is_file():
            messagebox.showerror(
                "No se encuentra Cambiador",
                "Coloca este parche EXE en la misma carpeta que Cambiador.exe y ejecútalo desde allí.\n\n"
                "No se ha modificado ningún archivo.",
                parent=root,
            )
            return

        if not messagebox.askyesno(
            "Parche de Cambiador 1.86",
            "Se actualizarán únicamente los archivos de programa incluidos en este parche.\n\n"
            "Tus carpetas de Diseños, Modelos_Prompts y Configuración no se modificarán.\n"
            "Se guardará una copia de los archivos sustituidos en:\n"
            f"{BACKUP_NAME}\n\n"
            "¿Continuar?",
            parent=root,
        ):
            return

        backup = install_patch(app_dir)
        messagebox.showinfo(
            "Parche aplicado",
            "Parche de Cambiador 1.86 aplicado correctamente.\n\n"
            "La versión anterior de los archivos de programa se ha guardado en:\n"
            f"{backup}\n\n"
            "Ya puedes abrir Cambiador.exe.",
            parent=root,
        )
    except Exception as error:
        messagebox.showerror(
            "No se pudo aplicar el parche",
            f"No se ha completado la actualización.\n\nDetalle: {error}",
            parent=root,
        )
    finally:
        root.destroy()


if __name__ == "__main__":
    main()
