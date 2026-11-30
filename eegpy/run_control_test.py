"""Purpose: main script of the control test phase. Run this file to start.
It is the same as the test phase (run_test.py): the same miniblocks, number of trials, omission
rate, seen/unseen order, trial, questions and mask correction. The only difference is that T1 never
predicts T2: valid trials, deviants and random deviants are all replaced by trials with a T1 and a
T2 at random positions (add_random_positions). It continues with the mask contrasts at the end of
the control learning phase (or, if there is none, those from the calibration).

Output in Data/ControlTest:
    P<id>_S<session>_controlTest.json     all data
    P<id>_S<session>_controlTest.csv      one row per trial
ESCAPE stops the task; the data collected so far are saved.
If the task stops (crash or ESCAPE), start it again with the same ID and session: it offers to
continue from the miniblock where it stopped (see general/resume_checkpoint.py).
"""
import copy
import json
import os

from psychopy import core

from add_paths import add_paths

add_paths()   # makes the functions in the subfolders available

from abort_experiment import AbortExperiment
from add_random_positions import add_random_positions
from ask_participant_info import ask_participant_info
from check_control_trials import check_control_trials
from close_screen import close_screen
from countdown import countdown
from get_key import get_key
from load_threshold import load_threshold
from make_control_test_trials import make_control_test_trials
from open_screen import open_screen
from params import get_params
from prep_stimuli import prep_stimuli
from resume_checkpoint import (archive_partial, ask_resume, clean_for_final, load_checkpoint,
                               resume_from, save_checkpoint)
from run_learning_trial import run_learning_trial
from run_questions import run_questions
from save_data import save_data
from set_mask_contrast import set_mask_contrast
from text_msg import text_msg


def main():
    # ---------------------------------------------------------------- PREPARATION
    P = get_params()
    info = ask_participant_info('Control test phase')
    if info is None:
        return

    folder = P['path']['controlTest']
    if not os.path.isdir(folder):
        os.makedirs(folder)
    name = 'P%s_S%d' % (info['id'], info['session'])
    dataFile = os.path.join(folder, name + '_controlTest')
    controlLearningFile = os.path.join(P['path']['controlLearning'], name + '_controlLearning.json')

    # mask contrasts: those at the end of the control learning phase
    # (if there is no control learning file, those from the calibration)
    threshold = load_threshold(P, info)
    if threshold is None:
        return

    # how the locations are answered (keyboard or mouse): the choice made in the calibration
    P['responseMode'] = threshold['participant'].get('responseMode', P['responseMode'])
    info['responseMode'] = P['responseMode']
    print('Location answers: %s' % P['responseMode'])

    # saved progress of this participant and session (after a crash or ESCAPE): the spawn point
    saved = load_checkpoint(dataFile)
    resume = False
    if saved is not None:
        resume = ask_resume(saved, 'Control test phase')
        if resume is None:
            return
        if not resume:
            archive_partial(dataFile)

    if resume:
        data, trials, contrast, startMiniblock = resume_from(saved, info)
    else:
        if os.path.isfile(controlLearningFile):
            with open(controlLearningFile) as f:
                contrast = json.load(f)['contrastNow']
            print('Mask contrasts taken from the end of the control learning phase: seen %.3f, unseen %.3f'
                  % (contrast['seen'], contrast['unseen']))
        else:
            print('WARNING: no control learning file found; the contrasts from the calibration are used.')
            contrast = {'seen': threshold['contrastSeen'], 'unseen': threshold['contrastUnseen']}

        # trial list: as in the test phase, but with random positions
        trials = make_control_test_trials(P, info['idNumber'])
        trials = add_random_positions(trials, P)
        check_control_trials(trials, P, 'Control test phase')
        data = {'info': info, 'threshold': threshold, 'phase': 'controlTest', 'trials': []}
        data['plannedTrials'] = copy.deepcopy(trials)   # needed to continue after a crash
        startMiniblock = 1
    nMiniblocks = max(t['Miniblock_no'] for t in trials)
    if not resume:
        save_checkpoint(dataFile, data, 0, contrast, nMiniblocks)   # spawn point at the start

    # ---------------------------------------------------------------- RUN
    D = open_screen(P)
    D = prep_stimuli(D)
    aborted = False
    try:
        text_msg(D, P['text']['testInst'])
        get_key(['space'])

        for miniblocki in range(startMiniblock, nMiniblocks + 1):
            block = [t for t in trials if t['Miniblock_no'] == miniblocki]
            vis = block[0]['visibility']   # 'seen' or 'unseen'

            # correction factor for the mask contrast (participants are not told whether the
            # miniblock is seen or unseen)
            if vis == 'seen':
                correction = P['correctionSeen']
            else:
                correction = P['correctionUnseen']
            countdown(D)
            nWrong = 0   # number of ratings that do not fit this miniblock

            for trial in block:
                # mask contrast on this trial
                trial['maskContrast'] = contrast[vis]
                set_mask_contrast(D, contrast[vis])

                # the trial and the questions
                timing = run_learning_trial(D, P, trial)
                answers = run_questions(D, P, trial)
                trial.update(timing)
                trial.update(answers)
                data['trials'].append(trial)

                # mask contrast correction (original code): only masked targets that were shown count
                ratings = []
                if trial['T1position'] > 0:
                    ratings.append(trial['T1visibility'])
                if trial['T2position'] > 0 and P['maskT2']:
                    ratings.append(trial['T2visibility'])
                if vis == 'seen':
                    nWrong = nWrong + sum(1 for r in ratings if r == 1)   # not seen in a seen miniblock
                else:
                    nWrong = nWrong + sum(1 for r in ratings if r > 1)    # seen in an unseen miniblock
                if nWrong >= P['nWrongAllowed']:
                    # between the floor (P['maskContrastMin']) and the ceiling (1), as in the manuscript
                    contrast[vis] = min(1.0, max(P['maskContrastMin'], contrast[vis] * correction))
                    nWrong = 0
                    print('Adjusting mask contrast')
                    if contrast[vis] == P['maskContrastMin']:
                        print('WARNING: the %s mask contrast has reached the floor (%.2f).' % (vis, P['maskContrastMin']))

                if P['testMode']:
                    print('   miniblock %d (%s) trial %d | %s | T1 %d T2 %d | answers %d %d | seen %d %d | mask %.3f'
                          % (miniblocki, vis, trial['Trial_no'], trial['trialType'], trial['T1position'],
                             trial['T2position'], trial['T1answer'], trial['T2answer'],
                             trial['T1visibility'], trial['T2visibility'], trial['maskContrast']))

            # save after every miniblock (spawn point), in case something goes wrong
            save_checkpoint(dataFile, data, miniblocki, contrast, nMiniblocks)

            # break between the miniblocks
            if miniblocki < nMiniblocks:
                text_msg(D, P['text']['break'] % (nMiniblocks - miniblocki))
                get_key(['space'])

        text_msg(D, P['text']['end'])
        core.wait(2.5)
    except AbortExperiment:
        aborted = True
        print('Stopped with ESCAPE.')
    except Exception:
        # an unexpected error: save the data collected so far, then show the error
        save_data(dataFile + '_partial', data)
        print('An error stopped the task. The data collected so far are saved as _partial.')
        print('Start the task again with the same ID and session to continue from the last unfinished miniblock.')
        raise
    finally:
        close_screen(D)

    # ---------------------------------------------------------------- SAVE
    data['contrastNow'] = dict(contrast)   # mask contrasts at the end (after the corrections)
    if aborted:
        save_data(dataFile + '_partial', data)
        print('Data so far saved in %s_partial.json / .csv' % dataFile)
        print('Start the task again with the same ID and session to continue from the last unfinished miniblock.')
    else:
        save_data(dataFile, clean_for_final(data))
        for ext in ('.json', '.csv'):
            if os.path.isfile(dataFile + '_partial' + ext):
                os.remove(dataFile + '_partial' + ext)
        print('%s.json and .csv have been saved' % dataFile)


if __name__ == '__main__':
    main()
