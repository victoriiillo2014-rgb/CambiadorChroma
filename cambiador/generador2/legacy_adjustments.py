"""Puente de solo lectura entre los ajustes activos del constructor histórico y Generador 2.0.

No reimplementa reglas: reutiliza adjustment_lines() y valida que cada línea
corresponda a un selector real de la instantánea.
"""
from __future__ import annotations

from cambiador.generador2.builder import Generador2Modular
from cambiador.generador2.catalog import InstructionCatalog
from cambiador.generador2.conditions import is_fragment_selected
from cambiador.generador2.models import (
    GenerationResult,
    InstructionFragment,
    SelectionSnapshot,
)

# Prefijos exactos que emite PromptMixin.adjustment_lines().
# Cada línea conserva su texto original; este mapa solo identifica su activador.
_LINE_RULES: tuple[tuple[str, str, str], ...] = (
    ("- PECHO:", "cuerpo.pecho", "pecho"),
    ("- FIGURA:", "cuerpo.figura", "figura"),
    ("- ALTURA:", "cuerpo.altura", "altura"),
    ("- COMPLEXIÓN:", "cuerpo.complexion", "complexion"),
    ("- TONO DE PIEL:", "cuerpo.tono_piel", "tono_piel"),
    ("- AFEITADO FACIAL COMPLETO:", "cuerpo.afeitado_facial", "sin_vello_facial"),
    ("- SILUETA:", "cuerpo.sin_bulto", "sin_bulto"),
    ("- ELIMINACIÓN INTEGRAL DEL VELLO CORPORAL VISIBLE:", "cuerpo.sin_vello", "sin_vello"),
    ("- PIEL:", "cuerpo.piel_suave", "piel_suave"),
    ("- MAQUILLAJE NATURAL FEMENINO:", "maquillaje.natural", "maquillaje_natural"),
    ("- REDUCCIÓN DE FALDA / SHORTS:", "ropa.reduccion_falda_shorts", "reducir_falda_shorts"),
    ("- MODO CROP:", "ropa.modo_crop", "modo_crop"),
)


class LegacyAdjustmentMismatch(ValueError):
    """La salida del constructor histórico no coincide con la instantánea capturada."""


def _rule_for_line(line: str) -> tuple[str, str] | None:
    for prefix, fragment_id, selector_key in _LINE_RULES:
        if line.startswith(prefix):
            return fragment_id, selector_key
    # Esta línea es una regla de conservación por defecto, no un cambio solicitado.
    if line.startswith("- TEXTURA NATURAL DE PIEL:"):
        return None
    raise LegacyAdjustmentMismatch(
        "adjustment_lines() produjo una instrucción sin clasificar: "
        + line[:100]
    )


def build_legacy_adjustment_catalog(
    app: object, snapshot: SelectionSnapshot
) -> tuple[InstructionCatalog, SelectionSnapshot]:
    """Convierte únicamente cambios activos del método histórico en fragmentos.

    El constructor histórico sigue siendo la autoridad sobre el contenido y sobre
    cuándo produce cada línea. Si el snapshot discrepa, se detiene sin omitirla.
    """
    legacy_builder = getattr(app, "adjustment_lines", None)
    if not callable(legacy_builder):
        raise TypeError("La aplicación no expone adjustment_lines().")

    fragments: list[InstructionFragment] = []
    seen: set[str] = set()
    for priority, line in enumerate(legacy_builder()):
        if not isinstance(line, str) or not line.strip():
            raise LegacyAdjustmentMismatch(
                "adjustment_lines() devolvió una instrucción vacía o no textual."
            )
        mapped = _rule_for_line(line)
        if mapped is None:
            continue
        fragment_id, selector_key = mapped
        if fragment_id in seen:
            raise LegacyAdjustmentMismatch(
                f"El constructor histórico produjo dos veces {fragment_id}."
            )
        fragment = InstructionFragment(
            id=fragment_id,
            category=fragment_id.split(".", 1)[0],
            template=line,
            selector_keys=(selector_key,),
            priority=priority,
        )
        if not is_fragment_selected(fragment, snapshot):
            raise LegacyAdjustmentMismatch(
                f"La instrucción {fragment_id} aparece en el constructor histórico, "
                f"pero el snapshot no registra activo {selector_key!r}."
            )
        fragments.append(fragment)
        seen.add(fragment_id)

    return InstructionCatalog(fragments), snapshot


def build_legacy_adjustment_result(
    app: object, snapshot: SelectionSnapshot
) -> GenerationResult:
    """Construye el primer bloque modular de cambios sin tocar prompts.py."""
    catalog, current_snapshot = build_legacy_adjustment_catalog(app, snapshot)
    return Generador2Modular(catalog).build(current_snapshot)
