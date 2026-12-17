from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
TEXT1 = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
COMPLEMENT = (ROOT / "cambiador" / "complemento_integridad_visual.txt").read_text(encoding="utf-8")


class GoogleAuthorityTests(unittest.TestCase):
    def test_same_full_priority_logic_as_normal_181(self):
        for phrase in (
            "MODO VESTIDO — MAPA EXCLUSIVO DE AUTORIDAD DE REFERENCIAS",
            "BASE (imagen 1, resultado del paso previo Vestidor) es la ÚNICA autoridad",
            "FONDO es la ÚNICA autoridad para",
            "POSE determina entonces toda la postura corporal",
            "Jerarquía única: FONDO define escena y encuadre",
            "POSE REFERENCE LOCK",
            "REFERENCIA AUTORITATIVA DE POSTURA CORPORAL",
            "REGLA CAMBIOS INVERSA — PRIORIDAD OBLIGATORIA PARA TODOS LOS CONTROLES",
            "Una referencia solo aporta la característica de su propia categoría",
            "category_rule(",
            "secondary_inspiration_line_es(",
        ):
            self.assertIn(phrase, PROMPTS)

    def test_both_complete_master_documents_remain_embedded(self):
        self.assertIn("===== INICIO ÍNTEGRO DE LOS DOCUMENTOS MAESTROS =====", PROMPTS)
        self.assertIn("===== FIN ÍNTEGRO DE LOS DOCUMENTOS MAESTROS =====", PROMPTS)
        self.assertGreater(len(TEXT1.splitlines()), 400)
        self.assertGreater(len(COMPLEMENT.splitlines()), 700)
        self.assertIn("cambio", TEXT1.lower())
        self.assertIn("cambio", COMPLEMENT.lower())

    def test_second_phase_hair_reference_overrides_previous_hair(self):
        self.assertIn('part2_has_hair_reference = "peinado.jpg" in phase2_names', PROMPTS)
        self.assertIn("La referencia PEINADO de esta segunda parte manda sobre el cabello", PROMPTS)
        self.assertIn("sustituye el peinado anterior", PROMPTS)
        self.assertIn("Conserva exactamente el peinado correcto de la parte 1", PROMPTS)


if __name__ == "__main__":
    unittest.main()
