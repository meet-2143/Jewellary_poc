# Jewellery Studio POC

Upload a jewellery photo, choose a user segment, scene and occasion, and get a studio-style shot from Gemini (Nano Banana).

## Run

```powershell
cd jewellery_studio_poc
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # then put your GEMINI_API_KEY in .env
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000

## How it works

- `app/prompts.py`: layered prompt builder (fidelity rules + jewellery type + segment + scene + occasion + shop text + user tweak). Edit the dicts to tune results.
- `app/gemini_client.py`: sends photo + prompt to the Gemini image model and returns a PNG.
- `app/main.py`: FastAPI routes. `/api/options`, `/api/preview-prompt`, `/api/generate`.
- `static/index.html`: single-page UI with original vs result side by side.
- Results are saved to `outputs/`.

## Changing the model

Set `GEMINI_IMAGE_MODEL` in `.env` or type a model id in the UI. Model ids change often, so check Google's current list (Nano Banana 2 / Pro ids differ from the default `gemini-2.5-flash-image`).

## Your own logo, images and regional text

Image models redraw logos badly and garble non-English scripts (a Gujarati headline came out with different letters in testing), so these are added by the server after generation, exactly as supplied:

- **Shop logo**: upload it and pick a position. It is pasted on as-is. PNG with transparency is best; a flat-coloured background is removed automatically.
- **Extra images** (up to 3): hallmark badge, QR code, certificate, offer sticker. Choose a position and size for each.
- **Regional-language text**: typed text is drawn with correct Indic shaping (Gujarati, Hindi, Marathi, Tamil...). On Windows it uses the built-in Nirmala UI font. On Linux/macOS install Noto Sans for your script or set `REGIONAL_FONT_PATH` in `.env`.

The model is told to leave those areas empty, so nothing collides. Pick different positions for each element.

## What to test

Run 15-20 real jewellery photos and check whether metal tone, stone colour/count and design details stay identical. If they drift, the next step is a cutout + composite pipeline (segment the product, generate only the background, paste the original pixels back).

## Not in this POC

Login, credits/billing, batch upload, cutout pipeline, automatic fidelity scoring, video, model shots with try-on.
# Jewellary_poc
