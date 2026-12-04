"""BIDS naming and dataset files (no PsychoPy).

The data folder (config.DATA_DIR) is a BIDS dataset:

    BlinkEEG_data/
        dataset_description.json, README, participants.tsv, participants.json
        sub-033/
            ses-01/                                    (only if config.USE_SESSIONS)
                sub-033_ses-01_scans.tsv               (file name + start time of each run)
                beh/
                    sub-033_ses-01_task-calibration_run-1_beh.tsv    (one row per trial)
                    sub-033_ses-01_task-calibration_run-1_beh.json   (column descriptions + run info)

Labels may only contain letters and digits. Each new run of a task gets the next run number,
so nothing is ever overwritten. Missing values are written as n/a.
"""
import json

import config
import saving

# columns of participants.tsv, and their descriptions for participants.json
PARTICIPANT_COLUMNS = ["participant_id", "age", "sex", "handedness"]
PARTICIPANT_DESCRIPTIONS = {
    "age": {"Description": "Age of the participant", "Units": "year"},
    "sex": {"Description": "Sex of the participant as reported by the participant",
            "Levels": {"female": "female", "male": "male", "other": "other"}},
    "handedness": {"Description": "Handedness of the participant as reported by the participant",
                   "Levels": {"right": "right", "left": "left", "ambidextrous": "ambidextrous"}},
}


# ------------------------------------------------------------------ labels
def valid_participant(code):
    """A participant code: exactly PARTICIPANT_DIGITS digits (e.g. 033)."""
    # isascii(): isdigit() alone would also accept digits of other scripts (e.g. Arabic)
    return code.isdigit() and code.isascii() and len(code) == config.PARTICIPANT_DIGITS


def valid_session(label):
    """A session label: exactly SESSION_DIGITS digits (e.g. 01)."""
    return label.isdigit() and label.isascii() and len(label) == config.SESSION_DIGITS


def existing_sessions(participant):
    """Session labels this participant already has data for, e.g. ['01']."""
    folder = config.DATA_DIR / f"sub-{participant}"
    # folder names ses-01, ses-02, ... -> ["01", "02", ...]
    return sorted(p.name[4:] for p in folder.glob("ses-*") if p.is_dir())


# ------------------------------------------------------------------ paths
def subject_dir(participant, session):
    """The participant's folder, e.g. .../sub-033/ses-01 (or .../sub-033 without sessions)."""
    path = config.DATA_DIR / f"sub-{participant}"
    return path / f"ses-{session}" if config.USE_SESSIONS else path


def name_prefix(participant, session):
    """e.g. sub-033_ses-01 (or sub-033 without sessions)."""
    return f"sub-{participant}_ses-{session}" if config.USE_SESSIONS else f"sub-{participant}"


def next_run(participant, session, task, datatype="beh"):
    """The first run number of this task that does not exist yet."""
    folder = subject_dir(participant, session) / datatype
    # count up until no file of that run exists, so an earlier run is never overwritten
    run = 1
    while list(folder.glob(f"{name_prefix(participant, session)}_task-{task}_run-{run}_*")):
        run += 1
    return run


def run_stem(participant, session, task, run, datatype="beh"):
    """Path without suffix, e.g. .../beh/sub-033_ses-01_task-calibration_run-1"""
    folder = subject_dir(participant, session) / datatype
    folder.mkdir(parents=True, exist_ok=True)      # create the folders if needed
    return folder / f"{name_prefix(participant, session)}_task-{task}_run-{run}"


# ------------------------------------------------------------------ TSV files
def tsv_value(value):
    """A value as text for a TSV file: missing -> n/a, True/False -> 1/0."""
    if value is None or value == "":
        return "n/a"
    if isinstance(value, bool):
        return "1" if value else "0"
    return str(value)


def write_tsv(path, rows, columns):
    """rows: list of dicts; columns: the keys to write, in this order."""
    # a header line, then one line per row; values separated by tabs
    lines = ["\t".join(columns)]
    lines += ["\t".join(tsv_value(row.get(c)) for c in columns) for row in rows]
    saving.write_atomic(path, "\n".join(lines) + "\n")


def read_tsv(path):
    """The rows of a TSV file as a list of dicts (empty list if the file does not exist)."""
    if not path.exists():
        return []
    header, *lines = path.read_text(encoding="utf-8").splitlines()
    columns = header.split("\t")
    return [dict(zip(columns, line.split("\t"))) for line in lines if line]


# ------------------------------------------------------------------ dataset files
def write_json_if_missing(path, data):
    """Write a JSON file only if it does not exist yet (never changes an existing one)."""
    if not path.exists():
        saving.save_json(path, data)


def prepare_dataset():
    """Create the dataset-level files if they do not exist yet."""
    root = config.DATA_DIR
    root.mkdir(parents=True, exist_ok=True)
    write_json_if_missing(root / "dataset_description.json",
                          {"Name": config.DATASET_NAME, "BIDSVersion": config.BIDS_VERSION,
                           "DatasetType": "raw"})
    write_json_if_missing(root / "participants.json", PARTICIPANT_DESCRIPTIONS)
    if not (root / "README").exists():
        saving.write_atomic(root / "README", f"{config.DATASET_NAME}: masked sequence learning task "
                                             "with EEG. Raw data in BIDS format.\n")


def add_participant(participant, age, sex, handedness):
    """Add the participant to participants.tsv. A participant who is already listed keeps the
    first entry; returns a message if the new values differ from it (else None)."""
    path = config.DATA_DIR / "participants.tsv"
    rows = read_tsv(path)
    new = {"participant_id": f"sub-{participant}", "age": age, "sex": sex, "handedness": handedness}
    new = {k: tsv_value(v) for k, v in new.items()}
    # already listed (e.g. a second session)? Then leave the file as it is.
    for row in rows:
        if row["participant_id"] == new["participant_id"]:
            if row != new:
                return f"sub-{participant} is already in participants.tsv with {row}; kept as it is."
            return None
    write_tsv(path, rows + [new], PARTICIPANT_COLUMNS)
    return None


def add_scan(participant, session, data_file, acq_time):
    """Add a data file and its start time to the participant's scans.tsv."""
    folder = subject_dir(participant, session)
    path = folder / f"{name_prefix(participant, session)}_scans.tsv"
    relative = data_file.relative_to(folder).as_posix()
    # file names are relative to the participant's (session) folder, as BIDS requires
    rows = [r for r in read_tsv(path) if r["filename"] != relative]
    write_tsv(path, rows + [{"filename": relative, "acq_time": acq_time}], ["filename", "acq_time"])
