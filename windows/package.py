"""Package a clean x64 build using a local cache of the embeddable runtime and wheels."""
import hashlib,json,shutil,sys,tempfile,zipfile
from pathlib import Path
from html import escape
root=Path(__file__).resolve().parents[1]
cache=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
goals=json.loads((root/'instructions_ko.json').read_text(encoding='utf8'))
bank=json.loads((root/'scenarios.json').read_text(encoding='utf8'))
assert len(goals)==20 and goals.keys()==bank.keys()
end={'search':'답변 제출','forum':'답글 게시','form':'반납 제출','booking':'예약하기','compare':'이 제품으로 결정','flight':'예약 완료','shopping':'결제'}
intro='평소 쓰시는 대로 자연스럽게 해 주시면 됩니다. 서두르지 않으셔도 됩니다.'
guide=(root/'windows/README.md').read_text()
guide+='\n## 과제별 진행표 · 연구자용\n\n각 행의 S 번호를 앱에서 선택한다. V 번호는 연구자 배정 참조값이다.\n\n'
for sid,row in bank.items():
    guide+=f"### {sid} · {row['videos']['HUMAN']}\n\n"+goals[sid].replace('\n','  \n')+f"\n\n마지막 버튼은 **{end[row['task']]}** 이다. 저장 후 2회차도 같은 과제로 진행한다.\n\n"
(out/'HUMAN_KO.md').write_text(guide,encoding='utf8')
def pack(base,name):
    with zipfile.ZipFile(out/name,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(base.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(base))
    with zipfile.ZipFile(out/name) as z:assert z.testzip() is None
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp)
    cards=base/'과제지'
    cards.mkdir()
    for sid,g in goals.items():
        page='''<!doctype html><html lang="ko"><meta charset="utf-8"><title>과제 '''+sid+'''</title>
        <style>body{font:20px/1.8 "Malgun Gothic",sans-serif;max-width:720px;margin:8vh auto;padding:24px;word-break:keep-all}h1{color:#0a6260}section{white-space:pre-line;padding:24px;background:#edf6f5;border-left:4px solid teal}footer{font-size:17px;color:#374e5d}</style>
        <h1>과제 '''+sid+'</h1><p>'+intro+'</p><section>'+escape(g)+'</section><footer><p>같은 과제를 두 번 수행합니다. 각 회차의 안내를 읽고 녹화 시작을 눌러 주세요. 실제 개인정보를 입력하지 마세요. 중단하려면 Esc를 누르세요.</p></footer></html>'
        (cards/(sid+'.html')).write_text(page,encoding='utf8')
    pack(base,'human_cards_ko.zip')
    (base/'먼저 읽기.txt').write_text(guide.split('## 과제별')[0].replace('**',''),encoding='utf-8-sig')
    shutil.copyfile(cache/'ChiCue.exe',base/'ChiCue.exe')
    runtime=base/'runtime'
    for f in [cache/'python.zip',*sorted((cache/'wheels').glob('*.whl'))]:
        with zipfile.ZipFile(f) as z:z.extractall(runtime)
    assert (runtime/'python313._pth').exists() and (runtime/'playwright/driver/node.exe').exists()
    (runtime/'windows/team').mkdir(parents=True,exist_ok=True)
    shutil.copyfile(root/'windows/team/assignments.csv',runtime/'windows/team/assignments.csv')
    for fn in 'team_queue.py pilot.py capture.py record.py human_app.py korean.py cues.py motion.py provenance.py agent.py instructions_ko.json scenarios.json goals_ko.json'.split():
        shutil.copyfile(root/fn,runtime/fn)
    for sub in ['templates','static']:
        shutil.copytree(root/sub,runtime/sub)
    pack(base,'ChiCue_KO_Windows_x64.zip')
for f in out.glob('*.zip'):print(f.name,f.stat().st_size,hashlib.sha256(f.read_bytes()).hexdigest())
