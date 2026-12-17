import unittest
from cambiador.prompts import PromptMixin
from cambiador.referencias import image_index_manifest, multi_phase_flow_instruction


class _Value:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class _MomentsPrompt(PromptMixin):
    def __init__(self, respect_pose):
        self.image_style_var = _Value("Funko")
        self.funko_edition = "Funko Pop! Moments"
        self.funko_name = "TARDEO EN PRIMAVERA"
        self.funko_series = "VickIA"
        self.funko_number = "27"
        self.funko_moments_respect_background_pose = respect_pose
        self.output_format_var = _Value("PNG")


class FunkoMomentsPromptTests(unittest.TestCase):
    def test_moments_uses_spanish_instructions_and_preserves_package_wording(self):
        prompt = _MomentsPrompt(True)
        text = prompt.image_style_line_en()
        for value in ("MOMENTS", "caja comercial auténtica de cartón", "ventana frontal transparente",
                      "VickIA", "TARDEO EN PRIMAVERA", "AGE 14+",
                      "ubicación exacta", "fotografía FONDO real"):
            self.assertIn(value, text)
        self.assertIn("ESTILO FUNKO POP! MOMENTS", text)
        self.assertIn("cartón", text)
        self.assertNotIn("cardboard retail box", text)
        self.assertNotIn("acrylic or glass case", text)
        self.assertNotIn("DELUXE", text.upper())
        self.assertNotIn("CHASE", text)

    def test_yes_copies_background_pose_but_keeps_background_location(self):
        text = _MomentsPrompt(True).image_style_line_en()
        self.assertIn("Reproduce la postura corporal completa", text)
        self.assertIn("exact location", text)
        self.assertNotIn("copy the background person's body pose faithfully", text)
        self.assertIn("exact location", text)

    def test_no_uses_cambiador_pose_without_moving_the_figure(self):
        text = _MomentsPrompt(False).image_style_line_en()
        self.assertIn("No copies la postura de la persona del fondo", text)
        self.assertIn("without moving the figure", text)
        self.assertNotIn("ignore the background person's body posture", text)
        self.assertIn("without moving the figure", text)

    def test_funko_reference_map_and_phase_handoff_are_spanish(self):
        manifest = image_index_manifest(
            "original.jpg",
            [{"filename": "fondo.jpg", "label": "FONDO"},
             {"filename": "pose.jpg", "label": "POSE CORPORAL"}],
            language="es",
        )
        self.assertIn("MAPA DE IMÁGENES NUMERADAS", manifest)
        self.assertIn("FUNCIÓN EXCLUSIVA", manifest)
        self.assertIn("FONDO", manifest)
        self.assertIn("postura corporal completa", manifest)
        self.assertNotIn("EXCLUSIVE ROLE", manifest)
        handoff = multi_phase_flow_instruction(1, 2, language="es")
        self.assertIn("FLUJO OBLIGATORIO DE DOS PARTES", handoff)
        self.assertIn("Pégame ahora la parte 2", handoff)
        self.assertNotIn("MANDATORY TWO-PART WORKFLOW", handoff)

    def test_app_asks_pose_only_for_moments_and_does_not_ask_for_category_there(self):
        with open("app.py", encoding="utf-8") as source_file:
            source = source_file.read()
        self.assertIn('"Funko Pop! Moments"', source)
        self.assertIn('¿Quieres respetar la pose de la persona que aparece en la fotografía de fondo?', source)
        self.assertIn('re.fullmatch(r"\\d{2}", collection_number)', source)
        moments_branch = source.split('if self.funko_edition == "Funko Pop! Moments":', 1)[1].split('elif self.funko_edition == "Limited Edition Numbered":', 1)[0]
        self.assertNotIn('¿Qué tipo de Funko quieres debajo del logotipo POP!?', moments_branch)


if __name__ == "__main__":
    unittest.main()
