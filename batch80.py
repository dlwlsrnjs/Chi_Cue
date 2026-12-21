"""Sequential, resumable, prospective agent recordings. Linux/Ubuntu."""
import argparse
from collections import Counter
from contextlib import contextmanager
import csv
import getpass
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

if __name__ == "__main__":
    os.environ.setdefault("CHI_CUE_BATCH", "agent80")
from provenance import BATCH, KIND, REL, digest, source_digest
from studio import HOME, ROOT, python

OUT = ROOT/REL
STUDIO = [sys.executable, "-u", "studio.py"]
SOURCE = source_digest()


def plan():
    bank = json.loads((ROOT/"scenarios.json").read_text(encoding="utf8"))
    cells = [(s,c) for s,r in sorted(bank.items()) for c in ["BASE", *r["cues"]]]
    if (len(set(cells)) != 80 or len(cells)!=80 or
        Counter(c for _,c in cells) != {"BASE":20, **{f"C{i}":10 for i in range(1,7)}}):
        raise ValueError("Invalid 80-cell design")
    return cells


def summary(out, cell):
    s,c = cell
    reports = []
    for p in (out/s/c).glob("*/run.json"):
        r = json.loads(p.read_text(encoding="utf8"))
        if (r["scenario"],r["condition"],r["run"],r["batch"],r["provenance"],r["source_sha256"]) != (
                s,c,p.parent.name,BATCH,KIND,SOURCE):
            raise ValueError(f"Mixed sources or batches at {p}. Start a new CHI_CUE_BATCH.")
        if digest(p.with_name("video.mp4")) != r["sha256"]:
            raise ValueError(f"Media hash mismatch: {p}")
        reports.append(r)
    reports.sort(key=lambda x:x["started_ns"])
    good = [r for r in reports if r["status"]=="MANUAL_REVIEW"]
    last = (good or reports or [{}])[-1]
    return dict(scenario=s,condition=c,attempts=len(reports),status=last.get("status","PENDING"),
                run=last.get("run",""),seconds=last.get("seconds",""),
                flags=",".join(last.get("review_flags",[])),provenance=KIND)


def save(out, rows):
    tmp = out/"progress.tmp"
    with tmp.open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    tmp.replace(out/"progress.csv")


def install():
    if not shutil.which("uv") and not (HOME/"tools/bin/uv").exists():
        subprocess.run([sys.executable,"-m","pip","install","--target",str(HOME/"tools"),
                        "uv==0.14.0"],check=True)
    # Install before the browser check so missing Linux shared libraries can be fixed.
    for role in ("human","client","ground"):
        subprocess.run([sys.executable,"-c",f"import studio; studio.install('{role}')"],check=True)
    trial = subprocess.run(STUDIO+["check","human"])
    if trial.returncode:
        if os.getuid()!=0 and not shutil.which("sudo"):
            raise SystemExit("Chromium failed. Ask the host admin to install Playwright system dependencies.")
        subprocess.run([python("human"),"-m","playwright","install-deps","chromium"],check=True)
        subprocess.run(STUDIO+["check","human"],check=True)
    if (HOME/"fonts/fonts.conf").is_file():
        os.environ["FONTCONFIG_FILE"] = str(HOME/"fonts/fonts.conf")
    if not shutil.which("fc-list") or not subprocess.check_output(["fc-list",":lang=ko"]).strip():
        prefix = [] if os.getuid()==0 else ["sudo"]
        subprocess.run(prefix+["apt-get","update"],check=True)
        subprocess.run(prefix+["apt-get","install","-y","fontconfig","fonts-nanum"],check=True)
    subprocess.run(STUDIO+["check","client"],check=True)


def stop(proc):
    if proc.poll() is None:
        os.killpg(proc.pid,signal.SIGTERM)
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL)
            proc.wait()


def ready():
    try:
        with urlopen("http://127.0.0.1:8000/healthz",timeout=3) as r:
            return json.load(r).get("ok") is True
    except (OSError,ValueError):
        return False


@contextmanager
def server(out):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",8000))
    print("Starting OpenCUA-32B. See",out/"ground.log",flush=True)
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    with (out/"ground.log").open("a") as log:
        p=subprocess.Popen(STUDIO+["serve"],env=env,start_new_session=True,
                           stdout=log,stderr=subprocess.STDOUT)
        try:
            deadline=time.monotonic()+7200
            while not ready():
                if p.poll() is not None or time.monotonic()>deadline:
                    raise RuntimeError(f"Grounder failed or timed out. Check {out/'ground.log'}")
                time.sleep(3)
            yield p
        finally:
            stop(p)


def record_one(cell,key):
    p=subprocess.Popen(STUDIO+["agent",*cell],start_new_session=True,
                       env=dict(os.environ,OPENAI_API_KEY=key,PYTHONUNBUFFERED="1"))
    try:
        return p.wait(timeout=1800)
    finally:
        stop(p)


def execute(out, rows, cap, run, limit):
    started=0
    consecutive_incomplete=0
    for i,row in enumerate(rows):
        cell=row["scenario"],row["condition"]
        while row["status"]!="MANUAL_REVIEW" and row["attempts"]<cap:
            if limit and started>=limit:
                return
            print(f"[{i+1}/80] {cell} attempt {row['attempts']+1}/{cap}",flush=True)
            before=row["attempts"]
            started+=1
            rc=run(cell)
            rows[i]=row=summary(out,cell)
            save(out,rows)
            consecutive_incomplete = consecutive_incomplete+1 if row["status"]=="INCOMPLETE" else 0
            if consecutive_incomplete >= 3:
                raise RuntimeError("Three incomplete runs. Check model access, action logs and GPU.")
            if rc or row["attempts"]<=before:
                raise RuntimeError(f"Stopped at {cell}. Inspect the error before resuming.")


def main():
    import fcntl
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan",action="store_true",help="local status only, no installation or API")
    parser.add_argument("--setup-only",action="store_true",help="install and check without loading weights or using the API")
    parser.add_argument("--skip-setup",action="store_true")
    parser.add_argument("--attempts",type=int,default=1,help="maximum recorded attempts per cell including previous ones")
    parser.add_argument("--limit",type=int,default=0,help="maximum new runs in this invocation, 0 for all")
    args=parser.parse_args()
    if args.attempts<1 or args.limit<0:
        parser.error("Invalid attempt or run limit")
    key=os.environ.pop("OPENAI_API_KEY","")
    os.chdir(ROOT)
    cells=plan()
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/".batch.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        rows=[summary(OUT,cell) for cell in cells]
        save(OUT,rows)
        print(OUT/"progress.csv", Counter(r["status"] for r in rows))
        todo=[r for r in rows if r["status"]!="MANUAL_REVIEW" and r["attempts"]<args.attempts]
        if args.plan:
            print("BASE 20 + CUE 60. Eligible for execution:",len(todo))
            return
        if args.setup_only:
            install()
            subprocess.run(STUDIO+["check","ground"],check=True)
            return
        if todo:
            if not key and sys.stdin.isatty():
                key=getpass.getpass("OpenAI API key (paid GPT-5 calls): ").strip()
            if not key:
                raise SystemExit("Set OPENAI_API_KEY or use an interactive terminal.")
            if not args.skip_setup:
                install()
            with server(OUT) as ground:
                def run(cell):
                    if ground.poll() is not None or not ready():
                        raise RuntimeError("Grounding service unavailable")
                    return record_one(cell,key)
                execute(OUT,rows,args.attempts,run,args.limit)
        print(Counter(r["status"] for r in rows))
        if any(r["attempts"] for r in rows):
            subprocess.run(STUDIO+["review","sheet"],check=True)
            subprocess.run(STUDIO+["review","verify"],check=True)
        if any(r["status"]!="MANUAL_REVIEW" for r in rows):
            raise SystemExit("Batch incomplete. See progress.csv; review failures before adding attempts.")
        print("80 candidates ready for manual review. No automatic final selection.")


if __name__=="__main__":
    signal.signal(signal.SIGTERM,lambda *_: sys.exit(143))
    main()
