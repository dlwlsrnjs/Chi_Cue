
import argparse
import base64
import io
import math
import os
import re
import threading
import time


import torch
from flask import Flask, jsonify, request
from PIL import Image
from transformers import AutoModel, AutoProcessor, AutoTokenizer

MODEL_ID = os.environ.get("OPENCUA_MODEL", "xlangai/OpenCUA-32B")

# Qwen2.5-VL's image grid, replicated here so the server can answer what
# coordinate space it is speaking in. Kept identical to agents_actor.smart_resize.
IMAGE_FACTOR = 28
MIN_PIXELS_DEFAULT = 3136
MAX_PIXELS_DEFAULT = 12845056


def smart_resize(height, width, factor=IMAGE_FACTOR,
                 min_pixels=MIN_PIXELS_DEFAULT, max_pixels=MAX_PIXELS_DEFAULT):
    def rnd(n):
        return round(n / factor) * factor

    h = max(factor, rnd(height))
    w = max(factor, rnd(width))
    if h * w > max_pixels:
        beta = math.sqrt((height * width) / max_pixels)
        h = math.floor(height / beta / factor) * factor
        w = math.floor(width / beta / factor) * factor
    elif h * w < min_pixels:
        beta = math.sqrt(min_pixels / (height * width))
        h = math.ceil(height * beta / factor) * factor
        w = math.ceil(width * beta / factor) * factor
    return h, w

app = Flask(__name__)
_lock = threading.Lock()
_S = {}


def _parse_max_memory(spec):
    if not spec:
        return None
    out = {}
    for part in str(spec).split(','):
        part = part.strip()
        if not part:
            continue
        if ':' not in part:
            raise ValueError(f"bad max-memory part: {part!r}")
        dev, mem = part.split(':', 1)
        dev = dev.strip()
        key = dev if dev == "cpu" else int(dev)
        out[key] = mem.strip()
    return out or None


def load(device, dtype=torch.bfloat16, max_pixels=None, max_memory=None):
    t0 = time.time()
    revision = {"revision": "7fc9dae2a94e7e25f3c23a19a18616fbe792db0f"} if MODEL_ID == "xlangai/OpenCUA-32B" else {}
    tok = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True, **revision)
    proc_kwargs = dict(revision)
    if max_pixels:
        # Fewer vision tokens per screenshot is the cheapest real speedup; the
        # page is legible well below the default 12.8M-pixel budget.
        proc_kwargs["max_pixels"] = int(max_pixels)
    proc = AutoProcessor.from_pretrained(MODEL_ID, trust_remote_code=True, **proc_kwargs)
    model_kwargs = {
        **revision,
        "torch_dtype": dtype,
        "device_map": device,
        "attn_implementation": "sdpa",
        "trust_remote_code": True,
    }
    mm = _parse_max_memory(max_memory)
    if mm:
        model_kwargs["max_memory"] = mm
    model = AutoModel.from_pretrained(MODEL_ID, **model_kwargs)
    model.eval()
    _S.update(tok=tok, proc=proc, model=model, device=device,
              max_pixels=max_pixels, max_memory=max_memory)
    print(f"loaded {MODEL_ID} on {device} in {time.time()-t0:.0f}s", flush=True)


# Agent-S builds the data URL as "data:image/png;base64,{...}" but other callers
# send a bare base64 string, and some encoders wrap it across lines. Strip any
# prefix, drop whitespace, and restore padding rather than 500-ing on the client.
_DATA_URL = re.compile(r"^\s*data:[^;]*;base64,", re.I)


def _decode_image(url):
    b = _DATA_URL.sub("", url or "")
    b = "".join(b.split())
    b += "=" * (-len(b) % 4)
    return base64.b64decode(b)


def _images_and_text(messages, image_token="<|media_placeholder|>"):
    """Flatten the OpenAI chat shape into (images, chat) for the processor.

    The placeholder has to be the model's own image token. Substituting a
    generic "<image>" leaves the prompt with zero placeholders while the vision
    tower still produces features, and the forward pass rejects the mismatch.
    """
    images, chat = [], []
    for m in messages:
        c = m.get("content")
        if isinstance(c, str):
            chat.append({"role": m["role"], "content": c})
            continue
        parts = []
        for p in c or []:
            if p.get("type") == "text":
                parts.append(p["text"])
            elif p.get("type") == "image_url":
                url = (p.get("image_url") or {}).get("url", "")
                raw = _decode_image(url)
                images.append(Image.open(io.BytesIO(raw)).convert("RGB"))
                parts.append(image_token)
        chat.append({"role": m["role"], "content": "\n".join(parts)})
    return images, chat


@app.route("/v1/models")
def models():
    return jsonify(data=[{"id": os.environ.get("SERVED_NAME", "opencua-32b"),
                          "object": "model"}])


@app.route("/v1/grounding_space")
def grounding_space():
    """The coordinate space this server's replies are actually in.

    The client cannot compute this: it depends on --max-pixels, which lives here.
    When the two disagree the error is invisible -- clicks land near the target
    and drift further the further they are from the origin -- so this endpoint
    exists to make the client stop guessing. Serving 1288x806 at max_pixels
    1003520 gives 1260x784, not the 1288x812 a default smart_resize returns, and
    that 3.5% y error was enough to miss a 43px button by one pixel.
    """
    w = int(request.args.get("width", 0))
    h = int(request.args.get("height", 0))
    if w <= 0 or h <= 0:
        return jsonify(error="width and height required"), 400
    mp = _S.get("max_pixels") or MAX_PIXELS_DEFAULT
    gh, gw = smart_resize(h, w, max_pixels=mp)
    return jsonify(width=gw, height=gh, max_pixels=mp, screen=[w, h])


@app.route("/healthz")
def healthz():
    return jsonify(ok="model" in _S, model=MODEL_ID, device=_S.get("device"))


# Agent-S grounds with a UI-TARS-shaped prompt ("Output only the coordinate of
# one point") and parses the reply with re.findall(r"\d+")[:2]. OpenCUA was not
# trained for that format -- it answers with a box, "x,y,w,h: 194, 583, 511, 77"
# -- so those first two numbers are the element's *top-left corner*, and every
# click lands on the corner instead of the target. On a 77px-tall list row that
# is survivable; on a button it misses entirely, which is why the compare run
# clicked for 22 steps without ever selecting a product.
#
# Fixed here rather than in Agent-S: we own this server, the box already carries
# the right answer, and patching a vendored parser would be undone by the next
# reinstall. Only the grounding prompt is affected -- opencua_actor.py's L2 CoT
# path must keep its full reflective output, so the rewrite is keyed on the
# prompt that asks for a single point.
_POINT_PROMPT = re.compile(r"coordinate of one point", re.I)
_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def _wants_point(messages):
    for m in messages:
        c = m.get("content")
        parts = [c] if isinstance(c, str) else [
            p.get("text", "") for p in (c or []) if p.get("type") == "text"]
        if any(_POINT_PROMPT.search(t or "") for t in parts):
            return True
    return False


def box_to_point(reply):
    """Collapse a bounding box to its centre; leave a bare point alone.

    Returns (text, changed). Four numbers are read as x,y,w,h -- the observed
    format, and the only reading under which the values are self-consistent
    (x1,y1,x2,y2 would put y2 above y1).
    """
    n = [float(x) for x in _NUM.findall(reply or "")]
    if len(n) < 4:
        return reply, False
    x, y, w, h = n[:4]
    if w <= 0 or h <= 0:
        return reply, False
    return f"({int(round(x + w / 2))}, {int(round(y + h / 2))})", True


@app.route("/v1/chat/completions", methods=["POST"])
def chat():
    p = request.get_json(force=True)
    proc0 = _S["proc"]
    img_tok = getattr(proc0, "image_token", None) or "<|media_placeholder|>"
    images, chat_msgs = _images_and_text(p.get("messages", []), img_tok)
    max_new = int(p.get("max_tokens", 512))
    temp = float(p.get("temperature", 0.0))

    proc, model = _S["proc"], _S["model"]
    text = proc.apply_chat_template(chat_msgs, tokenize=False,
                                    add_generation_prompt=True)
    inputs = proc(text=[text], images=images or None, return_tensors="pt")
    # transformers 5.x processors emit mm_token_type_ids, which OpenCUA's
    # remote modeling code predates and generate() rejects outright rather than
    # ignoring. Drop anything the model's forward does not accept.
    import inspect
    accepted = set(inspect.signature(model.forward).parameters)
    inputs = {k: (v.to(model.device) if hasattr(v, "to") else v)
              for k, v in inputs.items()
              if k in accepted or k in ("input_ids", "attention_mask")}

    gen = {"max_new_tokens": max_new}
    if temp > 0:
        gen.update(do_sample=True, temperature=temp,
                   top_p=float(p.get("top_p", 0.9)))
    else:
        gen.update(do_sample=False)

    t0 = time.time()
    with _lock, torch.inference_mode():
        if p.get("seed") is not None:
            torch.manual_seed(int(p["seed"]))
        out = model.generate(**inputs, **gen)
    n_in = inputs["input_ids"].shape[1]
    reply = _S["tok"].decode(out[0][n_in:], skip_special_tokens=True)
    rewritten = False
    if _wants_point(p.get("messages", [])):
        reply, rewritten = box_to_point(reply)
    dt = time.time() - t0

    return jsonify(
        id="chatcmpl-local", object="chat.completion",
        model=p.get("model", "opencua-32b"),
        choices=[{"index": 0, "finish_reason": "stop",
                  "message": {"role": "assistant", "content": reply}}],
        usage={"prompt_tokens": int(n_in),
               "completion_tokens": int(out.shape[1] - n_in),
               "total_tokens": int(out.shape[1])},
        timing={"latency_s": round(dt, 2), "n_images": len(images),
                "box_to_point": rewritten})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--max-pixels", type=int, default=1003520,
                    help="vision-token budget per image; lower is faster")
    ap.add_argument("--max-memory", default=os.environ.get("OPENCUA_MAX_MEMORY", ""),
                    help="optional transformers max_memory, e.g. 0:50GiB,1:22GiB,cpu:120GiB")
    a = ap.parse_args()
    if a.device.startswith("cuda"):
        if not torch.cuda.is_available():
            raise SystemExit("No CUDA device. Run studio.py check ground.")
        with torch.cuda.device(a.device):
            if not torch.cuda.is_bf16_supported() or torch.cuda.mem_get_info()[0] < 66905598456:
                raise SystemExit("Insufficient VRAM or BF16 support for the single-GPU 32B model.")
    load(a.device, max_pixels=a.max_pixels, max_memory=a.max_memory)
    from waitress import serve
    print(f"opencua server on 127.0.0.1:{a.port}", flush=True)
    serve(app, host="127.0.0.1", port=a.port, threads=4, channel_timeout=900)
