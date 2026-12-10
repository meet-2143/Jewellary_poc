import base64
import io
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

from . import prompts  # noqa: E402
from .gemini_client import DEFAULT_MODEL, GenerationError, generate_image  # noqa: E402

OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)
MAX_UPLOAD = 10 * 1024 * 1024
MAX_SIDE = 1536  # downscale big phone photos before sending

app = FastAPI(title="Jewellery Studio POC")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
app.mount("/outputs", StaticFiles(directory=OUTPUT_DIR), name="outputs")


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/options")
def options():
    return {
        "default_model": DEFAULT_MODEL,
        "segments": {k: v["label"] for k, v in prompts.SEGMENTS.items()},
        "styles": list(prompts.STYLES),
        "occasions": list(prompts.OCCASIONS),
        "jewellery_types": list(prompts.JEWELLERY_TYPES),
        "aspect_ratios": prompts.ASPECT_RATIOS,
    }


@app.post("/api/preview-prompt")
def preview_prompt(
    segment: str = Form(...),
    style: str = Form(...),
    jewellery_type: str = Form("auto"),
    occasion: str = Form("none"),
    shop_name: str = Form(""),
    headline: str = Form(""),
    offer_text: str = Form(""),
    extra: str = Form(""),
):
    _validate(segment, style, jewellery_type, occasion)
    return {"prompt": prompts.build_prompt(
        segment=segment, style=style, jewellery_type=jewellery_type, occasion=occasion,
        shop_name=shop_name, headline=headline, offer_text=offer_text, extra=extra)}


@app.post("/api/generate")
def generate(
    image: UploadFile = File(...),
    segment: str = Form(...),
    style: str = Form(...),
    jewellery_type: str = Form("auto"),
    occasion: str = Form("none"),
    aspect_ratio: str = Form("4:5"),
    model: str = Form(""),
    shop_name: str = Form(""),
    headline: str = Form(""),
    offer_text: str = Form(""),
    extra: str = Form(""),
):
    _validate(segment, style, jewellery_type, occasion)
    if aspect_ratio not in prompts.ASPECT_RATIOS:
        raise HTTPException(400, "Invalid aspect_ratio")

    raw = image.file.read(MAX_UPLOAD + 1)
    if len(raw) > MAX_UPLOAD:
        raise HTTPException(413, "Image too large (max 10 MB)")
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
    except Exception:
        raise HTTPException(400, "Uploaded file is not a valid image")

    img = img.convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)

    prompt = prompts.build_prompt(
        segment=segment, style=style, jewellery_type=jewellery_type, occasion=occasion,
        shop_name=shop_name, headline=headline, offer_text=offer_text, extra=extra)

    started = time.time()
    try:
        png = generate_image(
            prompt=prompt, image_bytes=buf.getvalue(), mime_type="image/jpeg",
            model=model.strip() or DEFAULT_MODEL, aspect_ratio=aspect_ratio)
    except GenerationError as e:
        raise HTTPException(502, str(e))

    name = f"{int(time.time())}_{segment}_{style}.png"
    (OUTPUT_DIR / name).write_bytes(png)
    return {
        "image": "data:image/png;base64," + base64.b64encode(png).decode(),
        "saved_as": f"/outputs/{name}",
        "prompt": prompt,
        "seconds": round(time.time() - started, 1),
    }


def _validate(segment, style, jewellery_type, occasion):
    if segment not in prompts.SEGMENTS:
        raise HTTPException(400, "Invalid segment")
    if style not in prompts.STYLES:
        raise HTTPException(400, "Invalid style")
    if jewellery_type not in prompts.JEWELLERY_TYPES:
        raise HTTPException(400, "Invalid jewellery_type")
    if occasion not in prompts.OCCASIONS:
        raise HTTPException(400, "Invalid occasion")
