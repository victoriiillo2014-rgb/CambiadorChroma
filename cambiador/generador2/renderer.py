"""Renderizado estricto: variables ausentes o errores de plantilla detienen la generación."""
from __future__ import annotations

from jinja2 import Environment, StrictUndefined

from .models import InstructionFragment, SelectionSnapshot


class FragmentRenderer:
    def __init__(self) -> None:
        self.environment = Environment(
            undefined=StrictUndefined,
            autoescape=False,
            keep_trailing_newline=True,
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def render(self, fragment: InstructionFragment, snapshot: SelectionSnapshot) -> str:
        template = self.environment.from_string(fragment.template)
        rendered = template.render(
            selectors=snapshot.selectors,
            modifiers=snapshot.modifiers,
            references=snapshot.references,
            mode=snapshot.mode,
        ).strip()
        if not rendered:
            raise ValueError(f"El fragmento {fragment.id} produjo texto vacío.")
        return rendered
