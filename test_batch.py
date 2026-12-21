"""Exercise orchestration with temporary fixtures only, without a model or API."""
import json
from pathlib import Path
import tempfile
import unittest
import batch80 as batch


class BatchTest(unittest.TestCase):
    def test_resume(self):
        cells = batch.plan()
        self.assertEqual(len(set(cells)),80)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            calls = []

            def fake(cell):
                s,c = cell
                calls.append(cell)
                run = str(len(calls))
                folder = out/s/c/run
                folder.mkdir(parents=True)
                path = folder/"video.mp4"
                path.write_bytes(b"orchestration test fixture")
                status = "CHECK_CAPTURE" if len(calls)==1 else "MANUAL_REVIEW"
                (folder/"run.json").write_text(json.dumps(dict(
                    scenario=s,condition=c,run=run,batch=batch.BATCH,provenance=batch.KIND,
                    source_sha256=batch.SOURCE,started_ns=len(calls),sha256=batch.digest(path),
                    status=status)),encoding="utf8")
                return 0

            rows = [batch.summary(out,x) for x in cells]
            batch.execute(out, rows, 1, fake, 2)
            self.assertEqual(calls,cells[:2])
            rows = [batch.summary(out,x) for x in cells]
            batch.execute(out, rows, 1, fake, 0)
            self.assertEqual(calls,cells)
            batch.execute(out, rows, 2, fake, 0)
            self.assertEqual(calls,cells+[cells[0]])
            self.assertTrue(all(r["status"]=="MANUAL_REVIEW" for r in rows))
            self.assertEqual(len((out/"progress.csv").read_text(encoding="utf-8-sig").splitlines()),81)
            s,c = cells[0]
            (out/s/c/"1"/"video.mp4").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                batch.summary(out,cells[0])

    def test_crash_stops(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            rows=[batch.summary(out,cell) for cell in batch.plan()]
            with self.assertRaises(RuntimeError):
                batch.execute(out,rows,1,lambda cell:1,0)
