import itertools
import json
import tempfile
import unittest
import csv
import review
from pathlib import Path
from unittest.mock import patch
import imageio_ffmpeg
from playwright.sync_api import sync_playwright
import agent
import record
from capture import BANK, ROOT, task_page
from cues import executor_profile_for


class Study(unittest.TestCase):
    def test_design(self):
        self.assertEqual(set(BANK),set(json.loads((ROOT/'goals_ko.json').read_text(encoding='utf8'))))
        cells = [tuple(sorted(row['cues'])) for row in BANK.values()]
        self.assertCountEqual(cells,itertools.combinations('C1 C2 C3 C4 C5 C6'.split(),3))
        for r in BANK.values():
            self.assertEqual(set(r['videos']),{'HUMAN','BASE',*r['cues']})
        self.assertCountEqual([v for r in BANK.values() for v in r['videos'].values()],
                              [f'V{i:03}' for i in range(1,101)])
        self.assertFalse(executor_profile_for('BASE')['typing'])
        self.assertEqual(executor_profile_for('C1')['undershoot_prob'],0.35)

    def test_selection(self):
        group=[(dict(run=k,started_ns=t,condition='BASE',status='MANUAL_REVIEW'),k)
               for k,t in [('later',200),('first',100)]]
        rows={k:dict(cue='PASS') for _,k in group}
        raters=[{k:dict.fromkeys(review.CRITERIA,'2') for _,k in group} for _ in range(2)]
        self.assertEqual(review.winner(group,rows,raters)[:3],(-24,100,'first'))
        raters[1]['first']['validity']='1'
        self.assertEqual(review.winner(group,rows,raters)[2],'later')
        raters[0]['later']['integrity']='3'
        with self.assertRaises(ValueError):
            review.winner(group,rows,raters)
        human=[(dict(run=k,session='one',take=t,condition='HUMAN',status='MANUAL_REVIEW'),k)
               for k,t in [('b',2),('a',1)]]
        rows={k:dict(privacy='PASS',capture='PASS',task='PASS') for _,k in human}
        self.assertEqual(review.winner(human,rows,[])[2],'a')
        rows['a']['task']='FAIL'
        self.assertEqual(review.winner(human,rows,[])[2],'b')

    def test_browser(self):
        with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
            browser=pw.chromium.launch()
            for name in sorted({r['task'] for r in BANK.values()}):
                p=task_page(browser,name)
                self.assertTrue(p.locator('main').inner_text())
                p.close()
            p=task_page(browser,'search')
            p.mouse.click(5,5)
            p.mouse.move(5,105)
            p.mouse.click(105,105)
            m=p.evaluate('finishMetrics().metrics')
            self.assertAlmostEqual(m['curvature'],2**0.5)
            p.mouse.click(5,5)
            self.assertEqual(p.evaluate('study.metrics.revisits'),1)
            d=agent.executor(p,'C3',42)
            p.focus('#answer')
            agent.apply_action(d,"import pyautogui; pyautogui.write('C-212')")
            self.assertEqual(p.input_value('#answer'),'C-212')
            self.assertEqual(p.evaluate('study.metrics.backspaces'),1)
            p.close()
            # Simulate a participant in an isolated directory; no human data.
            root=Path(tmp)
            (root/'goals_ko.json').write_bytes((ROOT/'goals_ko.json').read_bytes())
            def fixture(*args):
                page=task_page(*args)
                page.evaluate("""() => {
                  const handle=setInterval(()=>{
                    const b=document.querySelector('dialog button');
                    if(!b) return;
                    clearInterval(handle);
                    b.click();
                    setTimeout(()=>{
                      document.dispatchEvent(new MouseEvent('mousemove',{clientX:300,clientY:200}));
                      document.querySelector('#answer').value='C-212';
                      document.querySelector('#answer').focus();
                      document.querySelector('#submitAns').click();
                    },600);
                  },50)
                }""")
                page.set_default_timeout(5000)
                return page
            with patch.object(record,'ROOT',root), patch.object(record,'task_page',fixture):
                for take in (1,2):
                    self.assertTrue(record.record(browser,'S01','HUMAN',take))
            self.assertEqual(len(list(root.rglob('video.mp4'))),2)
            for path in root.rglob('video.mp4'):
                frames=imageio_ffmpeg.read_frames(str(path))
                meta=next(frames)
                self.assertEqual(meta['size'],(1280,720))
                self.assertEqual(meta['fps'],30)
                frames.close()
                self.assertTrue(json.loads(path.with_name('run.json').read_text(encoding='utf8'))['submitted'])
            with patch.object(review, 'OUT', root/review.REL), patch.object(review,'SHEET',root/review.REL/'review.csv'):
                review.sheet()
                with review.SHEET.open(encoding='utf-8-sig') as f:
                    rows=list(csv.DictReader(f))
                self.assertEqual(len(rows),2)
                for row in rows:
                    row.update(privacy='PASS',task='PASS',capture='PASS')
                with review.SHEET.open('w',encoding='utf-8-sig',newline='') as f:
                    w=csv.DictWriter(f,fieldnames=review.FIELDS)
                    w.writeheader()
                    w.writerows(rows)
                review.export()
                review.verify()
                files=list((review.OUT/'blind').glob('REPRO-*.mp4'))
                self.assertEqual(len(files),1)
                self.assertIn(b'NEW_REPRODUCTION',files[0].read_bytes())
                files[0].write_bytes(b'changed')
                with self.assertRaises(ValueError):
                    review.verify()
            browser.close()
