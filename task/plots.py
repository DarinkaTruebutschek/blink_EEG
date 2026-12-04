"""Quick-look plots after the calibration run (matplotlib, no PsychoPy).

One figure with three panels:
1. the two staircases: mask contrast per trial, seen (filled) or not seen (open), reversals used
   for the threshold (ringed) and the thresholds (dashed lines); does each staircase settle?
2. histogram of the measured target durations, with the planned duration; were the timings
   as planned?
3. ratings in the target-absent trials; how often was "seen" reported without a target?

Saved as a PNG in the derivatives folder of the BIDS dataset (not in the raw data):
    BlinkEEG_data/derivatives/quicklook/sub-033/ses-01/sub-033_ses-01_task-calibration_run-1_quicklook.png
"""
from matplotlib.ticker import MaxNLocator

import config
import saving

COLOURS = {"a": "#257de0", "b": "#f47230"}   # staircase a (blue), b (orange)
GREY = "#666666"


def quicklook_path(stem):
    """PNG path for the run whose BIDS file stem (path without _beh.tsv) is stem."""
    # derivatives/ holds anything computed from the raw data; quicklook/ is our own subfolder
    root = config.DATA_DIR / "derivatives" / "quicklook"
    relative = stem.relative_to(config.DATA_DIR).parent.parent     # sub-*/ses-*  (without beh/)
    folder = root / relative
    folder.mkdir(parents=True, exist_ok=True)
    # BIDS: every derivatives folder needs its own dataset_description.json
    description = root / "dataset_description.json"
    if not description.exists():
        saving.save_json(description, {
            "Name": config.DATASET_NAME + " quick-look plots", "BIDSVersion": config.BIDS_VERSION,
            "DatasetType": "derivative",
            "GeneratedBy": [{"Name": "BlinkEEG task, plots.py",
                             "Description": "Plots made right after each run"}]})
    return folder / (stem.name + "_quicklook.png")


def plot_staircases(ax, trial_list, stairs, threshold):
    """Panel 1: mask contrast per trial for each staircase."""
    for name, s in stairs.items():
        # the target-present trials of this staircase, in order (the ones that moved it)
        own = [t for t in trial_list if t["staircase"] == name and t["position"] is not None]
        x = [t["number"] for t in own]
        y = [t["contrast"] for t in own]
        colour = COLOURS.get(name, GREY)
        thr = "" if s.threshold() is None else f" (threshold {s.threshold():.3f}, dashed)"
        ax.plot(x, y, color=colour, linewidth=1.5, zorder=1, label=f"staircase {name}{thr}")
        # one dot per trial: filled if seen, white inside if not seen
        for xi, yi, seen in zip(x, y, s.responses):
            ax.scatter(xi, yi, s=30, zorder=2, linewidths=1.5, edgecolors=colour,
                       facecolors=colour if seen else "white")
        # rings around the reversals the threshold is based on
        used = s.reversals[-config.CAL_REVERSALS_USED:]
        ax.scatter([x[i] for i in used], [y[i] for i in used], s=140, zorder=0,
                   facecolors="none", edgecolors=colour, linewidths=1)
        if s.threshold() is not None:
            ax.axhline(s.threshold(), color=colour, linestyle="--", linewidth=1)
    if threshold is not None:
        ax.axhline(threshold, color="black", linestyle="--", linewidth=1.5,
                   label=f"mean threshold {threshold:.3f}")
    # legend entries for the marker meanings
    ax.scatter([], [], s=30, facecolors=GREY, edgecolors=GREY, label="seen")
    ax.scatter([], [], s=30, facecolors="white", edgecolors=GREY, label="not seen")
    ax.scatter([], [], s=140, facecolors="none", edgecolors=GREY,
               label=f"last {config.CAL_REVERSALS_USED} reversals")
    ax.set_xlabel("Trial")
    ax.set_ylabel("Mask contrast")
    ax.set_ylim(-0.05, 1.05)
    ax.set_title("Staircases (target-present trials)")
    ax.legend(fontsize=8, loc="upper right", frameon=False)


def plot_target_durations(ax, trial_list, frames, refresh_hz):
    """Panel 2: histogram of the measured target durations (ms)."""
    durations = [t["durations"]["target"] * 1000 for t in trial_list]
    planned = frames["target"] / refresh_hz * 1000
    frame = 1000 / refresh_hz
    # bins of 1/8 frame, from half a frame below to half a frame above the measured range,
    # so a skipped frame (one whole frame longer) shows as a separate bar
    width = frame / 8
    low = min(durations + [planned]) - frame / 2
    high = max(durations + [planned]) + frame / 2
    bins = [low + i * width for i in range(int((high - low) / width) + 2)]
    ax.hist(durations, bins=bins, color=COLOURS["a"], edgecolor="white", linewidth=1)
    ax.axvline(planned, color="black", linestyle="--", linewidth=1.5,
               label=f"planned {planned:.1f} ms ({frames['target']} frames)")
    dropped = sum(t["frame_drop"] for t in trial_list)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlabel("Measured target duration (ms)")
    ax.set_ylabel("Trials")
    ax.set_title(f"Target duration\n(skipped frame in target, ISI or mask: {dropped} of {len(trial_list)} trials)")
    ax.legend(fontsize=8, frameon=False)


def plot_absent_ratings(ax, trial_list):
    """Panel 3: how often each rating was given when there was no target."""
    absent = [t for t in trial_list if t["position"] is None]
    counts = [sum(t["rating"] == r for t in absent) for r in (1, 2, 3, 4)]
    bars = ax.bar([1, 2, 3, 4], counts, color=COLOURS["a"], width=0.6)
    ax.bar_label(bars, fontsize=9)               # the count above each bar
    seen = sum(counts[1:])
    ax.set_xticks([1, 2, 3, 4])
    ax.set_xlabel("Rating (1 = not seen, 2-4 = seen)")
    ax.set_ylabel("Trials")
    ax.set_ylim(0, max(len(absent), 1) * 1.1)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_title(f"Target-absent trials\nrated as seen: {seen} of {len(absent)}")


def calibration_figure(trial_list, stairs, threshold, frames, refresh_hz, title):
    """The figure with the three panels side by side (the staircase panel twice as wide)."""
    # pyplot is only loaded when a figure is actually made
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(16, 5), gridspec_kw={"width_ratios": [2, 1, 1]})
    plot_staircases(axes[0], trial_list, stairs, threshold)
    plot_target_durations(axes[1], trial_list, frames, refresh_hz)
    plot_absent_ratings(axes[2], trial_list)
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(title)
    fig.tight_layout()
    return fig


def save_and_show(trial_list, stairs, threshold, frames, refresh_hz, stem):
    """Make the figure, save it next to the run (derivatives) and show it if SHOW_PLOTS.
    Returns the PNG path."""
    import matplotlib.pyplot as plt
    fig = calibration_figure(trial_list, stairs, threshold, frames, refresh_hz, stem.name)
    path = quicklook_path(stem)
    fig.savefig(path, dpi=120)
    if config.SHOW_PLOTS:
        plt.show()                               # waits until the plot window is closed
    plt.close(fig)
    return path
