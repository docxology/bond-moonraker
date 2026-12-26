# Abstract

**Moonraker: DRAX — Special-Agent Mission Software** — Critical-Path Hijack Timelining and Crashing, Orbital Logistics and Resupply Rendezvous, and Certification of Centrifuge G-Force Training. Mission codename **DRAX**,
modelled on the 1979 film *Moonraker*, is a deterministic special-agent
mission-software package. It operationalises the DRAX mission across three
concept areas: the space-shuttle hijack as a critical-path timeline (including
minimum-cost schedule crashing), Drax space-station orbital logistics (Kepler
orbit physics, launch windows, consumables, the Hohmann resupply transfer and
its propellant budget, and a Clohessy–Wiltshire rendezvous), and the centrifuge
g-force training programme (the g-tolerance envelope plus an exposure-capped
weekly regimen).

The shuttle hijack plan completes in **57.0 minutes** across
**8 phases**, feasible within the 60.0
point of no return (margin **3.0 min**), and can be crashed
to a **50.0-minute** deadline at a cost of
**20.0**. The DRAX station at 350.0 km
has an orbital period of 5483.6 s and admits up to
**450** per resupply cycle as a logistics ceiling (the
station's own crew is 6) on the configured cadence. A
Hohmann resupply transfer costs **0.0874 km/s** over
**44.9 minutes**, needing **238.2 kg** of
propellant; the final Clohessy–Wiltshire approach requires a
**1.875 m/s** impulse. The **6.0 g**
training profile is **not certified**: its 12.0 s
plateau overruns the **7.26 s** tolerance allowance by
**4.74 s**. At the weekly level the exposure caps still
admit **4** sessions of
**97.5 g·s**.

Every result is a closed-form, deterministic computation — no random draws, no
external calls, no wall clock — enforcing the suite's reproducibility contract.
Manuscript dated 2026-08-05, rendered on Python 3.15.2
(Darwin).
