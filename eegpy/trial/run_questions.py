"""Purpose: the questiosn after the trials,same for the letters or mouse condition. 
"""
import random

from psychopy import core

from get_letter import get_letter
from get_location_mouse import get_location_mouse
from get_rating import get_rating
from show_fixation import show_fixation
from text_msg import text_msg


def run_questions(D, P, trial):
    letters = list(P['letters'])
    random.shuffle(letters)   # letters[0] is shown at position 1, letters[1] at position 2, ...
    result = {'letters': ''.join(letters), 'responseMode': P['responseMode']}

    # questions 1 and 2 -> the locations
    for targeti in (1, 2):
        for posi in range(P['nPositions']):
            D['letters'][posi].text = letters[posi]
            D['letters'][posi].draw()
        D['centreText'].text = P['text']['loc%d' % targeti]
        D['centreText'].draw()
        D['win'].flip()

        if P['responseMode'] == 'mouse':
            position, RT = get_location_mouse(D)
            letter = letters[position - 1]          # the letter at that position
        else:
            letter, RT = get_letter(letters)
            position = letters.index(letter) + 1    # the position of that letter
        result['T%dletter' % targeti] = letter
        result['T%danswer' % targeti] = position
        result['T%danswerRT' % targeti] = RT
        core.wait(P['afterResponse'])

    # questions 3 and 4 -> visibility
    text_msg(D, P['text']['vis1'])
    result['T1visibility'], result['T1visibilityRT'] = get_rating()
    core.wait(P['afterResponse'])
    text_msg(D, P['text']['vis2'])
    result['T2visibility'], result['T2visibilityRT'] = get_rating()

    # one of the ITI jitters between 333 and 666ms like in the code and manuscript
    ITI = random.choice(P['ITI'])
    show_fixation(D, ITI)
    result['ITI'] = ITI

    # were the locations correct? 
    #T1
    if trial['T1position'] > 0:
        if result['T1answer'] == trial ['T1position']:
            result['T1correct'] = 1
        else: 
            result['T1correct'] = 0
    else:                                            #T1 omitted -> but should not be the case
        result['T1correct'] = ''

    #T2
    if trial['T2position'] > 0;
        if result['T2answer'] == trial['T2position']:
            result['T2correct'] = 1
        else: 
            result['T2correct'] = 0
    else:                                            #omission
        result['T2correct'] = ''

    return result
