"""Pruebas unitarias de la infraestructura modular de Generador 2.0."""
import pytest

from cambiador.generador2 import (
    Generador2Modular,
    InstructionCatalog,
    InstructionFragment,
    SelectionSnapshot,
)
from cambiador.revisor_generador2 import MasterLogicSnapshot, RevisorGenerador2


def fragment(identifier, category, selector, text, priority=100, required=()):
    return InstructionFragment(
        id=identifier, category=category, selector_keys=(selector,),
        template=text, priority=priority, required_fragments=required,
    )


def test_only_selected_categories_are_rendered():
    catalog = InstructionCatalog([
        fragment("hair", "cabello", "hair", "Cambiar cabello.", priority=10),
        fragment("clothes", "ropa", "clothes", "Cambiar ropa.", priority=20),
        fragment("nails", "unas", "nails", "Cambiar uñas."),
    ])
    result = Generador2Modular(catalog).build(
        SelectionSnapshot(selectors={"hair": True, "clothes": True, "nails": False})
    )
    assert result.text == "Cambiar cabello.\n\nCambiar ropa."
    assert result.included_fragment_ids == ("hair", "clothes")
    assert result.excluded_fragment_ids == ("nails",)


def test_empty_selection_produces_empty_third_document():
    catalog = InstructionCatalog([fragment("hair", "cabello", "hair", "Cambiar cabello.")])
    result = Generador2Modular(catalog).build(SelectionSnapshot())
    assert result.text == ""
    assert result.included_fragment_ids == ()


def test_duplicate_fragment_registration_is_rejected():
    item = fragment("hair", "cabello", "hair", "Cambiar cabello.")
    with pytest.raises(ValueError, match="duplicado"):
        InstructionCatalog([item, item])


def test_missing_dependency_fails_closed():
    catalog = InstructionCatalog([
        fragment("hair", "cabello", "hair", "Cambiar cabello.", required=("base",))
    ])
    with pytest.raises(ValueError, match="requiere"):
        Generador2Modular(catalog).build(SelectionSnapshot(selectors={"hair": True}))


def test_review_reports_missing_master_instruction_without_mutating_master():
    master = MasterLogicSnapshot(
        required_fragment_ids=frozenset({"hair"}),
        source_fingerprint="master-sha256:fixture",
    )
    report = RevisorGenerador2().review((), master)
    assert not report.passed
    assert report.findings[0].code == "MISSING_REQUIRED_FRAGMENT"
    assert master.required_fragment_ids == frozenset({"hair"})


def test_review_does_not_change_master_order():
    master = MasterLogicSnapshot(
        required_fragment_ids=frozenset({"hair", "clothes"}),
        expected_order=("hair", "clothes"),
        source_fingerprint="master-sha256:fixture",
    )
    report = RevisorGenerador2().review(("clothes", "hair"), master)
    assert not report.passed
    assert report.findings[0].code == "FRAGMENT_ORDER_MISMATCH"


def test_default_ui_values_do_not_activate_specific_fragments():
    catalog = InstructionCatalog([
        fragment("hair", "cabello", "hair", "Cambiar cabello."),
        fragment("skin", "piel", "skin", "Cambiar tono de piel."),
        fragment("clothes", "ropa", "clothes", "Cambiar ropa."),
    ])
    result = Generador2Modular(catalog).build(
        SelectionSnapshot(selectors={
            "hair": "Automático",
            "skin": "Sin editar",
            "clothes": "Otros",
        })
    )
    assert result.text == ""
    assert result.included_fragment_ids == ()


def test_legacy_master_adapter_extracts_present_categories_without_mutating_prompt():
    from cambiador.revisor_generador2.legacy_master import capture_master_logic

    prompt = (
        "PEINADO: utiliza peinado.jpg como referencia.\n"
        "ROPA GENERAL: utiliza ropa.jpg.\n"
        "TATUAJE: aplica el diseño en el antebrazo."
    )
    master = capture_master_logic(prompt)
    assert master.required_fragment_ids == frozenset({
        "category.cabello", "category.ropa", "category.tatuajes",
    })
    assert master.expected_order == (
        "category.cabello", "category.ropa", "category.tatuajes",
    )
    assert master.source_fingerprint.startswith("sha256:")
    assert prompt == (
        "PEINADO: utiliza peinado.jpg como referencia.\n"
        "ROPA GENERAL: utiliza ropa.jpg.\n"
        "TATUAJE: aplica el diseño en el antebrazo."
    )


def test_legacy_master_adapter_ignores_global_defaults_without_specific_change():
    from cambiador.revisor_generador2.legacy_master import capture_master_logic

    prompt = (
        "CABELLO BASE — FIDELIDAD ABSOLUTA SI NO SE HA PEDIDO CAMBIO.\n"
        "PRIORIDAD DEL CALZADO: conserva el calzado original.\n"
        "REGLA CAMBIOS INVERSA — PRIORIDAD OBLIGATORIA."
    )
    master = capture_master_logic(prompt)
    assert master.required_fragment_ids == frozenset()


def test_legacy_master_adapter_can_read_the_live_app_builder():
    from cambiador.revisor_generador2.legacy_master import capture_master_logic_from_app

    class LegacyApp:
        calls = 0

        def build_prompt_detailed(self):
            self.calls += 1
            return ("PEINADO: cambio solicitado.\nROPA GENERAL: referencia cargada.", [])

    app = LegacyApp()
    master = capture_master_logic_from_app(app)
    assert app.calls == 1
    assert master.required_fragment_ids == frozenset({
        "category.cabello", "category.ropa",
    })


def test_reviewer_reports_when_modular_result_differs_from_live_master():
    class LegacyApp:
        def build_prompt_detailed(self):
            return ("PEINADO: cambio solicitado.", [])

    report = RevisorGenerador2().review_against_app((), LegacyApp())
    assert not report.passed
    assert report.findings[0].code == "MISSING_REQUIRED_FRAGMENT"
    assert report.findings[0].fragment_id == "category.cabello"
