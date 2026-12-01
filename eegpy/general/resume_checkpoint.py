"""Purpose: lets a task continue from the miniblock where it stopped (a crash, ESCAPE, a computer
restart), like a spawn point. Used by run_test.py and run_control_test.py.

How it works:
    - At the start, and after every finished miniblock, the run script saves the _partial file
      with a checkpoint: the number of finished miniblocks, the mask contrasts at that moment,
      and the full planned trial list (the trial list is random, so it cannot be made again).
    - When the task is started again with the same ID and session and a _partial file exists,
      a dialog asks whether to continue from the next miniblock or to start over.
    - Continue: the trials of the finished miniblocks are kept, the trials of the miniblock that
      was interrupted are moved to data['interruptedTrials'] (that miniblock is run again from
      its first trial), and the mask contrasts go back to those at the end of the last finished
      miniblock. Every resume is written in data['resumes'].
    - Start over: the old _partial files are renamed to _partial_old_<date_time> (not deleted).

Functions:
    load_checkpoint(dataFile)                      -> saved data with a checkpoint, or None
    ask_resume(saved, title)                       -> True (continue), False (start over), None (cancel)
    resume_from(saved, info)                       -> data, trials, contrast, startMiniblock
    save_checkpoint(dataFile, data, nDone, contrast, nMiniblocks)
    archive_partial(dataFile)                      -> renames the old _partial files
    clean_for_final(data)                          -> removes the checkpoint fields before the final save
"""
import copy
import json
import os
import time

from save_data import save_data


def load_checkpoint(dataFile):
    fileName = dataFile + '_partial.json'
    if not os.path.isfile(fileName):
        return None
    try:
        with open(fileName) as f:
            saved = json.load(f)
    except (OSError, ValueError):
        print('WARNING: %s exists but cannot be read; it cannot be used to continue.' % fileName)
        archive_partial(dataFile)   # keep it: the new run would otherwise overwrite it
        return None
    if 'checkpoint' not in saved or 'plannedTrials' not in saved:
        print('WARNING: %s was saved by an older version without a checkpoint; '
              'it cannot be used to continue.' % fileName)
        archive_partial(dataFile)   # keep it: the new run would otherwise overwrite it
        return None
    return saved


def ask_resume(saved, title):
    # psychopy is imported here so the other functions can be used without it
    from psychopy import gui

    cp = saved['checkpoint']
    nDone = cp['completedMiniblocks']
    nMiniblocks = cp['nMiniblocks']
    print('Saved progress found: %d of %d miniblocks finished (last saved %s).'
          % (nDone, nMiniblocks, cp.get('time', '?')))

    if nDone >= nMiniblocks:
        resumeLabel = 'All %d miniblocks were finished: save the final file' % nMiniblocks
    else:
        resumeLabel = 'Continue from miniblock %d of %d' % (nDone + 1, nMiniblocks)
    restartLabel = 'Start over (the old file is kept as a backup)'

    answers = {'Saved progress': [resumeLabel, restartLabel]}   # a list becomes a drop-down menu
    dlg = gui.DlgFromDict(dictionary=answers, title='%s: saved progress found' % title)
    if not dlg.OK:
        return None
    return answers['Saved progress'] == resumeLabel


def resume_from(saved, info):
    data = saved
    cp = data['checkpoint']
    nDone = cp['completedMiniblocks']

    # trials of the finished miniblocks are kept; those of the interrupted miniblock are set aside
    kept = [t for t in data['trials'] if t['Miniblock_no'] <= nDone]
    lost = [t for t in data['trials'] if t['Miniblock_no'] > nDone]
    data['trials'] = kept
    if lost:
        data.setdefault('interruptedTrials', []).extend(lost)
        print('%d trials of the interrupted miniblock %d are set aside; that miniblock starts again.'
              % (len(lost), nDone + 1))

    data.setdefault('resumes', []).append({
        'time': time.strftime('%Y-%m-%d %H:%M:%S'),
        'fromMiniblock': nDone + 1,
        'nInterruptedTrials': len(lost),
        'info': info,
    })

    trials = copy.deepcopy(data['plannedTrials'])
    contrast = dict(cp['contrast'])
    data['contrastNow'] = dict(contrast)
    print('Continuing from miniblock %d with mask contrasts seen %.3f, unseen %.3f'
          % (nDone + 1, contrast['seen'], contrast['unseen']))
    return data, trials, contrast, nDone + 1


def save_checkpoint(dataFile, data, nDone, contrast, nMiniblocks):
    data['checkpoint'] = {
        'completedMiniblocks': nDone,
        'nMiniblocks': nMiniblocks,
        'contrast': dict(contrast),
        'time': time.strftime('%Y-%m-%d %H:%M:%S'),
    }
    data['contrastNow'] = dict(contrast)
    save_data(dataFile + '_partial', data)


def archive_partial(dataFile):
    stamp = time.strftime('%Y%m%d_%H%M%S')
    for ext in ('.json', '.csv'):
        old = dataFile + '_partial' + ext
        if os.path.isfile(old):
            new = dataFile + '_partial_old_' + stamp + ext
            os.rename(old, new)
            print('Old progress kept as %s' % new)


def clean_for_final(data):
    data.pop('checkpoint', None)
    data.pop('plannedTrials', None)
    return data
