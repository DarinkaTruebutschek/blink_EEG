"""Writing files (no PsychoPy). Where and under which names: see bids.py."""
import datetime
import json
import os

import config


def settings():
    """All settings from config.py (upper-case names), as saveable values."""
    # every UPPER-CASE name in config.py is a setting; paths become text, because JSON
    # cannot store a Path
    values = {}
    for name in dir(config):
        if name.isupper():
            value = getattr(config, name)
            values[name] = str(value) if isinstance(value, os.PathLike) else value
    return values


def write_atomic(path, text):
    """Write a file via a temporary file, so it is never left half-written."""
    # write everything to name.tmp, then rename it to name. Renaming is a single step, so if
    # the task crashes while writing, the previous version of the file is still intact.
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def save_json(path, data):
    """Save data (dicts, lists, numbers, text) as a readable JSON file."""
    write_atomic(path, json.dumps(data, indent=2))


def now():
    """The current date and time (local time of the computer)."""
    return datetime.datetime.now()
