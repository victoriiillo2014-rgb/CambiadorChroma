"""Verificación de cobertura: ninguna regla fuente puede desaparecer en Gemini."""
from __future__ import annotations

import re

from .deduplicador_semantico import (
    _cosine,
    _load_model,
    _same_safety_markers,
)

_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÜÑ¿¡])")


def _units(text: str) -> list[str]:
    result = []
    for line in str(text or "").splitlines():
        for sentence in _SENTENCE.split(line.strip()):
            sentence = sentence.strip()
            if len(sentence.split()) >= 6:
                result.append(sentence)
    return result


def verify_instruction_coverage(
    original: str,
    adapted: str,
    threshold: float = 0.90,
) -> tuple[bool, tuple[str, ...]]:
    """Comprueba que cada unidad sustantiva tiene equivalente en el adaptado.

    No modifica el texto. Ante cualquier unidad sin correspondencia clara,
    devuelve fallo para impedir que el adaptado se envíe como válido.
    """
    source_units = _units(original)
    target_units = _units(adapted)
    if not source_units:
        return True, ()
    if not target_units:
        return False, ("El texto adaptado no contiene instrucciones verificables.",)

    model = _load_model()
    source_vectors = model.encode(
        source_units, normalize_embeddings=True, convert_to_numpy=True,
        show_progress_bar=False,
    )
    target_vectors = model.encode(
        target_units, normalize_embeddings=True, convert_to_numpy=True,
        show_progress_bar=False,
    )

    missing = []
    for source_index, source_sentence in enumerate(source_units):
        best = 0.0
        for target_index, target_sentence in enumerate(target_units):
            if not _same_safety_markers(source_sentence, target_sentence):
                continue
            score = _cosine(source_vectors[source_index], target_vectors[target_index])
            best = max(best, score)
        if best < threshold:
            missing.append(
                f"No se ha podido verificar la conservación de esta instrucción: "
                f"{source_sentence}"
            )
    return not missing, tuple(missing)
