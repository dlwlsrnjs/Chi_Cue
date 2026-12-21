"""Single entry point for installing and using three independent environments."""
import argparse
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
HOME = Path(os.environ.get("CHI_CUE_HOME", Path.home()/".local"/"share"/"chi-cue")).expanduser().resolve()
REQ = {"human":"requirements.txt", "client":"requirements-agent.txt", "ground":"requirements-ground.txt"}


def python(role):
    return HOME/role/("Scripts/python.exe" if os.name == "nt" else "bin/python")


def launch(role, *args):
    exe = python(role)
    if not exe.exists():
        raise SystemExit(f"Run: python studio.py setup {role}")
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    if role != "client":
        env.pop("OPENAI_API_KEY", None)
    libs = HOME/"usr/lib/x86_64-linux-gnu"
    if libs.exists() and role != "ground":
        env["LD_LIBRARY_PATH"] = os.pathsep.join(filter(None, [str(libs), env.get("LD_LIBRARY_PATH")]))
    if (HOME/"fonts/fonts.conf").exists():
        env["FONTCONFIG_FILE"] = str(HOME/"fonts/fonts.conf")
    if role == "ground" and (HOME/"model-path.txt").exists():
        env.setdefault("OPENCUA_MODEL", (HOME/"model-path.txt").read_text(encoding="utf8").strip())
    result = subprocess.run([str(exe), *args], cwd=ROOT, env=env)
    if result.returncode:
        raise SystemExit(result.returncode)


def install(role):
    HOME.mkdir(parents=True, exist_ok=True)
    uv = shutil.which("uv")
    if not uv and (HOME/"tools/bin/uv").exists():
        uv = str(HOME/"tools/bin/uv")
    if not python(role).exists():
        if uv:
            subprocess.run([uv, "venv", "--seed", "--python", "3.11", HOME/role], check=True)
        elif sys.version_info[:2] == (3,11):
            subprocess.run([sys.executable, "-m", "venv", HOME/role], check=True)
        else:
            raise SystemExit("Install Python 3.11 with venv, or uv.")
    req = ROOT/REQ[role]
    if sys.platform == "linux" and platform.machine() == "x86_64":
        req = ROOT/"locks"/f"{role}-linux-py311.txt"
    if uv:
        subprocess.run([uv, "pip", "install", "--python", python(role), "-r", req], check=True)
    else:
        launch(role, "-m", "pip", "install", "-r", str(req))
    launch(role, "-m", "pip", "check")
    if role != "ground":
        launch(role, "-m", "playwright", "install", "chromium")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["setup","check","test","human","demo","agent","serve","list","review"])
    parser.add_argument("args", nargs=argparse.REMAINDER)
    parsed = parser.parse_args()
    cmd, args = parsed.command, parsed.args
    if cmd in ("setup","check"):
        if len(args)!=1 or args[0] not in (*REQ,"all"):
            parser.error("choose human, client, ground or all")
        for role in (REQ if args[0]=="all" else args):
            if cmd=="setup":
                install(role)
            launch(role,"check_setup.py",role)
    elif cmd=="serve":
        launch("ground","ground.py",*args)
    elif cmd=="review":
        launch("human","review.py",*args)
    elif cmd=="test":
        launch("human","-m","unittest","-v")
    else:
        if cmd=="human" and sys.platform=="linux" and not os.environ.get("DISPLAY"):
            raise SystemExit("No DISPLAY. Use a desktop PC for human recording.")
        if cmd=="agent" and not os.environ.get("OPENAI_API_KEY"):
            raise SystemExit("OPENAI_API_KEY is required for the planner.")
        launch("client" if cmd=="agent" else "human","record.py",cmd,*args)


if __name__=="__main__":
    main()
