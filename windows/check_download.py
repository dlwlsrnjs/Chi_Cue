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
from pywinauto.keyboard import send_keys

root = Path(os.environ['LOCALAPPDATA'])/'ChiCue'
exe = Path(os.environ['RUNNER_TEMP'])/'ChiCue.exe'
assert not root.exists(), "Expected a clean runner"
desktop = Desktop(backend="win32")
def wait_for(test, seconds=45):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        result=test()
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

def execute(pilot):
    proc=subprocess.Popen([str(exe)])
    if not pilot:
        consent=focus("ChiCue 한국어 녹화기")
        consents=[b for b in consent.children() if b.control_id()==6]
        assert len(consents)==1
        consent.post_message(0x0111,6,consents[0].handle)
        print("Accepted installation on clean runner")
    home=focus("화면 과제 녹화",100)
    print("Opened assignment screen",home.window_text())
    send_keys('{TAB}{TAB}'+('{SPACE}' if pilot else '')+'{TAB}{DOWN}'+
              ('{TAB}{DOWN}{DOWN}' if pilot else '')+'{TAB}{SPACE}{TAB}{ENTER}',pause=.23)
    for take in range(1,2 if pilot else 3):
        w=focus("자료실에서 정보 찾기")
        print("Opened S01",take,w.window_text())
        send_keys('{ENTER}')
        time.sleep(1.1)
        # S01 starts with two navigation links, a search box and button, then three article links.
        send_keys('{TAB 8}',pause=.16)
        send_keys(('x{BACKSPACE}' if pilot else '')+'c-212{TAB}{ENTER}',pause=.19)
        wait_for(lambda: not window('자료실에서 정보 찾기') or
                 len(list(root.glob('outputs/**/run.json')))>=(2+take if pilot else take))
        time.sleep(.8)
    done=focus("과제 녹화")
    print("Completion:",[x.window_text() for x in done.children() if x.class_name()=='Static'][:2])
    send_keys('{ENTER}')
    proc.wait(timeout=25)
    assert proc.returncode==0

execute(False)
execute(True)
out=root/'outputs'
human=out/'reproductions/batch-win_test/S01/HUMAN'
pilot=out/'human_roleplay_pilots/batch-win_test'
runs=list(human.glob('*/run.json'))+list(pilot.glob('S01/PILOT_C3/*/run.json'))
assert len(runs)==3 and len(list(out.rglob('run.json')))==len(list(out.rglob('video.mp4')))==3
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
        assert r['condition']=='PILOT_C3' and r['provenance']=='HUMAN_ROLEPLAY_PILOT'
        assert r['assigned_condition']=='C3' and r['operator']=='human' and r['status']=='PILOT_REVIEW'
        assert r['metrics']['backspaces']==1 and r['reference_slot']=='V023'
        with (pilot/'pilot_index.csv').open(encoding='utf-8-sig') as f:
            rows=list(csv.DictReader(f))
        assert len(rows)==1 and rows[0]['sha256']==r['sha256'] and pilot/rows[0]['file']==video
        assert rows[0]['backspaces']=='1'
    print("Decoded and verified",r['condition'],r['take'],r['seconds'],r['frames'],r['status'])
assert takes=={1,2} and len(sessions)==1
