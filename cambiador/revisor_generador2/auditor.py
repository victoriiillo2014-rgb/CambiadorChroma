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

    def review_adjustments_against_app(
        self, included_fragment_ids: tuple[str, ...], app: object
    ) -> ReviewReport:
        """Audita los cambios específicos contra adjustment_lines() en solo lectura."""
        from hashlib import sha256

        from cambiador.generador2.legacy_adjustments import (
            build_legacy_adjustment_catalog,
        )
        from cambiador.generador2.snapshot import capture_selection_snapshot

        snapshot = capture_selection_snapshot(app)
        catalog, _snapshot = build_legacy_adjustment_catalog(app, snapshot)
        fragments = catalog.all()
        expected_order = tuple(fragment.id for fragment in fragments)
        source_text = "\n".join(fragment.template for fragment in fragments)
        master = MasterLogicSnapshot(
            required_fragment_ids=frozenset(expected_order),
            expected_order=expected_order,
            source_fingerprint="sha256:" + sha256(source_text.encode("utf-8")).hexdigest(),
        )
        return self.review(included_fragment_ids, master)
    def review(
        self, included_fragment_ids: tuple[str, ...], master: MasterLogicSnapshot
    ) -> ReviewReport:
        included = set(included_fragment_ids)
        findings: list[ReviewFinding] = []

        allowed = set(master.required_fragment_ids) | set(master.forbidden_fragment_ids)
        for fragment_id in sorted(included - allowed):
            findings.append(ReviewFinding(
                code="UNEXPECTED_FRAGMENT_INCLUDED",
                severity="error",
                fragment_id=fragment_id,
                message="El tercer TXT contiene un fragmento que la lógica maestra no reconoce.",
            ))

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
