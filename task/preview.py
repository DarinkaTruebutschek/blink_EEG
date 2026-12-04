"""Preview of the display (step 1 of the calibration rewrite).

Shows the fixation cross, the target at all 16 positions (with their
numbers), the mask and the photodiode square (if PHOTODIODE is on), so we can check
layout and sizes. Press any key to close.
"""
from psychopy import core, event, visual

import config
import geometry
import stimuli

# the same window and stimuli as in the task
win = stimuli.open_window()
stim = stimuli.make_stimuli(win)
stimuli.set_mask_contrast(stim, 1.0)    # strongest mask, so it is clearly visible

stimuli.draw_fixation(stim)
stimuli.draw_mask(stim)
stimuli.draw_photodiode(stim)
# all 16 targets, each with its number a little further out from the center
for p in range(1, config.N_POSITIONS + 1):
    stimuli.draw_target(stim, p)
    x, y = geometry.position_xy(p)
    visual.TextStim(win, text=str(p), pos=(x * 1.22, y * 1.22), height=0.4,
                    color=[255] * 3, colorSpace="rgb255").draw()
win.flip()                              # show everything drawn above

event.waitKeys()                        # wait for any key
win.close()
core.quit()
