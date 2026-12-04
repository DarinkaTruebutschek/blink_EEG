"""Settings of the BlinkEEG task.

Sizes are in degrees of visual angle. They reproduce the 2022 pixel sizes on the 2022 setup
(24-inch 1920 x 1080 monitor, 53.1 cm wide, viewing distance 80 cm).
Colors are grey levels 0-255; see the color section to switch between a black and a grey
background.
"""

from pathlib import Path

# ------------------------------------------------------------------ data (BIDS, see bids.py)
DATA_DIR = Path.home() / "BlinkEEG_data"   # BIDS dataset root, outside the repository:
                                           # participant data never go into it
DATASET_NAME = "BlinkEEG"
BIDS_VERSION = "1.10.0"
PARTICIPANT_DIGITS = 3          # participant codes are numbers of this length, e.g. 033 -> sub-033
USE_SESSIONS = True             # several visits (user): files under sub-033/ses-01/, ses-02/, ...
SESSION_DIGITS = 2              # session labels are numbers of this length, e.g. 01; the dialog
                                # has no default, so the visit must always be typed in

# ------------------------------------------------------------------ screen
SCREEN = 0
FULLSCREEN = True              # True in the lab
WINDOW_SIZE = (1920, 1080)      # 2022: 1920 x 1080

# Physical setup. Set these to the lab's monitor; the stimuli then keep their size in degrees.
MONITOR_WIDTH_CM = 53.1         # 2022: BenQ 24-inch, 16:9 -> 53.1 cm
VIEWING_DISTANCE_CM = 80        # 2022: ~80 cm (manuscript)

# ------------------------------------------------------------------ stimuli (degrees)
N_POSITIONS = 16
RADIUS = 3.96                   # distance of the positions from fixation (2022: 200 px)
TARGET_SIZE = 0.32              # side of the target square (2022: 16 px)

MASK_LONG = 0.32                # side of a mask rectangle that faces the target (2022: 16 px)
MASK_SHORT = 0.24               # depth of a mask rectangle (2022: 12 px)
MASK_GAP = 0.18                 # target center -> inner edge of a mask rectangle (2022: 9 px)

FIX_ARM = 0.20                  # half-length of a fixation line (2022: 10 px)
FIX_WIDTH = 0.12                # thickness of a fixation line (2022: 6 px)

TEXT_HEIGHT = 0.7               # 2022: font size 35 px
QUESTION_Y = 1.0                # center of "Seen?" above fixation (2022: at fixation, no cross)

# Photodiode square: lights up in a screen corner for exactly as long as the target (in every
# trial, also target-absent ones, so it says nothing about whether a target was shown). A
# photodiode taped over it records when the target was really on the screen.
PHOTODIODE = False              # True: show the square (EEG lab); False: never drawn
PHOTODIODE_CORNER = "bottom_left"   # "bottom_left", "bottom_right", "top_left" or "top_right"
PHOTODIODE_SIZE_CM = 2.0        # side of the square on the screen; larger than the sensor
PHOTODIODE_GREY = 255           # grey level while lit; otherwise the corner shows the background

# ------------------------------------------------------------------ colors (grey levels 0-255)
# Choose a set-up with COLOUR_SETUP, or change the values of a set-up. The mask runs from the
# background (contrast 0: invisible) to MASK_END_GREY (contrast 1: strongest mask), so a higher
# contrast always means a mask that differs more from the background.
COLOUR_SETUP = "black"

COLOUR_SETUPS = {
    # 2022 A001-A006 and Lydia's code used target 89. That was often still seen with a white
    # mask (2022 nonconscious blocks at contrast 1 on 84% of trials; pilot sub-999, Dec 3, 2026:
    # seen on 11 of 22 trials at contrast >= 0.85). Now 40 (pilot value; try ~25 if still too
    # easy to see).
    # placeholder 70 and cursor on black: my choice (2022 black runs: placeholders 10, hardly
    # visible), to be checked on screen
    "black": {"background": 1, "fixation": 255, "target": 40, "mask_end": 255, "text": 250,
              "placeholder": 70, "cursor": 255},
    # Manuscript / 2022 B004-B032 background, fixation and target; the mask runs to black
    # (in 2022 the mask was 255 x contrast, so it was invisible at contrast 0.5).
    # placeholders 110 (manuscript); cursor black (my choice)
    "grey": {"background": 128, "fixation": 0, "target": 77, "mask_end": 0, "text": 250,
             "placeholder": 110, "cursor": 0},
}

_colours = COLOUR_SETUPS[COLOUR_SETUP]
BACKGROUND = _colours["background"]
FIX_GREY = _colours["fixation"]
TARGET_GREY = _colours["target"]
MASK_END_GREY = _colours["mask_end"]
TEXT_GREY = _colours["text"]
PLACEHOLDER_GREY = _colours["placeholder"]
CURSOR_GREY = _colours["cursor"]

# ------------------------------------------------------------------ timing (seconds)
# Converted to whole frames at the refresh rate measured at the start (see timing.py).
TIMING_TOLERANCE = 0.01         # shown duration may differ by at most 1% from the one set here

FIXATION_DURATION = 0.5         # calibration: fixation before the target (2022: 0.5 s)

# Target, ISI and mask are so short that they cannot be the same at every refresh rate
# (16.7 ms is 1 frame at 60 Hz and 2 at 120 Hz, but 1.67 frames at 100 Hz). So they are set per
# refresh rate; the measured rate is matched to the nearest rate listed here (within
# REFRESH_MATCH_HZ), and the task stops on a screen with any other rate.
# 2022: 120 Hz, target 16.7 ms, ISI 16.7 ms, mask 233 ms. EEG2 lab: 100 Hz.
REFRESH_MATCH_HZ = 2            # e.g. a measured 119.97 or 120.4 Hz counts as 120 Hz
REFRESH_ATTEMPTS = 5            # measure up to 5 times if the rate is not close to one of them
TARGET_DURATIONS = {60: 1 / 60,      # 1 frame (user, Dec 4, 2026)
                    100: 0.020,      # 2 frames (user, Dec 4, 2026)
                    120: 2 / 120}    # 2 frames (user, Dec 4, 2026; as in 2022)
ISI_DURATIONS = {60: 1 / 60,         # target offset -> mask onset: 1 frame
                 100: 0.020,         # 2 frames, same as the target (user, Dec 4, 2026)
                 120: 2 / 120}       # 2 frames (2022)
MASK_DURATIONS = {60: 0.233,         # 14 frames = 233.3 ms
                  100: 0.230,        # 23 frames, nearest to 233 ms (user, Dec 4, 2026)
                  120: 0.233}        # 28 frames = 233.3 ms (2022)
RESPONSE_PAUSE = 0.35           # the question stays on screen after the key press (2022: 0.35 s)
ITI_DURATIONS = (0.333, 0.417, 0.5, 0.583, 0.667)  # fixation before the next trial, one at random;
                                                    # rounded to the nearest frame (no 1% check)
                                                    # (2022: 333-666 ms in steps of 83.3 ms)

# Main task: fixation -> T1 -> ISI -> mask -> blank -> T2 -> ISI -> mask -> delay -> questions.
# Target, ISI and mask as above (per refresh rate); T2 gets the same mask as T1. All values
# are multiples of 10 ms, so they also work at 100 Hz.
MAIN_FIXATION_DURATION = 1.0    # fixation before T1 (2022: 1 s); baseline before T1
BLANK_DURATION = 1.0            # mask 1 offset -> T2 onset (2022: 1 s); T1 onset -> T2 onset is
                                # then 1.267 s at 60 and 120 Hz, 1.270 s at 100 Hz
DELAY_DURATION = 2.0            # mask 2 offset -> questions (2022: 2 s)

# Pairs (T1 -> T2) and the learning phase (see sequences.py)
PAIR_SETS = "matched"           # "matched" (Lydia's sets A and B) or "published" (the 2022 pairs)
LEARNING_MINIBLOCKS = 8         # per condition; 17 trials each -> ~30 valid repetitions per pair
SAME_CONDITION_IN_A_ROW = 2     # miniblocks of one condition before switching (C C N N ...): in
                                # 2022, conscious visibility needed ~2 trials to settle after a switch
OMISSION_EARLIEST_TRIAL = 3     # no omission in the first 2 trials of a miniblock (settling in)
# Mask contrast per condition in the main task. TEMPORARY fixed values for trying out the trial
# loop (as in try_main_trial.py); open decision: from the calibration threshold, fixed or adaptive
MAIN_CONTRASTS = {"conscious": 0.05, "nonconscious": 0.9}

# ------------------------------------------------------------------ calibration
CAL_TRIALS_PER_POSITION = 5     # target-present trials per position (2022: 5 -> 80 trials)
CAL_ABSENT_TRIALS = 20          # target-absent trials (2022: 20)

# Double staircase (see staircase.py). Seen -> contrast + step (stronger mask),
# not seen -> contrast - step; each target-present trial uses one staircase at random.
CAL_START_CONTRASTS = {"a": 0.95, "b": 0.05}   # 2022: 0.95 and 0.05
CAL_BIG_STEP = 0.2              # 2022: 0.2
CAL_SMALL_STEP = 0.05           # 2022: 0.05
CAL_STEP_CHANGE_REVERSALS = 2   # small steps after this many reversals (2022 code: 2; manuscript: 3)
CAL_BOUND_IS_REVERSAL = True    # a trial at contrast 0 or 1 also counts as a reversal (2022 code)
CAL_REVERSALS_USED = 4          # threshold = mean contrast at the last 4 reversals (2022: 4)

# Plots after the run (see plots.py): saved as PNG in DATA_DIR/derivatives/quicklook/ and,
# if SHOW_PLOTS, shown on screen (the task ends when the plot window is closed).
SHOW_PLOTS = True

# ------------------------------------------------------------------ responses
RATING_KEYS = ["1", "2", "3", "4"]   # "Seen?" rating: 1 = not seen, 2-4 = seen (2022)
QUIT_KEY = "escape"
CONTINUE_KEY = "space"               # next instruction screen
EXPERIMENTER_KEY = "c"               # experimenter continues after the set-up check (learning task)

# Localization (main task): after the trial, "1?" and then "2?" appear above the fixation
# cross, with 16 circular placeholders at the target positions. The participant moves a cursor
# (a dot, controlled with the mouse) onto the placeholder where the target was and clicks
# (user, Dec 4, 2026; 2022: the answer counted as soon as the cursor reached a placeholder).
# The cursor starts at a new random point for each answer, so the movement cannot be planned
# during the delay (user, Dec 4, 2026).
PLACEHOLDER_RADIUS = 0.35       # deg; size not reported for 2022 (0.25 looked too small, user, Dec 4, 2026)
CURSOR_RADIUS = 0.12            # deg (my choice)
CLICK_RADIUS = 0.75             # a click counts for a placeholder within this distance of its
                                # center (deg); half the distance between neighboring
                                # positions (1.55 deg), as the 2022 answer areas
START_MIN_DISTANCE = 1.0        # random start: inside the ring of placeholders, at least this
                                # far from each placeholder center (deg) (user, Dec 4, 2026)
LOCALIZE_TIME_LIMIT = 3.0       # s per answer (2022: 3 s); no answer in time -> n/a

# ------------------------------------------------------------------ instructions (texts: texts.py)
INSTRUCTION_HEIGHT = 0.5             # letter height (2022: 20 px = 0.4 deg)
INSTRUCTION_WRAP = 24                # line width
COUNTDOWN = ["3", "2", "1"]          # shown after the instructions (2022: 3, 2, 1)
COUNTDOWN_STEP = 1.0                 # seconds per number (2022: 1 s)
COUNTDOWN_HEIGHT = 1.0               # 2022: 50 px

# ------------------------------------------------------------------ EEG triggers (see triggers.py)
# "none": no triggers (e.g. on a laptop); "parallel": parallel port (psychopy.parallel);
# "serial": serial/USB trigger box (e.g. Brain Products TriggerBox), one byte per code.
TRIGGER_PORT = "none"
PARALLEL_ADDRESS = 0x0378            # address of the parallel port in the EEG lab
SERIAL_PORT = "COM3"                 # e.g. "COM3" (Windows) or "/dev/tty.usbmodem..." (Mac)
SERIAL_BAUDRATE = 115200
# Codes: the target position (1-16) is sent at the flip that shows the target's first frame
# and reset to 0 at the first frame after it (pulse = target duration).
TRIGGER_ABSENT = 20                  # code at the same moment in target-absent trials (None = no trigger)
