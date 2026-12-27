"""Deterministic post-processing on the generated image.

Image models redraw logos badly and garble non-English scripts (they turned a Gujarati headline into
different letters in testing). So the real logo, extra badge images and regional-language text are
composited here with Pillow, which reproduces them exactly.
"""
import io
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, features

POSITIONS = ["top_left", "top_center", "top_right", "center", "bottom_left", "bottom_center", "bottom_right"]
# Share of the image width an overlay image may take.
SIZES = {"small": 0.14, "medium": 0.24, "large": 0.38}
TEXT_STYLES = ["gold", "ivory"]

MARGIN = 0.035  # share of the image edge kept clear


# ---------------------------------------------------------------- images (logo, badges)

def _remove_flat_background(img: Image.Image) -> Image.Image:
    """If an image has no transparency, make its solid background (sampled from the corners) transparent."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    corners = [rgb.getpixel(p) for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
    bg = tuple(sorted(c[i] for c in corners)[len(corners) // 2] for i in range(3))
    diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, bg)).convert("L")
    # <=18 away from the background -> transparent, >=60 -> opaque, soft ramp between.
    alpha = diff.point(lambda v: 0 if v <= 18 else (255 if v >= 60 else int((v - 18) * 255 / 42)))
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out


def _anchor(base_size, item_size, position: str):
    bw, bh = base_size
    iw, ih = item_size
    m = int(min(bw, bh) * MARGIN)
    col, row = {"left": m, "center": (bw - iw) // 2, "right": bw - iw - m}, {"top": m, "center": (bh - ih) // 2, "bottom": bh - ih - m}
    if position == "center":
        return col["center"], row["center"]
    vert, horiz = position.split("_")
    return col[horiz], row[vert]


def place_image(
    base_png: bytes,
    image_bytes: bytes,
    *,
    position: str = "top_center",
    width_ratio: float = 0.34,
    max_height_ratio: float = 0.2,
    strip_background: bool = True,
) -> bytes:
    """Paste `image_bytes` onto the base at a named position, trimmed and scaled."""
    if position not in POSITIONS:
        raise ValueError(f"Unknown position {position!r}")
    base = Image.open(io.BytesIO(base_png)).convert("RGBA")
    item = Image.open(io.BytesIO(image_bytes))
    item.load()
    item = item.convert("RGBA")

    if strip_background and item.getchannel("A").getextrema()[0] == 255:  # fully opaque
        item = _remove_flat_background(item)

    bbox = item.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if bbox:
        item = item.crop(bbox)

    bw, bh = base.size
    scale = min((bw * width_ratio) / item.width, (bh * max_height_ratio) / item.height)
    item = item.resize((max(1, int(item.width * scale)), max(1, int(item.height * scale))), Image.LANCZOS)
    base.alpha_composite(item, _anchor(base.size, item.size, position))

    out = io.BytesIO()
    base.convert("RGB").save(out, format="PNG")
    return out.getvalue()


def overlay_logo(base_png: bytes, logo_bytes: bytes, position: str = "top_center") -> bytes:
    return place_image(base_png, logo_bytes, position=position, width_ratio=0.34, max_height_ratio=0.15)


# ---------------------------------------------------------------- regional text

def _font_candidates() -> list[str]:
    paths = [os.getenv("REGIONAL_FONT_PATH", "")]
    if sys.platform == "win32":
        win = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        paths += [os.path.join(win, "NirmalaB.ttc"), os.path.join(win, "Nirmala.ttc")]
    elif sys.platform == "darwin":
        paths += ["/System/Library/Fonts/Supplemental/Gujarati Sangam MN.ttc",
                  "/System/Library/Fonts/Kohinoor.ttc"]
    else:
        paths += ["/usr/share/fonts/truetype/noto/NotoSansGujarati-Bold.ttf",
                  "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
                  "/usr/share/fonts/truetype/lohit-gujarati/Lohit-Gujarati.ttf"]
    return [p for p in paths if p]


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    layout = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
    for path in _font_candidates():
        if os.path.exists(path):
            return ImageFont.truetype(path, size, layout_engine=layout)
    raise RuntimeError(
        "No Indic-script font found. Install Noto Sans (Gujarati/Devanagari...) or set REGIONAL_FONT_PATH in .env "
        "to a .ttf/.ttc file that supports your script."
    )


def _gradient(size, top, bottom) -> Image.Image:
    w, h = size
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        col.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return col.resize((w, h))


def draw_regional_text(
    base_png: bytes,
    text: str,
    *,
    position: str = "bottom_center",
    style: str = "gold",
    width_ratio: float = 0.84,
    max_height_ratio: float = 0.16,
    lift_ratio: float = 0.0,
) -> bytes:
    """Render text exactly (with correct Indic shaping) and composite it at a named position."""
    if position not in POSITIONS:
        raise ValueError(f"Unknown position {position!r}")
    if style not in TEXT_STYLES:
        raise ValueError(f"Unknown text style {style!r}")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return base_png

    base = Image.open(io.BytesIO(base_png)).convert("RGBA")
    bw, bh = base.size

    # Largest font size where every line fits the width and the block fits the height.
    size = int(bw * 0.14)
    while True:
        font = _load_font(size)
        probe = ImageDraw.Draw(Image.new("L", (1, 1)))
        boxes = [probe.textbbox((0, 0), ln, font=font) for ln in lines]
        line_h = int(size * 1.25)
        block_w = max(b[2] - b[0] for b in boxes)
        block_h = line_h * len(lines)
        if (block_w <= bw * width_ratio and block_h <= bh * max_height_ratio) or size <= 12:
            break
        size -= 2

    pad = int(size * 0.4)
    layer_w, layer_h = block_w + pad * 2, block_h + pad * 2
    mask = Image.new("L", (layer_w, layer_h), 0)
    d = ImageDraw.Draw(mask)
    for i, ln in enumerate(lines):
        d.text((layer_w // 2, pad + i * line_h), ln, font=font, fill=255, anchor="ma")

    if style == "gold":
        fill = _gradient((layer_w, layer_h), (255, 232, 150), (190, 125, 25))
    else:
        fill = Image.new("RGB", (layer_w, layer_h), (246, 240, 228))
    layer = Image.new("RGBA", (layer_w, layer_h), (0, 0, 0, 0))
    shadow_alpha = mask.filter(ImageFilter.GaussianBlur(size * 0.06)).point(lambda v: int(v * 0.65))
    shadow = Image.new("RGBA", (layer_w, layer_h), (0, 0, 0, 0))
    shadow.putalpha(shadow_alpha)
    layer.alpha_composite(shadow, (0, max(2, int(size * 0.05))))
    text_layer = fill.convert("RGBA")
    text_layer.putalpha(mask)
    layer.alpha_composite(text_layer)

    # The glyph box has padding; anchor on the padded layer.
    x, y = _anchor(base.size, layer.size, position)
    if position.startswith("bottom"):
        y -= int(bh * lift_ratio)  # keep clear of a footer strip
    base.alpha_composite(layer, (x, y))
    out = io.BytesIO()
    base.convert("RGB").save(out, format="PNG")
    return out.getvalue()
