"""Local Korean launcher for human reproductions. No planner or API key."""
import ctypes
import json
import os
import re
from pathlib import Path
import secrets
import sys

HERE = Path(__file__).resolve().parent
BASE = Path(os.environ.get('CHI_CUE_DATA_DIR', HERE.parent if (HERE/'python313._pth').exists() else HERE))
NAMES = ['공예 시간표','토론에 반론 작성','배낭 쇼핑','노트북 비교함','상품 가격 정렬',
         '노트 작성 도구 토론','강의실 검색','토론 요약','회의실 조건 확인','도쿄 출발 편도',
         '책상용 램프 쇼핑','배터리 용량 비교','뉴욕 출발 왕복','장비 두 품목 반납',
         '장비 세 품목 반납','회의실 상세 확인','예산 내 노트북 선택','강의실 변경 확인',
         '12인 회의 예약','서울 출발 왕복']


def message(text, error=False):
    if sys.platform == 'win32':
        ctypes.windll.user32.MessageBoxW(0, text, '과제 녹화', 16 if error else 64)
    else:
        print(text)


def choose(page, batch):
    from capture import BANK
    from pilot import GUIDES
    page.set_content((HERE/'templates'/'human_start.html').read_text(encoding='utf8'))
    page.evaluate("""([names,batch,bank,guides])=>{
        window.bank=bank;window.guides=guides;
        document.querySelector('#batch').value=batch;
        names.forEach((label,i)=>{
            const s='S'+String(i+1).padStart(2,'0');
            document.querySelector('select').add(new Option(s+'　'+label,s))
        })
    }""",[NAMES,batch,BANK,GUIDES])
    from team_queue import plan, progress
    counts={a:len(progress(BASE,plan(a))) for a in 'ABC'}
    page.evaluate('''counts=>document.querySelectorAll('[data-owner]').forEach(b=>{
        const n=counts[b.dataset.owner];
        b.querySelector('span').textContent=n+'/40 저장 · '+(n===40?'완료':n?'이어하기':'시작');
        b.disabled=false;
    })''',counts)
    page.wait_for_function('window.assigned',timeout=0)
    return page.evaluate('window.assigned')


def main():
    os.environ['CHI_CUE_UI']='ko'
    os.environ.setdefault('CHI_CUE_BATCH','ko01')
    from playwright.sync_api import sync_playwright, Error
    from imageio_ffmpeg import get_ffmpeg_exe
    import pilot
    from capture import BANK
    from subprocess import run, CREATE_NO_WINDOW
    from tempfile import TemporaryDirectory
    run([get_ffmpeg_exe(),'-version'],capture_output=True,check=True,creationflags=CREATE_NO_WINDOW)
    with sync_playwright() as pw:
        for channel in ['msedge','chrome']:
            try:
                browser=pw.chromium.launch(channel=channel,headless=False,args=['--lang=ko-KR'])
                break
            except Error:
                continue
        else:
            message('Microsoft Edge 또는 Google Chrome을 설치하거나 업데이트한 후 다시 실행하세요.',True)
            return
        home=browser.new_page(locale='ko-KR',viewport={'width':980,'height':620})
        try:
            sid=choose(home,os.environ['CHI_CUE_BATCH'])
        except Error:
            if home.is_closed():
                return
            raise
        if not sid:
            return
        if sid in ('A','B','C'):
            from team_queue import run_team
            try:
                run_team(browser,home,BASE,sid,message)
            except Error:
                if not browser.is_connected() or not any(p for p in browser.contexts if p.pages and home not in p.pages):
                    message('녹화를 중단했습니다. 다시 실행해 같은 담당을 선택하면 저장되지 않은 회차부터 시작합니다.')
                else:
                    raise
            return
        batch=home.locator('#batch').input_value()
        if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,47}',batch):
            message('배치 이름에 영문과 숫자, 밑줄, 붙임표를 사용하세요.',True)
            return
        os.environ['CHI_CUE_BATCH']=batch
        from record import record
        condition='HUMAN'
        if '/' in sid:
            sid,condition=sid.split('/',1)
        roleplay=condition!='HUMAN'
        if sid not in BANK:
            return
        from provenance import output_path
        folder=BASE/output_path(batch,roleplay)
        folder.mkdir(exist_ok=True,parents=True)
        with TemporaryDirectory(dir=folder):
            pass
        dest=folder/sid/('PILOT_'+condition if roleplay else 'HUMAN')
        if not roleplay and any(dest.glob('*/run.json')):
            message(f'{sid}의 기존 녹화가 있습니다. 다른 참여자는 시작 화면에서 새 배치 이름을 사용하세요. 기존 결과를 보존하세요.',True)
            return
        home.set_content('<html lang="ko"><title>과제 진행 중</title><main style="font:22px sans-serif;padding:70px">과제 창에서 진행해 주세요. 저장이 끝날 때까지 창을 닫지 마세요.</main></html>')
        session=secrets.token_hex(8)
        for take in ((1,) if roleplay else (1,2)):
            if not record(browser,sid,condition,take,session=session,output_root=BASE,roleplay=roleplay,batch=batch):
                message(f'{take}회차 녹화를 중단했습니다. 이번 회차는 저장하지 않았습니다. 이전에 저장한 파일은 그대로 남습니다.')
                return
        browser.close()
    reports=[json.loads(x.read_text(encoding='utf8')) for x in dest.glob('*/run.json')]
    reports=sorted([r for r in reports if r['session']==session],key=lambda r:r['take'])
    if roleplay:
        if len(reports)!=1:
            raise RuntimeError('Missing pilot')
        row=reports[0]
        try:
            pilot.export(folder)
            note='파일럿 폴더의 pilot_index.csv에 기록했습니다.'
        except PermissionError:
            note='영상은 저장했습니다. CSV가 열려 있어 목록을 갱신하지 못했습니다. 닫은 뒤 다음 녹화 시 갱신됩니다.'
        message(f"사람 수행 파일럿 · {sid} · {row['reference_slot']} · {condition}\n{row['seconds']:.2f}초 · {row['status']}\n{note}\n실제 에이전트 실행 자료에서 제외됩니다.")
        os.startfile(dest/row['run'])
        return
    if len(reports)!=2:
        raise RuntimeError('Missing recording')
    summary='\n'.join(f"{r['take']}회차  {r['seconds']:.2f}초  "+('검수 대기' if r['status']=='MANUAL_REVIEW' else '녹화 상태 확인 필요') for r in reports)
    message(f'{sid} 두 회차 저장 완료\n\n{summary}\n\n확인을 누르면 저장 폴더가 열립니다.\n{dest}')
    os.startfile(dest)


if __name__=='__main__':
    try:
        # No console is attached to the portable Windows executable.
        sys.stdout=open(os.devnull,'w',encoding='utf8')
        main()
    except Exception as exc:
        message(f'녹화를 마치지 못했습니다 ({type(exc).__name__}).\n압축 해제 경로와 쓰기 권한, 디스크 여유 공간, 브라우저 상태를 확인하세요.\n이미 저장된 파일은 유지됩니다.\n{BASE}',True)
