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
