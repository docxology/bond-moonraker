# Results

All numbers below are computed by `moonraker/mission_results.py` and injected
as tokens — the manuscript never hand-authors a metric. The consolidated table
collects the headline values; each is a live token whose resolved value appears
in `output/manuscript/03_results.md`.

| Concept | Metric | Value |
|---|---|---|
| Hijack timeline | Total duration | 57.0 min |
| Hijack timeline | Distinct critical paths | 2 |
| Crashed to deadline | Final duration | 50.0 min |
| Crashed to deadline | Minimum crash cost | 20.0 |
| Station | Orbital period | 5483.6 s |
| Station | Usable windows (4.0 h) | 6 |
| Station | Stores depletion | 450.0 days |
| Station | Sustainable crew (per cycle) | 450 |
| Transfer | Total Δv | 0.0874 km/s |
| Transfer | Propellant | 238.2 kg |
| Rendezvous | Intercept impulse | 1.875 m/s |
| Centrifuge | Peak / allowance | 6.0 g / 7.26 s |
| Centrifuge | Verdict / remediation | not certified / certified |
| Training | Sessions admitted per week | 4 |

## Shuttle hijack timeline

The hijack finishes in **57.0 minutes** over
**8 phases**. The network carries
**2** distinct critical paths, each
57.0 minutes long: **infiltrate_launch_tower → assume_ground_control → spoof_telemetry → rendezvous_drax_station; infiltrate_launch_tower → neutralise_shuttle_crew → launch_shuttle → execute_orbital_insertion → rendezvous_drax_station**. Their union
— the load-bearing, zero-slack activity set — is
**infiltrate_launch_tower, assume_ground_control, neutralise_shuttle_crew, launch_shuttle, execute_orbital_insertion, spoof_telemetry, rendezvous_drax_station**. That set is *not* itself a route: two of
its consecutive members are on different paths and are not linked by any
dependency, so delaying any one of them delays the mission while only the
listed paths can be walked end to end. Against the
60.0-minute point of no return the plan is
**yes**, with a margin of **3.0 minutes**.

![The shuttle-hijack critical-path Gantt chart.](../figures/timeline_critical_path.png){#fig:timeline}

If the operation must complete in **50.0 minutes**, schedule
crashing compresses the plan to **50.0 minutes** — saving
**7.0 minutes** — at a minimum cost of **20.0**
by crashing **infiltrate_launch_tower, rendezvous_drax_station**. The saving is a subtraction within one
network: the crashable model reads its durations and dependency edges from the
same `DRAX_HIJACK_TIMELINE` that produced the 57.0-minute
total, adding only the per-activity crash limit and cost.

## Space-station orbital logistics

The DRAX station at 350.0 km altitude has an orbital
period of **5483.6 s**, a circular speed of
**7.701 km/s**, and completes **15.7**
orbits per sidereal day. Over a 4.0-hour launch
planning horizon, **6** ground launch windows both open
and close in time to be usable — the count is the horizon divided by the
half-period after allowing for one full pass, not a requested number: raising
the station lengthens the period and drops the count, and a horizon shorter
than a single pass admits none. With
5400.0 kg of consumables delivered and a per-capita rate of
2.0 kg/person/day, the stores last
**450.0 days** — the depletion horizon for the configured
6 crew — and a single resupply can sustain up to
**450** people for the 6.0-day
cadence. That last figure is a **per-cycle logistics ceiling, not a
habitability claim**: it is capacity divided by (cadence × per-capita rate),
and the station's own crew is the far smaller 6. It is also
deliberately distinct from the 450.0-day stores figure:
the two only coincide at the shipped cadence and crew.

![Orbital period versus altitude with the DRAX station's launch windows.](../figures/orbit_period_windows.png){#fig:orbit}

### Resupply transfer and rendezvous

Flying from the 200.0-km parking orbit up to the station
with a Hohmann transfer costs **0.0438 + 0.0436 =
0.0874 km/s**, over a **44.9-minute**
half-ellipse. The chaser must wait **43.9 h** for the
**3.0°** lead angle. On a 300.0 s engine
the rocket equation gives a mass ratio of **1.03015**. The mass
that ratio acts on is the **burnout** mass — what the craft still weighs when
the second burn ends — which here is
**7900.0 kg**: the 2500.0 kg dry
structure *plus* the 5400.0 kg of consumables, since the cargo
is delivered after circularisation and is therefore accelerated by both burns.
So the propellant is
7900.0 × (1.03015 − 1) =
**238.2 kg**; deorbit adds
**0.0733 km/s**. The final
Clohessy–Wiltshire approach needs a **1.875 m/s**
corrective impulse over **1200 s**.

![The Hohmann resupply transfer geometry.](../figures/hohmann_transfer.png){#fig:hohmann}

## Centrifuge g-force profile and training regimen

A **6.0 g** run on an 8.0 m arm
demands about **25.9 rpm**. The governing allowance at that peak
is **7.26 s** — the +Gz tolerance envelope derated by the
20.0% safety margin, which here is tighter than the
30.0 s procedural ceiling. The DRAX profile's
12.0 s plateau therefore overruns the allowance by
**4.74 s**, and the run is **not certified**
(``CENTRIFUGE_SAFE = no``).

This is a substantive negative result, not a modelling artefact: the shooting
script's training sequence is *outside* the survivable envelope this package
computes, and the model reports so rather than being tuned until it agrees.
The remediation the model implies is itself computed, not inferred: holding the
plateau at **7.26 s** — cutting
**4.74 s** from the 12.0 s plateau —
yields a **certified** run
(``REMEDIATION_SAFE = yes``) under the same tolerance and
procedural ceilings. `tests/test_mission_results.py` pins both the failing
verdict and the certification of this remediated profile, so this paragraph
cannot drift away from the computation.

Each session accumulates
**97.5 g·s** of exposure; under the
150.0 g·s daily and
400.0 g·s weekly caps, the
**4-session** weekly programme is
**yes**, and the caps admit **4**
sessions per week.

![The centrifuge g-level profile with the g-duration tolerance envelope.](../figures/centrifuge_g_profile.png){#fig:centrifuge}

![Weekly centrifuge training load against the exposure caps.](../figures/training_weekly_load.png){#fig:training}
