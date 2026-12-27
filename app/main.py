import base64
import io
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

from . import prompts  # noqa: E402
from .compose import POSITIONS, SIZES, TEXT_STYLES, draw_regional_text, overlay_logo, place_image  # noqa: E402
from .gemini_client import DEFAULT_MODEL, GenerationError, generate_image  # noqa: E402

OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)
MAX_UPLOAD = 10 * 1024 * 1024
MAX_SIDE = 1536  # downscale big phone photos before sending
MAX_IMAGES = 4
MAX_OVERLAYS = 3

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
        "headline_styles": list(prompts.HEADLINE_STYLES),
        "presets": prompts.PRESETS,
        "max_images": MAX_IMAGES,
        "positions": POSITIONS,
        "overlay_sizes": list(SIZES),
        "text_styles": TEXT_STYLES,
        "max_overlays": MAX_OVERLAYS,
    }


def _fields(
    segment: str = Form(...),
    style: str = Form(...),
    jewellery_type: str = Form("auto"),
    occasion: str = Form("none"),
    shop_name: str = Form(""),
    headline: str = Form(""),
    headline_style: str = Form("elegant_serif"),
    offer_text: str = Form(""),
    event_details: str = Form(""),
    phone: str = Form(""),
    instagram: str = Form(""),
    facebook: str = Form(""),
    address: str = Form(""),
    extra: str = Form(""),
    regional_text: str = Form(""),
    regional_position: str = Form("bottom_center"),
    regional_style: str = Form("gold"),
) -> dict:
    """Shared form fields for the prompt (used by both preview and generate)."""
    if segment not in prompts.SEGMENTS:
        raise HTTPException(400, "Invalid segment")
    if style not in prompts.STYLES:
        raise HTTPException(400, "Invalid style")
    if jewellery_type not in prompts.JEWELLERY_TYPES:
        raise HTTPException(400, "Invalid jewellery_type")
    if occasion not in prompts.OCCASIONS:
        raise HTTPException(400, "Invalid occasion")
    if headline_style not in prompts.HEADLINE_STYLES:
        raise HTTPException(400, "Invalid headline_style")
    if regional_position not in POSITIONS:
        raise HTTPException(400, "Invalid regional_position")
    if regional_style not in TEXT_STYLES:
        raise HTTPException(400, "Invalid regional_style")
    return dict(
        segment=segment, style=style, jewellery_type=jewellery_type, occasion=occasion,
        shop_name=shop_name.strip(), headline=headline.strip(), headline_style=headline_style,
        offer_text=offer_text.strip(), event_details=event_details, phone=phone.strip(),
        instagram=instagram.strip(), facebook=facebook.strip(), address=address.strip(), extra=extra,
        regional_text=regional_text.strip(), regional_position=regional_position, regional_style=regional_style,
    )


def _check_positions(*positions: str):
    for p in positions:
        if p and p not in POSITIONS:
            raise HTTPException(400, f"Invalid position {p!r}")


def _prompt(f: dict, n_products: int, logo_position: str, overlay_positions: list[str]) -> str:
    _check_positions(logo_position, *overlay_positions)
    fields = {k: v for k, v in f.items() if k != "regional_style"}  # style only affects compositing
    return prompts.build_prompt(**fields, n_products=max(1, n_products),
                                logo_position=logo_position, overlay_positions=overlay_positions)


@app.post("/api/preview-prompt")
def preview_prompt(
    f: dict = Depends(_fields),
    n_products: int = Form(1),
    logo_position: str = Form(""),
    overlay_positions: list[str] = Form(default=[]),
):
    return {"prompt": _prompt(f, n_products, logo_position, overlay_positions)}


def _read_image(upload: UploadFile, what: str) -> Image.Image:
    raw = upload.file.read(MAX_UPLOAD + 1)
    if len(raw) > MAX_UPLOAD:
        raise HTTPException(413, f"{what} too large (max 10 MB)")
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
    except Exception:
        raise HTTPException(400, f"{what} is not a valid image")
    return img


@app.post("/api/generate")
def generate(
    images: list[UploadFile] = File(...),
    logo: UploadFile | None = File(None),
    logo_position: str = Form("top_center"),
    overlays: list[UploadFile] = File(default=[]),
    overlay_positions: list[str] = Form(default=[]),
    overlay_sizes: list[str] = Form(default=[]),
    aspect_ratio: str = Form("4:5"),
    model: str = Form(""),
    f: dict = Depends(_fields),
):
    if aspect_ratio not in prompts.ASPECT_RATIOS:
        raise HTTPException(400, "Invalid aspect_ratio")
    if not 1 <= len(images) <= MAX_IMAGES:
        raise HTTPException(400, f"Upload 1 to {MAX_IMAGES} jewellery photos")

    payload = []
    for i, up in enumerate(images, 1):
        img = _read_image(up, f"Photo {i}").convert("RGB")
        img.thumbnail((MAX_SIDE, MAX_SIDE))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=92)
        payload.append((buf.getvalue(), "image/jpeg"))

    overlays = [o for o in overlays if o.filename]
    if len(overlays) > MAX_OVERLAYS:
        raise HTTPException(400, f"At most {MAX_OVERLAYS} extra images")
    if len(overlay_positions) != len(overlays) or len(overlay_sizes) != len(overlays):
        raise HTTPException(400, "Each extra image needs a position and a size")
    for s in overlay_sizes:
        if s not in SIZES:
            raise HTTPException(400, f"Invalid overlay size {s!r}")
    overlay_pngs = []
    for i, o in enumerate(overlays, 1):
        ob = io.BytesIO()
        _read_image(o, f"Extra image {i}").save(ob, format="PNG")
        overlay_pngs.append(ob.getvalue())

    logo_png = None
    if logo is not None and logo.filename:
        logo_img = _read_image(logo, "Logo")
        b = io.BytesIO()
        logo_img.save(b, format="PNG")  # keeps transparency
        logo_png = b.getvalue()

    prompt = _prompt(f, len(payload), logo_position if logo_png else "", overlay_positions)

    started = time.time()
    try:
        png = generate_image(
            prompt=prompt, images=payload,
            model=model.strip() or DEFAULT_MODEL, aspect_ratio=aspect_ratio)
    except GenerationError as e:
        raise HTTPException(502, str(e))

    try:
        if logo_png:
            png = overlay_logo(png, logo_png, logo_position)
        for ob, pos, size in zip(overlay_pngs, overlay_positions, overlay_sizes):
            png = place_image(png, ob, position=pos, width_ratio=SIZES[size])
        if f["regional_text"]:
            has_footer = any(f[k] for k in ("address", "phone", "instagram", "facebook"))
            png = draw_regional_text(png, f["regional_text"], position=f["regional_position"],
                                     style=f["regional_style"], lift_ratio=0.1 if has_footer else 0.0)
    except Exception as e:
        raise HTTPException(500, f"Could not add logo / extra images / regional text: {e}")

    name = f"{int(time.time())}_{f['segment']}_{f['style']}.png"
    (OUTPUT_DIR / name).write_bytes(png)
    return {
        "image": "data:image/png;base64," + base64.b64encode(png).decode(),
        "saved_as": f"/outputs/{name}",
        "prompt": prompt,
        "logo_applied": logo_png is not None,
        "overlays_applied": len(overlay_pngs),
        "regional_text_applied": bool(f["regional_text"]),
        "seconds": round(time.time() - started, 1),
    }
