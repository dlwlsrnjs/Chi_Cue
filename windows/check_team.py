"""End-to-end test of the downloaded EXE on a disposable Windows desktop."""
import csv
import io
import zipfile
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from check_download import focus, root, exe, wait_for, send_keys
from full_windows import drive, digest

owner=os.environ['TEAM_OWNER']
with Path('windows/team/assignments.csv').open() as f:
    steps=[(s,c,v,i) for a,s,c,v,n in list(csv.reader(f))[1:] if a==owner
           for i in range(1,int(n)+1)]
assert len(steps)==40
out=root/'outputs'

def start():
    proc=subprocess.Popen([str(exe)])
    if not root.exists():
        dlg=focus('ChiCue 한국어 녹화기')
        yes=next(b for b in dlg.children() if b.control_id()==6)
        dlg.post_message(0x0111,6,yes.handle)
    focus('화면 과제 녹화',110)
    time.sleep(.7)
    send_keys('{TAB}'*('ABC'.index(owner)+1)+'{ENTER}',pause=.16)
    return proc

def dismiss(proc):
    dlg=focus('과제 녹화')
    text=' '.join(c.window_text() for c in dlg.children() if c.class_name()=='Static')
    print(text)
    send_keys('{ENTER}')
    assert proc.wait(timeout=20)==0
    return text

proc=start()
seen=set()
sessions={}
for number,(sid,c,v,take) in enumerate(steps,1):
    title=f'{owner} 담당 · {number}/40 · {sid}'
    w=focus(title)
    if number in (2, next(i for i,r in enumerate(steps,1) if r[1]!='HUMAN')+1):
        send_keys('{TAB}{ENTER}' if number==2 else '{ESC}',pause=.2)
        assert '다음 실행' in dismiss(proc)
        proc=start()
        w=focus(title)
        print('Resumed',title)
    send_keys('{ENTER}')
    time.sleep(1.1)
    drive(w,sid,c)
    path=wait_for(lambda:next((p for p in out.rglob('run.json') if p not in seen),None),35)
    seen.add(path)
    r=json.loads(path.read_text(encoding='utf8'))
    assert (r['team_owner'],r['team_step'],r['scenario'],r['reference_slot'],r['take'])==(owner,number,sid,v,take)
    assert r['condition']==('HUMAN' if c=='HUMAN' else 'PILOT_'+c)
    assert r['submitted'] and not r['aborted'] and digest(path.with_name('video.mp4'))==r['sha256']
    assert sessions.setdefault(v,r['session'])==r['session']
    if number<40:
        assert not list(out.rglob('*.zip'))
    print('Verified',title,v,c,take)
assert '40회 모두' in dismiss(proc)
archive=out/'delivery'/owner/f'ChiCue_{owner}_40_PRACTICE.zip'
assert list(out.rglob('*.zip'))==[archive]
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and len(z.namelist())==83
    rows=list(csv.DictReader(io.StringIO(z.read('index.csv').decode('utf-8-sig'))))
    assert len(rows)==40
    for row,(s,c,v,take) in zip(rows,steps):
        r=json.loads(z.read(row['log']))
        assert (row['owner'],row['scenario'],row['reference_slot'],int(row['take']))==(owner,s,v,take)
        assert out/row['log'] in seen and z.read(row['log'])==(out/row['log']).read_bytes()
        assert hashlib.sha256(z.read(row['video'])).hexdigest()==r['sha256']==row['sha256']
    print('Verified team ZIP',archive.name,len(rows))
stamp=archive.stat().st_mtime_ns
time.sleep(2)
assert '40회 모두' in dismiss(start())
assert archive.stat().st_mtime_ns==stamp
assert len(list(out.rglob('run.json')))==len(list(out.rglob('video.mp4')))==40
with next(out.rglob('pilot_index.csv')).open(encoding='utf-8-sig') as f:
    assert len(list(csv.DictReader(f)))==sum(c!='HUMAN' for _,c,_,_ in steps)
