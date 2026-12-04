"""One trial of the main task (step 1 of the main task: the stimulus sequence only).

fixation -> T1 -> ISI -> mask -> blank -> T2 -> ISI -> mask -> delay
The questions after the trial (where were T1 and T2, how well were they seen) come in the next
step. Either target can be left out (None): the screen sequence and its timing stay the same,
so an omitted T2 happens at exactly the time T2 would have appeared.
"""
import timing
import stimuli


def run_main_trial(win, stim, frames, t1, t2, contrast):
    """Show one T1-T2 sequence. t1, t2: positions 1-16, or None for an omitted target.
    contrast: mask contrast (0-1), the same for both masks. Returns the onset times (s, from
    the flips) of every part of the trial."""
    stimuli.set_mask_contrast(stim, contrast)

    # the screens of a trial, as small functions that draw them (timing.show_frames() calls
    # them once per frame)
    def fixation():
        stimuli.draw_fixation(stim)

    def target(position):
        def draw():
            stimuli.draw_fixation(stim)
            if position is not None:           # omitted target: nothing, same timing
                stimuli.draw_target(stim, position)
            stimuli.draw_photodiode(stim)      # whether or not the target is shown
        return draw

    def mask():
        stimuli.draw_fixation(stim)
        stimuli.draw_mask(stim)

    onsets = {}
    onsets["fixation"] = timing.show_frames(win, frames["fixation"], fixation)

    # T1 and its mask
    onsets["t1"] = timing.show_frames(win, frames["target"], target(t1))
    onsets["isi1"] = timing.show_frames(win, frames["isi"], fixation)
    onsets["mask1"] = timing.show_frames(win, frames["mask"], mask)

    # blank (fixation only), then T2 and its mask
    onsets["blank"] = timing.show_frames(win, frames["blank"], fixation)
    onsets["t2"] = timing.show_frames(win, frames["target"], target(t2))
    onsets["isi2"] = timing.show_frames(win, frames["isi"], fixation)
    onsets["mask2"] = timing.show_frames(win, frames["mask"], mask)

    # delay before the questions; the flip after it marks its end
    onsets["delay"] = timing.show_frames(win, frames["delay"], fixation)
    fixation()
    onsets["end"] = win.flip()
    return onsets


def measured_durations(onsets):
    """Duration of each part of the trial (s), from one onset to the next."""
    parts = ["fixation", "t1", "isi1", "mask1", "blank", "t2", "isi2", "mask2", "delay", "end"]
    durations = {a: onsets[b] - onsets[a] for a, b in zip(parts, parts[1:])}
    durations["t1_to_t2"] = onsets["t2"] - onsets["t1"]     # stimulus onset asynchrony
    return durations


def frame_drop(durations, frames, refresh_hz):
    """True if a target, ISI or mask of the trial lasted more than half a frame longer than
    planned (a frame was skipped; as timing.frame_drop for the calibration)."""
    frame = 1 / refresh_hz
    planned = {"t1": "target", "isi1": "isi", "mask1": "mask",
               "t2": "target", "isi2": "isi", "mask2": "mask"}
    return any(durations[part] > (frames[k] + 0.5) * frame for part, k in planned.items())
