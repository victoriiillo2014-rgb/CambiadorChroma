"""Actualizador seguro de módulos externos de Cambiador.

Se ejecuta con la aplicación cerrada. Solo sustituye archivos dentro de
cambiador/; nunca modifica el ejecutable, preferencias ni fotografías.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import tempfile
import urllib.request
import zipfile
from datetime import datetime, timezone

APP_DIR = Path(__file__).resolve().parent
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
    request = urllib.request.Request(url, headers={"User-Agent": "Cambiador-Updater/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response, destination.open("wb") as out:
        shutil.copyfileobj(response, out)


def safe_module_path(raw: str) -> Path:
    posix = PurePosixPath(raw)
    if (
        posix.is_absolute()
        or ".." in posix.parts
        or not raw.startswith(MODULE_PREFIX)
        or "\\" in raw
        or ":" in raw
        or "\x00" in raw
    ):
        raise ValueError(f"Ruta de módulo no permitida: {raw}")
    if len(posix.parts) < 2:
        raise ValueError(f"Ruta de módulo no válida: {raw}")
    return APP_DIR.joinpath(*posix.parts)

def load_manifest(url: str, work: Path) -> dict:
    manifest_path = work / "manifest.json"
    download(url, manifest_path)
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(data.get("version"), str) or not data["version"].strip():
        raise ValueError("El manifiesto no contiene una versión válida.")
    if not isinstance(data.get("package_url"), str) or not isinstance(data.get("package_sha256"), str):
        raise ValueError("El manifiesto no contiene el paquete y su SHA-256.")
    files = data.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("El manifiesto no contiene archivos.")
    for name, digest in files.items():
        safe_module_path(name)
        if not isinstance(digest, str) or len(digest) != 64:
            raise ValueError(f"Hash no válido para {name}")
    return data


def apply_update(manifest_url: str) -> str:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cambiador-update-") as temp:
        work = Path(temp)
        manifest = load_manifest(manifest_url, work)
        version = manifest["version"]
        current = {}
        try:
            current = json.loads(VERSION_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
        if current.get("version") == version:
            return f"Cambiador ya está actualizado ({version})."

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
                if relative.is_absolute() or ".." in relative.parts:
                    raise ValueError("El ZIP contiene una ruta no segura.")
                name = relative.as_posix()
                safe_module_path(name)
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
        try:
            for name in sorted(expected):
                target = safe_module_path(name)
                staged = staging.joinpath(*PurePosixPath(name).parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():
                    saved = backup.joinpath(*PurePosixPath(name).parts)
                    saved.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(target, saved)
                changed.append((target, backup.joinpath(*PurePosixPath(name).parts)))
                replacement = target.with_name(target.name + ".update_tmp")
                shutil.copy2(staged, replacement)
                os.replace(replacement, target)
            VERSION_FILE.write_text(
                json.dumps({"version": version}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            for target, saved in reversed(changed):
                try:
                    if saved.exists():
                        os.replace(saved, target)
                    elif target.exists():
                        target.unlink()
                except OSError:
                    pass
            raise
        return f"Actualización aplicada: {version}. Copia anterior: {backup}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Actualiza solo los módulos externos de Cambiador.")
    parser.add_argument("--manifest-url", required=True, help="URL HTTPS del manifiesto de actualización.")
    args = parser.parse_args()
    if not args.manifest_url.lower().startswith("https://"):
        parser.error("El manifiesto debe descargarse mediante HTTPS.")
    try:
        print(apply_update(args.manifest_url))
        return 0
    except Exception as exc:
        print(f"No se pudo aplicar la actualización: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
