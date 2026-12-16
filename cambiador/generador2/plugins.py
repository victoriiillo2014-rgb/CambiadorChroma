"""Puntos de extensión Pluggy para módulos especializados de instrucciones."""
from __future__ import annotations

import pluggy

from .models import InstructionFragment, SelectionSnapshot

PROJECT_NAME = "cambiador_generador2"
hookspec = pluggy.HookspecMarker(PROJECT_NAME)
hookimpl = pluggy.HookimplMarker(PROJECT_NAME)


class Generador2HookSpec:
    @hookspec
    def register_instruction_fragments(self) -> list[InstructionFragment]:
        """Devuelve fragmentos propiedad de un módulo especializado."""

    @hookspec
    def enrich_selection_snapshot(self, snapshot: SelectionSnapshot) -> SelectionSnapshot:
        """Normaliza datos de un módulo sin inventar selecciones."""


def create_plugin_manager(plugins=()) -> pluggy.PluginManager:
    manager = pluggy.PluginManager(PROJECT_NAME)
    manager.add_hookspecs(Generador2HookSpec)
    for plugin in plugins:
        manager.register(plugin)
    return manager


def collect_plugin_fragments(manager: pluggy.PluginManager) -> tuple[InstructionFragment, ...]:
    collected = manager.hook.register_instruction_fragments()
    return tuple(fragment for group in collected if group for fragment in group)
