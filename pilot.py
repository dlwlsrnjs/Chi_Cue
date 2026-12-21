"""Human-operated rehearsal only. These files never enter the agent or HUMAN bank."""
import csv
import json
from provenance import BATCH, output_path

KIND = 'HUMAN_ROLEPLAY_PILOT'
REL = output_path(BATCH,True)
GUIDES = {
    'BASE': ('기본 수행', '별도 행동을 연출하지 않고 목표를 수행하세요. 모델의 일괄 입력을 흉내 내려고 외부에서 복사하거나 붙여넣지 마세요.'),
    'C1': ('포인터 이동과 미세 조정', '대상으로 이동할 때 조금 굽은 경로로 접근하고, 누르기 직전에 위치를 작게 조절해 보세요. 불필요하게 배회하지 마세요.'),
    'C2': ('멈춤과 리듬', '새 정보를 읽거나 확정할 때는 잠시 멈추고, 익숙한 단계는 바로 진행하세요. 일정한 간격으로 기다릴 필요가 없습니다.'),
    'C3': ('입력과 교정', '첫 글 입력 중 잘못된 글자 하나를 Backspace로 한 번 지우고 바로잡으세요. 최종 값은 정확히 유지하세요. 한글 조합 중 삭제는 글자 일부만 지울 수 있습니다.'),
    'C4': ('스크롤과 탐색', '내용을 읽으며 조금씩 스크롤하세요. 앞 내용을 다시 볼 때만 방향을 바꿔도 됩니다.'),
    'C5': ('비교와 재확인', '두 후보를 비교하거나 근거를 다시 열고, 최종 선택이나 입력한 내용을 한 번 더 확인한 뒤 제출하세요.'),
    'C6': ('실수와 복구', '초반 또는 중간에 가볍고 되돌릴 수 있는 실수를 한 번 하고 곧바로 바로잡으세요. 잘못된 상태로 제출하지 마세요.')
}
METRICS = ['clicks','distanceKpx','curvature','pauseCV','backspaces','scrollEvents','scrollReversals','revisits','lostFocus','resized']


def badge(page,slot,condition):
    page.evaluate("""text=>{
      const badge=document.createElement('div');
      badge.textContent=text;
      badge.id='pilot-label';
      badge.style='position:fixed;top:4px;right:8px;z-index:2147483647;background:#752f08;color:white;padding:5px 12px;border:1px solid white;font:bold 14px sans-serif;pointer-events:none';
      document.body.appendChild(badge);
    }""",f'사람 수행 파일럿 · HUMAN PILOT · {slot} · {condition}')


def index_row(r,video):
    fields=['reference_slot','scenario','assigned_condition','operator','provenance','run',
            'recorded_utc','seconds','status','sha256']
    return {**{k:r[k] for k in fields},**{k:r['metrics'].get(k) for k in METRICS},
            'file':str(video)}


def export(folder):
    """Rebuild the pilot-only index from run manifests. A missing metric stays blank."""
    rows=[]
    for path in sorted(folder.glob('S*/PILOT_*/*/run.json')):
        r=json.loads(path.read_text(encoding='utf8'))
        if r['provenance']!=KIND or r['operator']!='human':
            raise ValueError('Unexpected record in pilot folder')
        rows.append(index_row(r,path.parent.relative_to(folder)/'video.mp4'))
    if rows:
        tmp=folder/'pilot_index.tmp'
        with tmp.open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        tmp.replace(folder/'pilot_index.csv')
