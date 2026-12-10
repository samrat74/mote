#!/usr/bin/env python3
"""Mote power model (P0 rebuild, 10 Dec 2026). All values est.

The old bmodel.py was lost with the old cloud workspace. This rebuild uses the
mode currents in the processor report and back-fits the bus figure so that it
gives the Rev D results (school day 294-415 mAh, trip week 742-1,091 mAh).
P1/P3/P6: replace the currents with data-sheet or DevKitC values when known.
"""
from dataclasses import dataclass

CELL_MAH = 1200
USABLE = 0.85  # fraction of the cell that the gauge lets us use (est)

@dataclass
class Case:
    name: str
    bus_ma: tuple        # card music + flashcards on screen (panel ~30 % lit), low/high
    flash_ma: tuple      # flashcards only, screen on
    standby_ma: float    # screen off, touch scan on
    music_off_ma: tuple  # card music, screen off (trip)
    trip_screen_ma: tuple  # 10 min a day screen use on the trip

REV_D = Case("S3 as planned (Rev D)", (74.4, 122.8), (93, 93), 1.2, (30, 45), (93, 125))
TUNED = Case("S3, tuned firmware", (74.0, 112.0), (50, 60), 1.2, (30, 45), (55, 70))

def school_day(c: Case, i: int) -> float:
    return 2.5 * c.bus_ma[i] + 1.0 * c.flash_ma[i] + 12.5 * c.standby_ma

def trip_week(c: Case, i: int) -> float:
    return 7 * (3.0 * c.music_off_ma[i] + (10 / 60) * c.trip_screen_ma[i])

def left_pct(used: float, cell: float = CELL_MAH) -> float:
    """Percent left of the USABLE capacity (this is how Rev D quotes it)."""
    usable = cell * USABLE
    return 100 * (usable - used) / usable

def standby_days(c: Case, cell: float = CELL_MAH) -> float:
    return cell * USABLE / c.standby_ma / 24

if __name__ == "__main__":
    print(f"Cell {CELL_MAH} mAh, usable {CELL_MAH*USABLE:.0f} mAh (est)\n")
    print(f"{'Case':28} {'School day mAh':>16} {'Left 23:00':>12} {'Trip week mAh':>15} {'Standby d':>10}")
    for c in (REV_D, TUNED):
        d = [school_day(c, i) for i in (0, 1)]
        t = [trip_week(c, i) for i in (0, 1)]
        print(f"{c.name:28} {d[0]:7.0f}-{d[1]:<7.0f} {left_pct(d[1]):5.0f}-{left_pct(d[0]):<5.0f}%"
              f" {t[0]:7.0f}-{t[1]:<7.0f} {standby_days(c):9.1f}")
    print("\nChecks against requirements.md:")
    for c in (REV_D, TUNED):
        worst = left_pct(school_day(c, 1))
        print(f"  {c.name}: R1.1 >=20 % left -> {worst:.0f} % {'PASS' if worst >= 20 else 'FAIL'}; "
              f"R1.2 trip <= 2 x usable -> {trip_week(c,1):.0f} vs {2*CELL_MAH*USABLE:.0f} "
              f"{'PASS' if trip_week(c,1) <= 2*CELL_MAH*USABLE else 'FAIL'}; "
              f"R1.3 standby >= 12 d -> {standby_days(c):.0f} d {'PASS' if standby_days(c) >= 12 else 'FAIL'}")
