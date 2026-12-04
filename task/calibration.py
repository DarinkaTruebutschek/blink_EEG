"""Calibration task for BlinkEEG.

Start dialog -> instructions (texts.py) -> countdown -> 100 trials with the double staircase on
the mask contrast, saved in BIDS format (see bids.py) after every trial -> quick-look plots
(plots.py).

Each trial: fixation -> target -> ISI -> mask -> "Seen?" rating (keys 1-4) -> fixation before
the next trial. Escape quits (the data up to the previous trial are saved).

Run it from the task/ folder:  python calibration.py
"""
import random

from psychopy import core, event

# our own modules (all in this folder)
import bids          # file names and folders (BIDS)
import config        # all settings
import dialog        # start dialog
import plots         # quick-look plots after the run
import saving        # writing files
import screens       # instruction pages and countdown
import staircase     # the staircase that adjusts the mask contrast
import stimuli       # window, fixation cross, target, mask, photodiode square
import texts         # instruction texts
import timing        # refresh rate, seconds -> frames, frame check
import trials        # trial list
import triggers      # EEG triggers


# ================================================================== one trial

def show_frames(win, n_frames, draw):
    """Show the screen drawn by draw() for n_frames frames. Returns the time of the first flip
    (when this screen appeared)."""
    # PsychoPy draws into a hidden buffer; win.flip() shows it at the next screen refresh and
    # returns the time of that refresh. Everything has to be drawn again for every frame.
    times = []
    for _ in range(n_frames):
        draw()
        times.append(win.flip())
    return times[0]


def run_trial(win, stim, frames, position, contrast, port):
    """One calibration trial. position: 1-16, or None for a target-absent trial.
    contrast: mask contrast (0-1). port: trigger port (triggers.py); the target position is sent
    as trigger code at target onset. Returns the rating (1-4) and the reaction time (s), measured
    from target onset (in a target-absent trial: from when the target would have appeared), and
    the measured onset times of target, ISI, mask and question (s, from the flips)."""
    stimuli.set_mask_contrast(stim, contrast)

    # The three screens of a trial, as small functions that draw them. show_frames() calls
    # them once per frame.
    def fixation():
        stimuli.draw_fixation(stim)

    def target():
        stimuli.draw_fixation(stim)
        if position is not None:             # target-absent trial: no target, same timing
            stimuli.draw_target(stim, position)
        stimuli.draw_photodiode(stim)        # in every trial, also target-absent ones

    def mask():
        stimuli.draw_fixation(stim)
        stimuli.draw_mask(stim)

    # 1. fixation cross alone
    show_frames(win, frames["fixation"], fixation)

    # 2. target. win.callOnFlip(f) runs f right after the next flip, i.e. exactly when the
    # target's first frame appears: start the reaction time clock and send the trigger then.
    clock = core.Clock()
    code = triggers.target_code(position)
    win.callOnFlip(clock.reset)
    if code is not None:
        win.callOnFlip(port.set, code)
    onsets = {"target": show_frames(win, frames["target"], target)}

    # 3. ISI (fixation only); the trigger goes back to 0 with its first frame
    if code is not None:
        win.callOnFlip(port.reset)
    onsets["isi"] = show_frames(win, frames["isi"], fixation)

    # 4. mask
    onsets["mask"] = show_frames(win, frames["mask"], mask)

    # 5. rating: "Seen?" above the fixation cross, until a key is pressed
    stimuli.draw_fixation(stim)
    stim["question"].draw()
    onsets["question"] = win.flip()
    event.clearEvents()                      # ignore keys pressed before the question
    # waitKeys returns a list of (key, time); timeStamped=clock gives the time on our clock,
    # which started at target onset
    key, rt = event.waitKeys(keyList=config.RATING_KEYS + [config.QUIT_KEY], timeStamped=clock)[0]
    if key == config.QUIT_KEY:
        win.close()
        core.quit()
    core.wait(config.RESPONSE_PAUSE)         # the question stays on briefly after the key press

    # 6. fixation before the next trial, with a random duration (so the next target onset
    # cannot be predicted)
    show_frames(win, random.choice(frames["iti"]), fixation)
    return int(key), rt, onsets


# ================================================================== saving

TASK = "calibration"            # BIDS task label (part of the file names)

# Columns of the _beh.tsv file (one row per trial), in this order, and their descriptions for
# the _beh.json sidecar (BIDS: every column must be described there).
COLUMNS = {
    "trial": {"Description": "Trial number"},
    "target_position": {"Description": "Target position, 1-16 counterclockwise from 6 o'clock "
                                       "(2022 numbering); n/a = target-absent trial"},
    "staircase": {"Description": "Staircase whose mask contrast was used (target-absent trials "
                                 "use it without updating it)",
                  "Levels": {"a": "starts at a strong mask", "b": "starts at a weak mask"}},
    "mask_contrast": {"Description": "Mask contrast: 0 = mask invisible (background), "
                                     "1 = strongest mask (see MaskEndGrey)"},
    "rating": {"Description": "Answer to 'Seen?'",
               "Levels": {"1": "not seen", "2": "seen (2)", "3": "seen (3)", "4": "seen (4)"}},
    "seen": {"Description": "Rating 2-4", "Levels": {"0": "not seen", "1": "seen"}},
    "response_time": {"Description": "Time of the rating key press from target onset "
                                     "(target-absent: from when it would have appeared)",
                      "Units": "s"},
    "trigger": {"Description": "EEG trigger code sent at target onset: the target position "
                               "(1-16), or TRIGGER_ABSENT for target-absent trials; n/a = none "
                               "(see Settings: TRIGGER_PORT)"},
    "target_duration": {"Description": "Measured duration of the target (flip to flip)", "Units": "s"},
    "isi_duration": {"Description": "Measured target offset to mask onset (flip to flip)", "Units": "s"},
    "mask_duration": {"Description": "Measured duration of the mask (flip to flip)", "Units": "s"},
    "frame_drop": {"Description": "Target, ISI or mask lasted more than half a frame longer than "
                                  "planned (a frame was skipped)",
                   "Levels": {"0": "timing as planned", "1": "frame skipped"}},
}


def tsv_row(trial):
    """A trial as a row of the _beh.tsv file."""
    # trial is the dict filled in by run_calibration(); the keys here are the COLUMNS names.
    # Durations are rounded to 0.01 ms; None and True/False are written as n/a and 1/0
    # (bids.tsv_value).
    return {"trial": trial["number"], "target_position": trial["position"],
            "staircase": trial["staircase"], "mask_contrast": trial["contrast"],
            "rating": trial["rating"], "seen": trial["seen"], "response_time": trial["rt"],
            "trigger": trial["trigger"],
            "target_duration": round(trial["durations"]["target"], 5),
            "isi_duration": round(trial["durations"]["isi"], 5),
            "mask_duration": round(trial["durations"]["mask"], 5),
            "frame_drop": trial["frame_drop"]}


# ================================================================== all trials

def run_calibration(win, stim, frames, refresh_hz, save, port):
    """Run all calibration trials with the double staircase. Each trial uses the contrast of a
    staircase chosen at random; only target-present trials update it (as in 2022).
    save(trials_done, stairs) is called after every trial.
    Returns the trial list with the results filled in, and the staircases."""
    # two staircases, e.g. {"a": starts at 0.95, "b": starts at 0.05}
    stairs = {name: staircase.Staircase(start)
              for name, start in config.CAL_START_CONTRASTS.items()}
    trial_list = trials.calibration_trials()       # shuffled; each trial is {"position": ...}

    for number, trial in enumerate(trial_list, start=1):
        # pick a staircase at random and use its current contrast
        name = random.choice(list(stairs))
        contrast = stairs[name].next_contrast
        rating, rt, onsets = run_trial(win, stim, frames, trial["position"], contrast, port)
        durations = timing.measured_durations(onsets)

        # rating 1 = not seen, 2-4 = seen. Target-absent trials do not move the staircase.
        if trial["position"] is not None:
            stairs[name].update(seen=rating > 1)

        # store the results in the trial's dict (written to the .tsv by tsv_row)
        trial.update(number=number, staircase=name, contrast=contrast, rating=rating,
                     seen=rating > 1, rt=rt, trigger=triggers.target_code(trial["position"]),
                     durations=durations,
                     frame_drop=timing.frame_drop(durations, frames, refresh_hz))

        # save after every trial, so a crash or Escape loses at most the current trial
        save(trial_list[:number], stairs)
    return trial_list, stairs


# ================================================================== results

def print_summary(trial_list):
    """Proportion of trials rated as seen (rating 2-4), for present and absent targets."""
    for label, present in (("target present", True), ("target absent", False)):
        selected = [t for t in trial_list if (t["position"] is not None) == present]
        seen = sum(t["rating"] > 1 for t in selected)
        print(f"{label}: {seen} of {len(selected)} rated as seen")
    dropped = sum(t["frame_drop"] for t in trial_list)     # True counts as 1
    print(f"trials with a skipped frame (target, ISI or mask too long): {dropped} of {len(trial_list)}")


def calibration_threshold(stairs):
    """Threshold = mean of the staircases' thresholds (as in 2022)."""
    # print each staircase, with a warning if it has too few reversals for a stable threshold
    for name, s in stairs.items():
        thr = "none" if s.threshold() is None else f"{s.threshold():.3f}"
        warning = "" if s.enough_reversals() else f"  WARNING: fewer than {config.CAL_REVERSALS_USED} reversals"
        print(f"staircase {name}: {len(s.contrasts)} trials, {len(s.reversals)} reversals, threshold {thr}{warning}")
    # mean over the staircases that have a threshold (None if neither has one)
    values = [s.threshold() for s in stairs.values() if s.threshold() is not None]
    return sum(values) / len(values) if values else None


# ================================================================== the whole task

def main():
    # --- who: start dialog, and the participant in participants.tsv
    info = dialog.ask_info(TASK)
    participant, session_label = info["participant"], info["session"]
    bids.prepare_dataset()          # creates the dataset files the first time
    message = bids.add_participant(participant, info["age"], info["sex"], info["handedness"])
    if message:
        print("NOTE: " + message)

    # --- hardware: trigger port, window, refresh rate -> durations in frames
    port = triggers.open_port()
    win = stimuli.open_window()
    refresh_hz = timing.measure_refresh(win)
    frames = timing.frame_counts(refresh_hz)
    print(f"Refresh rate: {refresh_hz:.2f} Hz")
    print(f"Frames: {frames}")

    # --- instructions and countdown; the run's files are only created after them, so
    # quitting during the instructions leaves no empty run behind
    screens.show_pages(win, texts.CALIBRATION_INSTRUCTIONS)
    screens.countdown(win)

    # --- file names: the next free run number, e.g. .../beh/sub-033_ses-01_task-calibration_run-1
    run = bids.next_run(participant, session_label, TASK)
    stem = bids.run_stem(participant, session_label, TASK, run)
    tsv_path, json_path = stem.parent / (stem.name + "_beh.tsv"), stem.parent / (stem.name + "_beh.json")
    started = saving.now()

    # the _beh.json sidecar: task name and column descriptions (BIDS), then information about
    # this run (our own keys)
    sidecar = {"TaskName": TASK, "Instructions": "\n\n---\n\n".join(texts.CALIBRATION_INSTRUCTIONS),
               **COLUMNS,
               "Experimenter": info["experimenter"], "Complete": False, "TrialsDone": 0,
               "RefreshRate": refresh_hz, "FrameCounts": frames, "MaskEndGrey": config.MASK_END_GREY,
               "Settings": saving.settings()}

    # save() rewrites both files completely; it is called after every trial (run_calibration)
    def save(trials_done, stairs):
        bids.write_tsv(tsv_path, [tsv_row(t) for t in trials_done], list(COLUMNS))
        sidecar["TrialsDone"] = len(trials_done)
        sidecar["Staircases"] = {name: s.as_dict() for name, s in stairs.items()}
        saving.save_json(json_path, sidecar)

    # --- the trials
    stim = stimuli.make_stimuli(win)
    save([], {})                    # empty files first, so the run is listed even if it stops early
    bids.add_scan(participant, session_label, tsv_path, started.isoformat(timespec="seconds"))
    trial_list, stairs = run_calibration(win, stim, frames, refresh_hz, save, port)

    # --- results: print them and mark the run as complete
    print_summary(trial_list)
    threshold = calibration_threshold(stairs)
    print("Threshold mask contrast: " + ("none (no reversals)" if threshold is None else f"{threshold:.3f}"))

    sidecar.update(Threshold=threshold, Complete=True)
    save(trial_list, stairs)
    print(f"Saved: {tsv_path} and the .json sidecar")

    port.close()
    win.close()

    # --- quick-look plots (the data are already saved, so a plotting error loses nothing)
    try:
        png = plots.save_and_show(trial_list, stairs, threshold, frames, refresh_hz, stem)
        print(f"Plots: {png}")
    except Exception as error:
        print(f"WARNING: plots could not be made ({error!r}); the data are saved.")
    core.quit()


# runs main() when the file is started (python calibration.py), not when it is imported
if __name__ == "__main__":
    main()
