"""Three-layer analysis framework planner for Kontexa.

This planner separates local structural checks, model-assisted semantic review
and human editorial approval. A plan is evidence preparation, never publication
or mutation of the source document.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Iterable, Sequence


class AnalysisFrameworkError(ValueError):
    """Invalid analysis-stage contract or unsafe pipeline composition."""


@dataclass(frozen=True)
class AnalysisStage:
    stage_id: str
    layer: str
    dependencies: tuple[str, ...] = ()
    requires: tuple[str, ...] = ()
    provides: tuple[str, ...] = ()
    effects: tuple[str, ...] = ("document.read", "analysis.report")


@dataclass(frozen=True)
class AnalysisPlan:
    ordered_stages: tuple[str, ...]
    available_outputs: tuple[str, ...]
    review_required: bool = True
    source_mutation: bool = False
    publication: bool = False


@dataclass
class AnalysisEvidence:
    stages_run: int = 0
    stages_passed: int = 0
    stages_failed: int = 0
    diagnostics: list[str] = field(default_factory=list)

    def record(self, stage_id: str, passed: bool, diagnostic: str = "") -> None:
        if not stage_id.strip():
            raise AnalysisFrameworkError("stage id is required")
        self.stages_run += 1
        if passed:
            self.stages_passed += 1
        else:
            self.stages_failed += 1
            if diagnostic:
                self.diagnostics.append(f"{stage_id}: {diagnostic}")

    @property
    def ready_for_editorial_review(self) -> bool:
        return self.stages_run > 0 and self.stages_failed == 0


_FORBIDDEN = frozenset({
    "document.write", "publish", "send", "identity.infer", "consent.override",
})


def plan_analysis(
    stages: Iterable[AnalysisStage],
    selected: Sequence[str],
    *,
    initial_outputs: Iterable[str] = ("document.source",),
) -> AnalysisPlan:
    items = tuple(stages)
    catalog: dict[str, AnalysisStage] = {}
    for item in items:
        if not item.stage_id or item.stage_id in catalog:
            raise AnalysisFrameworkError("stage ids must be unique and non-empty")
        if item.layer not in {"structural", "semantic", "editorial", "evidence"}:
            raise AnalysisFrameworkError(f"{item.stage_id}: unknown analysis layer")
        if _FORBIDDEN.intersection(item.effects):
            raise AnalysisFrameworkError(f"{item.stage_id}: unsafe side effect declared")
        if len(item.dependencies) != len(set(item.dependencies)):
            raise AnalysisFrameworkError(f"{item.stage_id}: duplicate dependency")
        catalog[item.stage_id] = item

    for item in items:
        if any(dependency not in catalog for dependency in item.dependencies):
            raise AnalysisFrameworkError(f"{item.stage_id}: missing stage dependency")

    closure: set[str] = set()

    def include(key: str) -> None:
        if key not in catalog:
            raise AnalysisFrameworkError(f"unknown stage: {key}")
        if key in closure:
            return
        closure.add(key)
        for dependency in catalog[key].dependencies:
            include(dependency)

    for key in selected:
        include(key)

    order: list[str] = []
    state: dict[str, int] = {}

    def visit(key: str) -> None:
        current = state.get(key, 0)
        if current == 1:
            raise AnalysisFrameworkError(f"stage dependency cycle at {key}")
        if current == 2:
            return
        state[key] = 1
        for dependency in catalog[key].dependencies:
            visit(dependency)
        state[key] = 2
        order.append(key)

    for item in items:
        if item.stage_id in closure:
            visit(item.stage_id)

    available = set(initial_outputs)
    for key in order:
        stage = catalog[key]
        missing = set(stage.requires).difference(available)
        if missing:
            raise AnalysisFrameworkError(
                f"{key}: missing inputs {', '.join(sorted(missing))}"
            )
        available.update(stage.provides)

    return AnalysisPlan(tuple(order), tuple(sorted(available)))
