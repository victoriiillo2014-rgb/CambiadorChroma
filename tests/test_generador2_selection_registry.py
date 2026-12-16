"""Pruebas del mapa de categorías de los controles de Cambiador."""
from cambiador.generador2.models import SelectionSnapshot
from cambiador.generador2.selection_registry import selected_categories


def test_only_categories_with_explicit_active_controls_are_selected():
    snapshot = SelectionSnapshot(
        selectors={
            "color_pelo": "Rubio",
            "tipo_prenda": "Otros",
            "estilo_imagen": "Fotorealista",
        },
        references={"accesorios": True, "fondo": False},
        modifiers={"sin_vello": False},
    )
    assert selected_categories(snapshot) == ("cabello", "accesorios")


def test_scene_and_pose_are_independent_categories():
    snapshot = SelectionSnapshot(
        references={"fondo": True, "pose": False},
        modifiers={"texto_pose": "Brazos cruzados"},
    )
    assert selected_categories(snapshot) == ("escena", "pose")


def test_no_selection_means_no_categories():
    assert selected_categories(SelectionSnapshot()) == ()


def test_clothing_classification_defaults_do_not_activate_clothing_without_change():
    snapshot = SelectionSnapshot(
        selectors={
            "tipo_prenda": "Otros",
            "tipo_prenda_arriba": "Camiseta",
            "tipo_prenda_abajo": "Shorts",
        }
    )
    assert selected_categories(snapshot) == ()


def test_base_people_import_is_its_own_category():
    snapshot = SelectionSnapshot(modifiers={"importar_personas_base": True})
    assert selected_categories(snapshot) == ("personas_base",)


def test_clothing_references_activate_only_clothing_category():
    snapshot = SelectionSnapshot(
        references={"parte_arriba": True, "parte_abajo": False, "ropa": False}
    )
    assert selected_categories(snapshot) == ("ropa",)


def test_hand_and_foot_nail_references_activate_nails_category():
    snapshot = SelectionSnapshot(
        references={"unas_manos": False, "unas_pies": True}
    )
    assert selected_categories(snapshot) == ("unas",)


def test_hair_reference_activates_hair_category_without_other_changes():
    snapshot = SelectionSnapshot(references={"peinado": True})
    assert selected_categories(snapshot) == ("cabello",)


from cambiador.constantes import CHECK_OPTIONS
from cambiador.generador2.conditions import CATEGORY_SELECTOR_KEYS


def test_every_real_checkbox_from_app_constants_has_a_category():
    registered = {
        selector
        for selectors in CATEGORY_SELECTOR_KEYS.values()
        for selector in selectors
    }
    missing = {key for key, _label in CHECK_OPTIONS} - registered
    assert missing == set()


def test_ineligible_raw_clothing_toggle_does_not_activate_category():
    snapshot = SelectionSnapshot(
        selectors={"modo_crop": True, "piernas_al_descubierto": True},
        modifiers={"modo_crop": False, "piernas_al_descubierto": False},
    )
    assert selected_categories(snapshot) == ()


def test_effective_clothing_modifier_still_activates_category():
    snapshot = SelectionSnapshot(
        selectors={"modo_crop": False},
        modifiers={"modo_crop": True},
    )
    assert selected_categories(snapshot) == ("ropa",)
