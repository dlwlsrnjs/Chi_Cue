"""Prepare a review sheet and export manually approved, blinded copies."""
import argparse
import csv
import hashlib
import json
import shutil
from capture import BANK, ROOT

OUT = ROOT/'outputs'
SHEET = OUT/'review.csv'
FIELDS = 'slot scenario condition session take run seconds status privacy task capture consistency leakage comparability cue rating select note'.split()


def candidates():
    for path in sorted(OUT.glob('*/*/*/run.json')):
        r = json.loads(path.read_text(encoding='utf8'))
        if r['condition']=='DEMO':
            continue
        slot = BANK[r['scenario']]['videos'][r['condition']]
        if slot != r['reference_slot']:
            raise ValueError(path)
        yield slot, r, path.with_name('video.mp4')


def sheet():
    OUT.mkdir(exist_ok=True)
    old = {}
    if SHEET.exists():
        with SHEET.open(encoding='utf-8-sig', newline='') as f:
            old = {r['run']:r for r in csv.DictReader(f)}
    new = []
    for slot, r, _ in candidates():
        if r['run'] not in old:
            new.append(dict(slot=slot, **{k:r[k] for k in FIELDS[1:8]}))
    if new or not SHEET.exists():
        exists = SHEET.exists()
        with SHEET.open('a',encoding='utf-8-sig',newline='') as f:
            w = csv.DictWriter(f,fieldnames=FIELDS)
            if not exists:
                w.writeheader()
            w.writerows(new)
    print(SHEET, 'added', len(new))


def export():
    source = {r['run']:(slot,r,p) for slot,r,p in candidates()}
    with SHEET.open(encoding='utf-8-sig',newline='') as f:
        rows = list(csv.DictReader(f))
    chosen = {}
    for row in rows:
        if row['select']!='YES':
            continue
        slot, r, path = source[row['run']]
        checks = ['privacy','task','capture']
        if r['condition']!='HUMAN':
            checks.extend(['consistency','leakage','comparability','cue'])
        if slot!=row['slot'] or slot in chosen or r['status']!='MANUAL_REVIEW':
            raise ValueError(f'{slot}: duplicate, mismatched or flagged take')
        if any(row[k]!='PASS' for k in checks):
            raise ValueError(f'{slot}: missing manual PASS')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=r['sha256']:
            raise ValueError(f'{slot}: changed file')
        chosen[slot]=path
    if not chosen:
        raise ValueError('No YES rows')
    dest=OUT/'blind'
    dest.mkdir(exist_ok=False)
    for slot,path in chosen.items():
        shutil.copyfile(path,dest/(slot+'.mp4'))
    print(dest, len(chosen), '/ 100')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['sheet','export'])
    sheet() if parser.parse_args().action=='sheet' else export()
