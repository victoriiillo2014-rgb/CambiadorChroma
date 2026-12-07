import unittest

from cambiador.constantes import CHECK_OPTIONS, CHECK_DEFAULTS
from cambiador.prompts import PromptMixin


class Value:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class PromptFixture(PromptMixin):
    def __init__(self):
        self.chest_var = Value("Sin cambios")
        self.figure_var = Value("Sin cambios")
        self.height_var = Value("Sin cambios")
        self.build_var = Value("Sin cambios")
        self.skin_tone_var = Value("Natural")
        self.skin_reference_image = None
        self.makeup_references = []
        self.lower_clothing_var = Value("Falda")
        self.upper_clothing_var = Value("Top")
        self.crop_mode_var = Value(True)
        self.check_vars = {
            key: Value(False) for key, _label in CHECK_OPTIONS
        }


class Version109cPromptTests(unittest.TestCase):
    def test_hombros_checkbox_replaced_with_skirt_short_reduction(self):
        keys = [key for key, _label in CHECK_OPTIONS]
        self.assertNotIn("hombros", keys)
        self.assertIn("reducir_falda_shorts", keys)
        self.assertFalse(CHECK_DEFAULTS["reducir_falda_shorts"])

    def test_crop_and_skirt_modifiers_are_conditioned_by_selected_garments(self):
        fixture = PromptFixture()
        fixture.check_vars["reducir_falda_shorts"] = Value(True)
        lines = fixture.adjustment_lines()
        self.assertTrue(any("REDUCCIÓN DE FALDA / SHORTS" in line for line in lines))
        self.assertTrue(any("MODO CROP" in line for line in lines))

        fixture.lower_clothing_var = Value("Pantalón")
        fixture.upper_clothing_var = Value("Polo")
        lines = fixture.adjustment_lines()
        self.assertFalse(any("REDUCCIÓN DE FALDA / SHORTS" in line for line in lines))
        self.assertFalse(any("MODO CROP" in line for line in lines))

    def test_body_hair_is_removed_before_skin_softening(self):
        fixture = PromptFixture()
        fixture.check_vars["sin_vello"] = Value(True)
        fixture.check_vars["piel_suave"] = Value(True)
        lines = fixture.adjustment_lines()
        hair_index = next(i for i, line in enumerate(lines) if "VELLO CORPORAL" in line)
        skin_index = next(i for i, line in enumerate(lines) if line.startswith("- PIEL:"))
        self.assertLess(hair_index, skin_index)
        self.assertIn("después de eliminar el vello corporal", lines[skin_index])

    def test_natural_skin_texture_is_explicit_when_softening_is_off(self):
        fixture = PromptFixture()
        fixture.check_vars["piel_suave"] = Value(False)
        lines = fixture.adjustment_lines()
        self.assertTrue(any("TEXTURA NATURAL DE PIEL" in line for line in lines))


if __name__ == "__main__":
    unittest.main()
