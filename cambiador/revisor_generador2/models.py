"""Contratos del revisor. La lógica maestra se recibe en modo solo lectura."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class MasterLogicSnapshot(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    required_fragment_ids: frozenset[str] = frozenset()
    forbidden_fragment_ids: frozenset[str] = frozenset()
    expected_order: tuple[str, ...] = ()
    source_fingerprint: str


class ReviewFinding(BaseModel):
    code: str
    severity: str
    message: str
    fragment_id: str | None = None


class ReviewReport(BaseModel):
    passed: bool
    findings: tuple[ReviewFinding, ...] = ()
    checked_fragment_ids: tuple[str, ...] = ()
