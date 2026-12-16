"""Pruebas del puente de solo lectura con el constructor histórico."""
import pytest

from cambiador.generador2.legacy_adjustments import (
    LegacyAdjustmentMismatch,
    build_legacy_adjustment_result,
)
from cambiador.generador2.models import SelectionSnapshot


class LegacyAdjustmentApp:
    def __init__(self, lines):
        self.lines = lines
        self.calls = 0

    def adjustment_lines(self):
        self.calls += 1
        return list(self.lines)


def test_bridge_preserves_only_the_active_legacy_change_lines():
    hair_and_clothes = [
        "- PECHO: ajustar únicamente el volumen.",
        "- FIGURA: conseguir una cintura más marcada.",
    ]
    app = LegacyAdjustmentApp(hair_and_clothes)
    snapshot = SelectionSnapshot(
        selectors={"pecho": "Reducidos", "figura": "Cintura más marcada"}
    )

    result = build_legacy_adjustment_result(app, snapshot)

    assert app.calls == 1
    assert result.text == "\n\n".join(hair_and_clothes)
    assert result.included_fragment_ids == ("cuerpo.pecho", "cuerpo.figura")


def test_bridge_excludes_default_preservation_line_not_requested_as_a_change():
    app = LegacyAdjustmentApp([
        "- TEXTURA NATURAL DE PIEL: conserva la textura de BASE.",
    ])

    result = build_legacy_adjustment_result(app, SelectionSnapshot())

    assert result.text == ""
    assert result.included_fragment_ids == ()


def test_bridge_fails_closed_when_legacy_output_and_snapshot_disagree():
    app = LegacyAdjustmentApp(["- FIGURA: cintura más marcada."])

    with pytest.raises(LegacyAdjustmentMismatch, match="snapshot"):
        build_legacy_adjustment_result(app, SelectionSnapshot())


def test_bridge_rejects_unclassified_legacy_instruction():
    app = LegacyAdjustmentApp(["- CAMBIO NUEVO: instrucción sin clasificar."])

    with pytest.raises(LegacyAdjustmentMismatch, match="sin clasificar"):
        build_legacy_adjustment_result(app, SelectionSnapshot())


def test_bridge_does_not_mutate_the_snapshot_or_legacy_app():
    app = LegacyAdjustmentApp(["- AFEITADO FACIAL COMPLETO: eliminar vello facial."])
    snapshot = SelectionSnapshot(modifiers={"sin_vello_facial": True})

    result = build_legacy_adjustment_result(app, snapshot)

    assert snapshot.modifiers == {"sin_vello_facial": True}
    assert app.lines == ["- AFEITADO FACIAL COMPLETO: eliminar vello facial."]
    assert result.included_fragment_ids == ("cuerpo.afeitado_facial",)
