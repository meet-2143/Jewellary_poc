import io
import os

from PIL import Image

DEFAULT_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")


class GenerationError(Exception):
    pass


def _client():
    from google import genai

    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        raise GenerationError("GEMINI_API_KEY is not set. Copy .env.example to .env and add your key.")
    return genai.Client(api_key=key)


def generate_image(*, prompt: str, images: list[tuple[bytes, str]], model: str, aspect_ratio: str) -> bytes:
    """Send product photo(s) + prompt to a Gemini image model, return PNG bytes.

    `images` is a list of (bytes, mime_type), one per jewellery product.
    """
    from google.genai import types

    client = _client()
    try:
        config = types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio=aspect_ratio),
        )
    except Exception:  # older SDKs without image_config
        config = types.GenerateContentConfig(response_modalities=["IMAGE"])

    contents = [prompt] + [types.Part.from_bytes(data=b, mime_type=m) for b, m in images]
    try:
        resp = client.models.generate_content(model=model, contents=contents, config=config)
    except Exception as e:
        raise GenerationError(f"Gemini API error: {e}") from e

    for cand in resp.candidates or []:
        for part in (cand.content.parts if cand.content else []) or []:
            if getattr(part, "inline_data", None) and part.inline_data.data:
                img = Image.open(io.BytesIO(part.inline_data.data)).convert("RGB")
                out = io.BytesIO()
                img.save(out, format="PNG")
                return out.getvalue()

    reason = getattr(resp.candidates[0], "finish_reason", None) if resp.candidates else "no candidates"
    raise GenerationError(f"Model returned no image (reason: {reason}). Try a different photo or prompt.")
