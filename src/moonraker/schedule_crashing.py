"""Time-cost crashing of the shuttle-hijack timeline.

When the hijack plan must finish inside a deadline tighter than its critical
path, the operation can be *crashed*: individual phases are compressed (more
agents, redundant systems, faster procedures) at a per-minute cost. This
module implements the classic project-crashing trade-off:

* :class:`CrashableActivity` — a phase with a normal duration, a minimum
  (crashed) duration and a linear cost per minute saved.
* :func:`crash_schedule` — the deterministic **minimum-cost** crash: at each
  step it solves a minimum s-t cut over the current critical network (activity
  capacities are the per-minute crash costs), crashes every activity in that
  cheapest cut together until the project shortens or a new path turns
  critical, and repeats until the deadline is met or no compression is left.
  This charges for a shared activity *once* whether one or several critical
  paths pass through it.
* :data:`DRAX_CRASH_OPTIONS` — the canonical crashable version of the DRAX
  hijack timeline. It is *derived* from
  :data:`moonraker.shuttle_ops.DRAX_HIJACK_TIMELINE` rather than re-typed:
  durations and dependency edges come from the timeline, and only the crash
  economics (minimum duration and cost per minute) are new data here. The two
  networks therefore cannot drift apart, and
  :func:`_crashable_from_timeline` raises if the economics table stops covering
  the timeline exactly.

The module is infrastructure-free (stdlib only), deterministic, and shares the
CPM solver with :mod:`moonraker.shuttle_ops`.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from .shuttle_ops import (
    DRAX_HIJACK_TIMELINE,
    TimelineActivity,
    TimelineSchedule,
    compute_timeline,
)

__all__ = [
    "CrashableActivity",
    "CrashResult",
    "crash_schedule",
    "DRAX_CRASH_ECONOMICS",
    "DRAX_CRASH_OPTIONS",
]


@dataclass(frozen=True)
class CrashableActivity:
    """A hijack phase that can be compressed at a cost.

    Fields:
        name: activity identifier (must match a timeline activity).
        normal_duration_min: the planned duration.
        crash_duration_min: the minimum achievable duration (<= normal).
        cost_per_min: cost of saving one minute (>= 0).
        depends_on: prerequisite activity names (mirrors the base timeline).
    """

    name: str
    normal_duration_min: float
    crash_duration_min: float
    cost_per_min: float
    depends_on: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("CrashableActivity.name must be a non-empty string")
        if not (
            isinstance(self.normal_duration_min, (int, float)) and self.normal_duration_min > 0
        ):
            raise ValueError(f"normal_duration_min must be > 0 (got {self.normal_duration_min!r})")
        if not (
            isinstance(self.crash_duration_min, (int, float))
            and 0 < self.crash_duration_min <= self.normal_duration_min
        ):
            raise ValueError(
                "crash_duration_min must satisfy 0 < crash <= normal "
                f"(got {self.crash_duration_min!r} vs normal {self.normal_duration_min!r})"
            )
        if not (isinstance(self.cost_per_min, (int, float)) and self.cost_per_min >= 0):
            raise ValueError(f"cost_per_min must be >= 0 (got {self.cost_per_min!r})")
        if not isinstance(self.depends_on, tuple):
            raise ValueError("CrashableActivity.depends_on must be a tuple")
        for dep in self.depends_on:
            if not (isinstance(dep, str) and dep.strip()):
                raise ValueError("CrashableActivity.depends_on entries must be non-empty strings")


@dataclass(frozen=True)
class CrashResult:
    """Outcome of a schedule-crash run.

    Fields:
        original_duration_min: the uncrashed critical-path length.
        final_duration_min: the critical-path length after crashing.
        total_cost: the summed crash cost.
        crashed: activity name -> minutes crashed.
        feasible: True when the deadline was reached.
        final_critical_activities: the zero-slack activity *set* after crashing
            (a union when the crashed network carries several critical paths —
            see :class:`moonraker.shuttle_ops.TimelineSchedule`).
    """

    original_duration_min: float
    final_duration_min: float
    total_cost: float
    crashed: dict[str, float]
    feasible: bool
    final_critical_activities: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.crashed, dict):
            raise ValueError("CrashResult.crashed must be a dict")
        for label, value in (
            ("original_duration_min", self.original_duration_min),
            ("final_duration_min", self.final_duration_min),
            ("total_cost", self.total_cost),
        ):
            if not (isinstance(value, (int, float)) and value >= 0):
                raise ValueError(f"{label} must be >= 0 (got {value!r})")
        if not (
            isinstance(self.feasible, bool) and isinstance(self.final_critical_activities, tuple)
        ):
            raise ValueError(
                "CrashResult.feasible must be bool and final_critical_activities a tuple"
            )


def crash_schedule(
    activities: tuple[CrashableActivity, ...],
    deadline_min: float,
) -> CrashResult:
    """Crash the network at minimum cost until the deadline is met.

    Each step takes the minimum s-t cut of the current critical network (with
    activity crash costs as capacities) and crashes every activity in that cut
    together, so an activity lying on several critical paths is paid for once.
    The step stops early if a new path is about to turn critical, and the CPM
    is re-solved before the next cut.

    Args:
        activities: the crashable phases (all names unique).
        deadline_min: the hard deadline to reach (minutes).

    Returns:
        A :class:`CrashResult`; ``feasible`` is False when even fully-crashed
        critical phases cannot reach the deadline.

    Raises:
        ValueError: on duplicate names, an empty set, a non-positive deadline,
            or activities whose names do not form a valid dependency network.
    """
    if not activities:
        raise ValueError("crash_schedule requires at least one activity")
    if not (isinstance(deadline_min, (int, float)) and deadline_min > 0):
        raise ValueError(f"deadline_min must be > 0 (got {deadline_min!r})")

    names = {a.name for a in activities}
    if len(names) != len(activities):
        raise ValueError("CrashableActivity names must be unique")

    crashed: dict[str, float] = {a.name: 0.0 for a in activities}
    remaining: dict[str, float] = {
        a.name: float(a.normal_duration_min - a.crash_duration_min) for a in activities
    }

    def _base_schedule() -> TimelineSchedule:
        timeline = tuple(
            TimelineActivity(
                name=a.name,
                duration_min=float(a.normal_duration_min) - crashed[a.name],
                depends_on=a.depends_on,
            )
            for a in activities
        )
        return compute_timeline(timeline)

    schedule = _base_schedule()
    original = schedule.total_duration_min
    total_cost = 0.0
    costs = {a.name: float(a.cost_per_min) for a in activities}

    while schedule.total_duration_min - deadline_min > 1e-9:
        cut = _min_cut_activities(schedule.critical_chains, remaining, costs)
        if not cut:
            break
        step = min(
            schedule.total_duration_min - deadline_min,
            *(remaining[name] for name in cut),
        )
        non_critical_slack = [value for value in schedule.slack.values() if value > 1e-9]
        if non_critical_slack:
            step = min(step, min(non_critical_slack))
        for name in cut:
            crashed[name] += step
            remaining[name] = max(0.0, remaining[name] - step)
            total_cost += step * costs[name]
        schedule = _base_schedule()

    final_duration = schedule.total_duration_min
    return CrashResult(
        original_duration_min=original,
        final_duration_min=final_duration,
        total_cost=total_cost,
        crashed={name: round(minutes, 4) for name, minutes in crashed.items() if minutes > 1e-9},
        feasible=bool(final_duration <= deadline_min + 1e-9),
        final_critical_activities=schedule.critical_activities,
    )


#: Infinite edge capacity in the min-cut network. Any cut containing one is
#: treated as infeasible (no activity left to crash).
_INF_CAP = 1e12

#: Numerical tolerance for residual-capacity comparisons.
_FLOW_EPS = 1e-12


def _min_cut_activities(
    chains: tuple[tuple[str, ...], ...],
    remaining: dict[str, float],
    cost_per_min: dict[str, float],
) -> list[str]:
    """Return the activities in the cheapest cut of the critical network.

    Every critical activity is split into an ``in`` and an ``out`` node joined
    by an edge whose capacity is its per-minute crash cost (or an effectively
    infinite capacity when it cannot be crashed further). Tight dependency
    edges carry infinite capacity, so an s-t cut can only sever activity
    edges: it is exactly a set whose simultaneous shortening by one minute
    shortens every critical path by one minute. An empty list means no finite
    cut exists — compression is exhausted.
    """
    critical = sorted({name for chain in chains for name in chain})
    if not critical:
        return []
    source = ("__source__",)
    sink = ("__sink__",)
    graph: dict[tuple[str, ...], dict[tuple[str, ...], float]] = {}

    def add_edge(start: tuple[str, ...], end: tuple[str, ...], capacity: float) -> None:
        graph.setdefault(start, {})
        graph.setdefault(end, {})
        graph[start][end] = graph[start].get(end, 0.0) + capacity
        graph[end].setdefault(start, 0.0)

    for name in critical:
        capacity = cost_per_min[name] if remaining[name] > _FLOW_EPS else _INF_CAP
        add_edge(("in", name), ("out", name), capacity)

    for chain in chains:
        for pred, succ in zip(chain, chain[1:], strict=False):
            add_edge(("out", pred), ("in", succ), _INF_CAP)
        if chain:
            add_edge(source, ("in", chain[0]), _INF_CAP)
            add_edge(("out", chain[-1]), sink, _INF_CAP)

    # Edmonds-Karp max flow on the small split-activity graph.
    flow = 0.0
    while True:
        parent: dict[tuple[str, ...], tuple[str, ...] | None] = {source: None}
        queue: deque[tuple[str, ...]] = deque([source])
        while queue and sink not in parent:
            node = queue.popleft()
            for neighbor, capacity in graph[node].items():
                if capacity > _FLOW_EPS and neighbor not in parent:
                    parent[neighbor] = node
                    queue.append(neighbor)
        if sink not in parent:
            break
        bottleneck = float("inf")
        node = sink
        while node != source:
            predecessor = parent[node]
            assert predecessor is not None
            bottleneck = min(bottleneck, graph[predecessor][node])
            node = predecessor
        node = sink
        while node != source:
            predecessor = parent[node]
            assert predecessor is not None
            graph[predecessor][node] -= bottleneck
            graph[node][predecessor] = graph[node].get(predecessor, 0.0) + bottleneck
            node = predecessor
        flow += bottleneck

    if flow >= _INF_CAP / 2.0:
        return []

    reachable: set[tuple[str, ...]] = {source}
    reachable_queue: deque[tuple[str, ...]] = deque([source])
    while reachable_queue:
        node = reachable_queue.popleft()
        for neighbor, capacity in graph[node].items():
            if capacity > _FLOW_EPS and neighbor not in reachable:
                reachable.add(neighbor)
                reachable_queue.append(neighbor)
    return [
        name for name in critical if ("in", name) in reachable and ("out", name) not in reachable
    ]


def activities_by_name(activities: tuple[CrashableActivity, ...], name: str) -> CrashableActivity:
    """Return the crashable activity with ``name``."""
    for activity in activities:
        if activity.name == name:
            return activity
    raise KeyError(f"no crashable activity named {name!r}")


#: Crash economics for the DRAX hijack: activity name -> (minimum achievable
#: duration in minutes, cost per minute saved). This table is the ONLY crash
#: data authored here; normal durations and dependency edges are read from
#: :data:`moonraker.shuttle_ops.DRAX_HIJACK_TIMELINE`.
DRAX_CRASH_ECONOMICS: dict[str, tuple[float, float]] = {
    "infiltrate_launch_tower": (8.0, 2.0),
    "neutralise_shuttle_crew": (6.0, 3.0),
    "seize_flight_deck": (4.0, 4.0),
    "assume_ground_control": (10.0, 2.5),
    "launch_shuttle": (3.0, 5.0),
    "execute_orbital_insertion": (8.0, 3.5),
    "spoof_telemetry": (5.0, 2.0),
    "rendezvous_drax_station": (18.0, 4.0),
}


def _crashable_from_timeline(
    timeline: tuple[TimelineActivity, ...],
    economics: dict[str, tuple[float, float]],
) -> tuple[CrashableActivity, ...]:
    """Attach crash economics to a timeline, refusing any mismatch.

    Durations and prerequisites come from ``timeline``, so the crashable network
    is a projection of the canonical one rather than a hand-kept copy. The
    economics table must name every timeline activity and nothing else — an
    activity added to the timeline without crash data, or crash data left behind
    for a deleted activity, raises here at import rather than silently producing
    a crash network that models a different plan.

    Raises:
        ValueError: when the economics keys and the timeline names differ.
    """
    names = {a.name for a in timeline}
    missing = sorted(names - set(economics))
    extra = sorted(set(economics) - names)
    if missing or extra:
        raise ValueError(
            f"crash economics must cover the timeline exactly (missing={missing}, unknown={extra})"
        )
    return tuple(
        CrashableActivity(
            name=activity.name,
            normal_duration_min=float(activity.duration_min),
            crash_duration_min=economics[activity.name][0],
            cost_per_min=economics[activity.name][1],
            depends_on=activity.depends_on,
        )
        for activity in timeline
    )


#: Canonical crashable DRAX hijack timeline, derived from the canonical network.
DRAX_CRASH_OPTIONS: tuple[CrashableActivity, ...] = _crashable_from_timeline(
    DRAX_HIJACK_TIMELINE, DRAX_CRASH_ECONOMICS
)
