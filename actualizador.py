"""Actualizador gráfico e independiente de los módulos externos de Cambiador."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import tempfile
import threading
import urllib.request
import zipfile
from datetime import datetime, timezone
import tkinter as tk
from tkinter import messagebox, ttk

MANIFEST_URL = (
    "https://github.com/victoriiillo2014-rgb/CambiadorChroma/"
    "releases/download/actualizador-prueba-v0.1.1/manifest.json"
)
APP_DIR = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
if APP_DIR.is_file():
    APP_DIR = APP_DIR.parent
CANDIDATE_MODULE_DIRS = (APP_DIR / "_internal" / "cambiador", APP_DIR / "cambiador")
MODULE_DIR = next((p for p in CANDIDATE_MODULE_DIRS if p.is_dir()), CANDIDATE_MODULE_DIRS[0])
MODULE_PREFIX = "cambiador/"
VERSION_FILE = APP_DIR / "version.json"
BACKUP_DIR = APP_DIR / "actualizador_backup"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, destination: Path) -> None:
    if not isinstance(url, str) or not url.lower().startswith("https://"):
        raise ValueError("Solo se permiten descargas HTTPS.")
    request = urllib.request.Request(
        url, headers={"User-Agent": "Cambiador-Updater/1.1", "Cache-Control": "no-cache"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        if not response.geturl().lower().startswith("https://"):
            raise ValueError("La descarga intentó continuar sin HTTPS.")
        with destination.open("wb") as out:
            shutil.copyfileobj(response, out)


def safe_module_path(raw: str) -> Path:
    if not isinstance(raw, str) or not raw or "\x00" in raw or "\\" in raw:
        raise ValueError(f"Ruta de módulo no permitida: {raw}")
    posix = PurePosixPath(raw)
    if (posix.is_absolute() or ".." in posix.parts or
            not raw.startswith(MODULE_PREFIX) or ":" in raw or len(posix.parts) < 2):
        raise ValueError(f"Ruta de módulo no permitida: {raw}")
    target = MODULE_DIR.joinpath(*posix.parts[1:])
    if not target.resolve().is_relative_to(MODULE_DIR.resolve()):
        raise ValueError(f"Ruta fuera de la carpeta de módulos: {raw}")
    return target


def load_manifest(url: str, work: Path) -> dict:
    manifest_path = work / "manifest.json"
    download(url, manifest_path)
    data = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    if not isinstance(data.get("version"), str) or not data["version"].strip():
        raise ValueError("El manifiesto no contiene una versión válida.")
    if not isinstance(data.get("package_url"), str) or not isinstance(data.get("package_sha256"), str):
        raise ValueError("El manifiesto no contiene el paquete y su SHA-256.")
    if len(data["package_sha256"]) != 64:
        raise ValueError("Hash SHA-256 del paquete no válido.")
    files = data.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("El manifiesto no contiene archivos.")
    for name, digest in files.items():
        safe_module_path(name)
        if (not isinstance(digest, str) or len(digest) != 64 or
                any(c not in "0123456789abcdefABCDEF" for c in digest)):
            raise ValueError(f"Hash no válido para {name}")
    return data


def apply_update(manifest_url: str = MANIFEST_URL, report=None) -> str:
    if not MODULE_DIR.is_dir():
        raise FileNotFoundError(
            "No encuentro los módulos de Cambiador. Coloca Actualizador.exe "
            "en la misma carpeta que Cambiador.exe y conserva _internal."
        )
    lock_path = APP_DIR / ".cambiador_update.lock"
    try:
        lock_fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise RuntimeError("Ya hay otra actualización en curso.") from None
    os.close(lock_fd)

    def status(message):
        if report:
            report(message)

    try:
        with tempfile.TemporaryDirectory(prefix="cambiador-update-") as temp:
            work = Path(temp)
            status("Consultando la versión disponible…")
            manifest = load_manifest(manifest_url, work)
            version = manifest["version"]
            current = {}
            try:
                current = json.loads(VERSION_FILE.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass
            if current.get("version") == version:
                return f"Cambiador ya está actualizado ({version})."

            status("Descargando el paquete de módulos…")
            archive = work / "modulos.zip"
            download(manifest["package_url"], archive)
            if sha256_file(archive).lower() != manifest["package_sha256"].lower():
                raise ValueError("El SHA-256 del paquete no coincide. No se ha modificado nada.")

            staging = work / "staging"
            staging.mkdir()
            expected = set(manifest["files"])
            with zipfile.ZipFile(archive) as zf:
                found = set()
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    relative = PurePosixPath(info.filename)
                    if relative.is_absolute() or ".." in relative.parts or "\\" in info.filename:
                        raise ValueError("El ZIP contiene una ruta no segura.")
                    name = relative.as_posix()
                    safe_module_path(name)
                    if (info.external_attr >> 16) & 0o170000 == 0o120000:
                        raise ValueError("El ZIP contiene un enlace simbólico no permitido.")
                    if name in found:
                        raise ValueError(f"Archivo duplicado en el ZIP: {name}")
                    found.add(name)
                    target = staging.joinpath(*relative.parts)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info) as source, target.open("wb") as dest:
                        shutil.copyfileobj(source, dest)
                if found != expected:
                    raise ValueError("Los archivos del ZIP no coinciden con el manifiesto.")

            for name, expected_hash in manifest["files"].items():
                staged = staging.joinpath(*PurePosixPath(name).parts)
                if not staged.is_file() or sha256_file(staged).lower() != expected_hash.lower():
                    raise ValueError(f"El hash de {name} no coincide. No se ha modificado nada.")

            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = BACKUP_DIR / stamp
            changed = []
            old_version = VERSION_FILE.read_bytes() if VERSION_FILE.exists() else None
            try:
                names = sorted(expected)
                for index, name in enumerate(names, 1):
                    status(f"Instalando módulos verificados… {index}/{len(names)}")
                    target = safe_module_path(name)
                    staged = staging.joinpath(*PurePosixPath(name).parts)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    saved = backup.joinpath(*PurePosixPath(name).parts)
                    if target.exists():
                        saved.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(target, saved)
                    changed.append((target, saved))
                    replacement = target.with_name(target.name + ".update_tmp")
                    shutil.copy2(staged, replacement)
                    os.replace(replacement, target)

                version_tmp = VERSION_FILE.with_suffix(".json.tmp")
                version_tmp.write_text(json.dumps({"version": version}, indent=2), encoding="utf-8")
                os.replace(version_tmp, VERSION_FILE)
            except Exception:
                status("Ha ocurrido un error. Restaurando la copia anterior…")
                for target, saved in reversed(changed):
                    try:
                        if saved.exists():
                            os.replace(saved, target)
                        elif target.exists():
                            target.unlink()
                    except OSError:
                        pass
                try:
                    if old_version is None:
                        VERSION_FILE.unlink(missing_ok=True)
                    else:
                        VERSION_FILE.write_bytes(old_version)
                except OSError:
                    pass
                raise
            return f"Actualización aplicada: {version}.\nCopia anterior guardada en:\n{backup}"
    finally:
        lock_path.unlink(missing_ok=True)


class Updater:
    def __init__(self, root):
        self.root = root
        root.title("Actualizador de Cambiador")
        root.geometry("650x330")
        root.minsize(580, 300)
        root.resizable(False, False)

        ttk.Label(root, text="Cambiador · Actualizador", font=("Segoe UI", 16, "bold")).pack(
            anchor="w", padx=22, pady=(20, 3)
        )
        ttk.Label(
            root, text="Actualiza los módulos sin reconstruir ni sustituir Cambiador.exe."
        ).pack(anchor="w", padx=22, pady=(0, 15))
        ttk.Separator(root).pack(fill="x", padx=22, pady=(0, 15))

        self.location = tk.StringVar(value=str(APP_DIR))
        ttk.Label(root, text="Carpeta de la aplicación:").pack(anchor="w", padx=22)
        ttk.Label(root, textvariable=self.location, wraplength=600).pack(
            anchor="w", padx=22, pady=(4, 10)
        )
        self.status = tk.StringVar(value=self.initial_status())
        ttk.Label(root, textvariable=self.status, wraplength=600).pack(
            anchor="w", padx=22, pady=(8, 12)
        )
        self.progress = ttk.Progressbar(root, mode="indeterminate", length=600)
        self.progress.pack(fill="x", padx=22, pady=(0, 12))
        self.button = ttk.Button(root, text="Buscar y actualizar", command=self.start)
        self.button.pack(pady=(2, 12))
        ttk.Label(
            root,
            text="Solo se modifica cambiador/. Tus fotografías, configuración y el EXE se conservan.",
            wraplength=600,
        ).pack(padx=22)

    def initial_status(self):
        if MODULE_DIR.is_dir():
            return "Aplicación localizada. Cierra Cambiador y pulsa «Buscar y actualizar»."
        return "No encuentro los módulos. Comprueba que Actualizador.exe está junto a Cambiador.exe."

    def start(self):
        if not MODULE_DIR.is_dir():
            messagebox.showwarning(
                "No encuentro Cambiador",
                "Coloca Actualizador.exe en la misma carpeta que Cambiador.exe. "
                "No muevas ni elimines la carpeta _internal.",
                parent=self.root,
            )
            return
        if not messagebox.askyesno(
            "Actualizar Cambiador",
            "Cierra Cambiador antes de continuar.\n\n"
            "Se descargarán y verificarán los módulos. El ejecutable y tus datos no se modificarán.\n\n"
            "¿Quieres continuar?",
            parent=self.root,
        ):
            return
        self.button.configure(state="disabled")
        self.progress.start(12)
        self.status.set("Iniciando actualización…")
        threading.Thread(target=self.update_worker, daemon=True).start()

    def update_worker(self):
        try:
            result = apply_update(report=lambda message: self.root.after(0, self.status.set, message))
            self.root.after(0, self.finish_success, result)
        except Exception as exc:
            self.root.after(0, self.finish_error, str(exc))

    def finish_success(self, message):
        self.progress.stop()
        self.button.configure(state="normal")
        self.status.set("Proceso terminado.")
        messagebox.showinfo("Actualizador de Cambiador", message, parent=self.root)

    def finish_error(self, message):
        self.progress.stop()
        self.button.configure(state="normal")
        self.status.set("No se ha completado la actualización.")
        messagebox.showerror(
            "No se pudo actualizar",
            message + "\n\nNo se instalarán archivos que no hayan superado las verificaciones.",
            parent=self.root,
        )


if __name__ == "__main__":
    try:
        root = tk.Tk()
        Updater(root)
        root.mainloop()
    except Exception as exc:
        import traceback
        details = traceback.format_exc()
        try:
            (APP_DIR / "actualizador_error.log").write_text(details, encoding="utf-8")
        except Exception:
            pass
        try:
            fallback = tk.Tk()
            fallback.withdraw()
            messagebox.showerror(
                "No se pudo iniciar el actualizador",
                str(exc) + "\\n\\nSe ha guardado el detalle en actualizador_error.log."
            )
            fallback.destroy()
        except Exception:
            print(details)
        raise

