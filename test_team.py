import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import team_queue as team


class TeamPractice(unittest.TestCase):
    def test_coverage(self):
        bank=json.loads((team.PLAN.parents[2]/'scenarios.json').read_text(encoding='utf8'))
        steps=[s for owner in 'ABC' for s in team.plan(owner)]
        self.assertEqual(len(steps),120)
        self.assertEqual({(s.sid,s.condition,s.slot,s.take) for s in steps},
                         {(sid,c,v,t) for sid,r in bank.items() for c,v in r['videos'].items()
                          for t in ([1,2] if c=='HUMAN' else [1])})

    def test_recovery(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            steps=team.plan('C')
            pilot_index=next(i for i,s in enumerate(steps) if s.role)

            def write(i,session):
                s=steps[i]
                folder=s.folder(root)/(session+str(i))
                folder.mkdir(parents=True)
                video=folder/'video.mp4'
                video.write_bytes(b'test fixture')
                r=dict(run=folder.name,session=session,scenario=s.sid,condition=s.label,
                       reference_slot=s.slot,batch=s.batch,take=s.take,submitted=True,
                       aborted=False,provenance=team.pilot.KIND if s.role else team.KIND,
                       sha256=team.digest(video))
                (folder/'run.json').write_text(json.dumps(r))
                return video

            first=write(0,'pair')
            write(1,'other')
            self.assertEqual(set(team.progress(root,steps)),{0})
            write(1,'pair')
            p=write(pilot_index,'pilot')
            self.assertEqual(set(team.progress(root,steps)),{0,1,pilot_index})
            self.assertFalse(team.progress(root,team.plan('B')))
            first.write_bytes(b'truncated')
            self.assertEqual(set(team.progress(root,steps)),{pilot_index})
            p.unlink()
            self.assertFalse(team.progress(root,steps))
