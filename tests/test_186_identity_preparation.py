import numpy as np
from PIL import Image

from cambiador.preparador_identidad import (
    PreparationError,
    _face_measurements,
    _rgb_lab,
)


def test_face_measurements_returns_stable_normalized_ratios():
    points = [type("Point", (), {"x": 0.5, "y": 0.5})() for _ in range(478)]
    values = {
        234: (0.2, 0.5), 454: (0.8, 0.5),
        10: (0.5, 0.1), 152: (0.5, 0.9),
        33: (0.35, 0.4), 263: (0.65, 0.4),
        98: (0.44, 0.55), 327: (0.56, 0.55),
        61: (0.4, 0.68), 291: (0.6, 0.68),
        168: (0.5, 0.42), 2: (0.5, 0.58),
    }
    for index, (x, y) in values.items():
        points[index].x = x
        points[index].y = y

    result = _face_measurements(points)

    assert result["face_width_height"] == 0.75
    assert result["eye_distance_face_width"] == 0.5
    assert result["nose_width_eye_distance"] == 0.4
    assert result["mouth_width_eye_distance"] == 0.667
    assert len(result["face_box"]) == 4


def test_rgb_lab_is_repeatable_for_same_color():
    assert _rgb_lab(np.array([180, 120, 90])) == _rgb_lab(np.array([180, 120, 90]))


def test_preparation_error_keeps_phase_and_original_exception():
    original = FileNotFoundError("modelo ausente")
    error = PreparationError("CABELLO", "No se ha podido cargar el modelo.", original)

    assert error.phase == "CABELLO"
    assert error.original_type == "FileNotFoundError"
    assert "modelo ausente" in str(error)


def test_rgb_lab_uses_three_channels():
    lab = _rgb_lab(np.array([128, 128, 128]))
    assert len(lab) == 3
    assert 0 <= lab[0] <= 100
