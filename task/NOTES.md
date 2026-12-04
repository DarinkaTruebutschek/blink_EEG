# BlinkEEG task: working notes

Handoff notes for continuing the rewrite of the task (written December 3, 2026).
Read this before changing anything in `task/`.

## How we work

- Build the code **step by step, like a person writing it**: one small, runnable step at a
  time. The user runs each step and looks at it before we go on. Never write a whole
  component at once.
- Keep it **modular from the start**: separate files (config, geometry, stimuli, ...), but each
  file only contains what the current step needs.
- American English. Scientific claims must be based on evidence (data, code, manuscript).
- Participant data never go into this repository.

## Repository layout (`blink_EEG`, clone of github.com/lydiastridia/blink_EEG)

| Folder | What it is |
|---|---|
| `Calibration/`, `LearningPhase/`, `TestPhase/` | Lydia's MATLAB rewrite (reference only) |
| `eegpy/` | Lydia's PsychoPy version (reference only; see "Known issues in eegpy") |
| `experiment/` | Earlier draft (Dec 2): PsychoPy-free modules with pytest tests, including a replay of the 2022 data. Useful to borrow from (trial lists, staircase, mask rule); may be deleted later |
| `task/` | **The current build.** |

Nothing in `experiment/` or `task/` is committed yet.

## Current state of `task/`

Step 1 (done): draw the display. Step 2 (done, ran on the user's Mac, Dec 3, 2026): one
calibration trial with real timing. Step 3 (done): trial list and trial loop. Step 4 (written
Dec 3, 2026): the double staircase (user chose it over QUEST). Step 5 (written Dec 3, 2026,
waiting for the user to run steps 4-5): start dialog and saving in BIDS format.
- `config.py`: screen, monitor (cm), stimulus sizes (degrees), colours (`COLOUR_SETUP`
  "black" or "grey", each a set of grey levels 0-255), durations
  (seconds), calibration trial numbers, keys
- `trials.py`: `calibration_trials()`: 16 positions x 5 + 20 absent, shuffled (as in 2022's
  `nonconSeq_prepTrials_cal.m`); a trial is a dict, `position` None = absent (no PsychoPy)
- `geometry.py`: `position_xy(p)`, `mask_rects(p)` (no PsychoPy)
- `stimuli.py`: `open_window()` (units "deg"), `make_fixation/target/mask/question()`,
  `make_stimuli()`, `mask_grey()`, `set_mask_contrast()`, `draw_fixation/target/mask()`
- `timing.py`: `measure_refresh(win)`, `to_frames()`, `frame_counts()` (no PsychoPy import).
  Durations are fixed in seconds; frames follow from the measured rate, so the task runs at
  60 and 120 Hz alike (user's decision, Dec 3, 2026: no fixed expected rate). It stops only if
  a duration cannot be shown at the measured rate within `TIMING_TOLERANCE` (1% of the
  duration; an absolute 2 ms failed on the user's Mac, measured 120.4 Hz, for the 667 ms ITI). The measured
  rate and the frame counts are stored in the `_beh.json` sidecar (RefreshRate, FrameCounts).
  Frame check (user, Dec 3, 2026): `measured_durations(onsets)` gives target, ISI and mask
  durations from the flip times (target flip -> ISI flip -> mask flip -> question flip);
  `frame_drop()` is True if any of them lasted more than half a frame longer than planned.
  Saved per trial (`target_duration`, `isi_duration`, `mask_duration`, `frame_drop`); flagged
  trials still update the staircase (exclude them in the analysis if needed). A frame skipped
  at target onset only delays the onset (trigger and RT clock move with it, durations
  unchanged) and is not flagged. Checked with a fake 120 Hz window: no skip 16.7/16.7/233.3 ms;
  a skip in target, ISI or mask gives 25.0/25.0/241.7 ms and is flagged.
- `staircase.py`: `Staircase(start)` with `next_contrast`, `update(seen)`, `threshold()`,
  `enough_reversals()` (no PsychoPy). Settings `CAL_*` in `config.py`. Replaying the 2022
  ratings (all 40 `*_Cal_Final.mat`) reproduces every 2022 contrast (80/80 staircases); the
  only differences are 9 extra reversals, all at trials where 2022 stored ~1e-17 instead of 0
  (now rounded). Simulated observers (50% point 0.2/0.5/0.8, 100 trials): unbiased, SD
  0.02-0.04, both staircases always >= 4 reversals. Test scripts are in the session scratchpad
  only (they read participant data).
- Data are saved as a **BIDS dataset** (user, Dec 3, 2026) in `config.DATA_DIR` =
  `~/BlinkEEG_data` (outside the repo). `bids.py` (no PsychoPy): dataset_description.json,
  README, participants.tsv/.json (participant_id, age, sex, handedness; a returning participant
  keeps the first entry, a differing entry is reported), `sub-<NNN>/ses-<label>/beh/
  sub-<NNN>_ses-<label>_task-calibration_run-<n>_beh.tsv` + `_beh.json`, and
  `sub-<NNN>_ses-<label>_scans.tsv` (filename, acq_time). Participant codes: plain numbers
  with `PARTICIPANT_DIGITS` = 3 digits (user's choice). Sessions: participants come for
  **several visits** (user, Dec 3, 2026): `USE_SESSIONS` = True, session = visit, a number
  with `SESSION_DIGITS` = 2 digits (01, 02, ...), no default in the dialog (must be typed);
  a console note lists the participant's existing sessions when a new one starts. Every new run of a task gets the next
  run number, nothing is overwritten. TSV: tab-separated, n/a for missing, booleans 1/0.
  Calibration columns: trial, target_position, staircase, mask_contrast, rating, seen,
  response_time; the sidecar describes them (BIDS) and adds our own keys: Experimenter,
  Complete, TrialsDone, RefreshRate, FrameCounts, MaskEndGrey, Settings (all of config.py),
  Staircases, Threshold. Both files rewritten after every trial. Tested with simulated runs
  (invalid entries, repeated runs, stopped run, without sessions); not yet checked with the
  official bids-validator.
- `dialog.py`: `ask_info(task)`: participant, session, age, sex, handedness, experimenter
  initials (user's choice of fields); `gui.DlgFromDict` (stable across PsychoPy versions),
  a warning box lists invalid entries and the dialog is shown again with the entries kept.
- `texts.py`: `CALIBRATION_INSTRUCTIONS`, 5 screens agreed with the user (Dec 3, 2026): what
  you will see; keep your eyes on the cross (also while answering, do not search); NOT seeing
  is intended and normal, not an eye test; the rating scale (2022 wording, "target" ->
  "square") with "no impression at all -> 1, anything seen -> 2, 3 or 4 by clarity"; no right or
  wrong answers, no need to hurry (the 2022 "as fast and accurately as possible" was dropped).
  No blinking instruction yet (only relevant if EEG is recorded during the calibration).
- `screens.py`: `show_pages(win, pages)` (SPACE = next, Escape quits), `countdown(win)` (instruction lines centered, user Dec 4, 2026)
  (3, 2, 1, 1 s each, as in 2022). Settings `INSTRUCTION_*`, `COUNTDOWN*`, `CONTINUE_KEY`.
  The calibration shows them after the refresh measurement; the run's BIDS files are created
  only after the countdown. The sidecar stores the text under the BIDS key `Instructions`.
- `triggers.py`: EEG triggers (user, Dec 3, 2026: a trigger at each target onset, code =
  target position). `TRIGGER_PORT` "none" (default, no hardware), "parallel"
  (`psychopy.parallel`, `PARALLEL_ADDRESS`) or "serial" (pyserial, `SERIAL_PORT`,
  `SERIAL_BAUDRATE`, e.g. a Brain Products TriggerBox). Calibration: code = position 1-16 at the
  flip that shows the target's first frame (`win.callOnFlip`), reset to 0 at the first ISI
  frame (pulse = target duration); target-absent trials send `TRIGGER_ABSENT` = 20 at the same
  moment (my addition, None switches it off). Saved per trial in the `trigger` column. Checked
  with a fake window: set on the first target flip, reset 2 frames later at 120 Hz. Not yet
  tested with real hardware or a photodiode. The main task will need its own code ranges
  (e.g. T1 vs T2), to be decided.
- Photodiode square (user's request Dec 3, 2026): `PHOTODIODE` (on/off, default off),
  `PHOTODIODE_CORNER`, `PHOTODIODE_SIZE_CM` (2 cm), `PHOTODIODE_GREY` (255) in `config.py`;
  `stimuli.make_photodiode()` / `draw_photodiode()`. Drawn in "height" units, flush with the
  corner whatever the screen size; the cm size assumes `WINDOW_SIZE` has the monitor's aspect
  ratio and `MONITOR_WIDTH_CM` is right. Lit on exactly the target frames (same flips as the
  trigger), in every trial including target-absent ones (my choice: otherwise the flash would
  tell the participant whether a target was shown). Checked with a fake window: lit on the two
  target frames at 120 Hz, present and absent; correct corner and size for 16:9, retina and
  16:10 windows. Also shown in `preview.py`. Open: the flash is a timing cue the 2022 task did
  not have (no photodiode anywhere in the old code), so it should be covered by the sensor, or used only for
  timing checks rather than with participants.
- `saving.py` (no PsychoPy): `settings()`, `write_atomic()`, `save_json()`, `now()`.
- `calibration.py`: `run_trial(win, stim, frames, position, contrast, port)` (returns rating,
  rt and the flip onsets), `run_calibration()`
  (each trial takes the contrast of a random staircase; only present trials update it;
  fills in number, staircase, contrast, rating, rt per trial; rt is measured from target onset, user's decision Dec 3, 2026; 2022 measured it
  from the onset of the "Seen?" question; the fixation cross stays on during the rating with
  "Seen?" 1 deg above it, user's decision Dec 3, 2026; 2022 showed "Seen?" alone at the
  centre), `print_summary()` (seen counts, present vs absent, trials with a skipped frame), `calibration_threshold()`
  (prints each staircase, warns below 4 reversals, returns the mean), `main()` behind
  `if __name__ == "__main__"`
- `plots.py` (matplotlib; user's request Dec 3, 2026): quick-look figure after the run, three
  panels: (1) both staircases, mask contrast per trial (x = trial number of the run), filled =
  seen, open = not seen, ringed = the last 4 reversals, dashed = each staircase's threshold and
  the mean; (2) histogram of the measured target durations with the planned duration and the
  number of trials with a skipped frame; (3) ratings in the target-absent trials and how many
  were rated as seen. Saved as `derivatives/quicklook/sub-*/ses-*/<run>_quicklook.png` (a BIDS
  derivative, own `dataset_description.json`), shown if `SHOW_PLOTS`; called after the data
  are saved and the window is closed, inside try/except so a plotting error loses nothing.
  Checked with a simulated run (Agg backend); not yet run on screen with PsychoPy.
- Main task, step 1 (written Dec 4, 2026, waiting for the user to run it): `main_trial.py`
  `run_main_trial(win, stim, frames, t1, t2, contrast)`: fixation 1 s -> T1 -> ISI -> mask ->
  blank 1 s -> T2 -> ISI -> mask -> delay 2 s (2022 timing; `MAIN_FIXATION_DURATION`,
  `BLANK_DURATION`, `DELAY_DURATION`); same mask contrast for both masks; t1/t2 None = omitted
  (same timing, photodiode still lit); returns flip onsets, `measured_durations()`.
  `timing.main_frame_counts()`; `timing.show_frames()` (moved from calibration.py, shared).
  `try_main_trial.py`: four example trials (weak/strong mask, T2 omitted, T1 omitted), prints
  measured durations. Fake-window check: T1 -> T2 onset 1266.7 ms at 60/120 Hz, 1270.0 ms at
  100 Hz, correct screen sequence. No questions, triggers or saving yet.
- `preview.py`: the step-1 preview (all 16 numbered targets, white mask)

Planned next steps for the calibration:
6. Example trial and practice (instructions done).
Then the main sequence-learning task, reusing the same modules.

## Conventions

- **Position numbering (same as the 2022 task, decided Dec 3, 2026):** 1-16 counterclockwise
  from 6 o'clock; position 1 is 11.25 deg right of straight down (verified from screen
  coordinates stored in the 2022 data). 1-8 right hemifield, 9-16 left. Quadrants: 1-4 lower
  right, 5-8 upper right, 9-12 upper left, 13-16 lower left.
- **Lydia's eegpy numbers differently:** 1-16 clockwise from 12 o'clock. Conversion between
  the two: `p -> 9 - p` for p = 1-8, `p -> 25 - p` for p = 9-16 (its own inverse).
  `experiment/` also uses the eegpy numbering.
- Coordinates: x right, y up, (0, 0) = fixation (PsychoPy `units="pix"`).
- Mask contrast c in [0, 1]; mask grey = background + c x (MASK_END_GREY - background):
  c = 0 is invisible, c = 1 the strongest mask (`stimuli.mask_grey()`). Black set-up: 1 -> 255
  (practically 255 x c, as in 2022 and Lydia's code); grey set-up: 128 -> 0. The 2022 code used
  255 x c on every background (invisible at c = 0.5 on grey), so 2022 grey-background
  contrasts are not on the same scale.

## The 2022 task as actually run (reconstructed from the raw data)

Sources (on the user's Mac):
- Original MATLAB code: `~/Library/CloudStorage/OneDrive-MaastrichtUniversity/Research/nonconSeq_EEG/Code/`
  (this copy is in a debugging state and does NOT match what was run; trust the data)
- Raw data: `.../nonconSeq_EEG/RawData_Behavior/` (A001-A008 younger, B001-B032 older;
  `B010 - INVALID` duplicates B010). Reading the MATLAB tables needs Python >= 3.11 with
  `scipy` and `mat-io`.
- Manuscript: `.../nonconSeq_EEG/Manuscript_CurrBio_v2-2.pdf`

Display: 1920 x 1080, 120 Hz (A003, A007, A008: 60 Hz). Manuscript (Methods): BenQ 24-inch
monitor (written "XL24020Z", probably the XL2420Z), viewing distance ~80 cm with a chin rest.
A 24-inch 16:9 screen is about 53.1 cm wide (0.277 mm per pixel), so at 80 cm: radius 200 px
= 3.96 deg, target 16 px = 0.32 deg. Decided Dec 3, 2026: use 80 cm (the manuscript) as the
2022 viewing distance; `task/` defines sizes in degrees from these values. Older sample: background 128, black
fixation, target grey 83 (B001-B003) or 77 (B004-B032), placeholders 110. A001-A006: background
1, white fixation, target 89, placeholders 10. A007-A008: background 128, target 102.
Sizes: radius 200 px, target 16 px, mask rectangles 16 x 12 px with a 9 px gap, fixation lines
20 x 6 px.

Calibration trial (flip timestamps in all 40 `*_Cal_Final.mat` files, checked Dec 3, 2026):
fixation 0.5 s -> target **16.7 ms** (2 frames at 120 Hz, 1 at 60 Hz; not 1 frame) -> ISI 16.7 ms
(fixation only) -> mask 233 ms (median 233.4 or 241.7 ms depending on participant, i.e.
sometimes one frame late) -> "Seen?" alone (text grey 250, size 35, no fixation), untimed, any
key -> screen stays 0.35 s -> fixation for an ITI of 333-666 ms -> next trial's 0.5 s fixation.
The target was drawn with `DrawDots` (square dot); target and mask screens include the fixation.

Calibration: 100 trials (80 present, 20 absent), fixation 0.5 s. Two staircases starting at
0.95 / 0.05, chosen at random per present trial; unseen -> contrast - step, seen -> + step;
step 0.2, then 0.05 once the staircase has had **2** reversals (manuscript says 3); a trial at
contrast 0 or 1 also counts as a reversal (but floating point sometimes left 1.4e-17 instead of
0, so the rule did not fire on 56 trials). Threshold = mean contrast at the last 4 reversals per
staircase, averaged over both. Absent trials use the current contrast of a random staircase.

Main task trial: fixation 1 s -> T1 -> ISI -> mask 233 ms -> blank 1 s -> T2 -> ISI -> mask ->
delay 2 s -> localize T1, T2 (mouse hover onto placeholders, max 3 s) -> visibility T1, T2
(keys 1-4, untimed) -> ITI 333-666 ms. In practice at 120 Hz the mask lasted 241.7 ms and
fixation/blank ~1008 ms (one frame late).
Structure: miniblocks of 26 trials (4 duplets + 1 catch kind, every transition once);
6 miniblocks per block, 2-3 blocks (468 trials max). Conditions alternate within a block, but
the starting condition was re-drawn for every block. Catch trials: T1-absent or T2-absent at
random (~50/50).
Mask rule: start conscious = threshold x 0.5, nonconscious = x 1.5; after 2 mismatched ratings
of shown targets (rating 1 in conscious, >1 in nonconscious) x 0.95 / x 1.05; count restarts
after each change and each miniblock; floor 0.03, ceiling 1; contrast carries over between
miniblocks and sessions. Contrasts drifted a lot (nonconscious median 3x threshold at the end,
24% of trials at ceiling; conscious 0.37x, 21% at floor).
Duplets (identical for all participants, never swapped; our numbering = 2022 numbering):
- conscious: (1,10) (8,14) (9,5) (16,2) -> 157.5, 135, 90, 45 deg
  (eegpy numbering: (8,15) (1,11) (16,4) (9,7))
- nonconscious: (3,11) (7,6) (12,15) (13,4) -> 180, 22.5, 67.5, 157.5 deg
  (eegpy numbering: (6,14) (2,3) (13,10) (12,5))
After the main task: an unreported detection task (112 trials) first, then completion and
recognition (128 trials each, order varied), then a reproduction questionnaire.

Learning time course in 2022 (checked Dec 4, 2026; 40 participants with raw files, the
manuscript has 51; script and figure kept outside the repo): pairs were shown a median 47 times
per participant (range 15-50); T2-absent catch trials: median 21 per participant and condition.
Trial duration (fixation onset to next): median 10.1 s (IQR 9.5-11.0), of which the answers
(probe 1 -> ITI) 4.7 s. T2 minus T1 near-correct (+-1) by pair occurrence: conscious ~0.03 at
1-15, ~0.06-0.08 from 16 on (1-10 vs 21-40: 0.026 vs 0.058, Wilcoxon p = .09); nonconscious
noisy around 0 to 0.04, no clear curve (p = .20). T2-absent catch answers within +-1 of the
predicted T2 (chance 0.1875): conscious 0.23 at 1-5, 0.34-0.36 at 16-30, 0.26 at 41-60;
nonconscious 0.19 at 1-5, then ~0.25-0.28 except 0.19 at 16-20; 1-10 vs 21-40 not
significant in either. So conscious learning shows after ~15-20 repetitions of a pair.
Correction after the user's reading (Dec 4, 2026): nonconscious T2 advantage does rise too
(one dip at 21-30): 1-10 vs >30 repetitions -0.016 vs 0.034 (one-sided Wilcoxon p = .022, n =
39); per-participant slope +0.009 per 10 repetitions (p = .053); conscious: 0.026 vs 0.068
(p = .033), slope p = .006. T2-absent catch trials: rising means, but no test significant
(nonconscious 1-10 vs >30: 0.226 vs 0.275, p = .18), with only ~21 catch trials per person and
condition. So nonconscious learning builds up over roughly 30+ repetitions of a pair.

Caveat 2 (user, Dec 4, 2026), for the **learning phase** (the test phase is discussed
separately): keep the miniblock structure with uniform transitions between pairs, so the previous trial does not predict the next one (only T1 -> T2 is learnable). 2022:
5 kinds (4 pairs + 1 catch kind), every transition once -> 26 trials, so catch trials were
1/5 of trials (checked: duplet 5 = 20% of trials). With "every transition once", every kind is
equally frequent, so omissions or deviants as kinds of their own are forced to 1/(n kinds).
Proposed: balance the transitions over the 4 pairs only (4 x 4 transitions + 1 = 17 trials),
and make omission/deviant a variant of a pair trial (same T1, T2 valid/deviant/omitted),
assigned within the pairs, so the proportions can be set freely.
Manuscript (Methods): the target-absent control condition replaced T1 or T2 of the duplets by a
blank, "allowing us to objectively quantify participants' sensitivity to the target stimuli as
well as to evaluate their ability to predict an upcoming target location"; 26-trial miniblocks,
each of the 5 trial types 5 times, uniform transition probabilities (TP = .04); the
recognition task's foils were between-trial transitions (T2 of trial N-1 -> T1 of trial N), so
uniform between-trial transitions also keep those foils unlearned. T1-absent trials give the
false-alarm rate for T1 detection (d', Table S1, Figure S5 null-sensitivity analysis), which
the blindsight claim and the committee's request for an objective measure need.

Literature on learning vs test structure (checked Dec 4, 2026, methods read):
- Richter, Ekman & de Lange 2018, J Neurosci 38:7452 (PMC6596138): day 1 behavioral training
  with only expected pairs (1792 trials, P(T2|T1) = 1); test (fMRI, 512 trials): expected
  trailing image 56.25%, each unexpected 6.25%; every trailing image is expected after one
  leading image and unexpected after others (deviant = T2 of another pair). No omissions.
- McDermott, de Martino, Schwiedrzik & Auksztulewicz, eLife 103689: no training phase,
  expected pairs at 75% validity from the first trial, 8 x 216 trials (~90 min EEG); learning
  tracked over trials (decoding benefit stabilised after a median 11% of trials in the early
  window). No omissions (catch task: upside-down images, ~5%).
- Not found yet: a visual study with omissions in a learning phase. In 2022 the T2-absent
  catch trials during learning gave the decisive evidence for nonconscious learning (Fig. 2C).

Trial counts, learning + test vs mixed design (Dec 4, 2026; ~300 trials per condition and day,
counting deviants/omissions only after a pair is learned: 20 valid reps conscious, 30
nonconscious). Mixed from the start: 70/15/15 -> 28 (conscious) / 19 (nonconscious) deviants
and omissions each per condition; 60/20/20 -> 33 / 20. Learning phase (136 trials per
condition = 30 valid reps per pair, 2 omissions per 17-trial miniblock) + test (164 per
condition): 60/20/20 -> 33 each, 50/25/25 -> 41 each, plus 8 T2-omissions per condition from
learning, for both conditions. The mixed numbers assume learning is not slowed by the
deviants. 2022 reliability P(T2 follows | T1 shown) = 20 / 22.5 = 0.89 (an earlier chat
table said 0.81, wrong).

## Known issues in eegpy (Lydia's version)

- Durations are hard-coded 60 Hz frame counts (halve on a 120 Hz monitor); no refresh check,
  no frame-interval logging.
- Sizes scaled to a 900-px MacBook screen height.
- Only duplets 1 and 2 can start a miniblock (first-kind selection bug).
- Deviant T2 positions only near the vertical midline and not balanced.
- Check functions' results are ignored; the same miniblock loop is copied in four run scripts.
- No EEG triggers / EyeLink; only T2-absent catch trials; 104 learning trials.

## Aims of the main task (user, Dec 4, 2026)

EEG effects of interest, all three: (1) omission responses when the predicted T2 is absent,
(2) deviant vs expected T2 (vMMN, P3b), (3) anticipation before T2 (decoding of the predicted
T2 location; CNV, alpha/beta). The time from T1 to T2 must therefore stay fixed, with triggers
at T1, T2, the masks, and the expected T2 time in omission trials.
Visibility: the user is interested in blindsight, i.e. localization above chance on trials
rated "not seen" (not in full invisibility, d' near chance, as the lab committee suggested).
Confound to keep in mind: once the pairs are learned, T2 tells where T1 was, so T1 localization
on predictive trials partly measures learning. The clean blindsight test for T1 uses trials
where T2 carries no information about T1: T2-omitted trials and no-structure (random pair)
trials. For T2, help from T1 is the prediction effect itself. Both this and decoder training
(train on T2-evoked activity in no-structure trials, test before T2) call for more T2-omitted
and no-structure trials than in 2022 (~23 T2-omitted per condition).

Design (user, Dec 4, 2026): every participant does two versions, 1 x structured (predictive
pairs) and 1 x unstructured (control, no predictive pairs). The unstructured version also
supplies no-structure trials for decoder training and the clean T1 blindsight test. Open:
order and counterbalancing of the two versions, and whether they are on separate visits.
User (Dec 4, 2026): structured and unstructured versions on **separate days**. Per day 4 h:
~1 h EEG preparation, ~30 min instructions + calibration + training, ~30 min clean-up at
the end, so **~2 h for the task including breaks**. Idea (user): a learning phase with very few omissions, then a separate test
phase with frequent deviants and omissions (as eegpy). Points raised: unlearning during the
test (keep most test trials valid, or top-up learning blocks); deviant T2 at a location that is
a valid T2 of another pair, so expected vs unexpected is compared at the same location (eegpy
does the opposite); trial ~9-10 s with answers (estimate, to be measured).

Localization response (Dec 4, 2026): mouse, as in 2022 (manuscript Methods: drag from the
center to one of 16 circular placeholders, grey 110 on grey, max 3 s; 2022 code: the answer
counted when the cursor reached a placeholder). eegpy default: typing shuffled letters.
User: answer by **click** (not on reaching a placeholder). User idea: cursor starts at a
random position, so the movement cannot be planned from the target location during the delay
(otherwise motor preparation would carry location information, a confound for decoding the
anticipated T2). Open: where the random start may be, whether it resets for the T2 answer,
time limit (3 s may be short with a click and a random start), placeholder grey on black.
User (Dec 4, 2026): random start anywhere inside the ring of placeholders, at least 1 deg from
each placeholder, new random start for the T2 answer. Built (main task step 2, waiting for the
user to run it): `responses.localize(win, stim, mouse, prompt)` ("1?" / "2?" above the
fixation, 16 placeholders, our own cursor dot; a click counts for the nearest placeholder
within `CLICK_RADIUS` 0.75 deg, clicks between placeholders are ignored, a button held from the
previous answer must be released first; no click within `LOCALIZE_TIME_LIMIT` 3 s -> None);
rt is measured from the onset of the target the question is about (T1 for "1?", T2 for
"2?"; omitted: when it would have appeared) (user, Dec 4, 2026); the 3 s limit counts from the
question;
`geometry.random_start()`, `geometry.nearest_position()`; placeholder radius 0.25 deg, cursor
0.12 deg, placeholder grey 70 / cursor 255 on black (my choices; grey setup: 110, cursor 0).
Checked with a fake mouse and 20000 simulated starts (max radius 3.25 deg, min distance 1.00
deg, nearest placeholder of the start evenly spread over the 16 positions). Placeholder radius
0.35 deg (user, Dec 4, 2026: 0.25 too small). Lazy answers (user's question): a participant
who, when unsure, clicks the placeholder nearest to the cursor start cannot score above chance,
because the start is independent of the target (simulated, 200000 trials: 6.17% correct vs
1/16, 18.7% within +-1 vs 3/16). It only dilutes real information on unseen trials. The start
positions must be saved (not yet: no saving in the main task), so laziness can be measured per participant (answer = placeholder nearest
the start; chance 1/16). The instructions should ask for a real gut-feeling guess.
Visibility ratings (main task step 3, Dec 4, 2026, waiting for the user to run it):
`responses.rate(win, stim, prompt, target_onset)`: "Seen 1?" / "Seen 2?" above the fixation
cross (manuscript prompts), keys 1-4, no time limit, RESPONSE_PAUSE 0.35 s after the key (as
eegpy's afterResponse); rt from the onset of the target rated (user). Order after a trial as
in 2022: "1?", "2?", "Seen 1?", "Seen 2?". Checked with simulated keys.
Learning-phase trial list (main task step 4, Dec 4, 2026; `sequences.py`, no PsychoPy):
- Decided with the user: 17-trial miniblocks over the 4 pairs of a condition, every pair ->
  pair transition once; per miniblock one T1-omitted and one T2-omitted trial from different
  pairs (omission = pair trial with one target left out), each pair's T1 and T2 omitted once
  per round of 4 miniblocks; 8 miniblocks per condition (16 in all, 272 trials, ~40-45 min at
  8-10 s per trial; ~2 full 2022 blocks: 30 repetitions per pair). The 2022 data
  (40 participants): T2 advantage after ~15-20 repetitions conscious, ~30 nonconscious.
- Conditions in pairs of miniblocks (C C N N ..., `SAME_CONDITION_IN_A_ROW` = 2), first
  condition counterbalanced (groups 1-4, also which set is conscious). Why: in 2022 (always
  alternating) conscious trial 1 after a switch was seen 68% / localized 50% vs 85% / 63% from
  trial 3 on (trial 2: 81% / 57%); nonconscious showed no such dip. Switch not confounded with
  the break in 2022's data, so partly a post-break effect is possible. No announcement of the
  switch (user, Dec 4, 2026; 2022 announced it only to the elderly sample).
- No omission in trials 1-2 of a miniblock (`OMISSION_EARLIEST_TRIAL` = 3; my choice, from
  the settling-in above).
- Lydia's sets converted to the 2022 numbering: her A = [(8,5) (2,12) (15,3) (9,14)], B =
  [(7,13) (1,4) (16,11) (10,6)] (the conversion maps her A onto her B's numbers and vice
  versa). `config.PAIR_SETS` "matched" (default) or "published". The example pair (1, 4) in
  `try_main_trial.py` is from her set B (comment corrected).
- Checked (scratchpad `test_sequences.py`): 300 seeds x 4 groups x both sets pass
  `check_learning_trials()`; 120 pair trials + 8 T1- + 8 T2-omitted per condition; mean 30.0
  valid repetitions per pair; omissions spread evenly over trials 3-17; every pair starts
  miniblocks equally often; same seed -> same list.
- First trial of a miniblock: a random pair; the rest is a random walk over the unused
  transitions (restarted if stuck). Such an order ends where it began, so the starting pair
  occurs 5 times, the others 4. Per participant every pair now starts 2 of the 8 miniblocks of
  its condition (`start_plan`), so every pair has exactly 34 trials = 30 valid + 2 T1- + 2
  T2-omitted per participant (before this, equal only on average). The transition from the last
  trial of a miniblock to the first of the next (same condition, across the break) is not
  balanced.
- Per participant, at the start of the learning task (user, Dec 4, 2026: embedded in the main
  script, not a separate one): `main_task.py` (main task step 5) = dialog -> `sequence_files.prepare()`: if no sequence is saved for this participant/session, make
  one with a new random seed (`secrets`; remade if identical to any saved sequence), check it,
  save it to `<DATA_DIR>/sourcedata/setup/sub-033/ses-01/sub-033_ses-01_task-main_trials
  .tsv/.json` (no answers; JSON: seed, group, pairs, first condition, check summary, settings,
  column descriptions), read it back and check again; if one is saved (restart after a crash),
  reuse it and check again, never replace it. Checks (`check_learning_trials(trial_list,
  setup)`): miniblock and trial numbers, condition order, every transition once per miniblock,
  positions = the condition's pairs, one T1- and one T2-omission from different pairs not before
  trial 3, each round of 4 balanced, equal starts, equal counts per pair. Group =
  (number - 1) % 4 + 1 (no dialog field yet).
  Then (step 6, user, Dec 4, 2026) a figure of the checks (`sequence_plots.py`), **only
  saved, never shown**, next to the list: `..._task-main_trials_check.png`; the check results
  are appended (one entry per start) to `..._task-main_trials_check.txt`. The terminal prints
  only "Set-up: all checks passed." (or "check FAILED" and the path of the .txt). Figure:
  per condition 4 x 4 transition counts between trial types A-D (all 8) and trials per type
  (30 / 2 / 2); bottom: session order, one column per miniblock, trials with one target where
  they are, dashed line below trial 2. **The figure gives nothing away** (user): no target
  positions, no "pair", no "conscious"/"nonconscious", no "omitted"; "condition 1" (=
  conscious), "condition 2" (= nonconscious), "both targets", "T1 only", "T2 only" (checked by
  scanning every text in the figure). Folder `sourcedata/setup/` (not "sequences"), as a path
  may be printed.
  Then window, refresh rate, and the screen
  "Please wait for the experimenter." with a small
  line at the bottom, "set-up OK - C to continue" (`EXPERIMENTER_KEY`) or "set-up error - see
  terminal - Esc to quit" (C disabled). Words chosen so the participant learns nothing (no
  "sequence", "pairs", conditions, numbers); group, seed and counts only in the
  terminal and the plots. Names (user, Dec 4, 2026): nothing the participant may see says
  "learning": script `main_task.py`, dialog "BlinkEEG main", files `task-main` (internal code
  names such as `learning_trials()` unchanged). Then it continues; the trial loop is the next step (it ends there for now).
  Tested with PsychoPy stubbed and a fake data folder (scratchpad `test_learning_start.py`,
  `test_make_sequence.py`): new -> saved; restart -> reused (same seed); a changed position in
  the file -> error screen, only Esc; 7 kinds of broken lists caught; 1200 seeds pass.
Trial loop (main task step 7, Dec 4, 2026; `main_task.py`, waiting for the user to run it):
- After C: "Press SPACE to start." + countdown, then the trials of the list in order. Each
  trial: `main_trial.run_main_trial` -> "1?", "2?" (click) -> "Seen 1?", "Seen 2?" -> fixation
  for a random ITI (`ITI_DURATIONS`). Before every miniblock but the first: "Short break. k of
  16 parts done. Press SPACE when you are ready to continue." + countdown (neutral wording, no
  condition). At the end: "This part is over. Thank you! Please wait for the experimenter."
- Saved after every trial (BIDS, as the calibration): `sub-*/ses-*/beh/sub-*_ses-*_task-main_run-N
  _beh.tsv/.json` and scans.tsv. Columns: miniblock, trial, condition, pair, kind, t1, t2,
  expected_t1/t2, mask_contrast, loc1/2 (+ rt from the target's onset, cursor start x/y, click
  x/y), vis1/2 (+ rt), t1_onset (from the run start), measured t1/mask1/t2/mask2 durations, soa,
  frame_drop (`main_trial.frame_drop`: any target/ISI/mask > planned + half a frame), iti.
  Sidecar: column descriptions, group, seed, pairs, first condition, mask contrasts, refresh
  rate, frame counts, settings, Complete/TrialsDone. The terminal prints only the number of
  trials saved and of trials with a skipped frame.
- Mask contrast: **temporary** fixed `MAIN_CONTRASTS` = 0.05 (conscious) / 0.9 (nonconscious),
  as in `try_main_trial.py`; open decision 5 (from the calibration threshold; fixed or
  adaptive).
- Not yet: instructions and practice, EEG triggers, resuming after a crash (a restart reuses
  the trial list but starts again at miniblock 1 in a new run file).
- Tested with PsychoPy stubbed (scratchpad `test_main_loop.py`): 272 rows, all columns
  described in the sidecar, 15 breaks (1-15 of 16), omitted targets n/a, a lengthened T2 flagged
  as frame drop, a stop at trial 40 leaves 39 saved rows with Complete false, both runs in
  scans.tsv.
- 2022 had 468 trials max (3 blocks x 6 miniblocks x 26), not 456; 33/40 did 3 blocks, 6 did
  2, 1 did 1.

## Open decisions (ask the user)

1. EEG lab hardware: monitor size, refresh rate, viewing distance; EEG system and trigger
   route; EyeLink yes/no. (2022 setup settled: 53.1 cm wide, 80 cm; `config.py` uses it
   until the EEG lab's monitor is known.) Lab committee (Dec 4, 2026): the EEG2 monitor runs at **100 Hz**. Checked:
   at 100 Hz the current calibration stops (target and ISI 16.7 ms -> nearest 20 ms; mask
   233 ms -> nearest 230 ms); fixation 0.5 s and the ITIs work. Durations must be chosen for
   100 Hz (multiples of 10 ms). Done (Dec 4, 2026): target, ISI and mask are set per refresh
   rate in `config.py` (`TARGET_DURATIONS`, `ISI_DURATIONS`, `MASK_DURATIONS`, keys 60/100/120);
   the measured rate is matched to the nearest key within `REFRESH_MATCH_HZ` = 2 Hz
   (`timing.nominal_rate()`), other rates stop the task. Target: 1 frame at 60 Hz, 2 frames
   (20 ms) at 100 Hz, 2 frames at 120 Hz (user). ISI 20 ms at 100 Hz (user, Dec 4,
   2026; target onset -> mask onset 40 ms vs 33 ms in 2022); mask 230 ms (user, Dec 4, 2026). ITIs are rounded to the nearest frame without the 1% check
   (333 ms failed at 100.3 Hz). Checked at 59.94-120.4 Hz. On the user's MacBook the first run of
   `try_main_trial.py` measured 123.3 Hz (dropped frames while the window opened; built-in
   1512 x 982 screen) and stopped. `measure_refresh()` now measures again, up to
   `REFRESH_ATTEMPTS` = 5 times, until the rate is within 2 Hz of 60/100/120 Hz.
8. Lab committee questions that affect the task design (Dec 4, 2026): conscious and
   nonconscious blocks must not share T1-T2 pairs (carry-over of explicit learning); T1
   visibility rated after T2 may be biased by T2, and an objective T1 measure (forced-choice
   localization, d') is advised; a pre-T2 decoder may read out T1 rather than anticipated T2
   (suggested: train on T2-evoked activity in no-structure trials, test before T2); baseline
   before T1 vs before T2 for vMMN/P3b (CNV expected before T2); task length, fatigue and
   threshold drift within a 4-hour session.
2. Background grey 128 (older sample) or black. **For now black** (user, Dec 3, 2026:
   black background like A001-A006 and Lydia's code, easy to switch: `COLOUR_SETUP` in
   `config.py`). Open: target grey on black (89 was often seen even with a white mask:
   A001-A006 nonconscious blocks at c = 1 on 84% of trials, T1 seen 39%; pilot a dimmer
   target). Pilot sub-999 (user's Mac, 120 Hz, target 89, run 3, Dec 3, 2026): seen
   6/8 at c 0-0.3, 14/24 at 0.5-0.7, 11/22 at >= 0.85 (flat), staircases ended at 0.89 (a)
   and 0.55 (b, still rising), 0/20 absent seen, no skipped frames. -> Target set to **40**
   (user, Dec 3, 2026). Pilot sub-999 run 4 (target 40, user: "worked much better"): both
   staircases threshold 0.225 (met by ~trial 45), seen 30/54 at c < 0.3, 5/15 at 0.3-0.5,
   2/11 at >= 0.5; unmasked (c = 0) 2/3 seen, rated 4; 2/20 absent rated 2; no skipped
   frames. Keep 40 for now.
   The final value must be checked on the EEG lab monitor. Earlier notes: On grey, mask contrast 0.5 = background (mask
   invisible), so the contrast scale is not monotonic. 2022 calibration on grey (34
   participants, `maskC` in `*_Cal_Final.mat`, checked Dec 3, 2026): both staircases (start
   0.95 and 0.05) ended at 0-0.25 in nearly everyone, i.e. a dark mask (grey 0-64); median
   threshold 0.11 on grey vs 0.53 on black (A001-A006). 2022 code: mask grey = 255 x c on any
   background (`nonconSeq_runCal.m` l. 151, `nonconSeq_runSeq.m` l. 155/219), designed for the
   code's default black background (bgColor = 1).
   Main task on grey (`trialSeq.maskContrast`, all 34 participants, checked Dec 3, 2026, with
   mat-io; figure kept outside the repo): conscious blocks ran at c ~0.03-0.06 (nearly black
   mask; 25% of trials at the 0.03 floor) and T1 was rated seen on 88%; nonconscious blocks ran
   at median c 0.26 (grey ~67, close to the target grey 77-83), drifting upward (12% at the
   ceiling), 79% of their trials below 0.5, T1 seen on 15%. Seen rate was lowest around
   c 0.2-0.3 and rose toward black (c < 0.1) and toward white; at c ~0.5 (mask invisible)
   nonconscious trials were still mostly unseen. So in the range actually used, higher c DID
   mean a stronger mask; an earlier hypothesis here (rule reversed below 0.5) was wrong.
   Caveat: c was set from the ratings (adaptive rule), so seen-vs-c is not a clean
   psychometric curve.
3. Duplets: the published set (replication) or Lydia's matched sets; swap sets across
   participants (four counterbalancing groups).
4. Catch trials: T1- and T2-absent (2022) or T2 omissions only.
5. Mask contrast: adaptive (2022 rule, drifts) or fixed per condition.
6. Number of learning miniblocks; test phase (deviants, omissions) and control session design.
7. Whether to keep the 2022 calibration details (2 reversals, bound rule) or the manuscript's.
   For now the 2022 code as run (`CAL_STEP_CHANGE_REVERSALS = 2`, `CAL_BOUND_IS_REVERSAL =
   True`), both switchable in `config.py`; not yet confirmed by the user.
