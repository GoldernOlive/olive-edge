"""
Configuration for the Etsy poster automation pipeline.

All secrets come from environment variables — never hardcode keys here.
"""
import os
from pathlib import Path

# ---------------------------------------------------------------- API keys
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Etsy Open API v3. Creating a draft listing requires an OAuth2 access token
# (a plain API key is only enough for read-only endpoints). See README.md
# for how to obtain ETSY_ACCESS_TOKEN and ETSY_REFRESH_TOKEN once.
ETSY_API_KEY = os.getenv("ETSY_API_KEY", "")
ETSY_ACCESS_TOKEN = os.getenv("ETSY_ACCESS_TOKEN", "")
ETSY_REFRESH_TOKEN = os.getenv("ETSY_REFRESH_TOKEN", "")
ETSY_SHOP_ID = os.getenv("ETSY_SHOP_ID", "")

# Required by Etsy's createDraftListing endpoint — these are specific to
# your shop/category and can't be guessed. Find them via:
#   - taxonomy_id: GET /v3/application/seller-taxonomy/nodes (find "Wall Decor"
#     or the closest poster/print category)
#   - shipping_profile_id: your Etsy shop's existing shipping profiles
#     (GET /v3/application/shops/{shop_id}/shipping-profiles)
#   - return_policy_id: your Etsy shop's return policies, required for
#     UK/EU shops (GET /v3/application/shops/{shop_id}/policies/return)
ETSY_TAXONOMY_ID = os.getenv("ETSY_TAXONOMY_ID", "")
ETSY_SHIPPING_PROFILE_ID = os.getenv("ETSY_SHIPPING_PROFILE_ID", "")
ETSY_RETURN_POLICY_ID = os.getenv("ETSY_RETURN_POLICY_ID", "")
ETSY_WHO_MADE = os.getenv("ETSY_WHO_MADE", "i_did")
ETSY_WHEN_MADE = os.getenv("ETSY_WHEN_MADE", "made_to_order")

# PrintShrimp's API contract (endpoint, auth header shape, payload fields)
# isn't public without an account — fill these in from your PrintShrimp
# developer dashboard. See printshrimp_uploader.py for the stub to complete.
PRINTSHRIMP_API_KEY = os.getenv("PRINTSHRIMP_API_KEY", "")
PRINTSHRIMP_BASE_URL = os.getenv("PRINTSHRIMP_BASE_URL", "https://api.printshrimp.com")

# ---------------------------------------------------------------- Paths
OUTPUT_DIR = Path("./poster_output")
RAW_IMAGES_DIR = OUTPUT_DIR / "raw_images"
SIZED_IMAGES_DIR = OUTPUT_DIR / "sized_images"
LISTINGS_DIR = OUTPUT_DIR / "listings"


def setup_directories() -> None:
    for d in (RAW_IMAGES_DIR, SIZED_IMAGES_DIR, LISTINGS_DIR):
        d.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- Print sizes
# Standard poster sizes requested. Each has its own aspect ratio, so images
# must be center-cropped to that ratio before resizing (never stretched) —
# see poster_resizer.py.
#
# PRINT_DPI controls output pixel dimensions. 150 DPI is a common minimum
# for wall art viewed at normal distance and keeps upscaling from DALL-E's
# native ~1024-1792px output reasonable. Raise to 300 DPI for gallery-quality
# prints, but note DALL-E's output will then need a dedicated AI upscaler
# (e.g. Real-ESRGAN via Replicate) to avoid visibly soft/blurry large prints
# — that upscale step is not included here and would need to be added.
PRINT_DPI = int(os.getenv("PRINT_DPI", "150"))

POSTER_SIZES_INCHES = {
    "5x7": (5, 7),
    "16x20": (16, 20),
    "24x36": (24, 36),
    "30x40": (30, 40),
}


def poster_sizes_pixels() -> dict:
    """Pixel dimensions for each poster size at PRINT_DPI."""
    return {
        label: (int(w * PRINT_DPI), int(h * PRINT_DPI))
        for label, (w, h) in POSTER_SIZES_INCHES.items()
    }


# ---------------------------------------------------------------- DALL-E
DALLE_MODEL = "dall-e-3"
# Portrait orientation matches all 4 poster sizes best (they're all
# taller-than-wide), minimising how much of the image gets cropped away.
DALLE_SIZE = "1024x1792"
DALLE_QUALITY = "hd"
