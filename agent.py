"""Map Agent S3's GUI actions to the study page, never to the host desktop."""
import ast
import json
import os
import random
import time
from urllib.request import urlopen

from cues import executor_profile_for
from motion import HumanMotion, HumanPyautogui

MODEL = 'gpt-5-2025-08-07'
ENDPOINT = 'http://127.0.0.1:8000/v1'


def make_agent():
    from gui_agents.s3.agents.agent_s import AgentS3
    from gui_agents.s3.agents.grounding import OSWorldACI
    with urlopen(ENDPOINT + '/grounding_space?width=1280&height=720', timeout=10) as r:
        space = json.load(r)
    planner = dict(engine_type='openai', model=MODEL, temperature=1,
                   api_key=os.environ['OPENAI_API_KEY'])
    ground = dict(engine_type='vllm', model='opencua-32b', base_url=ENDPOINT,
                  api_key='EMPTY', grounding_width=space['width'], grounding_height=space['height'])
    aci = OSWorldACI(env=None, platform='linux', width=1280, height=720,
                     engine_params_for_generation=planner,
                     engine_params_for_grounding=ground, code_agent_budget=0)
    return AgentS3(planner, aci, platform='linux', max_trajectory_length=6,
                   enable_reflection=True)


def key(k):
    return {'ctrl':'Control','shift':'Shift','alt':'Alt','esc':'Escape',
            'pageup':'PageUp','pagedown':'PageDown','space':'Space',
            'up':'ArrowUp','down':'ArrowDown','left':'ArrowLeft','right':'ArrowRight'
            }.get(k.lower(), k.title() if len(k)>1 else k)


class Browser:
    def __init__(self, page):
        self.page = page
        self.x, self.y = 640, 360
        page.mouse.move(self.x, self.y)

    def where(self):
        return self.x, self.y

    def path(self, points, delays):
        start = time.monotonic()
        for (x,y), delay in zip(points, delays):
            start += delay
            time.sleep(max(0, start-time.monotonic()))
            self.x, self.y = max(0,min(1279,x)), max(0,min(719,y))
            self.page.mouse.move(self.x, self.y)

    def click(self, button):
        self.page.mouse.click(self.x, self.y, button=button)

    def write(self, message, interval=0):
        self.page.keyboard.insert_text(message)

    def press(self, keys):
        for k in keys if isinstance(keys,list) else [keys]:
            self.page.keyboard.press(key(k))

    def hotkey(self, *keys):
        self.page.keyboard.press('+'.join(map(key, keys)))

    def keyDown(self, k):
        self.page.keyboard.down(key(k))

    def keyUp(self, k):
        self.page.keyboard.up(key(k))

    def scroll(self, n):
        self.page.mouse.wheel(0, -100*n)

    def hscroll(self, n):
        self.page.mouse.wheel(100*n, 0)

    def mouseDown(self, button):
        self.page.mouse.down(button=button)

    def mouseUp(self, button):
        self.page.mouse.up(button=button)


def executor(page, cue, seed):
    profile = executor_profile_for(cue)
    rng = random.Random(seed)
    browser = Browser(page)
    params = {k:profile[k] for k in ('curved','micro_adjust','jitter_px','bow_min',
                                     'bow_max','undershoot_prob','duration_scale')}
    motion = HumanMotion(rng, env=browser, **params)
    return HumanPyautogui(browser, motion, rng, profile)


def apply_action(driver, code):
    allowed = {'click','doubleClick','moveTo','move','dragTo','mouseDown','mouseUp',
               'write','typewrite','press','hotkey','keyDown','keyUp','scroll','vscroll','hscroll'}
    copied = None
    for node in ast.parse(code).body:
        if isinstance(node, (ast.Import, ast.Try)):  # skip S3 clipboard setup
            continue
        if not isinstance(node, ast.Expr) or not isinstance(node.value, ast.Call):
            raise ValueError('Unsupported S3 statement')
        call = node.value
        fn = ast.unparse(call.func)
        args = [ast.literal_eval(a) for a in call.args]
        kwargs = {k.arg:ast.literal_eval(k.value) for k in call.keywords}
        if fn == 'time.sleep':
            time.sleep(min(5, args[0]))
        elif fn == 'pyperclip.copy':
            copied = args[0]
        elif copied is not None and fn=='pyautogui.hotkey' and args==['ctrl','v']:
            driver.write(copied)
            copied = None
        elif fn in {'pyautogui.' + name for name in allowed}:
            getattr(driver, fn.split('.')[1])(*args, **kwargs)
        else:
            raise ValueError('Unsupported S3 action: ' + fn)


def run(page, agent, report, deadline):
    driver = executor(page, report['condition'], report['seed'])
    report.update(stats=driver.stats, trace=[], planner=MODEL, grounder='OpenCUA-32B')
    for step in range(24):
        if time.monotonic() >= deadline:
            break
        info, actions = agent.predict(instruction=report['prompt'],
                                      observation={'screenshot':page.screenshot()})
        code = actions[0] if actions else 'FAIL'
        report['trace'].append(dict(step=step, at_s=round((time.time_ns()-report['started_ns'])/1e9,3), action=code, plan=info.get('plan_code', info.get('executor_plan',''))))
        if code.strip() in ('DONE','FAIL') or time.monotonic() >= deadline:
            break
        apply_action(driver, code)
        page.wait_for_timeout(350)
        if page.evaluate('study.submitted || study.aborted'):
            break


def demo(page, report):
    # Fixed DOM targets for an offline pipeline test. Never an experimental take.
    driver = executor(page, 'C3', 42)
    report['stats'] = driver.stats
    for sel in ['[data-k=timetables]', '[data-k=craft-timetable]',
                '[data-k=studio-relocation]', '#answer', '#submitAns']:
        target = page.locator(sel).first
        target.scroll_into_view_if_needed(timeout=3000)
        box = target.bounding_box()
        x,y = [round(box[a]+box[b]/2) for a,b in [('x','width'),('y','height')]]
        apply_action(driver, f'import pyautogui; pyautogui.click({x},{y})')
        if sel=='#answer':
            apply_action(driver, "pyautogui.write('C-212')")
        page.wait_for_timeout(350)
