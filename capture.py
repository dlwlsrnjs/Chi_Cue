"""Offline, page-only Chromium capture. No local port or desktop capture."""
import base64
import os
import hashlib
import json
from pathlib import Path
import subprocess
import time

from imageio_ffmpeg import get_ffmpeg_exe
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).resolve().parent
BANK = json.loads((ROOT / 'scenarios.json').read_text(encoding='utf8'))
TEMPLATES = Environment(loader=FileSystemLoader(ROOT / 'templates'),
                        autoescape=True, undefined=StrictUndefined)
ORIGIN = 'https://study.invalid'
SIZE = dict(width=1280, height=720)


def surface_locale():
    return 'ko-KR' if os.environ.get('CHI_CUE_UI') == 'ko' else 'en-US'


def task_page(browser, task, scenario=None):
    page = browser.new_page(viewport=SIZE, device_scale_factor=1, locale=surface_locale(),
                            accept_downloads=False, service_workers='block')
    html = TEMPLATES.get_template(f'task_{task}.html').render(
        slug='task', task_id=task, sync_marker=False)
    if surface_locale() == 'ko-KR':
        from korean import localize
        html = localize(html, task, scenario)
    # Stay on the final page for the last frames.
    html = html.replace('location.href = location.pathname + "/done";', 'return;')

    def serve(route):
        url = route.request.url
        if url == ORIGIN + '/task':
            route.fulfill(content_type='text/html; charset=utf-8', body=html)
        elif url in [ORIGIN + '/static/' + x for x in
                     ('style.css', 'logger.js', 'customselect.js')]:
            route.fulfill(path=ROOT / 'static' / url.split('/')[-1])
        else:
            route.abort()

    page.route('**/*', serve)
    page.goto(ORIGIN + '/task')
    page.wait_for_function('window.study && document.fonts.status==="loaded"')
    assert page.evaluate('[innerWidth,innerHeight,devicePixelRatio]') == [1280,720,1]
    return page


class Recorder:
    """Re-sample timestamped changes onto a 30 Hz timeline including idle time."""
    def __init__(self, page, folder):
        self.cdp = page.context.new_cdp_session(page)
        self.folder = folder
        self.frames = []
        self.cdp.on('Page.screencastFrame', self.receive)

    def receive(self, event):
        t = event['metadata']['timestamp']
        path = self.folder / f'{len(self.frames)}.jpg'
        path.write_bytes(base64.b64decode(event['data']))
        self.frames.append((t, path))
        self.cdp.send('Page.screencastFrameAck', {'sessionId':event['sessionId']})

    def start(self):
        self.cdp.send('Page.startScreencast', dict(format='jpeg', quality=95,
                      maxWidth=1280, maxHeight=720, everyNthFrame=1))

    def finish(self, dest, provenance, stopped=None):
        end = time.time()
        self.cdp.send('Page.stopScreencast')
        self.cdp.detach()
        if stopped:
            stopped()
        if not self.frames:
            raise RuntimeError('No frames received')
        start = self.frames[0][0]
        count = round((end-start)*30)
        if not 1 <= count <= 30*3600:
            raise RuntimeError('Invalid frame timestamps')
        cmd = [get_ffmpeg_exe(), '-v','error','-f','image2pipe','-framerate','30',
               '-vcodec','mjpeg','-i','pipe:0','-an','-c:v','libx264','-threads','4',
               '-metadata',f'comment={provenance} - not original study media',
               '-pix_fmt','yuv420p','-crf','17','-movflags','+faststart',str(dest)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) as proc:
            pos = -1
            for i in range(count):
                while pos+1 < len(self.frames) and self.frames[pos+1][0] <= start+i/30:
                    pos += 1
                    frame = self.frames[pos][1].read_bytes()
                proc.stdin.write(frame)
        if proc.returncode:
            raise RuntimeError('Encoding failed')
        return dict(seconds=count/30, frames=count, captured_updates=len(self.frames),
                    sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
