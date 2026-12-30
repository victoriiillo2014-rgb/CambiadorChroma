import ast
from pathlib import Path

APP_SOURCE = Path("app.py").read_text(encoding="utf-8")
PREPARER_SOURCE = Path("cambiador/preparador_identidad.py").read_text(encoding="utf-8")
WORKFLOW_SOURCE = Path(".github/workflows/build-1-86.yml").read_text(encoding="utf-8")


def _method_source(class_name, method_name):
    tree = ast.parse(APP_SOURCE)
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name)
    method = next(
        node for node in cls.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == method_name
    )
    return ast.get_source_segment(APP_SOURCE, method)


def test_progress_window_is_not_global_or_modal():
    source = _method_source("AnimatedLoadingWindow", "__init__")
    forbidden = (
        '"-topmost"',
        "transient(",
        "grab_set(",
        "focus_force(",
        ".lift(",
        "overrideredirect(",
    )
    assert all(token not in source for token in forbidden)
    assert 'self.win.protocol("WM_DELETE_WINDOW", self.win.iconify)' in source


def test_progress_window_updates_without_nested_update_calls():
    source = _method_source("AnimatedLoadingWindow", "set_message")
    assert "message_label.configure(text=message)" in source
    assert ".update(" not in source
    assert ".update_idletasks(" not in source


def test_identity_analysis_runs_in_worker_and_reports_on_tk_thread():
    source = _method_source("App", "_prepare_identity_for_generation")
    assert "threading.Thread(" in source
    assert "queue.Queue()" in source
    assert "progress=lambda message: messages.put((\"progress\", message))" in source
    assert "self.after(40, process_messages)" in source
    assert "self.wait_variable(finished)" in source
    assert "self.attributes(\"-disabled\", True)" not in source


def test_identity_analysis_keeps_all_four_progress_phases():
    expected = (
        "Analizando rostro, identidad y tono de piel de la persona BASE…",
        "Observando longitud, color y caída del pelo de la referencia PEINADO…",
        "Observando longitud, color y caída del pelo de la persona BASE…",
        "Preparando la información analizada y las referencias para la generación…",
    )
    assert all(message in PREPARER_SOURCE for message in expected)

def test_workflow_uploads_the_zip_that_it_creates():
    archive_line = next(line for line in WORKFLOW_SOURCE.splitlines() if "Compress-Archive" in line)
    destination = archive_line.split("-DestinationPath ", 1)[1].split()[0].strip("'")
    upload_line = next(line for line in WORKFLOW_SOURCE.splitlines() if line.strip().startswith("path:"))
    upload_path = upload_line.split(":", 1)[1].strip()
    assert destination == upload_path

def test_progress_messages_remain_visible_long_enough_to_read():
    source = _method_source("App", "_prepare_identity_for_generation")
    assert '"next_message_at": time.monotonic() + 1.5' in source
    assert 'time.monotonic() + 1.5' in source
    assert "Cada fase permanece visible al menos 1,5 segundos" in source


def test_vickia_base_only_identity_rules_do_not_receive_normal_flow_override():
    source = _method_source("App", "_identity_instruction")
    base_only_return = source.index('return "', source.index("if base_only:"))
    normal_priority = source.index("JERARQUÍA OBLIGATORIA DE IDENTIDAD PARA EL FLUJO NORMAL")
    assert base_only_return < normal_priority
    assert "En este paso previo VickIA conserva exactamente el tono y subtono originales de BASE" in source
