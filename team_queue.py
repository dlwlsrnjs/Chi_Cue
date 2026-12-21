"""Resolve three-person practice progress from local, verified recording pairs."""
import csv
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
    message(f'{owner} 담당 · 40회 모두 저장했습니다. 영상과 로그를 검수해 주세요.\n{root/"outputs"}')
