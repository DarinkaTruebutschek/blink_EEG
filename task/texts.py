"""Texts shown to the participants. Each instruction is a list of screens (pages)."""

CALIBRATION_INSTRUCTIONS = [
    # 1. what you will see
    "In this task, a small grey square will flash very briefly at one of several positions "
    "around the cross in the middle of the screen.\n\n"
    "Right after the flash, a pattern of small rectangles appears around these positions. "
    "This makes the square hard to see.\n\n"
    "On some trials, there is no square at all.\n\n"
    "Press SPACE to continue.",

    # 2. fixation
    "Please keep your eyes on the central cross during the whole task, also while you answer.\n\n"
    "Do not move your eyes to look for the square. The flash is too short to catch it that "
    "way, and you will see it best while looking at the cross.\n\n"
    "Press SPACE to continue.",

    # 3. not seeing is normal
    "The task is designed so that you will often NOT see the square. This is intended and "
    "completely normal. It does not mean that you are doing anything wrong.\n\n"
    "We are not testing how good your eyes are. We only want to know what you saw on each "
    "trial.\n\n"
    "Press SPACE to continue.",

    # 4. how to answer (scale wording as in 2022)
    "After each flash, \"Seen?\" appears above the cross. Please rate how well you saw the "
    "square:\n\n"
    "1 – I did not see the square.\n"
    "2 – I saw a brief flash, but I am not sure.\n"
    "3 – I saw the square, but its visibility was weak.\n"
    "4 – I clearly saw the square.\n\n"
    "If you had no impression of a square at all, press 1.\n"
    "If you saw anything, press 2, 3 or 4, depending on how clearly you saw it.\n\n"
    "Press SPACE to continue.",

    # 5. start
    "There are no right or wrong answers. Simply report what you saw.\n\n"
    "Answer with the keys 1 to 4. You do not need to hurry.\n\n"
    "Press SPACE to start.",
]


# Learning task, set-up screen. The participant may see it, so it must not reveal anything about
# the task (no "sequence", "pairs", conditions or numbers); the details go to the terminal.
SETUP_DONE = "Please wait for the experimenter."
SETUP_STATUS_OK = "set-up OK - C to continue"           # small, at the bottom: for the experimenter
SETUP_STATUS_FAILED = "set-up error - see terminal - Esc to quit"

# Main task: start and breaks between miniblocks (neutral: "part", nothing about conditions)
MAIN_START = "Press SPACE to start."
MAIN_BREAK = ("Short break.\n\n"
              "{done} of {total} parts done.\n\n"
              "Press SPACE when you are ready to continue.")
MAIN_END = "This part is over. Thank you!\n\nPlease wait for the experimenter."
