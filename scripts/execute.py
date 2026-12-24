#!/usr/bin/env python3
"""DRAX — execute phase CLI (thin orchestrator)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT / "src"))  # noqa: E402

from moonraker.manuscript_variables import load_mission_config  # noqa: E402
from moonraker.mission import PROVIDER  # noqa: E402
from moonraker.mission_results import compute_mission_results  # noqa: E402


def main() -> int:
    """Run the DRAX plan and print the computed results.

    Mission parameters come from ``docs/manuscript/config.yaml``, the same
    source the flagship runner and the manuscript token map read, so this CLI
    can never report a verdict that contradicts the published artifacts. The
    provider's own run status is reported separately from the mission verdict:
    ``SHUTTLE_FEASIBLE`` (computed from the config) is the verdict.
    """
    brief = PROVIDER.brief()
    plan = PROVIDER.plan(brief)
    outcome = PROVIDER.execute(plan)
    params = load_mission_config(_PROJECT_ROOT)
    results = compute_mission_results(params)
    print(f"provider plan executed: {outcome.success}")
    if outcome.provenance:
        print(f"provenance: seed={outcome.provenance.seed}")
        print(f"  hash={outcome.provenance.input_hash[:16]}...")
    print(f"mission feasible: {results['SHUTTLE_FEASIBLE']}")
    print(f"mission margin min: {results['SHUTTLE_MARGIN_MIN']}")
    print("DRAX mission results:")
    print(json.dumps(results, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
