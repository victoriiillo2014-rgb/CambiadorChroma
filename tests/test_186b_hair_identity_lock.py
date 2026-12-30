from pathlib import Path

from cambiador.prompts import PromptMixin


def test_regla_peinado_prioriza_identidad_facial_base_en_ambos_modos():
    rule = PromptMixin.hairstyle_identity_lock_line()

    required = (
        "exactamente la persona de la fotografía BASE",
        "No basta con conservar una cara genéricamente parecida",
        "únicamente el cabello",
        "tono y subtono originales de la piel",
        "modo normal sin VickIA",
        "composición VickIA",
        "no adaptes ni remodeles la cara BASE",
    )
    for phrase in required:
        assert phrase in rule


def test_build_prompt_aplica_bloqueo_comun_si_hay_referencia_de_peinado():
    source = Path("cambiador/prompts.py").read_text(encoding="utf-8")
    start = source.index("    def build_prompt(self):")
    end = source.index("    def build_prompts_two_phase", start)
    builder = source[start:end]

    assert "has_hair_reference = self.slots[\"peinado\"].image is not None" in builder
    assert "if has_hair_reference:" in builder
    assert "self.hairstyle_identity_lock_line()" in builder
    # El bloqueo se añade en el constructor común antes del análisis y de la composición.
    assert builder.index("self.hairstyle_identity_lock_line()") < builder.index("ANÁLISIS PREVIO DE CONFIGURACIÓN")
