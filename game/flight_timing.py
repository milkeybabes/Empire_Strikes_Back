"""Observed phase-specific flight-command cadence (seconds), not CPU timing.
Source: consecutive changes of $5098/$509A, grouped by $4848.
Use a phase-specific nominal interval instead of one fitted global speed.
"""
PROBE_INTRO=.048761
PROBE_ACTIVE=.085329
PROBE_FULL=.130028
WALKER_ACTIVE=.097534
HIDEOUT=.073188

def period(phase,t,full=False,practice=False):
    if practice:return .14  # preserve the explicit single-object practice setup
    if phase=="probes":
        return PROBE_FULL if full else PROBE_INTRO if t<40*PROBE_INTRO else PROBE_ACTIVE
    if phase=="walkers":return WALKER_ACTIVE
    return HIDEOUT
