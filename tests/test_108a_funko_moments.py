import unittest
from cambiador.prompts import PromptMixin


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
    def test_moments_uses_authentic_cardboard_box_and_automatic_category(self):
        prompt = _MomentsPrompt(True)
        es = prompt.image_style_line_es()
        en = prompt.image_style_line_en()
        for value in ("MOMENTS", "cartón impreso", "ventana de plástico transparente",
                      "pliegues visibles", "paneles laterales sólidos",
                      "colores, gráficos e ilustraciones", "VickIA",
                      "TARDEO EN PRIMAVERA", "AGE 14+", "horizontal panorámico 4:3",
                      "lugar exacto que ocupaba la persona"):
            self.assertIn(value, es)
        for value in ("MOMENTS", "printed-cardboard box", "transparent plastic viewing window",
                      "visible folds", "printed side panels", "exterior cardboard colors",
                      "VickIA", "TARDEO EN PRIMAVERA", "AGE 14+", "wide horizontal 4:3",
                      "exact position occupied by the background person"):
            self.assertIn(value, en)
        for prompt_text in (es, en):
            self.assertNotIn("DELUXE", prompt_text.upper())
            self.assertNotIn("acrylic/glass display case", prompt_text)
            self.assertNotIn("urna de metacrilato/cristal", prompt_text)
            self.assertNotIn("CHASE", prompt_text)

    def test_brief_closing_lines_keep_moments_horizontal_4_by_3(self):
        prompt = _MomentsPrompt(True)
        closing = " ".join(prompt.closing_lines_en(1200, 1600))
        self.assertIn("wide horizontal 4:3", closing)
        self.assertNotIn("special vertical 3:4", closing)

    def test_yes_copies_background_pose_but_keeps_background_location(self):
        prompt = _MomentsPrompt(True)
        es = prompt.image_style_line_es()
        en = prompt.image_style_line_en()
        self.assertIn("copia fielmente la postura corporal", es)
        self.assertIn("copy the background person's body pose faithfully", en)
        self.assertIn("ubicación exacta", es)
        self.assertIn("exact location", en)

    def test_no_uses_cambiador_pose_without_moving_the_figure(self):
        prompt = _MomentsPrompt(False)
        es = prompt.image_style_line_es()
        en = prompt.image_style_line_en()
        self.assertIn("ignora por completo la postura corporal", es)
        self.assertIn("ignore the background person's body posture completely", en)
        self.assertIn("nunca desplaces la figura", es)
        self.assertIn("never move the figure", en)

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
