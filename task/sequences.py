"""Pairs and the trial list of the learning phase (no PsychoPy).

A pair is (T1, T2): the position of target 1 predicts the position of target 2. Each condition
(conscious, nonconscious) has its own set of four pairs; the two sets together use each of the
16 positions once. Positions use the 2022 numbering (geometry.py).

Learning phase (decided with the user, Dec 4, 2026):
- Miniblocks of 17 trials over the 4 pairs of one condition. Every transition between pairs
  (A->A, A->B, ..., D->D, 16 in all) occurs exactly once, so the previous trial does not
  predict the next one; only T1 -> T2 within a trial is learnable. 16 transitions need 17
  trials; the first trial is the lead-in.
- 2 omissions per miniblock, one with T1 omitted and one with T2 omitted, from different pairs.
  An omission is a pair trial with one target left out (same timing), so the transitions stay
  balanced. Over every 4 miniblocks of a condition, each pair has its T1 omitted once and its T2
  omitted once. No omission in the first OMISSION_EARLIEST_TRIAL - 1 trials of a miniblock.
- The first trial of a miniblock is a random pair; then the order is a random walk over the
  transitions not used yet. Such an order ends with the pair it began with, so that pair occurs
  5 times, the others 4 times. Every pair starts the same number of miniblocks (in random
  order), so every participant sees every pair equally often.
- The list is made, checked and saved per participant at the start of the learning phase
  (sequence_files.py).
- LEARNING_MINIBLOCKS per condition; the conditions take turns every SAME_CONDITION_IN_A_ROW
  miniblocks (C C N N ...). No announcement of the switch (user).

Counterbalancing groups 1-4 (as in experiment/blinkeeg/duplets.py):
    group  set in conscious miniblocks   first condition
    1      first set                     conscious
    2      first set                     nonconscious
    3      second set                    conscious
    4      second set                    nonconscious
"""
import random

import config

# Lydia's sets (eegpy/params.py) are numbered clockwise from 12 o'clock; converted to the 2022
# numbering with p -> 9 - p (1-8) and p -> 25 - p (9-16) (see NOTES.md, Conventions).
EEGPY_SETS = {"A": [(1, 4), (7, 13), (10, 6), (16, 11)],
              "B": [(2, 12), (8, 5), (9, 14), (15, 3)]}


def from_eegpy_numbering(p):
    """Position number in eegpy -> 2022 numbering (same screen location)."""
    return 9 - p if p <= 8 else 25 - p


PAIR_SETS = {
    # Lydia's sets A and B, converted to the 2022 numbering
    "matched": tuple([(from_eegpy_numbering(a), from_eegpy_numbering(b)) for a, b in EEGPY_SETS[s]]
                     for s in ("A", "B")),
    # the 2022 pairs: first set conscious, second nonconscious in 2022 (NOTES.md)
    "published": ([(1, 10), (8, 14), (9, 5), (16, 2)],
                  [(3, 11), (7, 6), (12, 15), (13, 4)]),
}

CONDITIONS = ("conscious", "nonconscious")
GROUPS = (1, 2, 3, 4)
MINIBLOCK_LENGTH = 17           # 4 x 4 transitions + 1


def check_sets(set1, set2):
    """Two sets of four pairs that together use every position exactly once."""
    for s in (set1, set2):
        if len(s) != 4 or any(t1 == t2 for t1, t2 in s):
            raise ValueError(f"a set needs 4 pairs with T1 != T2, got {s}")
    used = sorted(p for s in (set1, set2) for pair in s for p in pair)
    if used != list(range(1, config.N_POSITIONS + 1)):
        raise ValueError(f"the two sets must use every position once, used {used}")


def assignment(group, sets=None):
    """Which pairs belong to which condition, and which condition comes first."""
    if group not in GROUPS:
        raise ValueError(f"counterbalancing group must be 1-4, got {group}")
    first, second = PAIR_SETS[sets or config.PAIR_SETS]
    check_sets(first, second)
    conscious, nonconscious = (first, second) if group in (1, 2) else (second, first)
    return {"pairs": {"conscious": list(conscious), "nonconscious": list(nonconscious)},
            "first_condition": "conscious" if group in (1, 3) else "nonconscious"}


def balanced_order(rng, start, n=4):
    """A random order of pair indices 0..n-1 of length n*n + 1 that begins with pair index
    start and in which every transition (i -> j, including i -> i) occurs exactly once.
    Such an order always ends with the pair it began with, so the starting pair occurs n + 1
    times and every other pair n times."""
    while True:
        # random walk over the unused transitions; start again if it gets stuck early
        unused = {i: list(range(n)) for i in range(n)}
        order = [start]
        while unused[order[-1]]:
            nxt = rng.choice(unused[order[-1]])
            unused[order[-1]].remove(nxt)
            order.append(nxt)
        if len(order) == n * n + 1:
            return order


def omission_plan(rng, n_miniblocks):
    """For each miniblock of one condition: (pair whose T1 is omitted, pair whose T2 is omitted).
    In every round of 4 miniblocks each pair has T1 omitted once and T2 omitted once, never both
    in the same miniblock."""
    plan = []
    while len(plan) < n_miniblocks:
        p = rng.sample(range(4), 4)                     # a new random rotation for every round
        plan += [(p[k], p[(k + 2) % 4]) for k in range(4)]
    return plan[:n_miniblocks]


def start_plan(rng, n_miniblocks):
    """The starting pair (index 0-3) of each miniblock of one condition: every pair starts
    equally often, in random order. The starting pair occurs 5 times in its miniblock (the
    others 4), so this gives every pair the same number of trials per participant."""
    if n_miniblocks % 4:
        raise ValueError("LEARNING_MINIBLOCKS must be a multiple of 4")
    starts = list(range(4)) * (n_miniblocks // 4)
    rng.shuffle(starts)
    return starts


def make_miniblock(rng, pairs, start, t1_omitted, t2_omitted):
    """17 trials of one condition. pairs: the 4 (T1, T2) pairs; start: index of the first pair;
    t1_omitted, t2_omitted: indices of the pairs that get one T1-omitted and one T2-omitted
    trial."""
    order = balanced_order(rng, start)
    trials = [{"pair": i + 1, "expected_t1": pairs[i][0], "expected_t2": pairs[i][1],
               "t1": pairs[i][0], "t2": pairs[i][1], "kind": "pair"} for i in order]
    earliest = config.OMISSION_EARLIEST_TRIAL - 1       # index of the earliest allowed trial
    for pair_index, kind, target in ((t1_omitted, "t1_omitted", "t1"),
                                     (t2_omitted, "t2_omitted", "t2")):
        # one of this pair's trials (not too early, not already an omission) loses a target
        candidates = [k for k, i in enumerate(order)
                      if i == pair_index and k >= earliest and trials[k]["kind"] == "pair"]
        k = rng.choice(candidates)
        trials[k]["kind"] = kind
        trials[k][target] = None
    return trials


def condition_order(first, n_miniblocks):
    """Condition of every miniblock: SAME_CONDITION_IN_A_ROW of one, then of the other, ..."""
    second = CONDITIONS[1] if first == CONDITIONS[0] else CONDITIONS[0]
    run = config.SAME_CONDITION_IN_A_ROW
    return [(first, second)[(k // run) % 2] for k in range(2 * n_miniblocks)]


def learning_trials(group, seed=None, sets=None):
    """The whole learning phase as a list of trial dicts (in order). seed: for a reproducible
    list (store it with the data). Every trial: miniblock (1-16), trial (1-17 within the
    miniblock), condition, pair (1-4 within the condition), kind ("pair", "t1_omitted",
    "t2_omitted"), t1 and t2 (shown positions, None if omitted), expected_t1, expected_t2."""
    rng = random.Random(seed)
    setup = assignment(group, sets)
    n = config.LEARNING_MINIBLOCKS
    plans = {c: omission_plan(rng, n) for c in CONDITIONS}
    starts = {c: start_plan(rng, n) for c in CONDITIONS}
    used = {c: 0 for c in CONDITIONS}                   # miniblocks of each condition so far
    trial_list = []
    for number, condition in enumerate(condition_order(setup["first_condition"], n), start=1):
        t1_omitted, t2_omitted = plans[condition][used[condition]]
        start = starts[condition][used[condition]]
        used[condition] += 1
        miniblock = make_miniblock(rng, setup["pairs"][condition], start, t1_omitted, t2_omitted)
        for k, trial in enumerate(miniblock, start=1):
            trial.update(miniblock=number, trial=k, condition=condition)
            trial_list.append(trial)
    return trial_list


def check_learning_trials(trial_list, setup):
    """Check a participant's learning-phase list against all criteria; raises ValueError with
    the first problem found. setup: assignment() of the participant's group. Returns a
    summary per condition."""
    n = config.LEARNING_MINIBLOCKS
    miniblocks = {}
    for t in trial_list:
        miniblocks.setdefault(t["miniblock"], []).append(t)
    if sorted(miniblocks) != list(range(1, 2 * n + 1)):
        raise ValueError(f"needs miniblocks 1-{2 * n}, got {sorted(miniblocks)}")
    expected_conditions = condition_order(setup["first_condition"], n)
    all_transitions = [(i, j) for i in range(1, 5) for j in range(1, 5)]
    per_condition = {c: [] for c in CONDITIONS}       # (start pair, omitted pairs) per miniblock
    for number in sorted(miniblocks):
        mb = miniblocks[number]
        where = f"miniblock {number}"
        if [t["trial"] for t in mb] != list(range(1, MINIBLOCK_LENGTH + 1)):
            raise ValueError(f"{where}: trials must be 1-{MINIBLOCK_LENGTH} in order")
        condition = expected_conditions[number - 1]
        if any(t["condition"] != condition for t in mb):
            raise ValueError(f"{where}: should be {condition} throughout")
        # every transition between pairs exactly once
        order = [t["pair"] for t in mb]
        if sorted(zip(order, order[1:])) != all_transitions:
            raise ValueError(f"{where}: transitions between pairs not each exactly once")
        # positions: the condition's pairs, with the omitted target left out
        pairs = setup["pairs"][condition]
        for t in mb:
            expected = tuple(pairs[t["pair"] - 1])
            if (t["expected_t1"], t["expected_t2"]) != expected:
                raise ValueError(f"{where}, trial {t['trial']}: pair {t['pair']} is not {expected}")
            shown = (None if t["kind"] == "t1_omitted" else expected[0],
                     None if t["kind"] == "t2_omitted" else expected[1])
            if t["kind"] not in ("pair", "t1_omitted", "t2_omitted") or (t["t1"], t["t2"]) != shown:
                raise ValueError(f"{where}, trial {t['trial']}: wrong kind or positions")
        # one T1- and one T2-omission, from different pairs, not too early
        kinds = [t["kind"] for t in mb]
        if kinds.count("t1_omitted") != 1 or kinds.count("t2_omitted") != 1:
            raise ValueError(f"{where}: needs exactly one T1- and one T2-omission")
        if any(t["kind"] != "pair" for t in mb[:config.OMISSION_EARLIEST_TRIAL - 1]):
            raise ValueError(f"{where}: omission before trial {config.OMISSION_EARLIEST_TRIAL}")
        omitted = {t["kind"]: t["pair"] for t in mb if t["kind"] != "pair"}
        if omitted["t1_omitted"] == omitted["t2_omitted"]:
            raise ValueError(f"{where}: both omissions from the same pair")
        per_condition[condition].append((order[0], omitted))
    summary = {}
    for condition, blocks in per_condition.items():
        # every round of 4 miniblocks: each pair's T1 and T2 omitted once
        for k in range(0, n, 4):
            for kind in ("t1_omitted", "t2_omitted"):
                if sorted(o[kind] for _, o in blocks[k:k + 4]) != [1, 2, 3, 4]:
                    raise ValueError(f"{condition}, miniblocks {k + 1}-{k + 4} of the condition: "
                                     f"{kind} not once per pair")
        # every pair starts equally many miniblocks -> same number of trials per pair
        starts = [s for s, _ in blocks]
        if any(starts.count(p) != n // 4 for p in range(1, 5)):
            raise ValueError(f"{condition}: pairs do not start equally many miniblocks")
        trials = [t for t in trial_list if t["condition"] == condition]
        counts = {kind: [sum(1 for t in trials if t["pair"] == p and t["kind"] == kind)
                         for p in range(1, 5)]
                  for kind in ("pair", "t1_omitted", "t2_omitted")}
        if any(len(set(c)) != 1 for c in counts.values()):
            raise ValueError(f"{condition}: trial counts differ between pairs: {counts}")
        summary[condition] = {"miniblocks": len(blocks),
                              "per_pair": {kind: c[0] for kind, c in counts.items()}}
    return summary


if __name__ == "__main__":
    # print an example list and its summary: python sequences.py
    example = learning_trials(group=1, seed=1)
    print(check_learning_trials(example, assignment(1)))
    for t in example[:MINIBLOCK_LENGTH * 2]:
        print(t["miniblock"], t["trial"], t["condition"], t["pair"], t["kind"], t["t1"], t["t2"])
