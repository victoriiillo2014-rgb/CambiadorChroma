"""Evaluación explícita de activadores; nunca infiere selecciones por el texto."""
from __future__ import annotations

from .models import InstructionFragment, SelectionSnapshot


def is_fragment_selected(
    fragment: InstructionFragment, snapshot: SelectionSnapshot
) -> bool:
    if not fragment.enabled:
        return False
    if not fragment.selector_keys:
        return False
    for key in fragment.selector_keys:
        if key in snapshot.selectors and _active(snapshot.selectors[key]):
            return True
        if key in snapshot.modifiers and _active(snapshot.modifiers[key]):
            return True
        if snapshot.references.get(key):
            return True
    return False


def _active(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return bool(value.strip()) and value.strip().casefold() not in {
            "automático", "automatico", "sin editar", "ninguno", "ninguna", "no", "off", "false",
            "otros", "seleccionar", "seleccionar tono", "seleccionar zona", "seleccionar lugar",
            "foto base", "sin foto", "fotorealista",
        }
    return False
