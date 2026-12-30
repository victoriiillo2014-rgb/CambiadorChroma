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


def test_face_detection_progress_reports_attempts_and_base_original_authority():
    assert "Face Landmarker · intento" in PREPARER_SOURCE
    assert "fotografía BASE original completa" in PREPARER_SOURCE
    assert "_map_face_measurements_to_original" in PREPARER_SOURCE
    assert "_fallback_face_tiles(image)" in PREPARER_SOURCE
    assert "_detect_face(base_image, progress=progress)" in PREPARER_SOURCE


def test_face_crop_coordinates_are_mapped_back_to_original_base():
    import ast
    import numpy as np
    from cambiador.preparador_identidad import _map_face_measurements_to_original

    measurements = {
        "face_box": [0.25, 0.20, 0.75, 0.80],
        "face_outline": [(0.5, 0.5), (0.25, 0.2)],
        "eye_distance_face_width": 0.5,
    }
    mapped = _map_face_measurements_to_original(
        measurements, (200, 100, 600, 500), (1000, 1000)
    )
    assert np.allclose(mapped["face_box"], [0.3, 0.18, 0.5, 0.42])
    assert np.allclose(mapped["face_outline"][0], [0.4, 0.3])
    assert mapped["eye_distance_face_width"] == 0.5


def test_head_crop_is_derived_from_pose_landmarks():
    from cambiador.preparador_identidad import _head_crop_box_from_pose

    points = [(0.5, 0.5, 0.0) for _ in range(33)]
    points[0] = (0.50, 0.20, 0.95)
    points[2] = (0.47, 0.18, 0.95)
    points[5] = (0.53, 0.18, 0.95)
    points[7] = (0.44, 0.19, 0.80)
    points[8] = (0.56, 0.19, 0.80)
    box = _head_crop_box_from_pose(points, (1000, 1500))
    assert box is not None
    left, top, right, bottom = box
    assert left < 500 < right
    assert top < 300 < bottom
    assert right - left == bottom - top
    assert right - left < 500
