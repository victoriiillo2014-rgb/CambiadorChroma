"""Actualizador gráfico independiente para Cambiador modular."""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.request, zipfile
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

MANIFEST_URL = "https://github.com/victoriiillo2014-rgb/CambiadorChroma/releases/download/latest/manifest.json"
UPDATER_VERSION = "0.1.21"
MODULE_PREFIX = "cambiador/"
def fresh_manifest_url() -> str:
    # Igual que MotorLocal: manifiesto desde la Release latest, con cabeceras no-cache.
    return MANIFEST_URL


APP_EXE: Path | None = None
MODULE_DIR: Path | None = None
BACKUP_DIR: Path | None = None
VERSION_FILE: Path | None = None
CONFIG_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Cambiador" / "Actualizador"
CONFIG_FILE = CONFIG_DIR / "config.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def replace_file_with_retry(source: Path, target: Path) -> None:
    """Reemplaza un archivo en Windows tolerando el bloqueo breve del antivirus."""
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        try:
            # Un EXE marcado como solo lectura no puede sustituirse con os.replace.
            target.chmod(target.stat().st_mode | 0o200)
            if os.name == "nt":
                import ctypes
                get_attrs = ctypes.windll.kernel32.GetFileAttributesW
                set_attrs = ctypes.windll.kernel32.SetFileAttributesW
                attrs = get_attrs(str(target))
                if attrs != 0xFFFFFFFF and attrs & 0x1:  # FILE_ATTRIBUTE_READONLY
                    set_attrs(str(target), attrs & ~0x1)
        except OSError:
            pass

    last_error = None
    for attempt in range(12):
        try:
            os.replace(source, target)
            return
        except PermissionError as exc:
            last_error = exc
            if attempt < 11:
                time.sleep(0.75)
    raise PermissionError(
        f"No se ha podido sustituir {target.name} después de varios intentos. "
        "Windows sigue bloqueando el archivo o la protección del sistema impide modificarlo. "
        "No se ha eliminado el ejecutable anterior."
    ) from last_error


def locate_installation(exe: Path):
    exe = exe.expanduser().resolve()
    if not exe.is_file() or exe.name.casefold() != "cambiador.exe":
        raise FileNotFoundError("Selecciona el archivo Cambiador.exe de la instalación modular.")
    root = exe.parent
    candidates = (root / "_internal" / "cambiador", root / "cambiador")
    modules = next((p.resolve() for p in candidates if p.is_dir()), None)
    if modules is None:
        raise FileNotFoundError(
            "No encuentro la carpeta de módulos 'cambiador'. Comprueba que has seleccionado "
            "el Cambiador modular y que conservas la carpeta _internal o cambiador."
        )
    return exe, modules


def safe_module_path(raw: str, module_dir: Path) -> Path:
    if not isinstance(raw, str) or not raw or "\x00" in raw or "\\" in raw:
        raise ValueError(f"Ruta de módulo no permitida: {raw}")
    p = PurePosixPath(raw)
    if p.is_absolute() or ".." in p.parts or not raw.startswith(MODULE_PREFIX) or ":" in raw or len(p.parts) < 2:
        raise ValueError(f"Ruta de módulo no permitida: {raw}")
    target = module_dir.joinpath(*p.parts[1:])
    if not target.resolve().is_relative_to(module_dir.resolve()):
        raise ValueError(f"Ruta fuera de la carpeta de módulos: {raw}")
    return target


def safe_install_path(raw: str, module_dir: Path, app_dir: Path) -> Path:
    # El ejecutable principal se distribuye en la raíz, fuera de _internal/cambiador.
    if raw == "Cambiador.exe":
        return app_dir / "Cambiador.exe"
    if raw == "actualziacon exitosa.txt":
        target = app_dir / raw
        if target.resolve().parent != app_dir.resolve():
            raise ValueError(f"Ruta de instalación no permitida: {raw}")
        return target
    return safe_module_path(raw, module_dir)


def download(url: str, destination: Path) -> None:
    if not isinstance(url, str) or not url.lower().startswith("https://"):
        raise ValueError("Solo se permiten descargas HTTPS.")
    request = urllib.request.Request(
        url, headers={"User-Agent": "Cambiador-Updater", "Cache-Control": "no-cache, no-store", "Pragma": "no-cache"}
    )
    with urllib.request.urlopen(request, timeout=40) as response, destination.open("wb") as out:
        if not response.geturl().lower().startswith("https://"):
            raise ValueError("La descarga intentó continuar sin HTTPS.")
        shutil.copyfileobj(response, out)


def download_verified(url: str, destination: Path, expected_sha: str, expected_size: int, name: str) -> None:
    last_error = "sin respuesta"
    for attempt in range(1, 4):
        separator = "&" if "?" in url else "?"
        request = urllib.request.Request(
            f"{url}{separator}sha256={expected_sha}&retry={attempt}",
            headers={"User-Agent": "Cambiador-Updater", "Cache-Control": "no-cache, no-store", "Pragma": "no-cache"},
        )
        try:
            with urllib.request.urlopen(request, timeout=180) as response, destination.open("wb") as out:
                if not response.geturl().lower().startswith("https://"):
                    raise ValueError("La descarga intentó continuar sin HTTPS.")
                shutil.copyfileobj(response, out)
            actual_size = destination.stat().st_size
            actual_sha = sha256_file(destination).lower()
            if actual_sha == expected_sha.lower() and actual_size == expected_size:
                return
            last_error = (
                f"SHA esperado: {expected_sha}\\nSHA recibido: {actual_sha}\\n"
                f"Tamaño esperado: {expected_size}\\nTamaño recibido: {actual_size}"
            )
        except Exception as exc:
            last_error = str(exc)
        destination.unlink(missing_ok=True)
        if attempt < 3:
            time.sleep(attempt)
    raise RuntimeError(f"No se pudo verificar {name} tras 3 intentos.\\n{last_error}\\nNo se ha instalado ningún archivo.")



def preserve_latest_zip(zip_path: Path, app_dir: Path, manifest: dict) -> Path:
    """Conserva únicamente el ZIP de módulos más reciente, como MotorLocal."""
    backup_dir = Path(app_dir) / "Datos" / "Actualizador" / "CopiasZIP"
    backup_dir.mkdir(parents=True, exist_ok=True)
    destination = backup_dir / "Cambiador-Actualizacion-ultimo.zip"
    temporary = backup_dir / "Cambiador-Actualizacion-ultimo.zip.tmp"
    shutil.copy2(zip_path, temporary)
    os.replace(temporary, destination)

    # Eliminar copias ZIP antiguas de Cambiador; no tocar las de otras aplicaciones.
    for old_zip in backup_dir.glob("Cambiador-Actualizacion-*.zip"):
        if old_zip != destination:
            old_zip.unlink(missing_ok=True)

    package = manifest["package"]
    metadata = {
        "commit": manifest.get("commit"),
        "version": manifest.get("version"),
        "sha256": package["sha256"],
        "size": package["size"],
        "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    metadata_tmp = backup_dir / "informacion-cambiador.json.tmp"
    metadata_tmp.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(metadata_tmp, backup_dir / "informacion-cambiador.json")
    return destination



def prune_backup_history(backup_dir: Path, keep: int = 3) -> list[Path]:
    """Conserva las tres copias de restauración más recientes del actualizador."""
    if keep < 1:
        raise ValueError("Debe conservarse al menos una copia de seguridad.")
    if not backup_dir.is_dir():
        return []
    # Solo se consideran carpetas de respaldo creadas con el formato UTC del actualizador.
    backups = sorted(
        (
            path for path in backup_dir.iterdir()
            if path.is_dir()
            and len(path.name) == 16
            and path.name[8] == "T"
            and path.name.endswith("Z")
            and path.name[:8].isdigit()
            and path.name[9:15].isdigit()
        ),
        key=lambda path: path.name,
        reverse=True,
    )
    removed = []
    for old_backup in backups[keep:]:
        try:
            shutil.rmtree(old_backup)
            removed.append(old_backup)
        except OSError:
            # La limpieza nunca debe invalidar una actualización ya instalada.
            pass
    return removed

def version_tuple(value: str):
    try:
        return tuple(int(part) for part in value.split("."))
    except (ValueError, AttributeError):
        return (0,)


def maybe_update_updater(report=None) -> bool:
    """Actualiza el paquete portable completo, incluyendo las DLL de Python."""
    if not getattr(sys, "frozen", False):
        return False
    current_exe = Path(sys.executable).resolve()
    current_dir = current_exe.parent
    work = Path(tempfile.mkdtemp(prefix="cambiador-updater-self-"))
    try:
        manifest_path = work / "manifest.json"
        download(fresh_manifest_url(), manifest_path)
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        updater = manifest.get("updater", {})
        new_version = updater.get("version")
        url = updater.get("url")
        expected_hash = updater.get("sha256")
        expected_size = updater.get("size")
        if not isinstance(new_version, str) or version_tuple(new_version) <= version_tuple(UPDATER_VERSION):
            return False
        if not isinstance(url, str) or not url.lower().startswith("https://"):
            raise ValueError("El manifiesto no contiene una descarga HTTPS válida del actualizador.")
        if not isinstance(expected_hash, str) or len(expected_hash) != 64 or any(c not in "0123456789abcdefABCDEF" for c in expected_hash):
            raise ValueError("El manifiesto no contiene un SHA-256 válido del paquete del actualizador.")
        if report:
            report(f"Descargando el paquete portable del Actualizador v{new_version}…")
        archive = work / "Actualizador-portable.zip"
        download_verified(url, archive, expected_hash, expected_size, "paquete portable del actualizador")
        extracted = work / "extraido"
        extracted.mkdir()
        with zipfile.ZipFile(archive) as zf:
            for info in zf.infolist():
                name = PurePosixPath(info.filename)
                if name.is_absolute() or ".." in name.parts or not name.parts or name.parts[0] != "Actualizador":
                    raise ValueError("El ZIP del actualizador contiene una ruta no permitida.")
                if ((info.external_attr >> 16) & 0o170000) == 0o120000:
                    raise ValueError("El ZIP del actualizador contiene un enlace no permitido.")
            zf.extractall(extracted)
        source_dir = extracted / "Actualizador"
        if not (source_dir / "Actualizador.exe").is_file() or not (source_dir / "_internal").is_dir():
            raise ValueError("El paquete portable no contiene Actualizador.exe y sus DLL.")
        new_dir = current_dir.with_name(current_dir.name + ".new")
        shutil.rmtree(new_dir, ignore_errors=True)
        shutil.copytree(source_dir, new_dir)
        import base64
        current_dir_b64 = base64.b64encode(str(current_dir).encode("utf-8")).decode("ascii")
        new_dir_b64 = base64.b64encode(str(new_dir).encode("utf-8")).decode("ascii")
        exe_b64 = base64.b64encode(str(current_dir / "Actualizador.exe").encode("utf-8")).decode("ascii")
        ps = r"""
$ErrorActionPreference = 'Stop'
$pidToWait = [int]$args[0]
$currentDir = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('CURRENT_B64'))
$newDir = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('NEW_B64'))
$exe = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('EXE_B64'))
$backup = $currentDir + '.old'
while (Get-Process -Id $pidToWait -ErrorAction SilentlyContinue) { Start-Sleep -Milliseconds 400 }
try {
    if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Recurse -Force }
    Move-Item -LiteralPath $currentDir -Destination $backup
    Move-Item -LiteralPath $newDir -Destination $currentDir
    $newProcess = Start-Process -FilePath $exe -ArgumentList '--resume-update' -PassThru
    Start-Sleep -Seconds 4
    if ($newProcess.HasExited) { throw 'La nueva versión no ha conseguido arrancar.' }
    Remove-Item -LiteralPath $backup -Recurse -Force
} catch {
    if ($newProcess -and -not $newProcess.HasExited) { Stop-Process -Id $newProcess.Id -Force -ErrorAction SilentlyContinue }
    if (Test-Path -LiteralPath $currentDir) { Remove-Item -LiteralPath $currentDir -Recurse -Force }
    if (Test-Path -LiteralPath $backup) {
        Move-Item -LiteralPath $backup -Destination $currentDir
        Start-Process -FilePath $exe
    }
    throw
}
Remove-Item -LiteralPath $PSCommandPath -Force
""".replace("CURRENT_B64", current_dir_b64).replace("NEW_B64", new_dir_b64).replace("EXE_B64", exe_b64)
        helper = current_dir.parent / "reemplazar_actualizador.ps1"
        helper.write_text(ps, encoding="utf-8")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", str(helper), str(os.getpid())], creationflags=flags, close_fds=True)
        return True
    finally:
        shutil.rmtree(work, ignore_errors=True)


def apply_update(exe_path: Path, manifest_url: str = MANIFEST_URL, report=None) -> str:
    global APP_EXE, MODULE_DIR, BACKUP_DIR, VERSION_FILE
    APP_EXE, MODULE_DIR = locate_installation(exe_path)
    APP_DIR = APP_EXE.parent
    BACKUP_DIR = APP_DIR / "actualizador_backup"
    VERSION_FILE = APP_DIR / "version.json"
    lock = APP_DIR / ".cambiador_update.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise RuntimeError("Ya hay otra actualización en curso.") from None
    os.close(fd)

    def status(msg):
        if report:
            report(msg)

    try:
        with tempfile.TemporaryDirectory(prefix="cambiador-update-") as tmp:
            work = Path(tmp)
            status("Consultando la versión disponible…")
            manifest_file = work / "manifest.json"
            download(fresh_manifest_url() if manifest_url == MANIFEST_URL else manifest_url, manifest_file)
            manifest = json.loads(manifest_file.read_text(encoding="utf-8-sig"))
            version = manifest.get("version")
            package = manifest.get("package")
            package_url = package.get("url") if isinstance(package, dict) else None
            package_hash = package.get("sha256") if isinstance(package, dict) else None
            package_size = package.get("size") if isinstance(package, dict) else None
            file_items = manifest.get("files")
            if (manifest.get("repository") != "victoriiillo2014-rgb/CambiadorChroma"
                    or not isinstance(version, str) or not version.strip()
                    or not isinstance(package_url, str) or not package_url.lower().startswith("https://")
                    or not isinstance(package_hash, str) or len(package_hash) != 64
                    or not isinstance(package_size, int) or package_size <= 0
                    or not isinstance(file_items, list) or not file_items):
                raise ValueError("El manifiesto publicado no tiene el formato MotorLocal esperado.")
            files = {}
            sizes = {}
            for item in file_items:
                if not isinstance(item, dict):
                    raise ValueError("El manifiesto contiene una entrada de archivo no válida.")
                name, digest, size = item.get("path"), item.get("sha256"), item.get("size")
                safe_install_path(name, MODULE_DIR, APP_DIR)
                if (not isinstance(digest, str) or len(digest) != 64
                        or any(c not in "0123456789abcdefABCDEF" for c in digest)
                        or not isinstance(size, int) or size < 0):
                    raise ValueError(f"Hash o tamaño no válido para {name}.")
                if name in files:
                    raise ValueError(f"Archivo duplicado en el manifiesto: {name}")
                files[name] = digest
                sizes[name] = size
            status(f'Manifiesto recibido: versión {version}; {len(files)} archivos.')
            required_test_file = 'actualziacon exitosa.txt'
            if required_test_file not in files:
                raise ValueError(f'El manifiesto {version} no incluye {required_test_file}. No se ha modificado nada.')

            try:
                current = json.loads(VERSION_FILE.read_text(encoding="utf-8")).get("version")
            except (OSError, ValueError):
                current = None
            if current == version:
                # No confiar solo en version.json: una actualización anterior pudo
                # registrar la versión aunque faltara algún archivo de la entrega.
                all_files_ok = True
                for name, expected_hash in files.items():
                    installed = safe_install_path(name, MODULE_DIR, APP_DIR)
                    if not installed.is_file() or sha256_file(installed).lower() != expected_hash.lower():
                        all_files_ok = False
                        break
                if all_files_ok:
                    return f"Cambiador ya está actualizado ({version}); todos los archivos están verificados."
                status("La versión coincide, pero falta un archivo o está dañado. Reparando módulos…")

            status(f"Descargando actualización completa de la versión {version}…")
            archive = work / "Cambiador-Actualizacion.zip"
            status("Descargando ZIP de ejecutable y módulos; verificando tamaño/SHA-256…")
            download_verified(package_url, archive, package_hash, package_size, "ZIP de actualización")

            staging = work / "staging"
            staging.mkdir()
            expected = set(files)
            found = set()
            with zipfile.ZipFile(archive) as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    name = PurePosixPath(info.filename).as_posix()
                    safe_install_path(name, MODULE_DIR, APP_DIR)
                    if name in found or ((info.external_attr >> 16) & 0o170000) == 0o120000:
                        raise ValueError("El ZIP contiene archivos duplicados o enlaces no permitidos.")
                    found.add(name)
                    dest = staging.joinpath(*PurePosixPath(name).parts)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info) as src, dest.open("wb") as out:
                        shutil.copyfileobj(src, out)
            if found != expected:
                raise ValueError("Los archivos del ZIP no coinciden con el manifiesto.")
            for name, expected_hash in files.items():
                staged = staging.joinpath(*PurePosixPath(name).parts)
                if (not staged.is_file() or staged.stat().st_size != sizes[name]
                        or sha256_file(staged).lower() != expected_hash.lower()):
                    raise ValueError(f"El tamaño o hash de {name} no coincide. No se ha modificado nada.")

            zip_backup = preserve_latest_zip(archive, APP_DIR, manifest)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = BACKUP_DIR / stamp
            changed = []
            old_version = VERSION_FILE.read_bytes() if VERSION_FILE.exists() else None
            try:
                names = sorted(expected)
                for i, name in enumerate(names, 1):
                    status(f"Instalando módulos verificados… {i}/{len(names)}")
                    target = safe_install_path(name, MODULE_DIR, APP_DIR)
                    staged = staging.joinpath(*PurePosixPath(name).parts)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    saved = backup.joinpath(*PurePosixPath(name).parts)
                    if target.exists():
                        saved.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(target, saved)
                    changed.append((target, saved))
                    replacement = target.with_name(target.name + ".update_tmp")
                    shutil.copy2(staged, replacement)
                    replace_file_with_retry(replacement, target)
                version_tmp = VERSION_FILE.with_suffix(".json.tmp")
                version_tmp.write_text(json.dumps({
                    "version": version,
                    "app_version": manifest.get("app_version", version),
                    "updater_version": manifest.get("updater", {}).get("version", UPDATER_VERSION),
                    "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                }, indent=2, ensure_ascii=False), encoding="utf-8")
                os.replace(version_tmp, VERSION_FILE)
            except Exception:
                status("Error durante la instalación. Restaurando la copia anterior…")
                for target, saved in reversed(changed):
                    try:
                        if saved.exists():
                            os.replace(saved, target)
                        else:
                            target.unlink(missing_ok=True)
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
            test_file = safe_install_path(required_test_file, MODULE_DIR, APP_DIR)
            if not test_file.is_file() or sha256_file(test_file).lower() != files[required_test_file].lower():
                raise RuntimeError("La instalación terminó, pero el archivo de prueba no quedó verificado.")
            removed_backups = prune_backup_history(BACKUP_DIR, keep=3)
            cleanup_note = (
                f"\nSe han retirado {len(removed_backups)} copias antiguas; se conservan las 3 más recientes."
                if removed_backups else "\nSe conservan las 3 copias de seguridad más recientes."
            )
            return f"Actualización aplicada: {version}.\nArchivo de prueba instalado y verificado: {test_file.name}\nÚltimo ZIP verificado guardado en:\n{zip_backup}\n\nCopia de los archivos anteriores guardada en:\n{backup}{cleanup_note}"
    finally:
        lock.unlink(missing_ok=True)


class Updater:
    def __init__(self, root):
        self.root = root
        root.title("Actualizador de Cambiador")
        root.geometry("720x430")
        root.minsize(650, 400)
        root.resizable(False, False)
        try:
            saved = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            initial = saved.get("exe_path", "")
        except Exception:
            initial = ""
        self.exe_path = tk.StringVar(value=initial)
        ttk.Label(root, text="Cambiador · Actualizador", font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=24, pady=(20, 4))
        ttk.Label(root, text="Selecciona dónde está instalado Cambiador. No necesitas tener MotorLocal en la misma carpeta.").pack(anchor="w", padx=24, pady=(0, 16))
        ttk.Separator(root).pack(fill="x", padx=24, pady=(0, 16))
        ttk.Label(root, text="Ubicación del ejecutable Cambiador.exe:").pack(anchor="w", padx=24)
        row = ttk.Frame(root)
        row.pack(fill="x", padx=24, pady=(6, 8))
        ttk.Entry(row, textvariable=self.exe_path).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Elegir ejecutable…", command=self.choose_exe).pack(side="left", padx=(8, 0))
        self.location = tk.StringVar(value="Selecciona Cambiador.exe para localizar sus módulos.")
        ttk.Label(root, textvariable=self.location, wraplength=660).pack(anchor="w", padx=24, pady=(4, 12))
        self.status = tk.StringVar(value="Cuando la ubicación esté seleccionada, pulsa «Buscar y actualizar».")
        ttk.Label(root, textvariable=self.status, wraplength=660).pack(anchor="w", padx=24, pady=(8, 10))
        self.progress = ttk.Progressbar(root, mode="indeterminate", length=660)
        self.progress.pack(fill="x", padx=24, pady=(0, 14))
        self.button = ttk.Button(root, text="Buscar y actualizar", command=self.start)
        self.button.pack(pady=(2, 14))
        ttk.Label(root, text="Actualiza el EXE y los módulos incluidos en la entrega. MotorLocal, datos y modelos permanecen intactos.", wraplength=660).pack(padx=24)
        if initial:
            self.validate_saved()

    def validate_saved(self):
        try:
            exe, modules = locate_installation(Path(self.exe_path.get()))
            self.location.set(f"Instalación localizada: {exe.parent}\nMódulos: {modules}")
        except Exception as exc:
            self.location.set(str(exc))

    def choose_exe(self):
        selected = filedialog.askopenfilename(title="Selecciona Cambiador.exe", filetypes=[("Cambiador", "Cambiador.exe"), ("Ejecutables", "*.exe")])
        if not selected:
            return
        self.exe_path.set(selected)
        try:
            exe, modules = locate_installation(Path(selected))
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            CONFIG_FILE.write_text(json.dumps({"exe_path": str(exe)}, indent=2), encoding="utf-8")
            self.location.set(f"Instalación localizada: {exe.parent}\nMódulos: {modules}")
            self.status.set("Ubicación guardada. Cierra Cambiador antes de actualizar.")
        except Exception as exc:
            self.location.set(str(exc))
            messagebox.showwarning("No encuentro la instalación modular", str(exc), parent=self.root)

    def start(self, confirmed=False):
        try:
            exe, modules = locate_installation(Path(self.exe_path.get()))
        except Exception as exc:
            messagebox.showwarning("Selecciona Cambiador.exe", str(exc), parent=self.root)
            return
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps({"exe_path": str(exe)}, indent=2), encoding="utf-8")
        if not confirmed and not messagebox.askyesno("Actualizar Cambiador", f"Instalación seleccionada:\n{exe}\n\nCierra Cambiador antes de continuar. Se actualizarán el ejecutable y los módulos que incluya esta entrega. Se guardará una copia anterior. No se tocarán tus datos ni modelos. ¿Continuar?", parent=self.root):
            return
        self.button.configure(state="disabled")
        self.progress.start(12)
        self.status.set("Iniciando actualización…")
        threading.Thread(target=self.worker, args=(exe,), daemon=True).start()

    def worker(self, exe):
        try:
            report = lambda msg: self.root.after(0, self.status.set, msg)
            if maybe_update_updater(report=report):
                self.root.after(0, self.finish_self_update)
                return
            result = apply_update(exe, report=report)
            self.root.after(0, self.finish, True, result)
        except Exception as exc:
            self.root.after(0, self.finish, False, str(exc))

    def finish_self_update(self):
        self.progress.stop()
        messagebox.showinfo("Actualizador renovado", "Se ha descargado una versión nueva y verificada. Se abrirá automáticamente.", parent=self.root)
        self.root.destroy()

    def finish(self, ok, message):
        self.progress.stop()
        self.button.configure(state="normal")
        self.status.set("Actualización completada." if ok else "No se ha completado la actualización.")
        (messagebox.showinfo if ok else messagebox.showerror)("Actualizador de Cambiador", message, parent=self.root)


if __name__ == "__main__":
    try:
        root = tk.Tk()
        updater = Updater(root)
        if "--resume-update" in sys.argv:
            # La confirmación ya se aceptó antes de reemplazar el actualizador.
            root.after(350, lambda: updater.start(confirmed=True))
        root.mainloop()
    except Exception as exc:
        import traceback
        details = traceback.format_exc()
        try:
            (Path(sys.executable).resolve().parent / "actualizador_error.log").write_text(details, encoding="utf-8")
        except Exception:
            pass
        try:
            messagebox.showerror("Error al iniciar el actualizador", str(exc))
        except Exception:
            print(details)
        raise
