import unittest
from types import SimpleNamespace

from app import App
from cambiador.prompts import PromptMixin


class _Flag:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class _PromptHarness(PromptMixin):
    def __init__(self):
        self.slots = {
            "fondo": SimpleNamespace(image=object()),
            "pose": SimpleNamespace(image=None),
        }
        self.base_is_normal = False
        self.base_description = ""
        self.scene_use_pose_var = _Flag(False)
        self.scene_keep_people_var = _Flag(False)
        self.scene_keep_aesthetic_var = _Flag(False)
        self.base_import_people_var = _Flag(False)
        self.mirrors_var = _Flag(True)
        self.mirror_zones = [(0.1, 0.2, 0.3, 0.4), (0.6, 0.1, 0.2, 0.3)]


class MirrorInstructionTests(unittest.TestCase):
    def test_normalize_mirror_zones_rejects_invalid_coordinates(self):
        zones = App._normalize_mirror_zones([
            (0.1, 0.2, 0.3, 0.4),
            (0.8, 0.2, 0.3, 0.4),
            (-0.1, 0.0, 0.2, 0.2),
            (0.1, 0.1, 0, 0.2),
            ("bad", 0.1, 0.2, 0.2),
        ])
        self.assertEqual(zones, [(0.1, 0.2, 0.3, 0.4)])

    def test_spanish_prompt_contains_marked_zones_and_required_order(self):
        prompt = _PromptHarness().scene_integration_prompt(False)
        self.assertIn("espejo 1: x=10.0%, y=20.0%, ancho=30.0%, alto=40.0%", prompt)
        self.assertIn("espejo 2: x=60.0%, y=10.0%, ancho=20.0%, alto=30.0%", prompt)
        positions = [
            prompt.index("examina y memoriza los reflejos originales"),
            prompt.index("memoriza la fotografía original completa"),
            prompt.index("comprueba que cada reflejo original corresponde correctamente"),
            prompt.index("crea o actualiza PRIMERO el reflejo"),
            prompt.index("incorpora a la persona real sustituta"),
            prompt.index("vuelve a comprobar"),
        ]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("superficies reflectantes no marcadas", prompt)
        self.assertIn("no concede permiso para editarlas", prompt)

    def test_mirror_workflow_is_omitted_when_checkbox_is_off(self):
        harness = _PromptHarness()
        harness.mirrors_var = _Flag(False)
        prompt = harness.scene_integration_prompt(False)
        self.assertNotIn("ESPEJOS MARCADOS", prompt)


if __name__ == "__main__":
    unittest.main()
