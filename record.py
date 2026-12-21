import argparse
from datetime import datetime, timezone
from provenance import BATCH, KIND, REL, source_digest
from pathlib import Path
import json
import secrets
import tempfile
import time
from playwright.sync_api import sync_playwright
from capture import BANK, ROOT, Recorder, task_page, surface_locale
from cues import executor_profile_for, prompt_for
import agent
import pilot


def audit(report):
    m, c, a = report['metrics'], report['condition'], report.get('stats',{})
    if not report['submitted'] or report['aborted'] or report.get('error'):
        return 'INCOMPLETE'
    if m['lostFocus'] or m['resized'] or report['captured_updates'] < 2:
        return 'CHECK_CAPTURE'
    if report.get('provenance')==pilot.KIND:
        return 'PILOT_REVIEW'
    if c=='C3' and (m['backspaces']!=1 or a['forced_corrections']!=1):
        return 'CHECK_CORRECTION'
    if c=='C1' and not a['pointer_moves']:
        return 'CHECK_POINTER'
    if c in ('C2','C5','C6') and not a['pause_count']:
        return 'CHECK_PAUSE'
    if c=='C4' and not m['scrollEvents']:
        return 'CHECK_SCROLL'
    return 'MANUAL_REVIEW'


def record(browser, scenario, condition, take, planner=None, session=None, output_root=None, roleplay=False, batch=BATCH, team=None):
    row = BANK[scenario]
    run_id = secrets.token_hex(8)
    if roleplay and (planner is not None or condition not in ['BASE',*row['cues']]):
        raise ValueError('Choose a valid manual pilot assignment')
    manual = condition == 'HUMAN' or roleplay
    from provenance import output_path
    rel = output_path(batch,roleplay)
    label = 'PILOT_'+condition if roleplay else condition
    out = (output_root or ROOT)/rel/scenario/label/run_id
    out.mkdir(parents=True)
    report = dict(run=run_id, session=session, scenario=scenario, condition=condition, take=take,
                  task=row['task'], variant=row['variant'], goal=row['goal'],
                  reference_slot=row['videos'].get(condition), chromium=browser.version)
    report.update(ui_locale=surface_locale(), batch=batch, provenance='SCRIPTED_DEMO' if condition=='DEMO' else KIND,
                  source_sha256=source_digest(), fps=30, viewport=[1280,720])
    if roleplay:
        report.update(provenance=pilot.KIND, operator='human', condition=label,
                      assigned_condition=condition, cue_executed=None)
    if planner:
        report.update(seed=secrets.randbits(32), profile=executor_profile_for(condition),
                      prompt=row['goal']+prompt_for(condition))
    page = task_page(browser, row['task'], scenario)
    if manual:
        page.bring_to_front()
        instructions = 'instructions_ko.json' if surface_locale()=='ko-KR' else 'goals_ko.json'
        goal = json.loads((ROOT/instructions).read_text(encoding='utf8'))[scenario]
        briefing = '평소 쓰시는 대로 자연스럽게 해 주시면 됩니다. 서두르지 않으셔도 됩니다.'
        heading = f'{take}회차 / 총 2회'
        if roleplay:
            title,briefing=pilot.GUIDES[condition]
            heading=f"사람 수행 파일럿 · {report['reference_slot']} · {condition} {title}"
            pilot.badge(page,report['reference_slot'],condition)
        if team:
            owner,number=team
            report.update(team_owner=owner,team_step=number,workflow='TEAM_PRACTICE')
            heading=f"{owner} 담당 · {number}/40 · {scenario} · "+(heading if roleplay else f"{report['reference_slot']} · 일반 연습 · {heading}")
            page.evaluate("title => document.title=title",heading)
        print(heading, goal, flush=True)
        page.evaluate("""([goal,heading,briefing,team]) => {
          const box=document.createElement('dialog');
          box.style='width:620px;padding:36px;border:0;border-radius:18px;max-height:88vh;overflow:auto;font:18px/1.5 sans-serif;word-break:keep-all';
          box.innerText=heading+'\\n\\n'+goal+'\\n\\n'+briefing+'\\n과제에 지정된 가상 정보만 사용하세요. 중단은 Esc입니다.\\n';
          const btn=document.createElement('button');
          btn.textContent='녹화 시작';
          btn.onclick=()=>{box.remove(); study.ready=true};
          box.append(btn);
          if(team){
            const stop=document.createElement('button');
            stop.textContent='여기서 쉬기';
            stop.style.marginLeft='16px';
            stop.onclick=()=>{study.aborted=true};
            box.append(stop);
          }
          document.body.append(box); box.showModal();
        }""", [goal,heading,briefing,team])
        page.wait_for_function('study.ready || study.aborted', timeout=0)
        if page.evaluate('study.aborted'):
            page.close()
            return False
        page.evaluate('resetMetrics()')
        report['instructions_ko'] = goal
        report['briefing_ko'] = briefing
    print('Recording:', out, flush=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        rec = Recorder(page, Path(tmp))
        report['started_ns'] = time.time_ns()
        report['recorded_utc'] = datetime.now(timezone.utc).isoformat()
        rec.start()
        try:
            page.wait_for_timeout(250)
            deadline = time.monotonic()+900
            if condition=='DEMO':
                agent.demo(page, report)
            elif planner:
                agent.run(page, planner, report, deadline)
            else:
                page.wait_for_function('study.submitted || study.aborted', timeout=900000)
            page.wait_for_timeout(350)
        except Exception as exc:
            report['error'] = type(exc).__name__
            raise
        finally:
            state = page.evaluate('finishMetrics()')
            if state['aborted']:
                print('Aborted. No video saved.')
            else:
                report.update(state)
                def saving():
                    page.evaluate('''() => {
                      const box=document.createElement("dialog");
                      box.innerText="영상을 저장하고 있습니다. 창을 닫지 마세요.";
                      box.style="padding:36px;font-size:22px;border:none;border-radius:16px";
                      document.body.append(box);box.showModal()
                    }''')
                report.update(rec.finish(out/'video.mp4', report['provenance'], saving if manual else None))
                report['status'] = audit(report)
                m = report['metrics']
                report['review_flags'] = [name for name,flag in (
                    ('no_scroll_reversal', condition=='C4' and not m['scrollReversals']),
                    ('no_revisited_target', condition=='C5' and not m['revisits']),
                    ('check_mistake_and_recovery', condition=='C6'),
                    ('unexpected_backspace', planner is not None and condition!='C3' and m['backspaces'])
                ) if flag]
                if roleplay:
                    report['review_flags']=['human_pilot_only','manual_cue_check_required']
                (out/'run.tmp').write_text(json.dumps(report, ensure_ascii=False,
                                              indent=2), encoding='utf8')
                (out/'run.tmp').replace(out/'run.json')
                print(report['status'], round(report['seconds'],2), 's')
            page.close()
    return not state['aborted']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',choices=['list','demo','human','agent'])
    parser.add_argument('scenario',nargs='?',choices=BANK)
    parser.add_argument('cue',nargs='?')
    args = parser.parse_args()
    if args.mode=='list':
        for s,r in BANK.items():
            print(s,r['task'],r['variant'],r['videos'],r['goal'])
        return
    if args.mode=='demo':
        args.scenario='S01'
    if not args.scenario:
        parser.error('Specify S01–S20')
    human = args.mode=='human'
    if args.mode!='agent' and args.cue:
        parser.error('Cue only supported for agent')
    if args.mode=='agent' and args.cue not in ['BASE',*BANK[args.scenario]['cues']]:
        parser.error('Use an assigned condition: BASE, '+','.join(BANK[args.scenario]['cues']))
    planner = agent.make_agent() if args.mode=='agent' else None
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=not human)
        session=secrets.token_hex(8)
        for take in range(1, 3 if human else 2):
            if not record(browser,args.scenario,args.cue or args.mode.upper(),take,planner,session):
                break
        browser.close()


if __name__=='__main__':
    main()
