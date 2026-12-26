# Experimental Setup

## Mission parameters

All parameters live in `manuscript/config.yaml` → `mission:` and are read by
`moonraker/mission_results.py`:

| Parameter | Value | Consumed by |
|---|---|---|
| Hijack point of no return | 60.0 min | `shuttle_ops` |
| Tightened crash deadline | 50.0 min | `schedule_crashing` |
| Station altitude | 350.0 km | `orbital_logistics` |
| Crew | 6 | `orbital_logistics` |
| Resupply capacity | 5400.0 kg | `orbital_logistics` |
| Per-capita consumption | 2.0 kg/person/day | `orbital_logistics` |
| Resupply cadence | 6.0 days | `orbital_logistics` |
| Parking-orbit altitude | 200.0 km | `orbital_transfer` |
| Engine specific impulse | 300.0 s | `orbital_transfer` |
| Resupply dry mass | 2500.0 kg | `orbital_transfer` |
| Deorbit target perigee | 100.0 km | `orbital_transfer` |
| Intercept time | 1200.0 s | `rendezvous` |
| Centrifuge arm | 8.0 m | `centrifuge` |
| Centrifuge target g | 6.0 g | `centrifuge` |
| Sustained plateau | 12.0 s | `centrifuge` |
| Ramp / decay rate | 0.5 / 1.0 g/s | `centrifuge` |
| Peak-g ceiling | 9.0 g | `centrifuge` |
| Procedural plateau ceiling | 30.0 s | `centrifuge` |
| Tolerance safety margin | 20.0% | `centrifuge` |
| Daily exposure cap | 150.0 g·s | `centrifuge_training` |
| Weekly exposure cap | 400.0 g·s | `centrifuge_training` |
| Planned sessions per week | 4 | `centrifuge_training` |

These values are shared, single-source parameters; the manuscript consumes them
via token injection from `moonraker/manuscript_variables.py`, never as
hardcoded prose. `MISSION_DEFAULTS` in `moonraker/mission_results.py` mirrors
this block so the domain core stays runnable without reading a config file, and
any key the config omits falls back to it.

## Running the setup

```bash
uv sync --extra dev
uv run python scripts/run_mission.py                      # results + figures
uv run python scripts/z_generate_manuscript_variables.py  # tokens + resolved tree
```

## Software environment

- Python 3.15.2 on Darwin.
- Declared dependencies: `matplotlib`, `pyyaml`, and `bond-api` (the frozen
  BOND suite protocol); `numpy` is pulled transitively by matplotlib and is not
  imported by any module in this package.
- Determinism: fixed parameter set, no random draws, no wall-clock inputs in
  any persisted artifact.
