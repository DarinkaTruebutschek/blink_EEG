"""Answers in the main task: where each target was (localize) and how well it was seen (rate).

The order after a trial is as in 2022: "1?", "2?" (locations), then "Seen 1?", "Seen 2?"
(visibility). Every response time is measured from the onset of the target the question is
about (for an omitted target: from when it would have appeared).

localize(): "1?" or "2?" appears above the fixation cross together with the 16 placeholders.
The participant moves a cursor (a dot) with the mouse onto the placeholder where the target
was and clicks. The cursor starts at a random point inside the ring of placeholders (see
geometry.random_start), so the movement cannot be planned before the question appears.
"""
from psychopy import core, event

import config
import geometry
import screens
import stimuli


def make_mouse(win):
    """The mouse. The system pointer stays hidden; we draw our own cursor (stim["cursor"])."""
    return event.Mouse(visible=False, win=win)


def localize(win, stim, mouse, prompt, target_onset):
    """Ask where a target was. prompt: the question, e.g. "1?". target_onset: flip time of
    the target the question is about (for an omitted target: when it would have appeared).
    Returns a dict: position (1-16, or None if there was no click within
    LOCALIZE_TIME_LIMIT), rt (s from target_onset to the click, None without a click), start
    (x, y of the cursor at the start, deg), click (x, y of the click, deg, None without a
    click), onset (flip time of the question)."""
    stim["prompt"].text = prompt
    start = geometry.random_start()
    mouse.setPos(start)

    event.clearEvents()

    clock = core.Clock()
    win.callOnFlip(clock.reset)                 # the clock starts when the question appears
    onset = None
    # a click is the left button going down. If it is still held down from the previous answer,
    # it has to be released first, so one click cannot answer two questions.
    pressed_before = mouse.getPressed()[0]
    while True:
        # draw the answer screen with the cursor where the mouse is now
        x, y = mouse.getPos()
        stimuli.draw_placeholders(stim)
        stimuli.draw_fixation(stim)
        stim["prompt"].draw()
        stim["cursor"].pos = (x, y)
        stim["cursor"].draw()
        flip_time = win.flip()
        if onset is None:
            onset = flip_time

        if event.getKeys([config.QUIT_KEY]):
            screens.quit_task(win)
        if clock.getTime() > config.LOCALIZE_TIME_LIMIT:     # counted from the question
            return {"position": None, "rt": None, "start": start, "click": None, "onset": onset}

        # a click = the left button goes down (not: is held down)
        pressed = mouse.getPressed()[0]
        if pressed and not pressed_before:
            position, distance = geometry.nearest_position(x, y)
            if distance <= config.CLICK_RADIUS:  # clicks between the placeholders are ignored
                # time from the target to the click = target -> question (both flip times)
                # + question -> click
                rt = (onset - target_onset) + clock.getTime()
                return {"position": position, "rt": rt, "start": start,
                        "click": (x, y), "onset": onset}
        pressed_before = pressed


def rate(win, stim, prompt, target_onset):
    """Ask how well a target was seen. prompt: the question, e.g. "Seen 1?". target_onset: as
    in localize(). The question stays until one of RATING_KEYS (1-4) is pressed (no time
    limit, as in 2022), then for RESPONSE_PAUSE. Returns a dict: rating (1-4), rt (s from
    target_onset to the key press), onset (flip time of the question)."""
    stim["prompt"].text = prompt
    stimuli.draw_fixation(stim)
    stim["prompt"].draw()
    clock = core.Clock()
    win.callOnFlip(clock.reset)                 # the clock starts when the question appears
    onset = win.flip()
    event.clearEvents()                         # ignore keys pressed before the question
    key, t = event.waitKeys(keyList=config.RATING_KEYS + [config.QUIT_KEY], timeStamped=clock)[0]
    if key == config.QUIT_KEY:
        screens.quit_task(win)
    core.wait(config.RESPONSE_PAUSE)            # the question stays on briefly after the key press
    # time from the target to the key press = target -> question (both flip times) + question -> key
    return {"rating": int(key), "rt": (onset - target_onset) + t, "onset": onset}
