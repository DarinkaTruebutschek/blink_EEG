"""The start dialog: participant and session information."""
from psychopy import core, gui

import bids
import config

# choices in the dialog's drop-down lists (the first one is shown at the start)
SEX = ["female", "male", "other", "n/a"]
HANDEDNESS = ["right", "left", "ambidextrous", "n/a"]


def check(info):
    """Problems with the entered information (empty list = all fine)."""
    problems = []
    if not bids.valid_participant(info["participant"]):
        problems.append(f"Participant: a number with {config.PARTICIPANT_DIGITS} digits, e.g. 033")
    if config.USE_SESSIONS and not bids.valid_session(info["session"] or ""):
        problems.append(f"Session (visit): a number with {config.SESSION_DIGITS} digits, e.g. 01")
    if info["age"] != "n/a" and not (info["age"].isdigit() and 10 <= int(info["age"]) <= 100):
        problems.append("Age: a whole number of years (or n/a)")
    if not info["experimenter"].isalpha():
        problems.append("Experimenter: initials, letters only")
    return problems


def ask_info(task_title):
    """Ask for participant, session, age, sex, handedness and experimenter. Quits if the dialog
    is cancelled; asks again (keeping the entries) until everything is valid."""
    # the dialog's fields: text fields start empty, lists become drop-down menus
    entries = {"Participant": "", "Session": "", "Age": "",
               "Sex": list(SEX), "Handedness": list(HANDEDNESS), "Experimenter": ""}
    if not config.USE_SESSIONS:
        del entries["Session"]
    order = list(entries)
    while True:
        # shows the dialog and writes the answers back into entries
        dialog = gui.DlgFromDict(entries, title=f"BlinkEEG {task_title}", order=order)
        if not dialog.OK:                     # Cancel: stop the task
            core.quit()
        # tidy the answers: as text, without spaces at the ends; empty age -> n/a
        info = {"participant": str(entries["Participant"]).strip(),
                "session": str(entries.get("Session", "")).strip() or None,
                "age": str(entries["Age"]).strip() or "n/a",
                "sex": str(entries["Sex"]), "handedness": str(entries["Handedness"]),
                "experimenter": str(entries["Experimenter"]).strip().upper()}
        problems = check(info)
        # only a note for the experimenter in the terminal, e.g. when starting session 02
        if not problems and config.USE_SESSIONS:
            done = bids.existing_sessions(info["participant"])
            if done and info["session"] not in done:
                print(f"NOTE: sub-{info['participant']} already has session(s) {', '.join(done)}; "
                      f"starting session {info['session']}.")
        if not problems:
            return info
        gui.warnDlg(prompt="Please correct:\n" + "\n".join(problems))
        # ask again with the entries kept; the choice lists start with the chosen value
        entries["Sex"] = [info["sex"]] + [v for v in SEX if v != info["sex"]]
        entries["Handedness"] = [info["handedness"]] + [v for v in HANDEDNESS if v != info["handedness"]]
