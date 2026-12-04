import unittest
from types import SimpleNamespace

from cambiador.prompts import PromptMixin


class Var:
    def __init__(self, value):
        self.value = value

    def get(self, *args):
        return self.value

    def set(self, value):
        self.value = value


class FakeText(Var):
    def get(self, *args):
        return self.value

    def delete(self, *_args):
        self.value = ""

    def insert(self, _index, value):
        self.value = value


class FakePromptApp(PromptMixin):
    def __init__(self, bare_legs=True, include_leg_reference=True, include_pose=False):
        self.upper_clothing_var = Var("Body")
        self.bare_legs_var = Var(bare_legs)
        self.slots = {
            key: SimpleNamespace(image=None)
            for key in (
                "base", "ropa", "parte_arriba", "parte_abajo", "peinado",
                "unas_manos", "unas_pies", "fondo", "pose", "calzado", "maquillaje"
            )
        }
        self.slots["base"].image = SimpleNamespace(size=(503, 1143))
        self.slots["parte_arriba"].image = object()
        if include_leg_reference:
            self.slots["parte_abajo"].image = object()
        if include_pose:
            self.slots["pose"].image = object()

        self.base_is_normal = False
        self.base_description = ""
        self.clothing_var = Var("Otros")
        self.lower_clothing_var = Var("Otros")
        self.garment_length_var = Var("Automático")
        self.sleeves_var = Var("Automático")
        self.avoid_cleavage_var = Var(False)
        self.hair_color_var = Var("Automático")
        self.hair_custom_var = Var("")
        self.bangs_var = Var("Automático")
        self.hairstyle_var = Var("Automático")
        self.hair_length_var = Var("Automático")
        self.nail_length_var = Var("Automático")
        self.nail_shape_var = Var("Automático")
        self.nail_finish_var = Var("Automático")
        self.skin_tone_var = Var("Automático")
        self.chest_var = Var("Automático")
        self.figure_var = Var("Automático")
        self.height_var = Var("Automático")
        self.build_var = Var("Automático")
        self.skin_reference_image = None
        self.check_vars = {
            key: Var(False)
            for key in (
                "sin_bulto", "sin_vello", "piel_suave", "maquillaje_natural", "hombros",
                "importar_sonrisa", "importar_mirada", "importar_inclinacion_actitud",
                "importar_cejas", "importar_apertura_ojos", "importar_mejillas",
            )
        }
        self.intensity_var = Var("Moderada")
        self.background_text = FakeText("")
        self.pose_text = FakeText("")
        self.accessories = []
        self.tattoos = []
        self.extra = FakeText("")
        self.prompt_style_var = Var("Breve (recomendado)")
        self._save_tattoo_location = lambda: None
        self.output_format_var = Var("JPEG")


class BareLegsPromptTests(unittest.TestCase):
    def make_app(self, upper_type="Body", has_upper_image=True, checked=True):
        app = FakePromptApp(
            bare_legs=checked,
            include_leg_reference=True,
        )
        app.upper_clothing_var = Var(upper_type)
        if not has_upper_image:
            app.slots["parte_arriba"].image = None
        return app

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

    def test_leg_reference_is_attached_and_assigned_only_to_leg_anatomy(self):
        app = FakePromptApp(include_leg_reference=True)
        prompt, order = app.build_prompt_brief()
        self.assertIn("BARE-LEG REFERENCE: inspect image 3 (parte_abajo.jpg)", prompt)
        self.assertEqual(
            [item["filename"] for item in order[:2]],
            ["parte_arriba.jpg", "parte_abajo.jpg"],
        )
        self.assertNotIn("AUTOMATIC SKIN TONE:", prompt)
        self.assertIn("replace the chroma bodysuit only with the specific upper-body garment", prompt)

    def test_pose_reference_is_authoritative(self):
        app = FakePromptApp(include_pose=True)
        prompt, order = app.build_prompt_brief()
        self.assertIn("POSE — STRICT REFERENCE MATCH: use image 4 (pose.jpg)", prompt)

    def test_no_leg_reference_does_not_invent_an_image_number(self):
        app = FakePromptApp(include_leg_reference=False)
        prompt, order = app.build_prompt_brief()
        self.assertNotIn("BARE-LEG REFERENCE: inspect image", prompt)
        self.assertIn("BARE LEGS — ABSOLUTE PRIORITY", prompt)

    def test_two_phase_prompts_separate_references_and_preserve_image_order(self):
        app = FakePromptApp(bare_legs=False, include_leg_reference=False)
        app.slots["pose"].image = object()
        app.slots["fondo"].image = object()
        app.slots["calzado"].image = object()
        app.slots["unas_manos"].image = object()
        app.check_vars["importar_sonrisa"].value = True

        prompt1, order1, prompt2, order2 = app.build_prompts_two_phase()

        self.assertEqual(
            [item["filename"] for item in order2],
            ["pose.jpg", "fondo.jpg", "calzado.jpg", "uñas_manos.jpg"],
        )
        self.assertNotIn("pose.jpg", prompt1)
        self.assertNotIn("fondo.jpg", prompt1)
        self.assertNotIn("calzado.jpg", prompt1)
        self.assertNotIn("uñas_manos.jpg", prompt1)
        self.assertIn("image 2 (pose.jpg)", prompt2)
        self.assertIn("image 3 (fondo.jpg)", prompt2)
        self.assertIn("image 4 (calzado.jpg)", prompt2)
        self.assertIn("image 5 (uñas_manos.jpg)", prompt2)
        self.assertIn("FIRST attached image", prompt2)
        self.assertIn("SMILE EXPRESSION", prompt2)
        self.assertTrue(app.check_vars["importar_sonrisa"].get())
        self.assertIsNotNone(app.slots["pose"].image)
        self.assertIsNotNone(app.slots["fondo"].image)
        self.assertIsNotNone(app.slots["calzado"].image)
        self.assertIsNotNone(app.slots["unas_manos"].image)



if __name__ == "__main__":
    unittest.main()
