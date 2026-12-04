import unittest
from types import SimpleNamespace

from cambiador.prompts import PromptMixin
from cambiador.constantes import HAIR_FANTASY_COLORS
from app import App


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
        self.hair_fantasy_var = Var("Fucsia")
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

    def test_automatic_skin_tone_does_not_add_unselected_reference_instructions(self):
        app = FakePromptApp(bare_legs=False)
        lines = PromptMixin.adjustment_lines(app)
        self.assertFalse(any("TONO DE PIEL AUTOMÁTICO" in line for line in lines))

    def test_leg_reference_is_attached_and_assigned_only_to_leg_anatomy(self):
        app = FakePromptApp(include_leg_reference=True)
        prompt, order = app.build_prompt_brief()
        self.assertIn("BARE-LEG REFERENCE: use image 3 (parte_abajo.jpg)", prompt)
        self.assertEqual(
            [item["filename"] for item in order[:2]],
            ["parte_arriba.jpg", "parte_abajo.jpg"],
        )
        self.assertNotIn("AUTOMATIC SKIN TONE:", prompt)
        self.assertIn("UPPER-BODY CLOTHING: use image 2", prompt)
        self.assertIn("BODY as an ordinary sportswear or summer-fashion garment", prompt)

    def test_pose_reference_is_authoritative(self):
        app = FakePromptApp(include_pose=True)
        prompt, order = app.build_prompt_brief()
        self.assertIn("NATURAL POSE — TOP PRIORITY: use image 4 (pose.jpg) as inspiration and guidance", prompt)
        self.assertIn("Never copy the reference pose rigidly", prompt)
        self.assertNotIn("POSE — STRICT REFERENCE MATCH: use image 4", prompt)


    def test_body_bare_legs_without_pose_reference_uses_natural_pose_without_base_style(self):
        app = FakePromptApp(include_pose=False)
        prompt, _order = app.build_prompt_brief()
        self.assertIn("- NATURAL POSE: choose a relaxed, comfortable and anatomically coherent posture", prompt)
        self.assertIn("do not use the BASE as a style reference", prompt)

    def test_no_leg_reference_does_not_invent_an_image_number(self):
        app = FakePromptApp(include_leg_reference=False)
        prompt, order = app.build_prompt_brief()
        self.assertNotIn("BARE-LEG REFERENCE: inspect image", prompt)
        self.assertIn("BARE-LEG LOOK", prompt)
        self.assertIn("bare feet", prompt)




    def test_body_only_trial_requests_bare_legs_and_bare_feet_without_extra_references(self):
        app = FakePromptApp(include_leg_reference=False, include_pose=False)
        app.slots["calzado"].image = None
        prompt, order = app.build_prompt_brief()

        self.assertEqual(
            [item["filename"] for item in order],
            ["parte_arriba.jpg"],
        )
        self.assertIn("ordinary sportswear or summer-fashion garment", prompt)
        self.assertIn("both complete legs naturally bare down to bare feet", prompt)
        self.assertIn("BASE person's visible human skin", prompt)
        self.assertNotIn("BARE-LEG REFERENCE", prompt)
        self.assertNotIn("shoes.jpg", prompt)

class BareLegsClothingPriorityTests(unittest.TestCase):
    def test_general_outfit_reference_is_excluded_in_both_prompt_modes(self):
        app = FakePromptApp(bare_legs=True)
        app.slots["ropa"].image = object()

        brief, brief_order = app.build_prompt_brief()
        detailed, detailed_order = app.build_prompt_detailed()

        self.assertNotIn("ropa.jpg", brief)
        self.assertNotIn("ropa.jpg", detailed)
        self.assertNotIn("ropa.jpg", [item["filename"] for item in brief_order])
        self.assertNotIn("ropa.jpg", [item["filename"] for item in detailed_order])
        self.assertIn("ordinary sportswear or summer-fashion garment", brief)
        self.assertIn("the BODY ends at its actual lower edge. From there, show both complete legs naturally bare down to bare feet", brief)
        self.assertIn("termina en su borde inferior real", detailed)
        self.assertIn("los pies descalzos", detailed)
        self.assertIn("Body deportivo o un bañador enterizo", detailed)

    def test_general_outfit_reference_is_preserved_when_bare_legs_are_not_selected(self):
        app = FakePromptApp(bare_legs=False)
        app.slots["ropa"].image = object()

        brief, brief_order = app.build_prompt_brief()
        detailed, detailed_order = app.build_prompt_detailed()

        self.assertIn("ropa.jpg", brief)
        self.assertIn("ropa.jpg", detailed)
        self.assertIn("ropa.jpg", [item["filename"] for item in brief_order])
        self.assertIn("ropa.jpg", [item["filename"] for item in detailed_order])




class SelectedCategoryOnlyTests(unittest.TestCase):
    def make_body_only_app(self):
        app = FakePromptApp(bare_legs=False, include_leg_reference=False, include_pose=False)
        app.slots["parte_abajo"].image = None
        return app

    def test_brief_and_detailed_only_include_selected_body_category(self):
        app = self.make_body_only_app()
        brief, _ = app.build_prompt_brief()
        detailed, _ = app.build_prompt_detailed()

        self.assertIn("LOWER-BODY COVERAGE", brief)
        self.assertIn("PARTE INFERIOR", detailed)
        for prompt in (brief, detailed):
            self.assertIn("parte_arriba.jpg", prompt)
            self.assertIn("BODY", prompt)
            for unselected in (
                "PEINADO", "UÑAS DE MANOS", "UÑAS DE PIES", "FONDO:",
                "POSE CORPORAL", "CALZADO", "MAQUILLAJE", "PIERCING",
                "AFEITADO OBLIGATORIO", "FEMININE PRESENTATION", "HAIR FIDELITY",
            ):
                self.assertNotIn(unselected, prompt)

    def test_secondary_inspiration_uses_other_references_but_never_base(self):
        app = self.make_body_only_app()
        app.slots["peinado"].image = object()
        brief, _ = app.build_prompt_brief()
        detailed, _ = app.build_prompt_detailed()

        self.assertIn("SECONDARY INSPIRATION:", brief)
        self.assertIn("non-BASE reference images", brief)
        self.assertIn("INSPIRACIÓN SECUNDARIA:", detailed)
        self.assertIn("nunca en la foto BASE", detailed)

    def test_no_secondary_inspiration_line_when_no_references_are_attached(self):
        app = self.make_body_only_app()
        app.slots["parte_arriba"].image = None
        brief, _ = app.build_prompt_brief()
        detailed, _ = app.build_prompt_detailed()
        self.assertNotIn("SECONDARY INSPIRATION:", brief)
        self.assertNotIn("INSPIRACIÓN SECUNDARIA:", detailed)


class HairReferenceFidelityTests(unittest.TestCase):
    def test_brief_and_detailed_prompts_do_not_invent_unseen_hair_details(self):
        app = FakePromptApp(bare_legs=False)
        app.slots["peinado"].image = object()

        brief, _brief_order = app.build_prompt_brief()
        detailed, _detailed_order = app.build_prompt_detailed()

        self.assertIn(
            "Do not invent strands, layers, volume, length, partings, separations or details",
            brief,
        )
        self.assertIn(
            "No inventes mechones, capas, volumen, longitud, separaciones",
            detailed,
        )


class MakeupPromptIntegrationTests(unittest.TestCase):
    def test_selected_makeup_reference_reaches_both_prompt_modes(self):
        app = FakePromptApp(bare_legs=False)
        app.makeup_references = [{
            "category": "Ojos",
            "filename": "maquillaje_ojos.jpg",
            "image": object(),
        }]

        brief, brief_order = app.build_prompt_brief()
        detailed, detailed_order = app.build_prompt_detailed()

        self.assertIn("MAKEUP — OJOS", brief)
        self.assertIn("maquillaje_ojos.jpg", brief)
        self.assertIn("MAQUILLAJE — OJOS", detailed)
        self.assertIn("maquillaje_ojos.jpg", detailed)
        self.assertIn("maquillaje_ojos.jpg", [item["filename"] for item in brief_order])
        self.assertIn("maquillaje_ojos.jpg", [item["filename"] for item in detailed_order])


class MakeupCategoryTests(unittest.TestCase):
    def available(self, *selected):
        fake = SimpleNamespace(
            makeup_references=[{"category": category} for category in selected]
        )
        return list(App.available_makeup_categories(fake))

    def test_all_makeup_categories_start_available(self):
        self.assertEqual(
            self.available(),
            ["Facial completo", "Rostro", "Ojos", "Labios"],
        )

    def test_full_face_makeup_excludes_every_other_category(self):
        self.assertEqual(self.available("Facial completo"), [])

    def test_one_partial_category_leaves_the_other_two_available(self):
        self.assertEqual(self.available("Rostro"), ["Ojos", "Labios"])
        self.assertEqual(self.available("Ojos"), ["Rostro", "Labios"])
        self.assertEqual(self.available("Labios"), ["Rostro", "Ojos"])

    def test_partial_categories_can_be_combined_but_not_repeated(self):
        self.assertEqual(self.available("Rostro", "Ojos"), ["Labios"])
        self.assertEqual(self.available("Rostro", "Ojos", "Labios"), [])

    def test_fantasy_shades_match_motorlocal_catalog(self):
        self.assertEqual(
            [shade for shade in HAIR_FANTASY_COLORS if shade != "Seleccionar tono"],
            [
                "Rosa pastel", "Rosa chicle", "Rosa neón", "Fucsia", "Magenta",
                "Lila", "Lavanda", "Violeta", "Morado", "Azul pastel", "Azul cielo",
                "Azul eléctrico", "Azul turquesa", "Turquesa", "Verde menta",
                "Verde pastel", "Verde neón", "Verde esmeralda", "Amarillo",
                "Naranja", "Coral", "Rojo intenso", "Blanco", "Gris plata",
                "Plateado", "Dorado", "Arcoíris", "Combinación de varios tonos",
            ],
        )

    def test_selected_fantasy_tone_is_transmitted_without_restructuring_hair(self):
        app = FakePromptApp(bare_legs=False)
        app.hair_color_var.set("Fantasía")
        app.hair_fantasy_var.set("Fucsia")
        prompt, _order = app.build_prompt_brief()
        self.assertIn("fantasy shade Fucsia", prompt)
        self.assertIn("Hair color changes must affect only color", prompt)

    def test_makeup_reference_is_never_used_as_expression_source(self):
        slots = {
            key: SimpleNamespace(image=None)
            for key in (
                "pose", "ropa", "parte_arriba", "parte_abajo", "peinado",
                "unas_manos", "unas_pies", "fondo", "calzado", "maquillaje",
            )
        }
        slots["maquillaje"].image = object()
        fake = SimpleNamespace(slots=slots)
        self.assertIsNone(PromptMixin.expression_reference_key(fake))


class SinglePromptFlowTests(unittest.TestCase):
    def test_generate_button_uses_one_single_package_flow(self):
        calls = []
        fake = SimpleNamespace(
            _copy_instructions_single=lambda: calls.append("single") or "ok"
        )
        result = App.copy_instructions(fake)
        self.assertEqual(result, "ok")
        self.assertEqual(calls, ["single"])



if __name__ == "__main__":
    unittest.main()
