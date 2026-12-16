"""Registro determinista de fragmentos de instrucciones."""
from __future__ import annotations

from collections.abc import Iterable

from .models import InstructionFragment


class InstructionCatalog:
    def __init__(self, fragments: Iterable[InstructionFragment] = ()) -> None:
        self._fragments: dict[str, InstructionFragment] = {}
        for fragment in fragments:
            self.register(fragment)

    def register(self, fragment: InstructionFragment) -> None:
        if fragment.id in self._fragments:
            raise ValueError(f"Fragmento duplicado: {fragment.id}")
        self._fragments[fragment.id] = fragment

    def get(self, fragment_id: str) -> InstructionFragment:
        try:
            return self._fragments[fragment_id]
        except KeyError as exc:
            raise KeyError(f"Dependencia desconocida: {fragment_id}") from exc

    def all(self) -> tuple[InstructionFragment, ...]:
        return tuple(sorted(self._fragments.values(), key=lambda item: (item.priority, item.id)))

    def __len__(self) -> int:
        return len(self._fragments)
