"""Trial lists (no PsychoPy).

A trial is a dict. "position" is the target position (1-16), or None for a target-absent trial.
"""
import random

import config


def calibration_trials():
    """Every position CAL_TRIALS_PER_POSITION times plus CAL_ABSENT_TRIALS target-absent
    trials, in random order (as in 2022)."""
    # e.g. [{"position": 1}, {"position": 1}, ..., {"position": 16}] (5 of each)
    trial_list = [{"position": p}
                  for p in range(1, config.N_POSITIONS + 1)
                  for _ in range(config.CAL_TRIALS_PER_POSITION)]
    # plus the target-absent trials
    trial_list += [{"position": None} for _ in range(config.CAL_ABSENT_TRIALS)]
    random.shuffle(trial_list)     # shuffles the list in place
    return trial_list
