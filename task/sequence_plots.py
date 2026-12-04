"""Plots of a participant's trial sequence, for the experimenter, before the main task starts
(matplotlib, no PsychoPy).

One figure; one row per condition, plus the order of the whole session at the bottom:
1. transitions between trial types A-D (type of trial n -> type of trial n + 1, within
   miniblocks), summed over the condition's miniblocks: every cell must be the same (8 with 8
   miniblocks);
2. trials per type: both targets, T1 only (T2 omitted), T2 only (T1 omitted) (equal in every
   row);
3. session order: one column per miniblock (condition by color), trials with one target marked
   where they are; none above the dashed line (first trials of a miniblock).
The figure must not give anything away if the participant sees it (user, Dec 4, 2026): no
target positions, no "pair", no "conscious"/"nonconscious", no "omitted". The conditions are
called condition 1 (= conscious, weak mask) and condition 2 (= nonconscious, strong mask), the
four trial types of a condition A-D.

Only saved, never shown on screen (user, Dec 4, 2026), next to the participant's trial list:
    BlinkEEG_data/sourcedata/setup/sub-033/ses-01/sub-033_ses-01_task-main_trials_check.png
"""

import config
import sequences

COLOURS = {"conscious": "#257de0", "nonconscious": "#f47230"}   # as in plots.py (blue, orange)
LIGHT = {"conscious": "#cfe2f8", "nonconscious": "#fcdcc5"}
CMAPS = {"conscious": "Blues", "nonconscious": "Oranges"}
GREY = "#666666"
KINDS = ["pair", "t2_omitted", "t1_omitted"]   # in the order of KIND_LABELS
KIND_LABELS = ["both targets", "T1 only", "T2 only"]
NAMES = {"conscious": "condition 1", "nonconscious": "condition 2"}   # neutral names
TYPES = ["A", "B", "C", "D"]          # neutral names for the four trial types of a condition


def table(ax, values, row_labels, col_labels, cmap, title, xlabel=None, ylabel=None):
    """A small table of counts as colored cells with the number in each cell."""
    ax.imshow(values, cmap=cmap, vmin=0, vmax=max(max(r) for r in values) * 1.6, aspect="auto")
    for i, row in enumerate(values):
        for j, v in enumerate(row):
            ax.text(j, i, str(v), ha="center", va="center", fontsize=10)
    ax.set_xticks(range(len(col_labels)), col_labels, fontsize=8)
    ax.set_yticks(range(len(row_labels)), row_labels, fontsize=8)
    ax.tick_params(length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=9)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9)
    ax.set_title(title, fontsize=10)


def transitions(trial_list, condition):
    """4 x 4 counts: type of trial n (row) -> type of trial n + 1 (column), within miniblocks."""
    counts = [[0] * 4 for _ in range(4)]
    trials = [t for t in trial_list if t["condition"] == condition]
    for a, b in zip(trials, trials[1:]):
        if a["miniblock"] == b["miniblock"]:
            counts[a["pair"] - 1][b["pair"] - 1] += 1
    return counts


def plot_order(ax, trial_list):
    """Panel 4: the session, one column per miniblock, omissions at their trial."""
    miniblocks = sorted({t["miniblock"] for t in trial_list})
    for t in trial_list:
        ax.add_patch(plots_rect(t["miniblock"], t["trial"], LIGHT[t["condition"]]))
    for kind, marker, label in (("t2_omitted", "v", "T1 only"), ("t1_omitted", "^", "T2 only")):
        omitted = [t for t in trial_list if t["kind"] == kind]
        ax.scatter([t["miniblock"] for t in omitted], [t["trial"] for t in omitted], marker=marker,
                   s=45, color=[COLOURS[t["condition"]] for t in omitted], edgecolors="black",
                   linewidths=0.6, zorder=3)
        ax.scatter([], [], marker=marker, s=45, color="white", edgecolors="black",
                   linewidths=0.6, label=label)                  # legend entry, color-neutral
    ax.axhline(config.OMISSION_EARLIEST_TRIAL - 0.5, color=GREY, linestyle="--", linewidth=1)
    ax.set_xlim(0.5, len(miniblocks) + 0.5)
    ax.set_ylim(sequences.MINIBLOCK_LENGTH + 0.5, 0.5)            # trial 1 at the top
    ax.set_xticks(miniblocks, [f"{m}\n{NAMES[trial_list[(m - 1) * sequences.MINIBLOCK_LENGTH]['condition']][-1]}"
                               for m in miniblocks], fontsize=8)
    ax.set_yticks([1, 5, 10, 15, sequences.MINIBLOCK_LENGTH])
    ax.set_xlabel("Miniblock (and its condition, 1 or 2)", fontsize=9)
    ax.set_ylabel("Trial in miniblock", fontsize=9)
    ax.legend(fontsize=8, frameon=False, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_title("Session order: trials with one target (none above the dashed line)", fontsize=10)


def plots_rect(x, y, colour):
    from matplotlib.patches import Rectangle
    return Rectangle((x - 0.45, y - 0.5), 0.9, 1, facecolor=colour, edgecolor="white", linewidth=0.5)


def sequence_figure(trial_list, title):
    """The whole figure (see the module docstring)."""
    # a Figure without pyplot: it is only saved, never opened in a window
    from matplotlib.figure import Figure
    fig = Figure(figsize=(12, 10))
    grid = fig.add_gridspec(3, 2, height_ratios=[1, 1, 1.2])
    for row, condition in enumerate(sequences.CONDITIONS):
        counts = transitions(trial_list, condition)
        table(fig.add_subplot(grid[row, 0]), counts, TYPES, TYPES, CMAPS[condition],
              f"{NAMES[condition]}: transitions between trial types\n(all cells should be equal)",
              xlabel="next trial", ylabel="trial")
        per_type = [[sum(1 for t in trial_list if t["condition"] == condition
                         and t["pair"] == p and t["kind"] == k) for k in KINDS] for p in range(1, 5)]
        table(fig.add_subplot(grid[row, 1]), per_type, TYPES, KIND_LABELS, CMAPS[condition],
              f"{NAMES[condition]}: trials per type\n(all rows should be equal)", ylabel="trial type")
    plot_order(fig.add_subplot(grid[2, :]), trial_list)
    fig.suptitle(title, fontsize=11)
    fig.tight_layout()
    return fig


def save(trial_list, info, path):
    """Make the figure and save it as a PNG at path (it is not shown on screen)."""
    title = (f"{path.stem}: group {info['group']}, {NAMES[info['first_condition']]} first, "
             f"seed {info['seed']}, made {info['created']} - all checks passed")
    sequence_figure(trial_list, title).savefig(path, dpi=110)
    return path
