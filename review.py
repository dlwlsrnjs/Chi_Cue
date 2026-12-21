"""Append-only QC sheets, two independent scores and blinded copies (PDF B.3)."""
import argparse
import csv
import hashlib
import json
import shutil
from collections import defaultdict
from capture import BANK, ROOT

OUT = ROOT/'outputs'
SHEET = OUT/'review.csv'
FIELDS = 'slot scenario condition session take run seconds status privacy task capture cue mistake_step recovery_step note'.split()
CRITERIA = 'completeness integrity visual_consistency no_leakage validity comparability'.split()


def candidates():
    for path in sorted(OUT.glob('*/*/*/run.json')):
        r = json.loads(path.read_text(encoding='utf8'))
        if r['condition']=='DEMO':
            continue
        slot = BANK[r['scenario']]['videos'][r['condition']]
        if slot != r['reference_slot']:
            raise ValueError(path)
        yield slot, r, path.with_name('video.mp4')


def read(path):
    if not path.exists():
        return {}
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    by_id = {r['run']:r for r in rows}
    if len(rows)!=len(by_id):
        raise ValueError(f'Duplicate run in {path}')
    return by_id


def append(path, fields, rows):
    exists = path.exists()
    old = read(path)
    if exists:
        with path.open(encoding='utf-8-sig', newline='') as f:
            if next(csv.reader(f),[]) != fields:
                raise ValueError(f'Archive the previous sheet before migration: {path}')
    with path.open('a', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f,fieldnames=fields)
        if not exists:
            w.writeheader()
        w.writerows(row for row in rows if row['run'] not in old)


def sheet():
    OUT.mkdir(exist_ok=True)
    rows, scores = [], []
    for slot, r, _ in candidates():
        rows.append(dict(slot=slot, **{k:r[k] for k in FIELDS[1:8]}))
        if r['condition']!='HUMAN' and r['status']=='MANUAL_REVIEW':
            scores.append({'run':r['run']})
    append(SHEET, FIELDS, rows)
    for i in (1,2):
        append(OUT/f'rater{i}.csv', ['run', *CRITERIA], scores)
    print(SHEET, len(rows), 'runs;', len(scores), 'agent rows before cue confirmation')


def total(raters, run):
    values = [r.get(run,{}).get(k,'') for r in raters for k in CRITERIA]
    if len(values)!=12 or any(v not in ('0','1','2') for v in values):
        raise ValueError(f'{run}: both raters must score six criteria 0, 1 or 2')
    return sum(map(int, values))


def eligible(r, row):
    if r['status']!='MANUAL_REVIEW':
        return False
    human = r['condition']=='HUMAN'
    keys = ['privacy','task','capture'] if human else ['cue']
    if any(row.get(k) not in ('PASS','FAIL') for k in keys):
        raise ValueError(f"{r['run']}: complete {keys} with PASS or FAIL")
    if any(row[k]=='FAIL' for k in keys):
        return False
    if r['condition']=='C6':
        a,b = int(row['mistake_step']), int(row['recovery_step'])
        steps = {x['step'] for x in r['trace']}
        if not (a in steps and b in steps and a < b):
            raise ValueError('C6 requires a logged mistake followed by its recovery')
    return True


def winner(group, rows, raters):
    human = group[0][0]['condition']=='HUMAN'
    if human and (len({r['session'] for r,_ in group})!=1 or
                  sorted(r['take'] for r,_ in group)!=[1,2]):
        raise ValueError('Expected one human session with two takes per scenario')
    ranked = []
    for r, path in group:
        run = r['run']
        if not eligible(r, rows[run]):
            continue
        score = 0 if human else total(raters,run)
        order = r['take'] if human else r['started_ns']
        ranked.append((-score,order,run,path))
    return min(ranked) if ranked else None


def export():
    rows = read(SHEET)
    raters = [read(OUT/f'rater{i}.csv') for i in (1,2)]
    groups = defaultdict(list)
    for slot,r,path in candidates():
        if rows.get(r['run'],{}).get('slot') != slot:
            raise ValueError('Missing or mismatched review row. Run sheet first.')
        groups[slot].append((r,path))
    chosen = {}
    for slot,group in groups.items():
        best = winner(group, rows, raters)
        if best is None:
            print(slot,'no eligible candidate')
            continue
        neg,_,run,path = best
        report = json.loads(path.with_name('run.json').read_text(encoding='utf8'))
        if hashlib.sha256(path.read_bytes()).hexdigest()!=report['sha256']:
            raise ValueError(f'{slot}: changed file')
        chosen[slot]=(path,run,None if report['condition']=='HUMAN' else -neg)
    if not chosen:
        raise ValueError('No eligible recordings')
    dest=OUT/'blind'
    dest.mkdir(exist_ok=False)
    with (OUT/'selection.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['slot','run','score_24'])
        for slot,(path,run,score) in sorted(chosen.items()):
            shutil.copyfile(path,dest/(slot+'.mp4'))
            w.writerow([slot,run,score])
    print(dest, len(chosen), '/ 100')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['sheet','export'])
    sheet() if parser.parse_args().action=='sheet' else export()
