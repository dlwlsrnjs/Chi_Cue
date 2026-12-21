"""Keep prospective reproductions separate from archived materials."""
import hashlib
import os
from pathlib import Path
import re

BATCH = os.environ.get("CHI_CUE_BATCH", "pilot")
if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", BATCH):
    raise ValueError("CHI_CUE_BATCH must be a short alphanumeric label, - or _")
def output_path(batch,roleplay=False):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}",batch):
        raise ValueError("Invalid batch")
    return Path("outputs")/("human_roleplay_pilots" if roleplay else "reproductions")/("batch-"+batch)


REL = output_path(BATCH)
KIND = "NEW_REPRODUCTION"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for data in iter(lambda: f.read(1024*1024), b""):
            h.update(data)
    return h.hexdigest()


def source_digest():
    root = Path(__file__).resolve().parent
    h = hashlib.sha256()
    for pattern in ("*.py", "*.json", "static/*", "templates/*", "locks/*.txt", "windows/team/assignments.csv"):
        for path in sorted(root.glob(pattern)):
            if path.is_file():
                h.update(path.relative_to(root).as_posix().encode())
                h.update(bytes.fromhex(digest(path)))
    return h.hexdigest()
