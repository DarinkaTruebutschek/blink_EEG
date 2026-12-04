"""Try out the main-task trial (steps 1-3 of the main task).

Shows four example trials, each announced on screen (SPACE to start it, Escape quits):
a weak and a strong mask with T1 and T2 shown, then T2 omitted and T1 omitted. After each
trial, click where T1 was ("1?") and then where T2 was ("2?"), then rate how well you saw each
("Seen 1?", "Seen 2?", keys 1-4). The answers are printed after each trial, the measured
duration of every part of each trial at the end.

Run it from the task/ folder:  python try_main_trial.py
"""
from psychopy import core

import main_trial
import responses
import screens
import stimuli
import timing

# (description, T1, T2, mask contrast); positions use the 2022 numbering (1-16
# counterclockwise from 6 o'clock); (1, 4) is a pair of Lydia's set B (converted to this numbering)
EXAMPLES = [("weak mask: T1 at 1, T2 at 4", 1, 4, 0.05),
            ("strong mask: T1 at 1, T2 at 4", 1, 4, 0.9),
            ("weak mask: T1 at 1, T2 omitted", 1, None, 0.05),
            ("weak mask: T1 omitted, T2 at 4", None, 4, 0.05)]

win = stimuli.open_window()
refresh_hz = timing.measure_refresh(win)
frames = timing.main_frame_counts(refresh_hz)
stim = stimuli.make_stimuli(win)
mouse = responses.make_mouse(win)
print(f"Refresh rate: {refresh_hz:.2f} Hz")
print(f"Frames: {frames}", flush=True)

results = []
for number, (label, t1, t2, contrast) in enumerate(EXAMPLES, start=1):
    screens.show_pages(win, [f"Example {number} of {len(EXAMPLES)}\n\n{label}\n\nPress SPACE to start."])
    onsets = main_trial.run_main_trial(win, stim, frames, t1, t2, contrast)
    answer1 = responses.localize(win, stim, mouse, "1?", onsets["t1"])
    answer2 = responses.localize(win, stim, mouse, "2?", onsets["t2"])
    rating1 = responses.rate(win, stim, "Seen 1?", onsets["t1"])
    rating2 = responses.rate(win, stim, "Seen 2?", onsets["t2"])
    results.append((label, main_trial.measured_durations(onsets)))
    for name, shown, a in (("T1", t1, answer1), ("T2", t2, answer2)):
        rt = "no answer" if a["rt"] is None else f"{a['rt']:.2f} s after {name} onset"
        print(f"Example {number} {name}: shown {shown}, answered {a['position']} ({rt}), "
              f"cursor started at ({a['start'][0]:.2f}, {a['start'][1]:.2f}) deg", flush=True)
    for name, r in (("T1", rating1), ("T2", rating2)):
        print(f"Example {number} {name}: rated {r['rating']} ({r['rt']:.2f} s after {name} onset)", flush=True)

win.close()

# measured durations (ms), one row per example trial
parts = ["fixation", "t1", "isi1", "mask1", "blank", "t2", "isi2", "mask2", "delay", "t1_to_t2"]
print("\nMeasured durations (ms):")
print(f"{'':32s}" + "".join(f"{p:>9s}" for p in parts))
for label, durations in results:
    print(f"{label:32s}" + "".join(f"{durations[p] * 1000:9.1f}" for p in parts))
planned = [frames[k] for k in ["fixation", "target", "isi", "mask", "blank", "target", "isi", "mask", "delay"]]
planned.append(frames["target"] + frames["isi"] + frames["mask"] + frames["blank"])   # T1 -> T2
print(f"{'planned':32s}" + "".join(f"{n / refresh_hz * 1000:9.1f}" for n in planned))
core.quit()
