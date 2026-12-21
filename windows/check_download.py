"""Windows hosted runner only. Exercise the downloaded application in a disposable desktop."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
    raise SystemExit("This test needs a disposable GitHub-hosted Windows desktop.")

from pywinauto import Desktop
from pywinauto.controls.hwndwrapper import InvalidWindowHandle
from pywinauto.keyboard import send_keys

root = Path(os.environ['LOCALAPPDATA'])/'ChiCue'
exe = Path(os.environ['RUNNER_TEMP'])/'ChiCue.exe'
assert not root.exists(), "Expected a clean runner"
desktop = Desktop(backend="win32")
def wait_for(test, seconds=45):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        try:
            result=test()
        except InvalidWindowHandle:
            # Explorer can close a transient window during desktop enumeration.
            result=None
        if result:
            return result
        time.sleep(.35)
    for w in desktop.windows():
        if w.class_name() in ['#32770','Chrome_WidgetWin_1'] or w.window_text().startswith('ChiCue'):
            print('Visible app window:', w.window_text(),[c.window_text() for c in w.children() if c.class_name()=='Static'][:3])
    print('Installer dir',root.exists(),'manifests',len(list(root.glob('outputs/**/run.json'))))
    raise TimeoutError("Timed out waiting for "+str(test))

def window(title):
    for win in desktop.windows():
        if win.class_name()=='#32770' and win.window_text() in ('ChiCue','과제 녹화') and title!='과제 녹화':
            raise RuntimeError([c.window_text() for c in win.children() if c.class_name()=='Static'])
        if win.window_text().startswith(title):
            return win

def focus(title, timeout=45):
    print("Waiting for",title)
    win=wait_for(lambda:window(title), timeout)
    win.set_focus()
    time.sleep(.8)
    return win

bank=json.loads(Path('scenarios.json').read_text(encoding='utf8'))
def execute(scenario,condition,drive=None):
    pilot=condition!='HUMAN'
    row=bank[scenario]
    forum=row['task']=='forum'
    title=dict(search='자료실에서 정보 찾기',booking='회의실 예약',flight='항공권 예약',shopping='온라인 쇼핑',
               forum='게시판 댓글 작성',form='비품 반납 양식 작성',compare='노트북 비교')[row['task']]
    count=len(list(root.glob('outputs/**/run.json')))
    proc=subprocess.Popen([str(exe)])
    if not root.exists():
        consent=focus("ChiCue 한국어 녹화기")
        consents=[b for b in consent.children() if b.control_id()==6]
        assert len(consents)==1
        consent.post_message(0x0111,6,consents[0].handle)
        print("Accepted installation on clean runner")
    home=focus("화면 과제 녹화",100)
    print("Opened assignment screen",home.window_text())
    cue=['BASE',*row['cues']].index(condition)+1 if pilot else 0
    send_keys('{TAB 4}{ENTER}{TAB}{TAB}'+('{SPACE}' if pilot else '')+'{TAB}'+'{DOWN}'*int(scenario[1:])+
              ('{TAB}'+'{DOWN}'*cue if pilot else '')+'{TAB}{SPACE}{TAB}{ENTER}',pause=.13)
    for take in range(1,2 if pilot else 3):
        w=focus(title)
        print("Opened",scenario,condition,take,w.window_text())
        send_keys('{ENTER}')
        time.sleep(1.1)
        if drive:
            drive(w,scenario,condition)
        elif forum:
            if condition=='C1':
                from pywinauto.mouse import move
                for xy in [(155,240),(194,230),(240,218),(283,220),(305,227),(303,229)]:
                    move(coords=xy)
                    time.sleep(.15)
            if condition=='C4':
                send_keys('{PGDN}{PGDN}{PGUP}',pause=.65)
                # Restore focus to the start of the document for keyboard navigation.
                send_keys('^{HOME}')
                time.sleep(.5)
            send_keys('{TAB 4}',pause=.15)
            send_keys('한글입력기능점검'*28,pause=.012)
            if condition=='C5':
                send_keys('^{HOME}^{END}',pause=.55)
            send_keys('{TAB}{SPACE}{TAB}{ENTER}',pause=.22)
        else:
            send_keys('{TAB 8}',pause=.16)
            if condition=='C2':
                time.sleep(1.2)
            if condition=='C6':
                send_keys('b-104^a',pause=.16)
            send_keys(('x{BACKSPACE}' if condition=='C3' else '')+'c-212{TAB}{ENTER}',pause=.19)
        wait_for(lambda: len(list(root.glob('outputs/**/run.json')))>=count+take,25)
        time.sleep(.8)
    done=focus("과제 녹화")
    print("Completion:",[x.window_text() for x in done.children() if x.class_name()=='Static'][:2])
    send_keys('{ENTER}')
    proc.wait(timeout=25)
    assert proc.returncode==0

if __name__=='__main__':
    execute('S01','HUMAN')
    assignments={'BASE':'S01','C3':'S01','C6':'S01','C2':'S07','C1':'S02','C5':'S02','C4':'S06'}
    for cue,sid in assignments.items():
        execute(sid,cue)
    out=root/'outputs'
    human=out/'reproductions/batch-win_test/S01/HUMAN'
    pilot=out/'human_roleplay_pilots/batch-win_test'
    runs=list(human.glob('*/run.json'))+list(pilot.glob('S*/PILOT_*/*/run.json'))
    assert len(runs)==9 and len(list(out.rglob('run.json')))==len(list(out.rglob('video.mp4')))==9
    ffmpeg=next(root.glob('ko-*/imageio_ffmpeg/binaries/ffmpeg*.exe'))
    sessions=set()
    takes=set()
    for path in runs:
        r=json.loads(path.read_text(encoding='utf8'))
        video=path.with_name('video.mp4')
        assert r['sha256']==hashlib.sha256(video.read_bytes()).hexdigest()
        assert r['submitted'] and not r['aborted'] and r['fps']==30 and r['ui_locale']=='ko-KR'
        assert r['captured_updates']>=2 and r['frames']/30==r['seconds'] and r['seconds']>1
        probe=subprocess.run([str(ffmpeg),'-hide_banner','-i',str(video)],capture_output=True)
        assert b'1280x720' in probe.stderr and b'30 fps' in probe.stderr and b'Audio:' not in probe.stderr
        assert r['provenance'].encode() in video.read_bytes()
        # Burned-in badge uses dark orange, while ordinary captures have a blue header.
        rgb=subprocess.check_output([str(ffmpeg),'-v','error','-i',str(video),'-frames:v','1',
                                     '-vf','crop=400:40:880:0','-pix_fmt','rgb24','-f','rawvideo','-'])
        orange=sum(1 for R,G,B in zip(rgb[::3],rgb[1::3],rgb[2::3]) if 92<R<140 and 27<G<70 and B<33)
        print('1280x720 30fps, badge pixels:',orange)
        assert (orange>1000)==(r['condition']!='HUMAN')
        data=subprocess.check_output([str(ffmpeg),'-v','error','-xerror','-i',str(video),'-pix_fmt','gray','-f','rawvideo','-'])
        size=1280*720
        assert len(data)==r['frames']*size and data[:size]!=data[-size:]
        if r['condition']=='HUMAN':
            assert r['status']=='MANUAL_REVIEW' and r['reference_slot']=='V074'
            sessions.add(r['session'])
            takes.add(r['take'])
        else:
            c=r['assigned_condition']
            assert r['condition']=='PILOT_'+c and r['provenance']=='HUMAN_ROLEPLAY_PILOT'
            assert r['scenario']==assignments[c] and r['operator']=='human' and r['status']=='PILOT_REVIEW'
            assert r['reference_slot']==bank[assignments[c]]['videos'][c]
            if c=='C3':
                assert r['metrics']['backspaces']==1
            if c=='C1':
                assert r['metrics']['pointerDistance']>0
            if c=='C4':
                assert r['metrics']['scrollEvents']>0
            with (pilot/'pilot_index.csv').open(encoding='utf-8-sig') as f:
                rows=list(csv.DictReader(f))
            assert len(rows)==7 and {x['assigned_condition'] for x in rows}==set(assignments)
            entry=next(x for x in rows if x['run']==r['run'])
            assert entry['sha256']==r['sha256'] and pilot/entry['file']==video
            assert entry['reference_slot']==r['reference_slot'] and entry['assigned_condition']==c
            assert float(entry['seconds'])==r['seconds']
            for key in ['backspaces','scrollEvents','scrollReversals','revisits','clicks','lostFocus','resized']:
                assert int(entry[key])==r['metrics'][key]
        print("Decoded and verified",r['condition'],r['take'],r['seconds'],r['frames'],r['status'])
    assert takes=={1,2} and len(sessions)==1
