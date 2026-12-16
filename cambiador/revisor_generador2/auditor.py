"""Auditor independiente: informa; nunca corrige ni modifica la lógica maestra."""
from __future__ import annotations

from .models import MasterLogicSnapshot, ReviewFinding, ReviewReport


class RevisorGenerador2:
    def review_against_app(
        self, included_fragment_ids: tuple[str, ...], app: object
    ) -> ReviewReport:
        """Contrasta el resultado con el constructor activo, sin cambiarlo."""
        from .legacy_master import capture_master_logic_from_app

        master = capture_master_logic_from_app(app)
        return self.review(included_fragment_ids, master)

    def review(
        self, included_fragment_ids: tuple[str, ...], master: MasterLogicSnapshot
    ) -> ReviewReport:
        included = set(included_fragment_ids)
        findings: list[ReviewFinding] = []

        for fragment_id in sorted(master.required_fragment_ids - included):
            findings.append(ReviewFinding(
                code="MISSING_REQUIRED_FRAGMENT",
                severity="error",
                fragment_id=fragment_id,
                message="La lógica maestra exige este fragmento y no aparece en el tercer TXT.",
            ))
        for fragment_id in sorted(master.forbidden_fragment_ids & included):
            findings.append(ReviewFinding(
                code="FORBIDDEN_FRAGMENT_INCLUDED",
                severity="error",
                fragment_id=fragment_id,
                message="Este fragmento no está permitido por la lógica maestra para esta edición.",
            ))
        expected = [item for item in master.expected_order if item in included]
        actual = [item for item in included_fragment_ids if item in set(master.expected_order)]
        if actual != expected:
            findings.append(ReviewFinding(
                code="FRAGMENT_ORDER_MISMATCH",
                severity="error",
                message="El orden de fragmentos no coincide con el orden definido por la lógica maestra.",
            ))
        return ReviewReport(
            passed=not any(item.severity == "error" for item in findings),
            findings=tuple(findings),
            checked_fragment_ids=included_fragment_ids,
        )
