"""The main task (first part: the learning phase).

Neutral names on purpose: the script, the dialog title ("BlinkEEG main") and the file names
(task-main) do not say "learning" or "sequence", as the participant may see them.

Run it from the task/ folder:  python main_task.py

So far (main task steps 5-6): start dialog -> the participant's trial list is made, checked
and saved (or, if the task is restarted, the saved one is loaded and checked again; see
sequence_files.py); the check results and a figure of them are saved next to the list
(sourcedata/setup/sub-*/ses-*/..._check.txt and _check.png, sequence_plots.py), and the terminal
only prints "Set-up: all checks passed." (or where the details of a failure are) -> window and
refresh rate -> "Please wait for the experimenter." with a small status line at the bottom
("set-up OK - C to continue" or "set-up error").
Step 7: the trials of the list, miniblock by miniblock, with a break screen between miniblocks
("Short break. k of 16 parts done."), each trial saved in BIDS format right after it
(sub-*/ses-*/beh/sub-*_ses-*_task-main_run-*_beh.tsv/.json). Each trial: main_trial (fixation ->
T1 -> mask -> blank -> T2 -> mask -> delay) -> "1?", "2?" (click) -> "Seen 1?", "Seen 2?" (keys
1-4) -> fixation for a random ITI. Escape quits (the trials before are saved).
Not yet: instructions, practice, EEG triggers, the mask contrasts from the calibration
(MAIN_CONTRASTS in config.py are temporary fixed values), resuming after a crash.
"""
import random

from psychopy import core

import bids
import config
import dialog
import main_trial
import responses
import saving
import screens
import sequence_files
import sequence_plots
import stimuli
import texts
import timing
import triggers

TASK = "main"

# ================================================================== saving

# Columns of the _beh.tsv file (one row per trial) and their descriptions for the _beh.json
# sidecar. The file is for the analysis, not for the participant, so it may name everything.
COLUMNS = {
    "miniblock": {"Description": "Miniblock number (1-16)"},
    "trial": {"Description": "Trial number within the miniblock (1-17)"},
    "condition": {"Description": "Visibility condition of the miniblock",
                  "Levels": {"conscious": "weak mask", "nonconscious": "strong mask"}},
    "pair": {"Description": "Pair 1-4 of the condition (T1 -> T2, see Pairs)"},
    "kind": {"Description": "Trial kind", "Levels": {"pair": "both targets shown",
                                                      "t1_omitted": "T1 left out",
                                                      "t2_omitted": "T2 left out"}},
    "t1": {"Description": "Position of T1 (1-16, 2022 numbering); n/a = omitted"},
    "t2": {"Description": "Position of T2; n/a = omitted"},
    "expected_t1": {"Description": "T1 position of the pair"},
    "expected_t2": {"Description": "T2 position of the pair"},
    "mask_contrast": {"Description": "Mask contrast of both masks (0 = invisible, 1 = strongest)"},
    "loc1": {"Description": "Answer to '1?': clicked position (1-16); n/a = no click in time"},
    "loc1_rt": {"Description": "Click time from T1 onset (omitted: from when T1 would have "
                               "appeared)", "Units": "s"},
    "loc1_start_x": {"Description": "Cursor start position for '1?', x", "Units": "deg"},
    "loc1_start_y": {"Description": "Cursor start position for '1?', y", "Units": "deg"},
    "loc1_click_x": {"Description": "Cursor position at the click for '1?', x", "Units": "deg"},
    "loc1_click_y": {"Description": "Cursor position at the click for '1?', y", "Units": "deg"},
    "loc2": {"Description": "Answer to '2?': clicked position (1-16); n/a = no click in time"},
    "loc2_rt": {"Description": "Click time from T2 onset", "Units": "s"},
    "loc2_start_x": {"Description": "Cursor start position for '2?', x", "Units": "deg"},
    "loc2_start_y": {"Description": "Cursor start position for '2?', y", "Units": "deg"},
    "loc2_click_x": {"Description": "Cursor position at the click for '2?', x", "Units": "deg"},
    "loc2_click_y": {"Description": "Cursor position at the click for '2?', y", "Units": "deg"},
    "vis1": {"Description": "Answer to 'Seen 1?' (1 = not seen, 2-4 = seen)"},
    "vis1_rt": {"Description": "Key press time from T1 onset", "Units": "s"},
    "vis2": {"Description": "Answer to 'Seen 2?' (1 = not seen, 2-4 = seen)"},
    "vis2_rt": {"Description": "Key press time from T2 onset", "Units": "s"},
    "t1_onset": {"Description": "T1 onset (flip) from the run start (first flip of the first "
                                "trial)", "Units": "s"},
    "t1_duration": {"Description": "Measured T1 duration (flip to flip)", "Units": "s"},
    "mask1_duration": {"Description": "Measured duration of mask 1", "Units": "s"},
    "t2_duration": {"Description": "Measured T2 duration", "Units": "s"},
    "mask2_duration": {"Description": "Measured duration of mask 2", "Units": "s"},
    "soa": {"Description": "Measured T1 onset to T2 onset", "Units": "s"},
    "frame_drop": {"Description": "A target, ISI or mask lasted more than half a frame longer "
                                  "than planned", "Levels": {"0": "as planned", "1": "frame skipped"}},
    "iti": {"Description": "Fixation after the answers, before the next trial", "Units": "s"},
}


def r5(value):
    """Round to 0.01 ms (None stays None)."""
    return None if value is None else round(value, 5)


def tsv_row(t):
    """A trial (as filled in by run_trials) as a row of the _beh.tsv file."""
    row = {k: t[k] for k in ("miniblock", "trial", "condition", "pair", "kind", "t1", "t2",
                             "expected_t1", "expected_t2")}
    row["mask_contrast"] = t["contrast"]
    for n, answer in ((1, t["loc1"]), (2, t["loc2"])):
        row[f"loc{n}"] = answer["position"]
        row[f"loc{n}_rt"] = r5(answer["rt"])
        row[f"loc{n}_start_x"], row[f"loc{n}_start_y"] = (round(v, 3) for v in answer["start"])
        click = answer["click"] or (None, None)
        row[f"loc{n}_click_x"], row[f"loc{n}_click_y"] = (None if v is None else round(v, 3) for v in click)
    for n, rating in ((1, t["vis1"]), (2, t["vis2"])):
        row[f"vis{n}"] = rating["rating"]
        row[f"vis{n}_rt"] = r5(rating["rt"])
    d = t["durations"]
    row.update(t1_onset=r5(t["t1_onset"]), t1_duration=r5(d["t1"]), mask1_duration=r5(d["mask1"]),
               t2_duration=r5(d["t2"]), mask2_duration=r5(d["mask2"]), soa=r5(d["t1_to_t2"]),
               frame_drop=t["frame_drop"], iti=r5(t["iti"]))
    return row


# ================================================================== the trials

def run_trials(win, stim, mouse, frames, refresh_hz, trial_list, save):
    """All trials of the list, with a break before every miniblock but the first. save(done)
    is called after every trial with the trials done so far."""
    n_miniblocks = max(t["miniblock"] for t in trial_list)
    done = []
    run_start = None
    for trial in trial_list:
        if trial["trial"] == 1:                      # a new miniblock
            if trial["miniblock"] == 1:
                screens.show_pages(win, [texts.MAIN_START])
            else:
                screens.show_pages(win, [texts.MAIN_BREAK.format(done=trial["miniblock"] - 1,
                                                                 total=n_miniblocks)])
            screens.countdown(win)
        contrast = config.MAIN_CONTRASTS[trial["condition"]]

        # the trial, then the answers (all times from the onset of the target asked about)
        onsets = main_trial.run_main_trial(win, stim, frames, trial["t1"], trial["t2"], contrast)
        loc1 = responses.localize(win, stim, mouse, "1?", onsets["t1"])
        loc2 = responses.localize(win, stim, mouse, "2?", onsets["t2"])
        vis1 = responses.rate(win, stim, "Seen 1?", onsets["t1"])
        vis2 = responses.rate(win, stim, "Seen 2?", onsets["t2"])

        # fixation before the next trial, random duration
        iti_frames = random.choice(frames["iti"])
        timing.show_frames(win, iti_frames, lambda: stimuli.draw_fixation(stim))

        if run_start is None:
            run_start = onsets["fixation"]
        durations = main_trial.measured_durations(onsets)
        trial.update(contrast=contrast, loc1=loc1, loc2=loc2, vis1=vis1, vis2=vis2,
                     t1_onset=onsets["t1"] - run_start, durations=durations,
                     frame_drop=main_trial.frame_drop(durations, frames, refresh_hz),
                     iti=iti_frames / refresh_hz)
        done.append(trial)
        save(done)                                   # a crash or Escape loses at most this trial
    return done


# ================================================================== main


def main():
    # --- who: start dialog, and the participant in participants.tsv
    info = dialog.ask_info(TASK)
    participant, session_label = info["participant"], info["session"]
    bids.prepare_dataset()
    message = bids.add_participant(participant, info["age"], info["sex"], info["handedness"])
    if message:
        print("NOTE: " + message)

    # --- the trial list: made, checked and saved now (or the saved one, checked again). The
    # details and a figure of the checks go to files next to the list (sequence_files.py); the
    # terminal only says whether the checks passed, as the participant might see it.
    sequence = sequence_files.prepare(participant, session_label)
    report_path, figure_path = sequence_files.check_files(participant, session_label)
    if sequence["ok"]:
        try:
            sequence_plots.save(sequence["trials"], sequence["info"], figure_path)
        except Exception as error:               # the list is saved and checked anyway
            sequence_files.write_report(participant, session_label,
                                        [f"figure could not be made: {error!r}"])
        print("Set-up: all checks passed.", flush=True)
    else:
        print(f"Set-up: check FAILED. Details: {report_path}", flush=True)

    # --- hardware: trigger port, window, refresh rate -> durations in frames
    port = triggers.open_port()
    win = stimuli.open_window()
    refresh_hz = timing.measure_refresh(win)
    frames = timing.main_frame_counts(refresh_hz)
    print(f"Refresh rate: {refresh_hz:.2f} Hz")
    print(f"Frames: {frames}")

    # --- the experimenter continues (C) only if the sequence passed the checks
    screens.setup_check(win, sequence["ok"])
    trial_list = sequence["trials"]

    # --- file names: the next free run number, e.g. .../beh/sub-033_ses-01_task-main_run-1
    run = bids.next_run(participant, session_label, TASK)
    stem = bids.run_stem(participant, session_label, TASK, run)
    tsv_path, json_path = stem.parent / (stem.name + "_beh.tsv"), stem.parent / (stem.name + "_beh.json")
    started = saving.now()
    sidecar = {"TaskName": TASK, **COLUMNS,
               "Experimenter": info["experimenter"], "Complete": False, "TrialsDone": 0,
               "RefreshRate": refresh_hz, "FrameCounts": frames, "MaskEndGrey": config.MASK_END_GREY,
               "Group": sequence["info"]["group"], "Seed": sequence["info"]["seed"],
               "Pairs": sequence["info"]["pairs"], "FirstCondition": sequence["info"]["first_condition"],
               "MaskContrasts": config.MAIN_CONTRASTS, "Settings": saving.settings()}

    def save(done):
        bids.write_tsv(tsv_path, [tsv_row(t) for t in done], list(COLUMNS))
        sidecar["TrialsDone"] = len(done)
        saving.save_json(json_path, sidecar)

    # --- the trials
    stim = stimuli.make_stimuli(win)
    mouse = responses.make_mouse(win)
    save([])                        # empty files first, so the run is listed even if it stops early
    bids.add_scan(participant, session_label, tsv_path, started.isoformat(timespec="seconds"))
    done = run_trials(win, stim, mouse, frames, refresh_hz, trial_list, save)

    sidecar["Complete"] = True
    save(done)
    screens.show_pages(win, [texts.MAIN_END])
    dropped = sum(t["frame_drop"] for t in done)
    print(f"Done: {len(done)} trials saved ({tsv_path.name}); skipped frames in {dropped} trials.")
    port.close()
    win.close()
    core.quit()


# runs main() when the file is started (python main_task.py), not when it is imported
if __name__ == "__main__":
    main()
