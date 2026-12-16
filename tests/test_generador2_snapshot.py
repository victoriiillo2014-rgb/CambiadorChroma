"""Pruebas del adaptador de controles reales para Generador 2.0."""
from cambiador.generador2.snapshot import capture_selection_snapshot


class Variable:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class TextBox:
    def __init__(self, value):
        self.value = value

    def get(self, *_args):
        return self.value


class Slot:
    def __init__(self, image=None):
        self.image = image


class FakeApp:
    def __init__(self):
        self.chest_var = Variable("Sin editar")
        self.figure_var = Variable("Cintura más marcada")
        self.height_var = Variable("Sin editar")
        self.build_var = Variable("Sin editar")
        self.intensity_var = Variable("Normal")
        self.hair_color_var = Variable("Rubio")
        self.nail_length_var = Variable("Tamaño 3 — 11 mm — M (Media)")
        self.image_style_var = Variable("Fotorealista")
        self.base_is_normal = False
        self.base_description = ""
        self.check_vars = {
            "sin_vello": Variable(True),
            "piel_suave": Variable(False),
        }
        self.slots = {
            "base": Slot("base-image"),
            "peinado": Slot("hair-image"),
            "fondo": Slot(),
        }
        self.accessories = [{
            "kind": "Gafas",
            "label": "Montura negra",
            "location": "",
            "filename": "gafas.jpg",
            "image": object(),
        }]
        self.makeup_references = []
        self.tattoos = []
        self.background_text = Variable("")
        self.pose_text = Variable("")
        self.extra = TextBox("")


def test_snapshot_captures_current_selectors_modifiers_and_references():
    app = FakeApp()
    snapshot = capture_selection_snapshot(app)
    assert snapshot.selectors["figura"] == "Cintura más marcada"
    assert snapshot.selectors["color_pelo"] == "Rubio"
    assert snapshot.selectors["unas_longitud"].startswith("Tamaño 3")
    assert snapshot.modifiers["sin_vello"] is True
    assert snapshot.modifiers["piel_suave"] is False
    assert snapshot.references["peinado"] is True
    assert snapshot.references["fondo"] is False
    assert snapshot.references["accesorio:0:Gafas"] is True
    assert snapshot.references["accesorios"] is True
    assert snapshot.modifiers["accesorio:0:tipo"] == "Gafas"
    assert snapshot.modifiers["accesorio:0:etiqueta"] == "Montura negra"
    assert snapshot.modifiers["accesorio:0:archivo"] == "gafas.jpg"
    assert snapshot.mode == "standard"


def test_snapshot_detects_nails_only_mode():
    app = FakeApp()
    app.base_is_normal = True
    app.base_description = "Solo uñas"
    assert capture_selection_snapshot(app).mode == "solo_unas"


def test_snapshot_captures_tattoo_reference_and_its_real_location_fields():
    app = FakeApp()
    app.tattoos = [{
        "filename": "tatuaje_01.jpg",
        "image": object(),
        "zone": "Brazo",
        "detail": "Antebrazo izquierdo",
        "location": "Brazo — Antebrazo izquierdo",
        "source": "tatuaje.jpg",
    }]
    snapshot = capture_selection_snapshot(app)
    assert snapshot.references["tatuajes"] is True
    assert snapshot.references["tatuaje:0"] is True
    assert snapshot.modifiers["tatuaje:0:archivo"] == "tatuaje_01.jpg"
    assert snapshot.modifiers["tatuaje:0:zona"] == "Brazo"
    assert snapshot.modifiers["tatuaje:0:detalle"] == "Antebrazo izquierdo"
    assert snapshot.modifiers["tatuaje:0:origen"] == "tatuaje.jpg"



def test_legacy_adjustment_bridge_preserves_exact_master_text_and_ids():
    from cambiador.generador2.legacy_adjustments import build_legacy_adjustment_result

    app = FakeApp()
    app.adjustment_lines = lambda: [
        "- FIGURA: conseguir una cintura más definida y estrecha, de forma realista y proporcionada."
    ]
    result = build_legacy_adjustment_result(app, capture_selection_snapshot(app))
    assert result.included_fragment_ids == ("cuerpo.figura",)
    assert result.text == app.adjustment_lines()[0]


def test_reviewer_flags_missing_legacy_adjustment_without_mutating_app():
    from cambiador.revisor_generador2.auditor import RevisorGenerador2

    app = FakeApp()
    app.adjustment_lines = lambda: [
        "- FIGURA: conseguir una cintura más definida y estrecha, de forma realista y proporcionada."
    ]
    before = app.figure_var.get()
    report = RevisorGenerador2().review_adjustments_against_app((), app)
    assert report.passed is False
    assert any(item.code == "MISSING_REQUIRED_FRAGMENT" for item in report.findings)
    assert app.figure_var.get() == before


def test_legacy_adjustment_bridge_rejects_selector_snapshot_disagreement():
    import pytest

    from cambiador.generador2.legacy_adjustments import (
        LegacyAdjustmentMismatch,
        build_legacy_adjustment_result,
    )

    app = FakeApp()
    app.figure_var.value = "Sin editar"
    app.adjustment_lines = lambda: [
        "- FIGURA: conseguir una cintura más definida y estrecha, de forma realista y proporcionada."
    ]
    with pytest.raises(LegacyAdjustmentMismatch):
        build_legacy_adjustment_result(app, capture_selection_snapshot(app))
