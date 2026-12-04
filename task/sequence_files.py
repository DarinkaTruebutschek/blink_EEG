"""Making, checking, saving and loading a participant's learning-phase sequence (no PsychoPy).

prepare() is called at the start of the learning task (main_task.py):
- no sequence saved yet for this participant and session: make one with a new random seed
  (remade if identical to any sequence saved so far), check it against all criteria
  (sequences.check_learning_trials), save it, read it back and check it again;
- a sequence already saved (e.g. the task is restarted after a crash): load it and check it
  again; it is never replaced.

Saved in <DATA_DIR>/sourcedata/setup/sub-033/ses-01/ (outside this repository; BIDS leaves
sourcedata/ free-form; neutral folder name, as the participant might see a path):
    sub-033_ses-01_task-main_trials.tsv        one row per trial, no answers
    sub-033_ses-01_task-main_trials.json       seed, group, pairs, check summary, settings
    sub-033_ses-01_task-main_trials_check.txt  result of the checks, one entry per start
    sub-033_ses-01_task-main_trials_check.png  figure of the checks (sequence_plots.py)
The terminal only says whether the checks passed (the participant might see it).
"""
import json
import secrets

import bids
import config
import saving
import sequences

COLUMNS = ["miniblock", "trial", "condition", "pair", "kind", "t1", "t2",
           "expected_t1", "expected_t2"]
INT_COLUMNS = ["miniblock", "trial", "pair", "t1", "t2", "expected_t1", "expected_t2"]
COLUMN_DESCRIPTIONS = {
    "miniblock": "miniblock number in the learning phase (1-16)",
    "trial": "trial number within the miniblock (1-17)",
    "condition": "conscious (weak mask) or nonconscious (strong mask)",
    "pair": "pair 1-4 of the condition (see pairs)",
    "kind": "pair (both targets), t1_omitted or t2_omitted",
    "t1": "position of target 1 (1-16, 2022 numbering); n/a = omitted",
    "t2": "position of target 2; n/a = omitted",
    "expected_t1": "T1 position of the pair", "expected_t2": "T2 position of the pair"}


def suggested_group(participant):
    """Counterbalancing group 1-4 from the participant number: 001 -> 1, ..., 005 -> 1."""
    return (int(participant) - 1) % 4 + 1


def paths(participant, session):
    """The .tsv and .json file of the participant's sequence."""
    stem = file_stem(participant, session)
    return stem.with_suffix(".tsv"), stem.with_suffix(".json")


def file_stem(participant, session):
    """e.g. <DATA_DIR>/sourcedata/setup/sub-033/ses-01/sub-033_ses-01_task-main_trials"""
    folder = config.DATA_DIR / "sourcedata" / "setup" / f"sub-{participant}"
    if config.USE_SESSIONS:
        folder = folder / f"ses-{session}"
    return folder / f"{bids.name_prefix(participant, session)}_task-main_trials"


def check_files(participant, session):
    """The text file with the check results and the PNG of the check figure."""
    stem = file_stem(participant, session)
    return (stem.parent / (stem.name + "_check.txt"), stem.parent / (stem.name + "_check.png"))


def write_report(participant, session, lines):
    """Add the lines (with the date and time) to the participant's check file; returns its path."""
    path = check_files(participant, session)[0]
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"--- {saving.now().isoformat(timespec='seconds')}\n" + "\n".join(lines) + "\n")
    return path


def order_text(rows):
    """A trial order as one line of text, to compare sequences."""
    return " ".join(f"{r['condition'][0]}{bids.tsv_value(r['t1'])}-{bids.tsv_value(r['t2'])}"
                    for r in rows)


def existing_orders():
    """The trial orders of all sequences saved so far."""
    folder = config.DATA_DIR / "sourcedata" / "setup"
    return {order_text([{k: (None if v == "n/a" else v) for k, v in r.items()} for r in bids.read_tsv(p)])
            for p in folder.glob("**/*_task-main_trials.tsv")}


def load(participant, session):
    """The saved sequence and its information, checked again (ValueError if a criterion fails)."""
    tsv, info_path = paths(participant, session)
    info = json.loads(info_path.read_text(encoding="utf-8"))
    trial_list = []
    for row in bids.read_tsv(tsv):
        trial = {c: row[c] for c in COLUMNS}
        for c in INT_COLUMNS:
            trial[c] = None if trial[c] == "n/a" else int(trial[c])
        trial_list.append(trial)
    setup = {"pairs": {c: [tuple(p) for p in info["pairs"][c]] for c in sequences.CONDITIONS},
             "first_condition": info["first_condition"]}
    summary = sequences.check_learning_trials(trial_list, setup)
    return trial_list, info, summary


def make_and_save(participant, session, group):
    """Make a new sequence, check it, save it. Returns its info."""
    setup = sequences.assignment(group)
    taken = existing_orders()
    while True:
        seed = secrets.randbits(32)                 # a new random seed for every participant
        trial_list = sequences.learning_trials(group, seed=seed)
        if order_text(trial_list) not in taken:
            break
    summary = sequences.check_learning_trials(trial_list, setup)   # ValueError if a criterion fails
    tsv, info_path = paths(participant, session)
    tsv.parent.mkdir(parents=True, exist_ok=True)
    bids.write_tsv(tsv, trial_list, COLUMNS)
    saving.save_json(info_path, {
        "participant": participant, "session": session, "group": group, "seed": seed,
        "pair_sets": config.PAIR_SETS, "pairs": setup["pairs"],
        "first_condition": setup["first_condition"],
        "created": saving.now().isoformat(timespec="seconds"),
        "check_summary": summary,
        "settings": {k: getattr(config, k) for k in ("LEARNING_MINIBLOCKS", "SAME_CONDITION_IN_A_ROW",
                                                     "OMISSION_EARLIEST_TRIAL", "PAIR_SETS")},
        "columns": COLUMN_DESCRIPTIONS})


def prepare(participant, session, group=None):
    """The participant's sequence: made and saved if there is none yet, else the saved one.
    Always read back from the file and checked. Returns a dict: ok (True/False), status ("new"
    or "existing"), trials, info, summary, error (text if not ok), report (the lines also
    written to the check file)."""
    tsv, info_path = paths(participant, session)
    status = "existing" if tsv.exists() or info_path.exists() else "new"
    try:
        if status == "new":
            make_and_save(participant, session, group or suggested_group(participant))
        trial_list, info, summary = load(participant, session)   # exactly as it will be run
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as error:
        report = [f"CHECK FAILED ({status} trial list): {type(error).__name__}: {error}", f"  {tsv}"]
        write_report(participant, session, report)
        return {"ok": False, "status": status, "trials": None, "info": None, "summary": None,
                "error": f"{type(error).__name__}: {error}", "report": report}
    report = [f"Sequence: {status} ({'made now' if status == 'new' else 'saved earlier, reused'}), "
              f"all checks passed",
              f"  group {info['group']}, {info['first_condition']} first, seed {info['seed']}, "
              f"created {info['created']}"]
    if group and info["group"] != group:
        report.append(f"  NOTE: the saved sequence is group {info['group']}, not {group}")
    for condition in sequences.CONDITIONS:
        n = summary[condition]["per_pair"]
        report.append(f"  {condition}: each of the 4 trial types {n['pair']} x both targets, "
                      f"{n['t1_omitted']} x T1 omitted, {n['t2_omitted']} x T2 omitted")
    report.append(f"  {tsv}")
    write_report(participant, session, report)
    return {"ok": True, "status": status, "trials": trial_list, "info": info, "summary": summary,
            "error": None, "report": report}
