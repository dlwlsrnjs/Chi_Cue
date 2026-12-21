"""Validate all CI artifacts and build a browsable offline index."""
from pathlib import Path
import csv,hashlib,html,json,statistics,sys
from collections import Counter
folder=Path(sys.argv[1])
bank=json.loads(Path('scenarios.json').read_text(encoding='utf8'))
records=[]
expected={(s,c,t) for s,d in bank.items() for c in d['videos'] for t in ([1,2] if c=='HUMAN' else [1])}
for p in sorted(folder.glob('S*/*/test.json')):
    m=json.loads(p.read_text())
    r=json.loads((p.parent/'recorder_run.json').read_text(encoding='utf8'))
    video=p.parent/m['video']
    assert m['source']=='WINDOWS_AUTOMATION_TEST'
    assert m['slot']==bank[m['scenario']]['videos'][m['mode']]
    assert m['source_sha256']==r['sha256'] and r['run']==m['run']
    assert hashlib.sha256(video.read_bytes()).hexdigest()==m['sha256']
    m['video']=video.relative_to(folder).as_posix()
    m['log']=(p.parent/'recorder_run.json').relative_to(folder).as_posix()
    for k in ('clicks','distanceKpx','curvature','pauseCV','backspaces','scrollEvents','scrollReversals','revisits','lostFocus','resized'):
        m[k]=r['metrics'].get(k)
    records.append(m)
assert len(records)==120 and {(r['scenario'],r['mode'],r['take']) for r in records}==expected
assert len({r['run'] for r in records})==120 and len({r['slot'] for r in records})==100
assert len(list(folder.rglob('*.mp4')))==120 and len(list(folder.rglob('pilot_index.csv')))==20
def write(name,rows):
    with (folder/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
records.sort(key=lambda r:(r['slot'],r['take']))
write('index.csv',records)
summaries=[]
for group in ['HUMAN','BASE','C1','C2','C3','C4','C5','C6','ALL_PILOTS','ALL']:
    times=[m['seconds'] for m in records if m['mode']==group or group=='ALL' or (group=='ALL_PILOTS' and m['mode']!='HUMAN')]
    summary=dict(mode=group,n=len(times),mean=statistics.mean(times),sd=statistics.stdev(times),
                 median=statistics.median(times),minimum=min(times),maximum=max(times))
    summaries.append(summary)
    print('QA_DURATION',group,len(times),*[round(summary[k],3) for k in ('mean','sd','median','minimum','maximum')])
write('duration.csv',summaries)
notes="""Windows 자동 녹화 기능 테스트 | 100개 배정 · 120개 MP4

압축을 전부 풀고 index.html을 여세요. index.csv에는 파일 경로와 해시, duration.csv에는 조건별 평균·표본 표준편차·중앙값·범위(초)가 들어 있습니다.
Windows Server 2022에서 공개 EXE를 실행하고 테스트 스크립트가 입력했습니다. HUMAN은 일반 모드 두 회차이고 나머지는 사람이 역할을 맡는 파일럿 모드를 자동으로 조작한 결과입니다. 실제 사람 참여자나 모델의 행동, 과제 수행 품질 또는 과거 실험 영상을 검증하는 자료로 쓸 수 없습니다. 일부 과제는 미리 정한 답과 반복 글자를 사용해 제출만 시험했습니다.
영상은 자동 테스트라는 표시를 왼쪽 위에 넣어 다시 인코딩한 검토본입니다. 편집으로 시간을 바꾸지 않았습니다. 녹화 직후 원본의 SHA-256과 프레임 수를 확인하고 검토본도 전 프레임 디코딩했습니다. 원본 MP4는 배포하지 않습니다.
recorder_run.json은 원래 앱이 생성한 로그입니다. 그 안의 HUMAN과 human 표시는 선택한 화면 모드입니다. 그 해시와 pilot_index.csv의 원본 경로·해시는 변환 전 기준입니다. test.json에 자동 입력 사실, 실행 ID, EXE 해시, 원본 해시와 배포본 해시를 분리했습니다. 개별 키 입력 원문은 기록하지 않습니다.
"""
(folder/'README_KO.txt').write_text(notes,encoding='utf-8-sig')
page="""<!doctype html><html lang="ko"><meta charset="utf-8"><title>Windows 자동 녹화 테스트</title>
<style>body{background:#f5f7fa;color:#15364a;margin:24px auto;width:94%;max-width:1200px;font:16px/1.6 system-ui}main{display:grid;grid-template-columns:2fr 3fr;gap:20px}aside{max-height:65vh;overflow:auto}button{display:block;width:100%;background:white;text-align:left;border:none;padding:10px;font:inherit;cursor:pointer;margin-bottom:2px}button:hover,button.sel{color:white;background:#075c68}video{width:100%;background:black}input{padding:10px;width:90%}a{color:#086373}pre{white-space:pre-wrap} @media(max-width:750px){main{display:flex;flex-direction:column-reverse}aside{max-height:40vh}}</style>
<h1>Windows 자동 녹화 테스트</h1><p>100개 배정 · 120편 · 자동 입력 전용 · 실험 데이터로 사용하지 마세요.</p>
<p><a href="duration.csv">길이 통계</a> · <a href="index.csv">전체 목록</a> · <a href="README_KO.txt">로그·해시 읽는 법</a></p>
<main><section><input id="q" placeholder="V023, S01, C3 등으로 검색"><aside></aside></section>
<section><h2></h2><video controls preload="metadata"></video><p><a id="movie">MP4 열기</a> · <a id="log">녹화 로그</a> · <a id="audit">검증 정보</a></p><pre></pre></section></main><script>const rows="""+json.dumps(records)+""";
const $=s=>document.querySelector(s);
for(const r of rows){
let b=document.createElement("button");b.textContent=r.slot+" · "+r.scenario+" · "+r.mode+" · "+r.take+"회 · "+r.seconds.toFixed(2)+"초";
b.onclick=()=>{$(".sel")?.classList.remove("sel");b.classList.add("sel");$("h2").textContent=b.textContent;
$("video").src=$("#movie").href=r.video;$("#log").href=r.log;$("#audit").href=r.log.replace('recorder_run','test');
$("pre").textContent="프레임 "+r.frames+"  /  클릭 "+r.clicks+"  /  삭제 "+r.backspaces+"  /  스크롤 "+r.scrollEvents;};
$("aside").append(b)}
$("button").click();
$("#q").oninput=e=>{for(const b of document.querySelectorAll("button"))b.hidden=false,b.style.display=b.textContent.toLowerCase().includes(e.target.value.trim().toLowerCase())?'block':'none'};
</script></html>"""
(folder/'index.html').write_text(page,encoding='utf8')
