"""Regression tests for CambiadorChroma 1.09f scene priority."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from types import SimpleNamespace
from cambiador.prompts import PromptMixin

def flag(value):
    return SimpleNamespace(get=lambda: value)

def dummy(background=True, pose=True, use_pose=False, keep_people=False, keep_details=False):
    obj = SimpleNamespace(
        slots={
            "fondo": SimpleNamespace(image=object() if background else None),
            "pose": SimpleNamespace(image=object() if pose else None),
        },
        scene_use_pose_var=flag(use_pose),
        scene_keep_people_var=flag(keep_people),
        scene_keep_aesthetic_var=flag(keep_details),
        base_is_normal=False,
        base_description="mono chroma",
        selected_image_style=lambda: "Fotorealista",
        funko_edition="Normal",
    )
    obj._pose_reference_active = lambda: PromptMixin._pose_reference_active(obj)
    obj._scene_option = lambda name: PromptMixin._scene_option(obj, name)
    return obj

d=dummy(use_pose=False)
scene=PromptMixin.scene_integration_prompt(d, False)
assert "MODO POSE" in scene and "pose.jpg" in scene
assert "postura corporal exacta" not in scene
assert "elimina a todas las demás personas de fondo.jpg" in scene
assert "No transfieras de fondo.jpg el diseño de ropa" in scene

d=dummy(use_pose=False, keep_people=True)
scene=PromptMixin.scene_integration_prompt(d, False)
assert "PERSONAS SECUNDARIAS" in scene and "Adapta sus gestos" in scene
assert "DETALLES ESTÉTICOS DE LA ESCENA — NO TRANSFERIR" in scene

d=dummy(use_pose=False, keep_details=True)
scene=PromptMixin.scene_integration_prompt(d, False)
assert "DETALLES ESTÉTICOS DE LA ESCENA" in scene
assert "No transfieras la identidad, rostro, cuerpo" in scene
assert "PERSONAS SECUNDARIAS — ELIMINAR" in scene

d=dummy(use_pose=True, keep_people=True, keep_details=True)
scene=PromptMixin.scene_integration_prompt(d, False)
assert "MODO POSE" in scene and "adaptándolos naturalmente" in scene
assert "fondo.jpg" in scene and "pose.jpg" in scene
assert "PERSONAS SECUNDARIAS" in scene and "DETALLES ESTÉTICOS DE LA ESCENA" in scene

assert "fondo.jpg" in PromptMixin.output_framing_line_es(dummy(use_pose=True), 900, 1600)
assert "pose.jpg" in PromptMixin.output_framing_line_es(dummy(background=False, use_pose=True), 900, 1600)
assert "pose.jpg" in PromptMixin.output_framing_line_es(dummy(background=False, pose=True, use_pose=False), 900, 1600)
assert "BASE" in PromptMixin.output_framing_line_es(dummy(background=False, pose=False, use_pose=False), 900, 1600)
assert PromptMixin._pose_reference_active(dummy(background=False, pose=True, use_pose=False))
assert not PromptMixin._pose_reference_active(dummy(background=False, pose=False, use_pose=True))
print("OK: 1.09f scene switches, pose hierarchy and framing priority")
