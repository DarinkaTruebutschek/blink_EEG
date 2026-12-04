"""Text screens: instructions and the countdown before the first trial."""
from psychopy import core, event, visual

import config
import stimuli
import texts


def make_text(win, height):
    """A text in the center of the screen; every line is centered (user, Dec 4, 2026)."""
    return visual.TextStim(win, text="", height=height, wrapWidth=config.INSTRUCTION_WRAP,
                           alignText="center", color=stimuli.grey(config.TEXT_GREY),
                           colorSpace="rgb255")


def quit_task(win):
    """Close the window and stop the task."""
    win.close()
    core.quit()


def show_pages(win, pages):
    """Show each page until CONTINUE_KEY is pressed. Escape quits."""
    text = make_text(win, config.INSTRUCTION_HEIGHT)
    for page in pages:
        text.text = page
        text.draw()
        win.flip()
        event.clearEvents()                   # ignore keys pressed before the page appeared
        key = event.waitKeys(keyList=[config.CONTINUE_KEY, config.QUIT_KEY])[0]
        if key == config.QUIT_KEY:
            quit_task(win)
    win.flip()   # clear the screen


def countdown(win):
    """Show the countdown numbers, COUNTDOWN_STEP seconds each."""
    number = visual.TextStim(win, text="", height=config.COUNTDOWN_HEIGHT,
                             color=stimuli.grey(config.TEXT_GREY), colorSpace="rgb255")
    for n in config.COUNTDOWN:
        number.text = n
        number.draw()
        win.flip()
        core.wait(config.COUNTDOWN_STEP)      # the number stays on screen while we wait
    win.flip()


def setup_check(win, ok):
    """The screen after the set-up check of the learning task. The participant may be looking,
    so the large text is neutral ("Please wait for the experimenter."); a small line at the
    bottom tells the experimenter whether the check passed (details in the terminal).
    ok: EXPERIMENTER_KEY continues. Not ok: only Escape (quits)."""
    message = make_text(win, config.INSTRUCTION_HEIGHT)
    message.text = texts.SETUP_DONE
    # small and at the very bottom ("height" units: the screen runs from -0.5 to 0.5)
    status = visual.TextStim(win, text=texts.SETUP_STATUS_OK if ok else texts.SETUP_STATUS_FAILED,
                             units="height", height=0.018, pos=(0, -0.47),
                             color=stimuli.grey(config.TEXT_GREY), colorSpace="rgb255")
    message.draw()
    status.draw()
    win.flip()
    event.clearEvents()
    keys = [config.EXPERIMENTER_KEY, config.QUIT_KEY] if ok else [config.QUIT_KEY]
    if event.waitKeys(keyList=keys)[0] == config.QUIT_KEY:
        quit_task(win)
    win.flip()   # clear the screen

