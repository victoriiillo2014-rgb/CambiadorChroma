import unittest
from types import SimpleNamespace

from cambiador.prompts import PromptMixin


class Var:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class FakePromptApp(PromptMixin):
    def __init__(self, bare_legs=True):
        self.upper_clothing_var = Var("Body")
        self.bare_legs_var = Var(bare_legs)
        self.slots = {"parte_arriba": SimpleNamespace(image=object())}
        self.chest_var = Var("")
        self.figure_var = Var("")
        self.height_var = Var("")
        self.build_var = Var("")
        self.skin_tone_var = Var("Automático")
        self.check_vars = {
            key: Var(False)
            for key in ("sin_bulto", "sin_vello", "piel_suave", "maquillaje_natural", "hombros")
        }
        self.intensity_var = Var("Moderada")


class BareLegsPromptTests(unittest.TestCase):
    def make_app(self, upper_type="Body", has_upper_image=True, checked=True):
        return SimpleNamespace(
            upper_clothing_var=SimpleNamespace(get=lambda: upper_type),
            slots={"parte_arriba": SimpleNamespace(image=object() if has_upper_image else None)},
            bare_legs_var=SimpleNamespace(get=lambda: checked),
        )

    def test_body_and_explicit_checkbox_activates_rule(self):
        self.assertTrue(PromptMixin.bare_legs_requested(self.make_app()))

    def test_other_upper_garment_does_not_activate_rule(self):
        self.assertFalse(PromptMixin.bare_legs_requested(self.make_app(upper_type="Top")))

    def test_missing_upper_reference_does_not_activate_rule(self):
        self.assertFalse(PromptMixin.bare_legs_requested(self.make_app(has_upper_image=False)))

    def test_unchecked_option_does_not_activate_rule(self):
        self.assertFalse(PromptMixin.bare_legs_requested(self.make_app(checked=False)))

    def test_automatic_skin_tone_is_suppressed_for_bare_legs(self):
        app = FakePromptApp(bare_legs=True)
        lines = PromptMixin.adjustment_lines(app)
        self.assertFalse(any("TONO DE PIEL AUTOMÁTICO" in line for line in lines))

    def test_automatic_skin_tone_remains_for_normal_outfits(self):
        app = FakePromptApp(bare_legs=False)
        lines = PromptMixin.adjustment_lines(app)
        self.assertTrue(any("TONO DE PIEL AUTOMÁTICO" in line for line in lines))


if __name__ == "__main__":
    unittest.main()
