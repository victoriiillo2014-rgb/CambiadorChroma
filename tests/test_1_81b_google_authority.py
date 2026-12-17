from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")


class GoogleAuthorityTests(unittest.TestCase):
    def test_explicit_authority_map_covers_main_reference_categories(self):
        for phrase in (
            "MAPA GENERAL DE AUTORIDAD — QUÉ MANDA SOBRE QUÉ",
            "IDENTIDAD, rostro, rasgos faciales, piel y anatomía no seleccionados: manda BASE",
            "PEINADO: si hay fotografía en la casilla PEINADO, esa referencia manda sobre el cabello de BASE",
            "POSE: si hay fotografía POSE, manda sobre toda la postura corporal",
            "FONDO: manda sobre escenario, entorno, objetos, perspectiva",
            "ROPA, PARTE DE ARRIBA y PARTE DE ABAJO",
            "La imagen generada en una fase anterior sirve para continuidad, pero nunca desplaza estas autoridades",
        ):
            self.assertIn(phrase, PROMPTS)

    def test_second_phase_hair_reference_overrides_previous_hair(self):
        self.assertIn('part2_has_hair_reference = "peinado.jpg" in phase2_names', PROMPTS)
        self.assertIn("No conserves el peinado anterior cuando contradiga esa referencia", PROMPTS)
        self.assertIn("Conserva exactamente el peinado correcto de la parte 1", PROMPTS)


if __name__ == "__main__":
    unittest.main()
