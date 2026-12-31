from pathlib import Path
import ast

APP = Path("app.py").read_text(encoding="utf-8")
PROMPTS = Path("cambiador/prompts.py").read_text(encoding="utf-8")
CONFIG = Path("cambiador/configuracion.py").read_text(encoding="utf-8")
CLIPBOARD = Path("cambiador/portapapeles.py").read_text(encoding="utf-8")


def _method(source, name):
    tree = ast.parse(source)
    app_class = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "App")
    node = next(
        node for node in app_class.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name
    )
    return ast.get_source_segment(source, node)


def test_toolbar_order_and_existing_generate_emphasis_are_preserved():
    start = APP.index("# Orden de trabajo: empezar, recuperar, generar y guardar")
    end = APP.index("# Zona de trabajo:", start)
    toolbar = APP[start:end]
    expected = (
        'text="✨ Nuevo diseño"',
        'text="🧩 Precargar"',
        'text="📋 Generar"',
        'text="💾 Guardar diseño"',
        'text="Abrir Google IA"',
        'text="🎨 Estilo"',
        'text="🖼 Referencias actuales"',
        'text="Catalogador OK"',
        'text="Recortadora OK"',
        'text="⚙ Ajustes"',
        'text="📖 Bitácora"',
    )
    positions = [toolbar.index(token) for token in expected]
    assert positions == sorted(positions)
    assert 'text="📋 Generar", style="Big.TButton"' in toolbar
    assert 'text="✨ Nuevo diseño", style="Top.TButton"' in toolbar
    assert "Gemini" not in toolbar
    assert "ChatGPT" not in toolbar
    assert "Vista previa" not in toolbar


def test_hairstyle_reference_controls_actual_cut_length_and_silhouette():
    from cambiador.prompts import PromptMixin

    prompt = PromptMixin.hairstyle_identity_lock_line()
    for phrase in (
        "NO CONSERVAR POR INERCIA EL PEINADO BASE",
        "reemplaza el cabello anterior de BASE",
        "No promedies ambas longitudes",
        "punto de nacimiento",
        "extremo inferior de cada sección visible",
        "Si PEINADO muestra un corte corto y BASE tiene el pelo largo",
        "si PEINADO muestra pelo más largo que BASE",
        "La silueta exterior",
        "nunca puede cambiar el corte, la longitud, la dirección o la caída",
        "tono y subtono originales de la piel",
    ):
        assert phrase in prompt


def test_new_design_asks_to_save_only_when_the_current_design_is_dirty():
    source = _method(APP, "clear_all")
    assert "self._has_unsaved_design_changes()" in source
    assert "self._confirm_unsaved_design_before_new()" in source
    assert 'choice == "save"' in source
    assert 'choice == "cancel"' in source
    assert "self.save_design_as()" in source
    assert "Si el usuario cancela el guardado o este falla" in source
    dialog = _method(APP, "_confirm_unsaved_design_before_new")
    assert 'text="Guardar y empezar nuevo"' in dialog
    assert 'text="Empezar sin guardar"' in dialog
    assert 'text="Cancelar"' in dialog
    fingerprint = _method(APP, "_design_fingerprint")
    assert "hashlib.sha256" in fingerprint
    assert "self._design_state()" in fingerprint


def test_save_and_precargar_update_the_clean_design_baseline():
    save = _method(APP, "save_design_as")
    load = _method(APP, "precargar_diseno")
    assert "return True" in save
    assert "return False" in save
    assert "self._saved_design_fingerprint = self._design_fingerprint()" in save
    assert "self._saved_design_fingerprint = self._design_fingerprint()" in load


def test_current_references_window_contains_only_uploaded_images_and_copy_actions():
    items = _method(APP, "_current_reference_items")
    window = _method(APP, "open_current_references")
    assert "if image is not None:" in items
    assert "self.accessories" in items
    assert "self.tattoos" in items
    assert "self.makeup_references" in items
    assert "Aquí tienes las fotos por si Google necesita ayuda" in window
    assert 'text="Copiar"' in window
    assert 'text="Volver"' in window
    assert "thumbnail.thumbnail((132, 96)" in window


def test_reference_copy_uses_windows_image_clipboard_not_a_file_path():
    assert "def publish_image_to_clipboard(image):" in CLIPBOARD
    assert "image.convert(\"RGB\").save(bitmap, format=\"BMP\")" in CLIPBOARD
    assert "CF_DIB" in CLIPBOARD
    assert "user32.SetClipboardData(8, handle)" in CLIPBOARD


def test_recortadora_binding_is_persisted_and_opens_without_closing_cambiador():
    source = _method(APP, "configure_recortadora")
    assert "Recortadora Convertible.exe" in source
    assert "subprocess.Popen(" in source
    assert "cwd=str(Path(current).resolve().parent)" in source
    assert "self.recortadora_button.configure(text=\"Recortadora OK\")" in source
    assert "self.destroy()" not in source
    assert "self.quit()" not in source
    assert '"recortadora_exe": data.get("recortadora_exe", "")' in CONFIG
    assert '"recortadora_exe": cfg.get("recortadora_exe", "")' in CONFIG
