import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import sync_playwright
import record
from capture import BANK, ROOT, task_page
from human_app import NAMES, choose


class KoreanCapture(unittest.TestCase):
    @patch.dict(os.environ, CHI_CUE_UI='ko')
    def test_all_screens(self):
        goals=json.loads((ROOT/'instructions_ko.json').read_text(encoding='utf8'))
        self.assertEqual(set(goals),set(BANK))
        self.assertEqual(len(NAMES),20)
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            home=browser.new_page()
            home.evaluate("""() => {window.timer=setInterval(()=>{
                if(document.querySelectorAll('option').length!==21)return;
                clearInterval(timer);
                document.querySelector('select').value='S14';
                document.querySelector('#check').click();
                document.querySelector('details button').click()
            },40)}""")
            self.assertEqual(choose(home,'test'),'S14')
            home.close()
            for sid,r in BANK.items():
                task=r['task']
                p=task_page(browser,task,sid)
                p.set_default_timeout(2300)
                self.assertEqual(p.evaluate('navigator.language'),'ko-KR')
                self.assertRegex(p.title(),'[가-힣]')
                if task=='search':
                    for k in ['timetables','craft-timetable','studio-relocation']:
                        p.click(f'a[data-k="{k}"]')
                    self.assertIn('화요일 저녁',p.inner_text('#view'))
                    p.fill('#answer','C-212')
                    p.click('#submitAns')
                elif task=='forum':
                    self.assertIn('백링크',p.inner_text('#thread'))
                    p.fill('#reply','테스트'*70)
                    p.click('#postBtn')
                elif task=='booking':
                    self.assertEqual(p.locator('.cap').first.is_visible(),sid!='S16')
                    p.click('#room_D305 .hd')
                    self.assertIn('13명',p.inner_text('#d_cap'))
                    p.fill('#pick','D-305')
                    p.click('#book')
                elif task=='compare':
                    p.fill('#pick','AR-410')
                    p.click('#choose')
                elif task=='shopping':
                    if sid=='S11':
                        p.fill('#q','lamp')
                        p.select_option('#cat','desk')
                        p.check('#freeship')
                    elif sid=='S03':
                        p.fill('#q','backpack')
                        p.select_option('#sort','asc')
                    else:
                        p.select_option('#sort','desc')
                    p.click('#add0')
                    self.assertIn({'S11':'Lamp','S03':'Slim','S05':'Microphone'}[sid],p.inner_text('#cartBody'))
                    p.click('#checkoutBtn')
                elif task=='form':
                    for k,v in dict(who='Test',when='2026-10-15',tag0='331902',desc0='Test',qty0='2').items():
                        p.fill('#'+k,v)
                    p.select_option('#dept','Operations')
                    p.select_option('#cond0','Worn')
                    self.assertEqual(p.inner_text('#cs_cond0'),'마모')
                    p.check('#confirm')
                    p.click('#submitReturn')
                else:
                    for k,v in dict(origin='ICN',dest='BCN',depart='2026-10-14',ret='2026-10-22').items():
                        p.fill('#'+k,v)
                    p.click('#slotBox .opt')
                    for k,v in dict(fname='Test',lname='Test',email='t@example.com').items():
                        p.fill('#'+k,v)
                    p.check('#agree')
                    p.click('button[type=submit]')
                self.assertTrue(p.evaluate('study.submitted'),sid)
                p.close()
            browser.close()

    @patch.dict(os.environ, CHI_CUE_UI='ko')
    def test_two_takes(self):
        with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
            b=pw.chromium.launch()
            def fixture(*args):
                page=task_page(*args)
                page.evaluate("""() => {
                  let timer=setInterval(()=>{
                    const btn=document.querySelector("dialog button");
                    if(!btn)return;
                    clearInterval(timer);
                    btn.click();
                    setTimeout(()=>{
                      document.querySelector("#answer").value="C-212";
                      document.querySelector("#answer").focus();
                      document.querySelector("#submitAns").click()
                    },650)
                  },40)
                }""")
                return page
            with patch.object(record,'task_page',fixture):
                for take in (1,2):
                    self.assertTrue(record.record(b,'S07','HUMAN',take,session='test',output_root=Path(tmp)))
            files=list(Path(tmp).rglob('run.json'))
            self.assertEqual(len(files),2)
            for f in files:
                r=json.loads(f.read_text(encoding='utf8'))
                self.assertIn('서두르지',r['briefing_ko'])
                self.assertEqual(r['ui_locale'],'ko-KR')
                self.assertTrue(f.with_name('video.mp4').exists())
            b.close()

    @patch.dict(os.environ, CHI_CUE_UI='ko')
    def test_manual_pilot(self):
        import csv
        import pilot
        with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
            b=pw.chromium.launch()
            home=b.new_page()
            home.evaluate("""() => {window.timer=setInterval(()=>{
                if(document.querySelectorAll('#scenario option').length!==21)return;
                clearInterval(timer);
                const select=document.querySelector('#scenario');
                document.querySelector('#pilot').click();
                const cue=document.querySelector('#cue');
                window.options={};
                for(const sid of Object.keys(bank)){
                    select.value=sid;select.onchange();
                    window.options[sid]=[...cue.options].slice(1).map(x=>x.value)
                }
                select.value='S01';select.onchange();cue.value='C3';
                document.querySelector('#check').click();
                document.querySelector('details button').click()
            },40)}""")
            self.assertEqual(choose(home,'test'),'S01/C3')
            self.assertEqual(home.evaluate('window.options'),{s:['BASE',*v['cues']] for s,v in BANK.items()})
            home.close()
            def fixture(*args):
                p=task_page(*args)
                p.evaluate("""() => {
                  let timer=setInterval(()=>{
                    const btn=document.querySelector("dialog button");
                    if(!btn)return;
                    clearInterval(timer);
                    btn.click();
                    setTimeout(()=>{
                      document.querySelector("#answer").value="C-212";
                      document.querySelector("#answer").focus();
                      document.querySelector("#submitAns").click()
                    },650)
                  },40)
                }""")
                return p
            with patch.object(record,'task_page',fixture):
                for c in ['BASE','C3']:
                    self.assertTrue(record.record(b,'S01',c,1,session='test',output_root=Path(tmp),roleplay=True))
                with self.assertRaises(ValueError):
                    record.record(b,'S01','C1',1,output_root=Path(tmp),roleplay=True)
            folder=Path(tmp)/pilot.REL
            pilot.export(folder)
            with (folder/'pilot_index.csv').open(encoding='utf-8-sig') as f:
                rows=list(csv.DictReader(f))
            self.assertEqual({x['reference_slot'] for x in rows},{'V003','V023'})
            for x in rows:
                self.assertEqual(x['provenance'],pilot.KIND)
                self.assertEqual(x['operator'],'human')
                self.assertTrue((folder/x['file']).exists())
                self.assertIn(pilot.KIND.encode(),(folder/x['file']).read_bytes())
            self.assertFalse((Path(tmp)/record.REL).exists())
            b.close()
