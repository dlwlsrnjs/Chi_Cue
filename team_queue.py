"""Resolve three-person practice progress from local, verified recording pairs."""
import csv
import hashlib
import io
import os
import zipfile
import zlib
import json
from pathlib import Path
import secrets
from typing import NamedTuple

import pilot
from provenance import digest, output_path, KIND

PLAN = Path(__file__).parent/'windows/team/assignments.csv'


class Step(NamedTuple):
    owner: str
    sid: str
    condition: str
    slot: str
    take: int

    @property
    def role(self):
        return self.condition != 'HUMAN'

    @property
    def batch(self):
        return 'team'+self.owner+('_role' if self.role else '_practice')

    @property
    def label(self):
        return 'PILOT_'+self.condition if self.role else 'HUMAN'

    def folder(self, root):
        return root/output_path(self.batch,self.role)/self.sid/self.label


def plan(owner):
    with PLAN.open(encoding='utf-8-sig',newline='') as f:
        rows = list(csv.reader(f))[1:]
    steps = [Step(a,s,c,v,i) for a,s,c,v,n in rows if a==owner for i in range(1,int(n)+1)]
    if len(steps)!=40 or len(set(steps))!=40:
        raise ValueError('Invalid team assignment')
    return steps


def saved(root, step, session=None):
    matches=[]
    for path in step.folder(root).glob('*/run.json'):
        try:
            r=json.loads(path.read_text(encoding='utf8'))
            if not isinstance(r,dict) or not r.get('session') or (session and session!=r['session']):
                continue
            expected=dict(run=path.parent.name, batch=step.batch, scenario=step.sid,
                          condition=step.label, take=step.take, reference_slot=step.slot,
                          provenance=pilot.KIND if step.role else KIND, submitted=True, aborted=False)
            if r.get('error') or any(r.get(k)!=v for k,v in expected.items()):
                continue
            video=path.with_name('video.mp4')
            if video.stat().st_size and digest(video)==r.get('sha256'):
                matches.append(r)
        except (FileNotFoundError,ValueError):
            continue
    return min(matches,key=lambda x:x.get('started_ns',0),default=None)


def progress(root,steps):
    done={}
    for i,step in enumerate(steps):
        if step.take==2 and i-1 not in done:
            continue
        row=saved(root,step,done[i-1]['session'] if step.take==2 else None)
        if row:
            done[i]=row
    return done


def csv_bytes(rows):
    stream=io.StringIO(newline='')
    writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode('utf-8-sig')


def package_team(root,owner):
    """Publish only the 40 completed pairs for this owner; never archive a directory tree."""
    steps=plan(owner)
    done=progress(root,steps)
    if len(done)!=40:
        raise ValueError('Incomplete team recordings')
    outputs=root/'outputs'
    folder=outputs/'delivery'/owner
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/f'ChiCue_{owner}_40_PRACTICE.zip'
    movies={}
    files={}
    rows=[]
    pilots=[]
    for i,step in enumerate(steps):
        r=done[i]
        source=step.folder(root)/r['run']
        log=(source/'run.json').read_bytes()
        if json.loads(log)!=r:
            raise ValueError('Recording changed during export')
        name=source.relative_to(outputs).as_posix()
        video=name+'/video.mp4'
        files[name+'/run.json']=log
        movies[video]=(source/'video.mp4',r['sha256'])
        rows.append(dict(owner=owner,step=i+1,scenario=step.sid,reference_slot=step.slot,
                         condition=step.label,take=step.take,run=r['run'],seconds=r['seconds'],
                         status=r['status'],provenance=r['provenance'],video=video,
                         log=name+'/run.json',sha256=r['sha256']))
        if step.role:
            pilots.append(pilot.index_row(r,source.relative_to(root/output_path(step.batch,True))/'video.mp4'))
    if len(movies)!=40 or len(files)!=40:
        raise ValueError('Duplicate recording')
    files['index.csv']=csv_bytes(rows)
    files[f'human_roleplay_pilots/batch-team{owner}_role/pilot_index.csv']=csv_bytes(pilots)
    files['README_KO.txt']=(f'ChiCue {owner} 담당 · 신규 팀 연습 40회\n'
        '압축을 전부 풀고 index.csv에서 순번별 영상과 로그 경로를 확인하세요.\n'
        'HUMAN은 일반 연습, PILOT은 사람이 수행한 역할 파일럿입니다. 과거 실험 원본이나 모델 실행 자료로 사용할 수 없습니다.\n'
        '저장 확인과 과제 성공 판정은 별개입니다. 재시도 중 배정표의 진도에 반영된 회차만 포함합니다.\n').encode('utf-8-sig')

    def verified(path):
        try:
            with zipfile.ZipFile(path) as z:
                if sorted(z.namelist())!=sorted([*files,*movies]):
                    return False
                if any(z.read(k)!=v for k,v in files.items()):
                    return False
                for name,(_,expected) in movies.items():
                    with z.open(name) as f:
                        h=hashlib.sha256()
                        for part in iter(lambda:f.read(1024*1024),b''):
                            h.update(part)
                        if h.hexdigest()!=expected:
                            return False
            return True
        except (OSError,zipfile.BadZipFile,EOFError,zlib.error,RuntimeError):
            return False

    if dest.exists() and verified(dest):
        return dest
    tmp=dest.with_suffix('.part')
    try:
        with zipfile.ZipFile(tmp,'w',allowZip64=True) as z:
            for name,(source,_) in movies.items():
                z.write(source,name,compress_type=zipfile.ZIP_STORED)
            for name,data in files.items():
                z.writestr(name,data,compress_type=zipfile.ZIP_DEFLATED)
        if not verified(tmp):
            raise ValueError('Archive verification failed')
        tmp.replace(dest)
    finally:
        tmp.unlink(missing_ok=True)
    return dest


def run_team(browser,home,root,owner,message):
    from record import record, BANK
    steps=plan(owner)
    done=progress(root,steps)
    pilot_folder=root/output_path('team'+owner+'_role',True)

    def refresh_index():
        if pilot_folder.exists():
            try:
                pilot.export(pilot_folder)
            except (OSError,ValueError,KeyError):
                message('영상은 보존됩니다. pilot_index.csv를 닫고 파일럿 로그를 확인한 뒤 다시 실행하세요.',True)
                return False
        return True

    if not refresh_index():
        return
    for i,step in enumerate(steps):
        if i in done:
            continue
        if BANK[step.sid]['videos'][step.condition]!=step.slot:
            raise ValueError('Unexpected slot')
        session=done[i-1]['session'] if step.take==2 else secrets.token_hex(8)
        text=f'{owner} 담당 · {i+1}/40 · {step.sid} · {step.slot} · {step.condition}'
        home.set_content(f'<html lang="ko"><title>팀 녹화 진행 중</title><main style="font:21px sans-serif;padding:50px"><h2>{text}</h2>저장 {len(done)}회 · 과제 창에서 진행하세요. 쉬려면 과제 창에서 Esc를 누르세요.</main></html>')
        if not record(browser,step.sid,step.condition,step.take,session=session,output_root=root,
                      roleplay=step.role,batch=step.batch,team=(owner,i+1)):
            message(f'{owner} 담당 · {len(done)}/40회 저장됨\n다음 실행에서 {owner}를 고르면 {step.sid} {step.condition} {step.take}회차부터 다시 시작합니다.')
            return
        row=saved(root,step,session)
        if not row:
            message('제출 또는 영상과 로그의 일치 여부를 확인하지 못했습니다. 다음 실행에서 이 회차를 다시 진행하세요.',True)
            return
        done[i]=row
        if step.role and not refresh_index():
            return
    home.set_content(f'<html lang="ko"><title>전달용 ZIP 준비</title><main style="font:21px sans-serif;padding:50px"><h2>{owner} 담당 · 40회 저장됨</h2>영상과 로그를 압축하고 확인하고 있습니다. 완료 안내가 나올 때까지 기다려 주세요.</main></html>')
    try:
        archive=package_team(root,owner)
    except (OSError,ValueError,KeyError,zipfile.BadZipFile,RuntimeError) as exc:
        message(f'{owner} 담당 · 전달용 ZIP을 준비하지 못했습니다 ({type(exc).__name__}).\n원본은 보존됩니다. 열린 ZIP을 닫고 저장 공간과 파일을 확인한 뒤 다시 실행해 {owner}를 선택하세요.',True)
        return
    message(f'{owner} 담당 · 40회 모두 저장했습니다.\n영상 40개와 로그 40개를 확인했습니다.\n\n{archive}\n\n확인을 누르면 폴더가 열립니다. ZIP 한 개를 연구팀의 비공개 경로로 전달하세요.')
    try:
        os.startfile(archive.parent)
    except OSError:
        message(f'폴더를 직접 열어 주세요.\n{archive.parent}',True)
