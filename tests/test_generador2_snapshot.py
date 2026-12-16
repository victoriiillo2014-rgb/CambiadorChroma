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
    chest_var = Variable("Sin editar")
    figure_var = Variable("Cintura más marcada")
    height_var = Variable("Sin editar")
    build_var = Variable("Sin editar")
    intensity_var = Variable("Normal")
    hair_color_var = Variable("Rubio")
    nail_length_var = Variable("Tamaño 3 — 11 mm — M (Media)")
    image_style_var = Variable("Fotorealista")
    base_is_normal = False
    base_description = ""
    check_vars = {"sin_vello": Variable(True), "piel_suave": Variable(False)}
    slots = {"base": Slot("base-image"), "peinado": Slot("hair-image"), "fondo": Slot()}
    accessories = [{"kind": "Gafas", "label": "Montura negra"}]
    makeup_references = []
    tattoos = []
    background_text = Variable("")
    pose_text = Variable("")


def test_snapshot_captures_only_the_current_selection():
    snapshot = capture_selection_snapshot(FakeApp())
    assert snapshot.selectors["figura"] == "Cintura más marcada"
    assert snapshot.selectors["color_pelo"] == "Rubio"
    assert snapshot.selectors["unas_longitud"].startswith("Tamaño 3")
    assert snapshot.modifiers["sin_vello"] is True
    assert snapshot.modifiers["piel_suave"] is False
    assert snapshot.references["peinado"] is True
    assert snapshot.references["fondo"] is False
    assert snapshot.references["accesorio:0:Gafas"] is True
    assert snapshot.modifiers["accesorio:0:tipo"] == "Gafas"
    assert snapshot.modifiers["accesorio:0:etiqueta"] == "Montura negra"
    assert snapshot.mode == "standard"


def test_snapshot_detects_nails_only_mode():
    class NailsApp(FakeApp):
        base_is_normal = True
        base_description = "Solo uñas"

    assert capture_selection_snapshot(NailsApp()).mode == "solo_unas"
