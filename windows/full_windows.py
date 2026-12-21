"""Run a public Windows binary with synthetic form input. No study media enters this job."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from PIL import Image, ImageDraw, ImageFont
from pywinauto import Desktop
from pywinauto.keyboard import send_keys
from pywinauto.mouse import move, click
from check_download import bank, execute, root, exe

TAB='{TAB}'
DOWN='{DOWN}'
SPACE='{SPACE}'
ENTER='{ENTER}'
OUT=Path('test_export')
BATCH='batch-'+os.environ['CHI_CUE_BATCH']
TAG='WINDOWS_AUTOMATION_TEST'
def keys(s,pause=.078):
    send_keys(s,pause=pause,with_spaces=True)

def flight(window,s,prefix):
    origin,dest,start,end,first,last={
        'S10':('HND','SIN','2026-11-03','','Mina','Park'),
        'S13':('JFK','KEF','2026-09-18','2026-09-25','Sam','Iyer'),
        'S20':('ICN','BCN','2026-10-14','2026-10-22','Jordan','Avery')
    }[s]
    keys(TAB*4+('' if end else '{RIGHT}')+TAB+prefix+origin+TAB+dest+TAB+start)
    if end:
        keys(TAB+end)
    keys(TAB*2+(DOWN if end else '')+TAB*2+(DOWN if s=='S20' else ''))
    # The departure slot is a clickable div, not a keyboard control.
    time.sleep(.45)
    screen=window.capture_as_image().convert('RGB')
    rect=window.rectangle()
    y=next((i for i in range(min(220,screen.height)) if screen.getpixel((365,i))==(31,44,61)),None)
    print('Header offset',y,'screen size',screen.size)
    if y is None:
        document=Desktop(backend='uia').window(handle=window.handle)
        document.child_window(title='07:00 - 09:00',control_type='Text').wrapper_object().click_input()
    else:
        click(coords=(rect.left+420,rect.top+y+(586 if end else 494)))
    time.sleep(.45)
    keys(TAB+first+TAB+last+TAB+first.lower()+'.'+last.lower()+'@example.com')
    keys(TAB*2+(SPACE if s=='S10' else '')+TAB+(SPACE if s=='S13' else '')+TAB*2+SPACE+TAB+ENTER)

def drive(window,s,c):
    t=bank[s]['task']
    if c=='C1':
        for xy in [(168,259),(210,247),(300,240),(380,271),(450,315),(448,312)]:
            move(coords=xy)
            time.sleep(.105)
    if c=='C2':
        time.sleep(.85)
    if c=='C4' or t in ['booking','compare','forum']:
        keys('{PGDN}{PGDN}{PGUP}',.46)
        keys('^{HOME}',.44)
    if c=='C5':
        keys('^{END}^{HOME}',.55)
    prefix='x{BACKSPACE}' if c=='C3' else ('x^a' if c=='C6' else '')
    if t=='forum':
        keys(TAB*4+prefix)
        keys('한글입력기능점검'*28,.012)
        if c=='C5':
            keys('^{HOME}^{END}',.43)
        keys(TAB+(SPACE if s=='S02' else '')+TAB+ENTER)
    elif t in ['search','booking','compare']:
        text=dict(search='C-212',booking='D-305',compare='AR-410')[t]
        keys(TAB*(8 if t=='search' else 4)+prefix+text+TAB+ENTER,.14)
    elif t=='shopping':
        keys(TAB*4)
        if s=='S05':
            keys(TAB*6+(DOWN+'{HOME}' if c=='C6' else '')+DOWN*2+TAB*5)
            count=18
        elif s=='S03':
            keys(prefix+'backpack'+TAB*2+DOWN+TAB*2+DOWN*2+TAB*2+DOWN+TAB*5)
            count=2
        else:
            keys(prefix+'lamp'+TAB*2+DOWN*3+TAB*6+SPACE+TAB*3)
            count=1
        keys(ENTER,.3)
        keys(TAB*count+ENTER)
    elif t=='form':
        items=[('331902','Soldering station',2,2),('118745','Oscilloscope probe set',1,3)]
        if s=='S15':
            items=[('204881','Bench multimeter',1,1),('331902','Soldering station',1,1),('118745','Oscilloscope probe set',2,2)]
        keys(TAB*4+prefix+('Mina Park' if s=='S14' else 'Sam Iyer')+TAB*2+DOWN*(1 if s=='S14' else 4)+TAB+('2026-10-15' if s=='S14' else '2026-09-08'))
        for tag,name,n,status in items:
            keys(TAB+tag+TAB+name+TAB+str(n)+TAB*2+DOWN*status,.05)
        keys(TAB*(3+5*(4-len(items)))+SPACE+TAB+ENTER)
    elif t=='flight':
        flight(window,s,prefix)
    else:
        raise ValueError(t)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def media(ff,video,r,pilot):
    """Decode every frame. Check the original capture against the recorder's manifest."""
    probe=subprocess.run([ff,'-hide_banner','-i',video],capture_output=True).stderr
    assert b'1280x720' in probe and b'30 fps' in probe and b'Audio:' not in probe
    pixels=subprocess.check_output([ff,'-v','error','-xerror','-i',video,'-vf','scale=160:90',
                                    '-pix_fmt','gray','-f','rawvideo','-'])
    assert len(pixels)==r['frames']*160*90 and pixels[:14400]!=pixels[-14400:]
    rgb=subprocess.check_output([ff,'-v','error','-i',video,'-frames:v','1','-vf','crop=400:40:880:0','-pix_fmt','rgb24','-f','rawvideo','-'])
    orange=sum(1 for a,b,d in zip(rgb[::3],rgb[1::3],rgb[2::3]) if 92<a<140 and 27<b<70 and d<33)
    assert (orange>1000)==pilot

def collect(s):
    ff=next(root.glob('ko-*/imageio_ffmpeg/binaries/ffmpeg*.exe'))
    human=root/'outputs'/'reproductions'/BATCH/s/'HUMAN'
    pilots=root/'outputs'/'human_roleplay_pilots'/BATCH
    files=list(human.glob('*/run.json'))+list((pilots/s).glob('PILOT_*/*/run.json'))
    assert len(files)==6
    with (pilots/'pilot_index.csv').open(encoding='utf-8-sig') as f:
        index={x['run']:x for x in csv.DictReader(f) if x['scenario']==s}
    assert len(index)==4
    sessions=set()
    seen=set()
    for path in files:
        r=json.loads(path.read_text(encoding='utf8'))
        original=path.with_name('video.mp4')
        cue=r.get('assigned_condition','HUMAN')
        pilot=cue!='HUMAN'
        slot=bank[s]['videos'][cue]
        assert r['reference_slot']==slot and r['scenario']==s
        assert r['sha256']==digest(original) and r['submitted'] and not r['aborted']
        assert r['fps']==30 and r['frames']/30==r['seconds'] and r['ui_locale']=='ko-KR'
        assert r['captured_updates']>=2
        media(ff,original,r,pilot)
        if pilot:
            assert r['status']=='PILOT_REVIEW' and r['provenance']=='HUMAN_ROLEPLAY_PILOT'
            entry=index[r['run']]
            assert entry['sha256']==r['sha256'] and pilots/entry['file']==original
            assert entry['assigned_condition']==cue and float(entry['seconds'])==r['seconds']
            for k in ['backspaces','scrollEvents','scrollReversals','revisits','clicks','lostFocus','resized']:
                assert int(entry[k])==r['metrics'][k]
            if cue=='C3':assert r['metrics']['backspaces']==1
            if cue=='C4':assert r['metrics']['scrollEvents']>0
            if cue=='C1':assert r['metrics']['pointerDistance']>0
        else:
            assert r['status']=='MANUAL_REVIEW' and r['condition']=='HUMAN'
            sessions.add(r['session'])
        take=r['take']
        seen.add((cue,take))
        name=f'{slot}_{s}_{cue}_T{take}_AUTO_TEST'
        folder=OUT/s/name
        folder.mkdir(parents=True)
        image=Image.new('RGB',(422,31),'#610747')
        ImageDraw.Draw(image).text((9,5),f'AUTOMATED TEST   |   {slot}   {s}   {cue}   T{take}',fill='white',
                                  font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',16))
        badge=Path(os.environ['RUNNER_TEMP'])/'test_label.png'
        image.save(badge)
        copy=folder/(name+'.mp4')
        subprocess.run([ff,'-v','error','-xerror','-i',original,'-i',badge,'-filter_complex','[0:v][1:v]overlay=2:4',
                        '-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',
                        '-metadata','comment=AUTOMATED WINDOWS TEST - NOT STUDY MEDIA','-movflags','+faststart',copy],check=True)
        media(ff,copy,r,pilot)
        assert b'AUTOMATED WINDOWS TEST' in copy.read_bytes()
        meta=dict(source=TAG,scenario=s,slot=slot,mode=cue,take=take,run=r['run'],frames=r['frames'],
                  seconds=r['seconds'],video=copy.name,sha256=digest(copy),source_sha256=r['sha256'],
                  operator='SCRIPTED_WINDOWS_INPUT',application_sha256=digest(exe),commit=os.environ['GITHUB_SHA'])
        (folder/'test.json').write_text(json.dumps(meta,indent=2))
        (folder/'recorder_run.json').write_bytes(path.read_bytes())
        print('Verified',name,r['seconds'])
    assert seen=={(c,1) for c in bank[s]['videos']}|{('HUMAN',2)} and len(sessions)==1
    with (OUT/s/'pilot_index.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(next(iter(index.values()))))
        w.writeheader()
        w.writerows(index.values())

if __name__=='__main__':
    for scenario in os.environ['SCENARIOS'].split(','):
        for condition in ['HUMAN','BASE',*bank[scenario]['cues']]:
            execute(scenario,condition,drive)
        collect(scenario)
