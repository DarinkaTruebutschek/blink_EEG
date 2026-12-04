"""The calibration staircase (no PsychoPy).

A 1-up/1-down staircase on the mask contrast, as in the 2022 calibration: seen -> contrast +
step (stronger mask), not seen -> contrast - step. It settles where the target is seen on about
half of the trials. The step is large until the staircase has had CAL_STEP_CHANGE_REVERSALS
reversals, then small. The contrast stays between 0 and 1.
"""
import config


class Staircase:
    def __init__(self, start_contrast):
        self.next_contrast = start_contrast   # contrast for the next trial of this staircase
        self.contrasts = []                   # contrast of each trial
        self.responses = []                   # True = seen, False = not seen
        self.reversals = []                   # indices (into contrasts) of the reversal trials

    def step(self):
        """Step size for the next trial."""
        if len(self.reversals) >= config.CAL_STEP_CHANGE_REVERSALS:
            return config.CAL_SMALL_STEP
        return config.CAL_BIG_STEP

    def update(self, seen):
        """Record the response to a trial at next_contrast and set the next contrast."""
        contrast = self.next_contrast
        step = self.step()                    # chosen before this trial's reversal (2022 code)
        self.contrasts.append(contrast)
        self.responses.append(seen)

        # a reversal: the answer differs from the previous one of this staircase (seen ->
        # not seen or the other way round), or (2022 code) the trial was at 0 or 1
        if len(self.responses) > 1:
            changed = seen != self.responses[-2]
            at_bound = config.CAL_BOUND_IS_REVERSAL and contrast in (0, 1)
            if changed or at_bound:
                self.reversals.append(len(self.contrasts) - 1)

        # seen -> stronger mask (harder) next time; not seen -> weaker mask (easier)
        new = contrast + step if seen else contrast - step
        # round, so that e.g. 0.05 - 0.05 is exactly 0 (in 2022 it was sometimes 1.4e-17)
        self.next_contrast = round(min(1.0, max(0.0, new)), 6)

    def threshold(self):
        """Mean contrast at the last CAL_REVERSALS_USED reversals (all reversals if there are
        fewer; None if there are none)."""
        # the last few reversals; the early ones reflect the start value, not the threshold
        used = self.reversals[-config.CAL_REVERSALS_USED:]
        if not used:
            return None
        return sum(self.contrasts[i] for i in used) / len(used)

    def enough_reversals(self):
        """True if the threshold is based on CAL_REVERSALS_USED reversals (not fewer)."""
        return len(self.reversals) >= config.CAL_REVERSALS_USED

    def as_dict(self):
        """Everything about this staircase, for saving."""
        return {"contrasts": self.contrasts, "responses": self.responses,
                "reversals": self.reversals, "next_contrast": self.next_contrast,
                "threshold": self.threshold(), "enough_reversals": self.enough_reversals()}
