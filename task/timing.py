"""Screen refresh rate and durations in frames.

Everything on screen lasts a whole number of frames. The durations in config.py are in
seconds; they are turned into frames with the refresh rate measured at the start.
Most durations are the same at every refresh rate. Target, ISI and mask are set per refresh
rate in config.py (e.g. the target is 16.7 ms at 60 and 120 Hz but 20 ms at 100 Hz), and the
task only runs at the rates listed there. If a duration cannot be shown at the measured rate,
the task stops instead of silently changing the timing.
"""
import config


def measure_refresh(win):
    """Measure the refresh rate of the window (Hz)."""
    # PsychoPy flips the window repeatedly (after 20 warm-up frames) until 20 frame intervals
    # in a row have a standard deviation below 1 ms (trying at most 200 frames), and returns
    # the rate from them; None if that never happens
    rate = win.getActualFrameRate(nIdentical=20, nMaxFrames=200, nWarmUpFrames=20, threshold=1)
    if rate is None:
        raise RuntimeError("Could not measure a stable refresh rate.")
    return rate


def to_frames(seconds, refresh_hz, exact=True):
    """Number of frames for a duration in seconds. exact=False: just the nearest whole number
    of frames, without the tolerance check (for the random ITIs, where a few ms do not matter)."""
    # e.g. 0.0167 s at 120 Hz -> 2 frames; at 60 Hz -> 1 frame
    n = round(seconds * refresh_hz)
    # stop if that whole number of frames is more than TIMING_TOLERANCE (1%) away from the
    # wanted duration, e.g. 16.7 ms at 100 Hz (2 frames = 20 ms)
    if n < 1 or (exact and abs(n / refresh_hz - seconds) > config.TIMING_TOLERANCE * seconds):
        raise RuntimeError(f"{seconds * 1000:.1f} ms cannot be shown at {refresh_hz:.1f} Hz "
                           f"(nearest: {n} frames = {n / refresh_hz * 1000:.1f} ms).")
    return n


def measured_durations(onsets):
    """Durations of target, ISI and mask (s) from the onset times of target, ISI, mask and
    question (as measured at the flips)."""
    # each part lasts from its own first flip to the first flip of the next part
    return {"target": onsets["isi"] - onsets["target"],
            "isi": onsets["mask"] - onsets["isi"],
            "mask": onsets["question"] - onsets["mask"]}


def frame_drop(durations, frames, refresh_hz):
    """True if target, ISI or mask lasted more than half a frame longer than planned (i.e. a
    frame was skipped and the screen stayed on for an extra frame)."""
    frame = 1 / refresh_hz                     # duration of one frame (s), e.g. 8.3 ms at 120 Hz
    # planned: frames[k] frames. One skipped frame adds a whole frame, so "more than half a
    # frame too long" catches it without flagging the normal sub-millisecond jitter.
    return any(durations[k] > (frames[k] + 0.5) * frame for k in ("target", "isi", "mask"))


def nominal_rate(refresh_hz):
    """The refresh rate in config.TARGET_DURATIONS that the measured rate belongs to, e.g.
    119.97 Hz -> 120. Stops if the measured rate is not close to any of them."""
    nearest = min(config.TARGET_DURATIONS, key=lambda rate: abs(rate - refresh_hz))
    if abs(nearest - refresh_hz) > config.REFRESH_MATCH_HZ:
        raise RuntimeError(f"Measured refresh rate {refresh_hz:.1f} Hz; the task is set up for "
                           f"{sorted(config.TARGET_DURATIONS)} Hz (see TARGET_DURATIONS in config.py).")
    return nearest


def frame_counts(refresh_hz):
    """All durations of a calibration trial in frames."""
    rate = nominal_rate(refresh_hz)
    # "iti" is a list: one frame count per possible ITI duration (one is picked per trial)
    return {"fixation": to_frames(config.FIXATION_DURATION, refresh_hz),
            "target": to_frames(config.TARGET_DURATIONS[rate], refresh_hz),
            "isi": to_frames(config.ISI_DURATIONS[rate], refresh_hz),
            "mask": to_frames(config.MASK_DURATIONS[rate], refresh_hz),
            "iti": [to_frames(s, refresh_hz, exact=False) for s in config.ITI_DURATIONS]}
