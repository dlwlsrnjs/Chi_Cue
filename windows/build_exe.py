"""Build the standalone online launcher with Mono mcs, or csc.exe on Windows."""
import os,subprocess,sys,tempfile,zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'windows'
files='team_queue.py windows/team/assignments.csv pilot.py capture.py record.py human_app.py korean.py cues.py motion.py provenance.py agent.py instructions_ko.json scenarios.json goals_ko.json'.split()
files+=['templates/'+x for x in ('human_start.html','_base.html','task_booking.html','task_compare.html','task_flight.html','task_form.html','task_forum.html','task_search.html','task_shopping.html')]
files+=['static/'+x for x in ('style.css','logger.js','customselect.js')]
def build():
    with tempfile.TemporaryDirectory() as tmp:
        app=Path(tmp)/'app.zip'
        with zipfile.ZipFile(app,'w') as z:
            for name in files:
                z.writestr(zipfile.ZipInfo(name),(ROOT/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
        compiler=sys.argv[1:] or (['csc.exe'] if os.name=='nt' else ['mcs'])
        subprocess.run(compiler+['-target:winexe','-platform:x64','-optimize+','-out:ChiCue.exe',
                '-r:System.Windows.Forms.dll','-r:System.IO.Compression.dll','-r:System.IO.Compression.FileSystem.dll',
                '-resource:'+str(app)+',app.zip','-resource:runtime.lock,runtime.lock','ChiCue.cs'],cwd=src,check=True)
if __name__=='__main__':
    build()
