"""The PsychoPy window and the stimuli."""
from psychopy import monitors, visual

import config
import geometry


def grey(level):
    """A grey level 0-255 as an RGB color (used with colorSpace="rgb255")."""
    return [level, level, level]


def make_monitor():
    """The physical monitor, so PsychoPy can turn degrees into pixels."""
    mon = monitors.Monitor("blinkeeg", width=config.MONITOR_WIDTH_CM,
                           distance=config.VIEWING_DISTANCE_CM)
    mon.setSizePix(config.WINDOW_SIZE)   # screen width in pixels and cm -> pixels per degree
    return mon


def open_window():
    """The window; all sizes and positions are in degrees of visual angle."""
    win = visual.Window(size=config.WINDOW_SIZE, fullscr=config.FULLSCREEN, screen=config.SCREEN,
                        monitor=make_monitor(), units="deg",
                        color=grey(config.BACKGROUND), colorSpace="rgb255")
    win.mouseVisible = False            # hide the mouse cursor
    return win


def make_rect(win, **kwargs):
    """A filled rectangle without an outline."""
    # **kwargs passes on any further settings (size, position, color) to visual.Rect
    return visual.Rect(win, lineColor=None, colorSpace="rgb255", **kwargs)


def make_fixation(win):
    """The fixation cross: a horizontal and a vertical line."""
    colour = grey(config.FIX_GREY)
    horizontal = make_rect(win, width=2 * config.FIX_ARM, height=config.FIX_WIDTH, fillColor=colour)
    vertical = make_rect(win, width=config.FIX_WIDTH, height=2 * config.FIX_ARM, fillColor=colour)
    return [horizontal, vertical]


def make_target(win):
    """The target square. Its position is set when it is drawn."""
    # one square is enough: draw_target() moves it to the trial's position
    return make_rect(win, width=config.TARGET_SIZE, height=config.TARGET_SIZE,
                     fillColor=grey(config.TARGET_GREY))


def make_mask(win):
    """Four rectangles around each of the 16 positions (strongest mask until the contrast is set)."""
    # 16 positions x 4 rectangles = 64 rectangles, all drawn in every mask frame
    return [make_rect(win, pos=(x, y), width=w, height=h, fillColor=grey(mask_grey(1)))
            for p in range(1, config.N_POSITIONS + 1)
            for (x, y, w, h) in geometry.mask_rects(p)]


def make_question(win):
    """The visibility question, just above the fixation cross."""
    return visual.TextStim(win, text="Seen?", pos=(0, config.QUESTION_Y), height=config.TEXT_HEIGHT,
                           color=grey(config.TEXT_GREY), colorSpace="rgb255")


def make_placeholders(win):
    """The 16 circular placeholders for the localization answer."""
    return [visual.Circle(win, radius=config.PLACEHOLDER_RADIUS, edges=64, pos=geometry.position_xy(p),
                          fillColor=grey(config.PLACEHOLDER_GREY), lineColor=None, colorSpace="rgb255")
            for p in range(1, config.N_POSITIONS + 1)]


def make_cursor(win):
    """The cursor for the localization answer: a dot moved with the mouse."""
    return visual.Circle(win, radius=config.CURSOR_RADIUS, edges=32,
                         fillColor=grey(config.CURSOR_GREY), lineColor=None, colorSpace="rgb255")


def make_prompt(win):
    """A short question above the fixation cross (e.g. "1?"); its text is set when it is used."""
    return visual.TextStim(win, text="", pos=(0, config.QUESTION_Y), height=config.TEXT_HEIGHT,
                           color=grey(config.TEXT_GREY), colorSpace="rgb255")


PHOTODIODE_CORNERS = {"bottom_left": (-1, -1), "bottom_right": (1, -1),
                      "top_left": (-1, 1), "top_right": (1, 1)}


def make_photodiode(win):
    """The photodiode square, flush with a corner of the screen, or None if PHOTODIODE is off.
    It is placed in "height" units (screen height = 1), so it sits exactly in the corner
    whatever the screen size; its side is PHOTODIODE_SIZE_CM on the monitor."""
    if not config.PHOTODIODE:
        return None
    if config.PHOTODIODE_CORNER not in PHOTODIODE_CORNERS:
        raise ValueError(f"PHOTODIODE_CORNER must be one of {list(PHOTODIODE_CORNERS)}")
    # size: PHOTODIODE_SIZE_CM as a fraction of the screen height
    width_px, height_px = config.WINDOW_SIZE
    screen_height_cm = config.MONITOR_WIDTH_CM * height_px / width_px
    side = config.PHOTODIODE_SIZE_CM / screen_height_cm          # in screen heights
    # position: in "height" units the screen runs from -aspect/2 to +aspect/2 horizontally
    # and from -0.5 to +0.5 vertically; the square's center is half its side in from the edges
    aspect = win.size[0] / win.size[1]
    sx, sy = PHOTODIODE_CORNERS[config.PHOTODIODE_CORNER]
    return make_rect(win, units="height", width=side, height=side,
                     pos=(sx * (aspect / 2 - side / 2), sy * (0.5 - side / 2)),
                     fillColor=grey(config.PHOTODIODE_GREY))


def make_stimuli(win):
    """All stimuli, created once. Returns a dict."""
    return {"fixation": make_fixation(win),
            "target": make_target(win),
            "mask": make_mask(win),
            "question": make_question(win),
            "photodiode": make_photodiode(win),
            "placeholders": make_placeholders(win),
            "cursor": make_cursor(win),
            "prompt": make_prompt(win)}


def mask_grey(contrast):
    """Grey level of the mask: the background at contrast 0 (invisible), MASK_END_GREY at
    contrast 1 (strongest mask)."""
    return config.BACKGROUND + contrast * (config.MASK_END_GREY - config.BACKGROUND)


def set_mask_contrast(stim, contrast):
    """Set the mask contrast (between 0 and 1)."""
    # all 64 rectangles get the same grey; set once per trial, before the trial starts
    for r in stim["mask"]:
        r.fillColor = grey(mask_grey(contrast))


def draw_fixation(stim):
    """Draw the fixation cross (its two lines)."""
    for part in stim["fixation"]:
        part.draw()


def draw_target(stim, p):
    """Draw the target at position p (1-16)."""
    stim["target"].pos = geometry.position_xy(p)
    stim["target"].draw()


def draw_photodiode(stim):
    """Light up the photodiode square (does nothing if PHOTODIODE is off)."""
    if stim["photodiode"] is not None:
        stim["photodiode"].draw()


def draw_mask(stim):
    """Draw the mask around all 16 positions (whatever the target position)."""
    for r in stim["mask"]:
        r.draw()


def draw_placeholders(stim):
    for circle in stim["placeholders"]:
        circle.draw()
