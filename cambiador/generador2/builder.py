"""Orquestador modular del tercer TXT; todavía no sustituye al constructor histórico."""
from __future__ import annotations

from .catalog import InstructionCatalog
from .conditions import is_fragment_selected
from .dependencies import resolve_dependencies
from .models import GenerationResult, SelectionSnapshot
from .renderer import FragmentRenderer


class Generador2Modular:
    def __init__(
        self, catalog: InstructionCatalog, renderer: FragmentRenderer | None = None
    ) -> None:
        self.catalog = catalog
        self.renderer = renderer or FragmentRenderer()

    def build(self, snapshot: SelectionSnapshot) -> GenerationResult:
        all_fragments = self.catalog.all()
        selected = tuple(
            fragment
            for fragment in all_fragments
            if is_fragment_selected(fragment, snapshot)
        )
        ordered = resolve_dependencies(self.catalog, selected) if selected else ()
        rendered: list[str] = []
        included: list[str] = []
        for fragment in ordered:
            text = self.renderer.render(fragment, snapshot)
            if text in rendered:
                raise ValueError(
                    f"Dos fragmentos producen exactamente el mismo texto: {fragment.id}"
                )
            rendered.append(text)
            included.append(fragment.id)
        excluded = tuple(
            fragment.id for fragment in all_fragments if fragment.id not in set(included)
        )
        return GenerationResult(
            text="\n\n".join(rendered),
            included_fragment_ids=tuple(included),
            excluded_fragment_ids=excluded,
            diagnostics=(f"Fragmentos incluidos: {len(included)}",),
        )
