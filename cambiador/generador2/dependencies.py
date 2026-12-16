"""Ordenación y comprobación de dependencias mediante un grafo dirigido."""
from __future__ import annotations

import networkx as nx

from .catalog import InstructionCatalog
from .models import InstructionFragment


def resolve_dependencies(
    catalog: InstructionCatalog, selected: tuple[InstructionFragment, ...]
) -> tuple[InstructionFragment, ...]:
    graph = nx.DiGraph()
    selected_by_id = {fragment.id: fragment for fragment in selected}
    graph.add_nodes_from(selected_by_id)
    for fragment in selected:
        for dependency in fragment.required_fragments:
            try:
                catalog.get(dependency)
            except KeyError as exc:
                raise ValueError(
                    f"{fragment.id} requiere una dependencia registrada: {dependency}; la dependencia es desconocida."
                ) from exc
            if dependency not in selected_by_id:
                raise ValueError(
                    f"{fragment.id} requiere {dependency}, pero ese fragmento no está activado."
                )
            graph.add_edge(dependency, fragment.id)
    if not nx.is_directed_acyclic_graph(graph):
        cycle = nx.find_cycle(graph)
        raise ValueError(f"Dependencia circular entre fragmentos: {cycle}")
    ordered_ids = nx.lexicographical_topological_sort(
        graph, key=lambda fragment_id: (selected_by_id[fragment_id].priority, fragment_id)
    )
    return tuple(selected_by_id[fragment_id] for fragment_id in ordered_ids)
