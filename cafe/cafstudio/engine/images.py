"""Image editing with gpt-image-1.5 (same call as the 42k experiment), or a
local simulation in MOCK mode.

The input is padded to the closest supported size and the output is cropped
back to the original aspect ratio, so the canvas does not drift.
"""
import base64
import hashlib
import io
import time
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw, ImageEnhance, ImageOps

from .. import config

SIZES = [(1024, 1024), (1536, 1024), (1024, 1536)]


def _closest_size(w, h):
    r = w / h
    return min(SIZES, key=lambda s: abs(s[0] / s[1] - r))


def _pad(img, target, fill):
    tw, th = target
    scale = min(tw / img.width, th / img.height)
    fw, fh = max(1, round(img.width * scale)), max(1, round(img.height * scale))
    canvas = Image.new("RGBA", target, fill)
    left, top = (tw - fw) // 2, (th - fh) // 2
    canvas.paste(img.resize((fw, fh), Image.LANCZOS), (left, top))
    return canvas, (left, top, left + fw, top + fh)


def _png(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _data_url(png):
    return "data:image/png;base64," + base64.b64encode(png).decode()


def _edit_real(src_png, prompt, mask_png=None):
    from openai import OpenAI
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    src = Image.open(io.BytesIO(src_png)).convert("RGBA")
    target = _closest_size(*src.size)
    padded, box = _pad(src, target, (255, 255, 255, 255))
    tool = {"type": "image_generation", "action": "edit", "model": config.IMAGE_MODEL,
            "size": f"{target[0]}x{target[1]}", "output_format": "png",
            "quality": config.IMAGE_QUALITY}
    if mask_png:
        m = Image.open(io.BytesIO(mask_png)).convert("RGBA")
        m_padded, _ = _pad(m, target, (255, 255, 255, 255))   # padding = protected
        tool["input_image_mask"] = {"image_url": _data_url(_png(m_padded))}
    resp = client.responses.create(
        model=config.IMAGE_TOOL_MODEL, tools=[tool],
        input=[{"role": "user", "content": [
            {"type": "input_text", "text": prompt},
            {"type": "input_image", "image_url": _data_url(_png(padded))}]}])
    b64 = next((getattr(it, "result", None) for it in getattr(resp, "output", []) or []
                if getattr(it, "type", None) == "image_generation_call"), None)
    if not b64:
        raise RuntimeError("the image model returned no image")
    out = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA")
    if out.size != target:
        out = out.resize(target, Image.LANCZOS)
    out = out.crop(box).resize(src.size, Image.LANCZOS)
    return _png(out)


def _edit_mock(src_png, prompt, mask_png=None, seed=0):
    """Visible, deterministic fake edit: tint inside the mask (or the whole chart)
    and stamp the request, so every interface path can be exercised offline."""
    time.sleep(config.MOCK_DELAY)
    src = Image.open(io.BytesIO(src_png)).convert("RGBA")
    h = int(hashlib.sha1(f"{prompt}|{seed}".encode()).hexdigest(), 16)
    tint = ((h >> 8) % 200 + 30, (h >> 16) % 200 + 30, (h >> 24) % 200 + 30, 70)
    overlay = Image.new("RGBA", src.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    if mask_png:
        m = Image.open(io.BytesIO(mask_png)).convert("RGBA").resize(src.size)
        alpha = ImageOps.invert(m.getchannel("A").point(lambda v: 255 if v > 127 else 0))
        layer = Image.new("RGBA", src.size, tint)
        overlay.paste(layer, (0, 0), alpha)
    else:                                              # a local edit somewhere
        qx, qy = (h >> 32) % 2, (h >> 33) % 2
        w2, h2 = src.width // 2, src.height // 2
        d.rectangle([qx * w2 + w2 // 4, qy * h2 + h2 // 4, qx * w2 + 3 * w2 // 4,
                     qy * h2 + 3 * h2 // 4], fill=tint)
    out = Image.alpha_composite(src, overlay)
    if seed % 3 == 2:                                  # one variant slightly blurred
        out = ImageEnhance.Sharpness(out).enhance(0.3)
    d = ImageDraw.Draw(out)
    label = f"MOCK {seed + 1}: {prompt.splitlines()[0][:60]}"
    d.rectangle([0, src.height - 18, src.width, src.height], fill=(255, 255, 255, 230))
    d.text((4, src.height - 16), label, fill=(80, 80, 80, 255))
    return _png(out)


def edit(src_png, prompt, n=1, mask_png=None):
    """Return n edited PNGs (bytes). Variants run in parallel."""
    n = max(1, min(int(n), config.MAX_VARIANTS))
    if config.MOCK:
        return [_edit_mock(src_png, prompt, mask_png, seed=i) for i in range(n)]
    with ThreadPoolExecutor(max_workers=n) as ex:
        return list(ex.map(lambda _: _edit_real(src_png, prompt, mask_png), range(n)))
