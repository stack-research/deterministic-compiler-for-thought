"""Deterministic graph analysis for normalized IR."""

from __future__ import annotations

from bisect import insort
from typing import Any


def _graph_from_ir(ir: dict[str, Any]) -> tuple[list[str], dict[str, tuple[str, ...]], dict[str, int]]:
    nodes = sorted(step["step_id"] for step in ir["steps"])
    outgoing_sets: dict[str, set[str]] = {node: set() for node in nodes}
    indegree: dict[str, int] = {node: 0 for node in nodes}

    for dep in ir["dependencies"]:
        src = dep.get("from_step_id")
        dst = dep.get("to_step_id")
        if not src or not dst:
            raise ValueError("dependency has null/empty step_id reference")
        if src not in outgoing_sets or dst not in outgoing_sets:
            raise ValueError("dependency references unknown step_id")
        if dst in outgoing_sets[src]:
            continue
        outgoing_sets[src].add(dst)
        indegree[dst] += 1

    outgoing = {node: tuple(sorted(outgoing_sets[node])) for node in nodes}
    return nodes, outgoing, indegree


def deterministic_topological_sort(
    nodes: list[str], outgoing: dict[str, tuple[str, ...]], indegree: dict[str, int]
) -> tuple[list[str], bool]:
    """Kahn topological sort with lexical tie-breaking."""
    local_indegree = dict(indegree)
    ready = sorted(node for node in nodes if local_indegree[node] == 0)
    order: list[str] = []

    while ready:
        node = ready.pop(0)
        order.append(node)
        for nxt in outgoing[node]:
            local_indegree[nxt] -= 1
            if local_indegree[nxt] == 0:
                insort(ready, nxt)

    has_cycle = len(order) != len(nodes)
    if has_cycle:
        order_set = set(order)
        remaining = [node for node in nodes if node not in order_set]
        remaining.sort()
        order.extend(remaining)

    return order, has_cycle


def _tarjan_scc(nodes: list[str], outgoing: dict[str, tuple[str, ...]]) -> list[list[str]]:
    index = 0
    stack: list[str] = []
    on_stack: set[str] = set()
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    components: list[list[str]] = []

    def strongconnect(node: str) -> None:
        nonlocal index
        indices[node] = index
        lowlink[node] = index
        index += 1
        stack.append(node)
        on_stack.add(node)

        for nxt in outgoing[node]:
            if nxt not in indices:
                strongconnect(nxt)
                lowlink[node] = min(lowlink[node], lowlink[nxt])
            elif nxt in on_stack:
                lowlink[node] = min(lowlink[node], indices[nxt])

        if lowlink[node] == indices[node]:
            component: list[str] = []
            while True:
                popped = stack.pop()
                on_stack.remove(popped)
                component.append(popped)
                if popped == node:
                    break
            components.append(sorted(component))

    for node in nodes:
        if node not in indices:
            strongconnect(node)

    return components


def _cycle_components(nodes: list[str], outgoing: dict[str, tuple[str, ...]]) -> list[list[str]]:
    components = _tarjan_scc(nodes, outgoing)
    cycles: list[list[str]] = []

    for component in components:
        if len(component) > 1:
            cycles.append(component)
            continue
        node = component[0]
        if node in outgoing[node]:
            cycles.append(component)

    cycles.sort(key=lambda comp: tuple(comp))
    return cycles


def _critical_path_length(
    order: list[str], outgoing: dict[str, tuple[str, ...]], has_cycle: bool
) -> int | None:
    if has_cycle:
        return None

    longest: dict[str, int] = {node: 1 for node in order}
    for node in order:
        for nxt in outgoing[node]:
            longest[nxt] = max(longest[nxt], longest[node] + 1)

    return max(longest.values(), default=0)


def analyze_graph(ir: dict[str, Any]) -> dict[str, Any]:
    """Analyze dependencies with deterministic ordering and cycle detection."""
    nodes, outgoing, indegree = _graph_from_ir(ir)
    topo_order, has_cycle = deterministic_topological_sort(nodes, outgoing, indegree)
    cycles = _cycle_components(nodes, outgoing)
    critical_path_length = _critical_path_length(topo_order, outgoing, has_cycle)

    return {
        "step_count": len(nodes),
        "dependency_count": sum(len(neighbors) for neighbors in outgoing.values()),
        "topological_order": topo_order,
        "has_cycle": has_cycle,
        "cycle_components": cycles,
        "critical_path_length": critical_path_length,
    }
