# Etsy Poster Automation Pipeline

Standalone script (not wired into the olive-edge web app). Runs:

1. **Generate artwork** — DALL-E 3 generates a base design per product.
2. **Resize** — each design is center-cropped and resized into 4 poster
   sizes (5x7, 16x20, 24x36, 30x40), aspect-correct (no stretching), saved
   as individually SKU-named files.
3. **Push to PrintShrimp** — uploads the sized files for fulfillment.
   **Currently a stub** — see "PrintShrimp setup" below.
4. **Write listing copy + create Etsy draft** — GPT writes the title/
   description/tags, then a DRAFT listing (with size variations and
   per-size pricing) is created on Etsy. It is **never auto-published** —
   `createDraftListing` always lands in `draft` state, and nothing in this
   pipeline calls the publish endpoint. You review and hit Publish yourself.

## Setup

```bash
cd scripts/etsy_poster_pipeline
pip install -r requirements.txt
cp products.sample.json products.json   # then edit with your real products
```

Environment variables:

```bash
export OPENAI_API_KEY='...'             # DALL-E + GPT

export ETSY_API_KEY='...'               # your Etsy app's keystring
export ETSY_REFRESH_TOKEN='...'         # see "Etsy OAuth setup" below
export ETSY_SHOP_ID='...'
export ETSY_TAXONOMY_ID='...'           # e.g. "Wall Decor" category id
export ETSY_SHIPPING_PROFILE_ID='...'
export ETSY_RETURN_POLICY_ID='...'      # required for UK/EU shops

export PRINTSHRIMP_API_KEY='...'
export PRINTSHRIMP_BASE_URL='https://api.printshrimp.com'

export PRINT_DPI=150                    # see "Print quality" below
```

Run:

```bash
python pipeline.py                      # full pipeline
python pipeline.py --phase 1            # artwork only
python pipeline.py --phase 2            # + resizing
python pipeline.py --products my_products.json
```

## Safety defaults — nothing goes live until you flip these

- `PRINTSHRIMP_DRY_RUN` (default `true`) — logs what would be uploaded
  instead of calling PrintShrimp.
- `ETSY_DRY_RUN` (default `true`) — logs what would be created instead of
  calling Etsy.

Run once with both dry-run flags on to see the full plan, check the output
folders and logged payloads, then set them to `false` once you're confident.

## PrintShrimp setup (required before real uploads)

PrintShrimp's actual API contract (endpoint paths, auth header, request
schema) is only available inside their developer dashboard after signup —
it isn't public, so `printshrimp_uploader.py` currently only has a
documented stub in `_upload_one()`. To finish it:

1. Sign up at https://printshrimp.com and open their API integration docs
   (https://printshrimp.com/pages/api-integration).
2. Grab your API key and the "create product" / "upload artwork" endpoint
   details.
3. Fill in the real `requests` call in `printshrimp_uploader.py::_upload_one`
   (the shape is sketched in a comment there).

Everything else in the pipeline works independently of this piece.

## Etsy OAuth setup (required before real draft listings)

Creating listings needs OAuth2 (an API key alone only covers read-only
endpoints). One-time setup:

1. Follow Etsy's guide: https://developers.etsy.com/documentation/tutorials/authenticate
   (OAuth2 + PKCE) requesting scopes `listings_w listings_r shops_r`.
2. That flow gives you a refresh token — set it as `ETSY_REFRESH_TOKEN`.
   `etsy_draft.py` exchanges it for a short-lived access token automatically
   on each run.
3. Fill in `ETSY_TAXONOMY_ID`, `ETSY_SHIPPING_PROFILE_ID`, and
   `ETSY_RETURN_POLICY_ID` from your shop (see comments in `config.py` for
   which endpoints to call to find these).

Etsy's API can change — verify field names against the current reference
(https://developers.etsy.com/documentation/reference) before turning
`ETSY_DRY_RUN` off.

## Print quality note

DALL-E 3 tops out around 1024x1792px. A true 300 DPI 30x40" print needs
~9000x12000px — far beyond that, so this pipeline defaults to **150 DPI**
(a common, acceptable minimum for wall art viewed at normal distance,
rather than close-up gallery inspection). At 150 DPI the largest size
(30x40" = 4500x6000px) is still a ~3-6x upscale from DALL-E's native
resolution via Lanczos resampling, which will look soft compared to a
native high-res image.

If print quality at the larger sizes isn't good enough:

- Raise `PRINT_DPI` (e.g. to 300) for sharper on-screen 1:1 pixel density,
  but this makes the upscale problem worse, not better, on its own.
- Add a dedicated AI upscaler step between generation and resizing (e.g.
  Real-ESRGAN via Replicate's API) — not included here, but
  `poster_resizer.py::resize_for_all_sizes` is the place to slot it in,
  before the per-size crop/resize.
- Source higher-resolution base art elsewhere (stock, your own designs)
  instead of DALL-E for sizes above 16x20.
