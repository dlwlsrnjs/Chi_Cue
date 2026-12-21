"""No API calls, model downloads, or test recordings in production folders."""
import json
import os
from pathlib import Path
import sys
from urllib.request import urlopen


def check_browser():
    from capture import BANK, task_page, get_ffmpeg_exe
    from playwright.sync_api import sync_playwright
    import subprocess
    subprocess.run([get_ffmpeg_exe(), "-version"], stdout=subprocess.DEVNULL, check=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        tasks = {v["task"] for v in BANK.values()}
        for task in sorted(tasks):
            page = task_page(b,task)
            if not page.locator("main").inner_text():
                raise RuntimeError(task)
            page.close()
        print(f"OK Chromium {b.version}, FFmpeg, {len(tasks)} templates, 1280x720")
        b.close()
    if sys.platform == "linux" and not os.getenv("DISPLAY"):
        print("INFO No desktop display. Use a GUI PC for human recording.")


def check_client():
    import agent
    from unittest.mock import patch
    with patch.dict(os.environ, OPENAI_API_KEY="offline-test"), patch("agent.urlopen") as url:
        url.return_value.__enter__.return_value.read.return_value = b'{"width":1288,"height":728}'
        instance = agent.make_agent()
        from capture import task_page
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = task_page(browser,"search")
            page.locator("#answer").focus()
            obs = {"screenshot": page.screenshot()}
            fake = "`" * 3 + "python\nagent.type(text='C-212')\n" + "`" * 3
            with patch("gui_agents.s3.agents.worker.call_llm_formatted", return_value=fake):
                _, actions = instance.predict(instruction="Type a test room number", observation=obs)
            driver = agent.executor(page, "C3", 42)
            agent.apply_action(driver, actions[0])
            if page.input_value("#answer") != "C-212" or page.evaluate("study.metrics.backspaces") != 1:
                raise RuntimeError("Agent S3 input smoke test failed")
            browser.close()
        print("OK", type(instance).__name__, "offline action and C3 correction")
    print("OPENAI_API_KEY:", "present (untested)" if os.getenv("OPENAI_API_KEY") else "missing")
    try:
        with urlopen("http://127.0.0.1:8000/healthz", timeout=2) as r:
            print("OpenCUA server ready:", json.load(r)["ok"])
    except (OSError,ValueError,KeyError):
        print("INFO OpenCUA server not ready on local port 8000")


def check_ground():
    import ground
    import torch
    with ground.app.test_client() as client:
        space = client.get("/v1/grounding_space?width=1280&height=720").get_json()
        print("OK OpenCUA server imports, coordinate space", space["width"], space["height"])
    if torch.cuda.is_available():
        free,total = torch.cuda.mem_get_info()
        print(torch.cuda.get_device_name(), f"{free/2**30:.1f}/{total/2**30:.1f} GiB free")
        if free < 66905598456 or not torch.cuda.is_bf16_supported():
            print("BLOCKED Insufficient free VRAM or BF16 support for single-GPU OpenCUA-32B")
    else:
        print("BLOCKED No CUDA device")
    folder = Path(ground.MODEL_ID)
    index = folder/"model.safetensors.index.json"
    if not index.exists():
        print("INFO No explicit local snapshot. Set OPENCUA_MODEL to a verified model directory.")
        return
    parts = {folder/f for f in json.loads(index.read_text())["weight_map"].values()}
    size = sum(p.stat().st_size for p in parts)
    if not parts or any(p.stat().st_size == 0 for p in parts):
        raise ValueError("Invalid local model shards")
    print("OK", len(parts), "local shards,", size, "bytes (presence only)")


if __name__ == "__main__":
    role = sys.argv[1]
    print("Checking",role,sys.version.split()[0],flush=True)
    if role in ("human","client"):
        check_browser()
    if role == "client":
        check_client()
    if role == "ground":
        check_ground()
