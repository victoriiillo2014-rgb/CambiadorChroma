"""Modelos validados del motor modular. No contienen reglas de negocio de Cambiador."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SelectionSnapshot(BaseModel):
    """Instantánea inmutable de los controles reales en el momento de generar."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    selectors: dict[str, str | bool | int | float | None] = Field(default_factory=dict)
    modifiers: dict[str, str | bool | int | float | None] = Field(default_factory=dict)
    references: dict[str, bool] = Field(default_factory=dict)
    mode: str = "standard"

    @field_validator("mode")
    @classmethod
    def mode_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("El modo de generación no puede estar vacío.")
        return value


class InstructionFragment(BaseModel):
    """Unidad atómica registrada; sus condiciones se evalúan fuera de la plantilla."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    category: str
    template: str
    selector_keys: tuple[str, ...] = ()
    required_fragments: tuple[str, ...] = ()
    priority: int = 100
    enabled: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("id", "category")
    @classmethod
    def non_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Los identificadores y categorías no pueden estar vacíos.")
        return value


class ReviewIssue(BaseModel):
    code: str
    message: str
    fragment_id: str | None = None
    severity: str = "error"


class GenerationResult(BaseModel):
    text: str
    included_fragment_ids: tuple[str, ...]
    excluded_fragment_ids: tuple[str, ...] = ()
    diagnostics: tuple[str, ...] = ()
