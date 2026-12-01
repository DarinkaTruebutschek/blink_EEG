"""Purpose: shows the data of one task trial by trial as a neat page in the web browser, instead
of the raw .csv in Excel. Nothing is uploaded: the page is a file next to the data file.

How to use:
    python view_trials.py                      a window asks which .csv to open (starts in ~/Desktop/Data)
    python view_trials.py path/to/file.csv     opens that file directly

It works for the learning phase, test phase, control tasks and calibration (also _partial files).
The page is saved as <data file>_view.html and opened in the browser. On the page:
    - one section per miniblock (seen / unseen, mask contrast from start to end)
    - per trial: what was shown, what was answered, the error in positions and the ratings
      (green = exact, yellow = 1 position off, red = further off)
    - filters for miniblock, seen/unseen and trial type, and a switch to show the reaction times
      and the timing of the frames
Needs only standard Python (no PsychoPy), so it can be run with any Python 3.
"""
import csv
import html
import json
import os
import sys
import webbrowser

N_POSITIONS = 16


def choose_file():
    try:
        import tkinter
        from tkinter import filedialog
    except ImportError:
        return None
    root = tkinter.Tk()
    root.withdraw()
    start = os.path.join(os.path.expanduser('~'), 'Desktop', 'Data')
    fileName = filedialog.askopenfilename(title='Choose a data file (.csv)',
                                          initialdir=start if os.path.isdir(start) else None,
                                          filetypes=[('Data files', '*.csv'), ('All files', '*.*')])
    root.destroy()
    return fileName or None


def to_number(value):
    if value is None or value == '':
        return None
    try:
        number = float(value)
    except ValueError:
        return value
    return int(number) if number.is_integer() else number


def read_trials(csvFile):
    with open(csvFile, newline='') as f:
        rows = list(csv.DictReader(f))
    return [{key: to_number(value) for key, value in row.items()} for row in rows]


def read_extra(csvFile):
    """Participant details etc. from the .json saved next to the .csv (if it is there)."""
    jsonFile = os.path.splitext(csvFile)[0] + '.json'
    if not os.path.isfile(jsonFile):
        return {}
    try:
        with open(jsonFile) as f:
            saved = json.load(f)
    except (OSError, ValueError):
        return {}
    return {
        'info': saved.get('info', {}),
        'phase': saved.get('phase', ''),
        'seenSet': saved.get('pos', {}).get('seenSet'),
        'unseenSet': saved.get('pos', {}).get('unseenSet'),
        'contrastNow': saved.get('contrastNow'),
        'resumes': saved.get('resumes', []),
        'nInterrupted': len(saved.get('interruptedTrials', [])),
        'checkpoint': saved.get('checkpoint'),
        'threshold': (saved.get('thresholdValue') or {}).get('c'),
        'warnings': saved.get('warnings', []),
    }


def make_page(csvFile, trials, extra):
    title = os.path.splitext(os.path.basename(csvFile))[0]
    payload = json.dumps({'title': title, 'trials': trials, 'extra': extra, 'nPositions': N_POSITIONS})
    payload = payload.replace('</', '<\\/')   # safe inside <script>
    return PAGE.replace('__TITLE__', html.escape(title)).replace('__DATA__', payload)


def main():
    csvFile = sys.argv[1] if len(sys.argv) > 1 else choose_file()
    if not csvFile:
        print('No file chosen. Usage: python view_trials.py path/to/file.csv')
        return
    if not os.path.isfile(csvFile):
        print('File not found: %s' % csvFile)
        return
    trials = read_trials(csvFile)
    if not trials:
        print('The file has no trials: %s' % csvFile)
        return
    outFile = os.path.splitext(csvFile)[0] + '_view.html'
    with open(outFile, 'w', encoding='utf-8') as f:
        f.write(make_page(csvFile, trials, read_extra(csvFile)))
    print('Saved: %s' % outFile)
    webbrowser.open('file://' + os.path.abspath(outFile))


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root {
  --bg: #f7f7f5; --panel: #ffffff; --text: #1d1d1f; --muted: #6b6b70; --line: #e3e3e0;
  --head: #f0f0ec; --exact: #d9f2dd; --exact-t: #17632a; --near: #fbefc8; --near-t: #7a5a00;
  --off: #f9dcd9; --off-t: #9b2a1f; --seen: #D95319; --unseen: #0072BD; --chip: #ececea;
}
@media (prefers-color-scheme: dark) {
  :root { --bg: #161618; --panel: #1f1f22; --text: #ececec; --muted: #9a9aa0; --line: #333337;
    --head: #29292d; --exact: #1f3d26; --exact-t: #8fdc9f; --near: #3d3519; --near-t: #f0d27a;
    --off: #45231f; --off-t: #f3a197; --chip: #2c2c30; }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text);
  font: 14px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
header { padding: 20px 24px 8px; }
h1 { font-size: 20px; margin: 0 0 4px; }
.sub { color: var(--muted); }
.notes { margin: 8px 0 0; padding: 0; list-style: none; color: var(--muted); }
.controls { position: sticky; top: 0; z-index: 3; background: var(--bg); padding: 10px 24px;
  display: flex; flex-wrap: wrap; gap: 10px 16px; align-items: center; border-bottom: 1px solid var(--line); }
.controls label { color: var(--muted); }
select { font: inherit; padding: 3px 6px; border-radius: 6px; border: 1px solid var(--line);
  background: var(--panel); color: var(--text); }
.legend { display: flex; gap: 8px; flex-wrap: wrap; margin-left: auto; }
.pill { padding: 1px 8px; border-radius: 10px; font-size: 12px; }
main { padding: 12px 24px 40px; }
section { background: var(--panel); border: 1px solid var(--line); border-radius: 10px;
  margin: 0 0 18px; overflow: hidden; }
section h2 { font-size: 15px; margin: 0; padding: 10px 14px; border-bottom: 1px solid var(--line);
  display: flex; gap: 12px; align-items: baseline; flex-wrap: wrap; }
.vis { font-weight: 600; }
.vis.seen { color: var(--seen); } .vis.unseen { color: var(--unseen); }
.stat { color: var(--muted); font-weight: normal; font-size: 13px; }
.wrap { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }
th, td { padding: 5px 8px; text-align: center; border-bottom: 1px solid var(--line); white-space: nowrap; }
th { background: var(--head); font-weight: 600; font-size: 12px; color: var(--muted); }
th.grp { border-left: 2px solid var(--line); }
td.grp { border-left: 2px solid var(--line); }
tr:last-child td { border-bottom: none; }
tbody tr:hover td { background: var(--head); }
td.left { text-align: left; }
.exact { background: var(--exact); color: var(--exact-t); font-weight: 600; }
.near { background: var(--near); color: var(--near-t); font-weight: 600; }
.off { background: var(--off); color: var(--off-t); }
.muted { color: var(--muted); }
.type { display: inline-block; padding: 0 7px; border-radius: 9px; background: var(--chip); font-size: 12px; }
.rating { letter-spacing: 1px; }
.extra { display: none; }
body.showExtra .extra { display: table-cell; }
.empty { padding: 30px; text-align: center; color: var(--muted); }
@media (max-width: 600px) { header, .controls, main { padding-left: 16px; padding-right: 16px; } }
</style>
</head>
<body>
<header>
  <h1 id="title"></h1>
  <div class="sub" id="sub"></div>
  <ul class="notes" id="notes"></ul>
</header>
<div class="controls">
  <label>Miniblock <select id="fBlock"></select></label>
  <label>Blocks <select id="fVis"></select></label>
  <label>Trial type <select id="fType"></select></label>
  <label><input type="checkbox" id="fExtra"> reaction times &amp; timing</label>
  <div class="legend">
    <span class="pill exact">exact</span><span class="pill near">1 position off</span>
    <span class="pill off">further off</span>
  </div>
</div>
<main id="main"></main>
<script id="data" type="application/json">__DATA__</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent);
const T = D.trials, X = D.extra || {}, N = D.nPositions;
const has = k => T.length && Object.prototype.hasOwnProperty.call(T[0], k);
const isCalib = has('staircase') || has('tarPos');
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const blank = v => v === null || v === undefined || v === '';
const fmt = (v, d) => blank(v) ? '<span class="muted">–</span>' : (typeof v === 'number' && d !== undefined ? v.toFixed(d) : esc(v));
function offset(truePos, answer) {           // as in the analysis: -8..+7, clockwise errors negative
  return ((truePos - answer + N / 2) % N + N) % N - N / 2;
}
function errCell(truePos, answer, cls) {
  if (blank(truePos) || truePos <= 0 || blank(answer)) return '<td class="' + cls + ' muted">–</td>';
  const e = offset(truePos, answer), a = Math.abs(e);
  const c = a === 0 ? 'exact' : a === 1 ? 'near' : 'off';
  return '<td class="' + cls + ' ' + c + '">' + (e > 0 ? '+' + e : e) + '</td>';
}
const RATING = {1: 'not seen', 2: 'glimpse', 3: 'almost clear', 4: 'clear'};
function ratingCell(r, cls) {
  if (blank(r)) return '<td class="' + (cls || '') + ' muted">–</td>';
  const dots = '●'.repeat(r) + '<span class="muted">' + '○'.repeat(Math.max(0, 4 - r)) + '</span>';
  return '<td class="' + (cls || '') + '" title="' + (RATING[r] || '') + '"><span class="rating">' + dots + '</span> ' + r + '</td>';
}
const TYPE = {valid: 'valid', omission: 'omission', deviant: 'deviant', randomDeviant: 'random deviant'};

// ---------- header
document.title = D.title;
document.getElementById('title').textContent = D.title;
const info = X.info || {};
const sub = [];
if (info.id) sub.push('Participant ' + info.id + (info.session ? ', session ' + info.session : ''));
if (X.phase) sub.push(X.phase);
sub.push(T.length + ' trials');
const blocks = has('Miniblock_no') ? [...new Set(T.map(t => t.Miniblock_no))].sort((a, b) => a - b) : [];
if (blocks.length) sub.push(blocks.length + ' miniblocks');
if (X.seenSet) sub.push('seen set ' + X.seenSet + ', unseen set ' + X.unseenSet);
if (info.responseMode) sub.push('answers with ' + info.responseMode);
document.getElementById('sub').textContent = sub.join(' · ');
const notes = [];
if (X.checkpoint) notes.push('Not finished: ' + X.checkpoint.completedMiniblocks + ' of ' + X.checkpoint.nMiniblocks + ' miniblocks done (this is a _partial file).');
if (X.resumes && X.resumes.length) notes.push('Continued after a stop ' + X.resumes.length + '×, from miniblock ' + X.resumes.map(r => r.fromMiniblock).join(', ') + '; ' + X.nInterrupted + ' interrupted trials are not shown here.');
if (X.contrastNow) notes.push('Mask contrast at the end: seen ' + X.contrastNow.seen.toFixed(3) + ', unseen ' + X.contrastNow.unseen.toFixed(3) + '.');
if (typeof X.threshold === 'number') notes.push('Threshold (mask contrast): ' + X.threshold.toFixed(3) + '.');
(X.warnings || []).forEach(w => notes.push('Warning: ' + w));
document.getElementById('notes').innerHTML = notes.map(n => '<li>' + esc(n) + '</li>').join('');

// ---------- filters
function options(id, label, values, names) {
  const sel = document.getElementById(id);
  sel.innerHTML = '<option value="">' + label + '</option>' +
    values.map(v => '<option value="' + esc(v) + '">' + esc(names ? (names[v] || v) : v) + '</option>').join('');
  if (values.length < 2) sel.parentElement.style.display = 'none';
  return sel;
}
const fBlock = options('fBlock', 'all', blocks);
const fVis = options('fVis', 'all', has('visibility') ? [...new Set(T.map(t => t.visibility))] : []);
const typeKey = isCalib ? 'staircase' : 'trialType';
const fType = options('fType', 'all', has(typeKey) ? [...new Set(T.map(t => t[typeKey]))] : [], TYPE);
const fExtra = document.getElementById('fExtra');
try { fExtra.checked = localStorage.getItem('viewTrialsExtra') === '1'; } catch (e) {}

// ---------- tables
function taskTable(rows) {
  const head =
    '<tr><th rowspan="2">Trial</th><th rowspan="2">Type</th><th rowspan="2">Duplet</th>' +
    '<th colspan="4" class="grp">T1</th><th colspan="4" class="grp">T2</th>' +
    '<th rowspan="2" class="grp">Mask</th><th rowspan="2">Letters</th>' +
    '<th colspan="4" class="grp extra">Reaction times (s)</th><th colspan="5" class="grp extra">Timing (s)</th></tr>' +
    '<tr><th class="grp">shown at</th><th>answer</th><th>error</th><th>rating</th>' +
    '<th class="grp">shown at</th><th>answer</th><th>error</th><th>rating</th>' +
    '<th class="grp extra">T1 loc.</th><th class="extra">T2 loc.</th><th class="extra">T1 rating</th><th class="extra">T2 rating</th>' +
    '<th class="grp extra">T1 dur.</th><th class="extra">mask 1</th><th class="extra">T2 onset</th><th class="extra">T2 dur.</th><th class="extra">mask 2</th></tr>';
  const body = rows.map(t => {
    let t2shown;
    if (t.T2position > 0) t2shown = t.T2position;
    else t2shown = '<span class="muted" title="no T2 on this trial">none</span>';
    let t2note = '';
    if (!blank(t.predictedT2position) && t.predictedT2position > 0 && t.predictedT2position !== t.T2position)
      t2note = ' <span class="muted" title="where the duplet predicts T2">(pred. ' + t.predictedT2position + ')</span>';
    // omission: the T2 error is measured from the predicted position (as in the analysis)
    const t2err = t.T2position > 0 ? errCell(t.T2position, t.T2answer, '')
      : errCell(t.predictedT2position, t.T2answer, '').replace('<td class="', '<td title="distance from the predicted T2" class="');
    const duplet = blank(t.T1duplet) || t.T1duplet === 0 ? '<span class="muted">–</span>' :
      ((t.visibility === 'seen' ? X.seenSet : t.visibility === 'unseen' ? X.unseenSet : '') || '') + t.T1duplet;
    return '<tr><td>' + fmt(t.Trial_no) + '</td>' +
      '<td><span class="type">' + esc(TYPE[t.trialType] || t.trialType || '') + '</span></td>' +
      '<td>' + duplet + '</td>' +
      '<td class="grp">' + fmt(t.T1position) + '</td><td>' + fmt(t.T1answer) + '</td>' + errCell(t.T1position, t.T1answer, '') + ratingCell(t.T1visibility) +
      '<td class="grp">' + t2shown + t2note + '</td><td>' + fmt(t.T2answer) + '</td>' + t2err + ratingCell(t.T2visibility) +
      '<td class="grp">' + fmt(t.maskContrast, 3) + '</td><td class="muted">' + fmt(t.letters) + '</td>' +
      '<td class="grp extra">' + fmt(t.T1answerRT, 2) + '</td><td class="extra">' + fmt(t.T2answerRT, 2) + '</td>' +
      '<td class="extra">' + fmt(t.T1visibilityRT, 2) + '</td><td class="extra">' + fmt(t.T2visibilityRT, 2) + '</td>' +
      '<td class="grp extra">' + fmt(t.T1Duration, 4) + '</td><td class="extra">' + fmt(t.mask1Onset, 4) + '</td>' +
      '<td class="extra">' + fmt(t.T2Onset, 4) + '</td><td class="extra">' + fmt(t.T2Duration, 4) + '</td>' +
      '<td class="extra">' + fmt(t.mask2Onset, 4) + '</td></tr>';
  }).join('');
  return '<table><thead>' + head + '</thead><tbody>' + body + '</tbody></table>';
}
function calibTable(rows) {
  const head = '<tr><th>Trial</th><th>Staircase</th><th>Target at</th><th>Mask</th><th>Rating</th>' +
    '<th class="extra">RT (s)</th><th class="extra">Target dur. (s)</th></tr>';
  const body = rows.map(t => '<tr><td>' + fmt(t.trial) + '</td><td><span class="type">' + esc(t.staircase || '') + '</span></td>' +
    '<td>' + (t.tarPos > 0 ? t.tarPos : '<span class="muted">no target</span>') + '</td>' +
    '<td>' + fmt(t.maskContrast, 3) + '</td>' + ratingCell(t.rating) +
    '<td class="extra">' + fmt(t.RT, 2) + '</td><td class="extra">' + fmt(t.targetDuration, 4) + '</td></tr>').join('');
  return '<table><thead>' + head + '</thead><tbody>' + body + '</tbody></table>';
}
function genericTable(rows) {
  const cols = Object.keys(rows[0]);
  return '<table><thead><tr>' + cols.map(c => '<th>' + esc(c) + '</th>').join('') + '</tr></thead><tbody>' +
    rows.map(r => '<tr>' + cols.map(c => '<td>' + fmt(r[c]) + '</td>').join('') + '</tr>').join('') + '</tbody></table>';
}
const pct = (k, n) => n ? Math.round(100 * k / n) + '%' : '–';
function blockStats(rows) {
  const t1 = rows.filter(t => t.T1position > 0 && !blank(t.T1answer));
  const t2 = rows.filter(t => t.T2position > 0 && !blank(t.T2answer));
  const within = (arr, p, a) => arr.filter(t => Math.abs(offset(t[p], t[a])) <= 1).length;
  const seen = (arr, r) => arr.filter(t => t[r] > 1).length;
  const c = rows.map(t => t.maskContrast).filter(v => typeof v === 'number');
  const parts = [];
  if (t1.length) parts.push('T1 within 1: ' + pct(within(t1, 'T1position', 'T1answer'), t1.length) + ', rated seen ' + pct(seen(t1, 'T1visibility'), t1.length));
  if (t2.length) parts.push('T2 within 1: ' + pct(within(t2, 'T2position', 'T2answer'), t2.length) + ', rated seen ' + pct(seen(t2, 'T2visibility'), t2.length));
  if (c.length) parts.push('mask ' + c[0].toFixed(3) + ' → ' + c[c.length - 1].toFixed(3));
  return parts.join(' · ');
}
function render() {
  document.body.classList.toggle('showExtra', fExtra.checked);
  try { localStorage.setItem('viewTrialsExtra', fExtra.checked ? '1' : '0'); } catch (e) {}
  const rows = T.filter(t => (!fBlock.value || String(t.Miniblock_no) === fBlock.value) &&
    (!fVis.value || t.visibility === fVis.value) && (!fType.value || String(t[typeKey]) === fType.value));
  const main = document.getElementById('main');
  if (!rows.length) { main.innerHTML = '<div class="empty">No trials match these filters.</div>'; return; }
  const table = isCalib ? calibTable : has('T1position') ? taskTable : genericTable;
  if (!blocks.length) {
    main.innerHTML = '<section><h2>' + (isCalib ? 'Calibration trials' : 'Trials') + ' <span class="stat">' + rows.length + ' trials</span></h2><div class="wrap">' + table(rows) + '</div></section>';
    return;
  }
  main.innerHTML = blocks.map(b => {
    const r = rows.filter(t => t.Miniblock_no === b);
    if (!r.length) return '';
    const vis = r[0].visibility || '';
    return '<section><h2>Miniblock ' + b + ' <span class="vis ' + esc(vis) + '">' + esc(vis) + '</span>' +
      '<span class="stat">' + r.length + ' trials · ' + blockStats(r) + '</span></h2><div class="wrap">' + table(r) + '</div></section>';
  }).join('');
}
[fBlock, fVis, fType, fExtra].forEach(el => el.addEventListener('change', render));
render();
</script>
</body>
</html>
"""


if __name__ == '__main__':
    main()
