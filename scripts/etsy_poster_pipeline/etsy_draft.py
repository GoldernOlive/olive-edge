"""Phase 4b: create a fully-populated DRAFT Etsy listing (never published
automatically — createDraftListing always lands in 'draft' state, and
publish_listing() below is provided but never called from the pipeline, so
you always do the final "Publish" click yourself on Etsy).

Requires Etsy OAuth2 (not just an API key) since listing creation needs the
`listings_w` scope. One-time setup:
  1. Follow https://developers.etsy.com/documentation/tutorials/authenticate
     (Etsy uses OAuth2 + PKCE) to get a refresh token for your shop, with
     scopes: listings_w listings_r shops_r
  2. Set ETSY_API_KEY (your app's keystring) and ETSY_REFRESH_TOKEN.
     This module exchanges the refresh token for a short-lived access token
     automatically on each run.

Verify field names/shapes against the current Etsy Open API v3 reference
(https://developers.etsy.com/documentation/reference) before flipping
ETSY_DRY_RUN off — Etsy's API can change, and this was written from the
schema as documented at the time this script was built.
"""
import os
from pathlib import Path
from typing import Dict, List, Optional

import requests

import config

ETSY_DRY_RUN = os.getenv("ETSY_DRY_RUN", "true").lower() != "false"
ETSY_OAUTH_TOKEN_URL = "https://api.etsy.com/v3/public/oauth/token"


class EtsyDraftClient:
    def __init__(self):
        self.api_key = config.ETSY_API_KEY
        self.shop_id = config.ETSY_SHOP_ID
        self.base_url = "https://api.etsy.com/v3/application"
        self._access_token = None

    def _refresh_access_token(self) -> str:
        if self._access_token:
            return self._access_token
        if ETSY_DRY_RUN:
            self._access_token = "dry-run-token"
            return self._access_token

        if not config.ETSY_REFRESH_TOKEN:
            raise RuntimeError(
                "ETSY_REFRESH_TOKEN is not set — see the module docstring for "
                "the one-time Etsy OAuth2 setup needed before creating listings."
            )

        response = requests.post(
            ETSY_OAUTH_TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "client_id": self.api_key,
                "refresh_token": config.ETSY_REFRESH_TOKEN,
            },
            timeout=30,
        )
        response.raise_for_status()
        self._access_token = response.json()["access_token"]
        return self._access_token

    def _headers(self) -> Dict[str, str]:
        return {
            "x-api-key": self.api_key,
            "Authorization": f"Bearer {self._refresh_access_token()}",
            "Content-Type": "application/json",
        }

    def create_draft_listing(self, sku: str, listing_copy: Dict, base_price: float, quantity: int = 999) -> Optional[str]:
        """Creates the listing shell in 'draft' state. Returns listing_id."""
        print(f"\n  Creating Etsy draft listing: {listing_copy.get('title', sku)[:60]}")

        missing = [
            name for name, val in (
                ("ETSY_TAXONOMY_ID", config.ETSY_TAXONOMY_ID),
                ("ETSY_SHIPPING_PROFILE_ID", config.ETSY_SHIPPING_PROFILE_ID),
            ) if not val
        ]
        if missing and not ETSY_DRY_RUN:
            print(f"    Missing required config: {', '.join(missing)} — see config.py")
            return None

        payload = {
            "quantity": quantity,
            "title": listing_copy["title"],
            "description": listing_copy["description"],
            "price": base_price,
            "who_made": config.ETSY_WHO_MADE,
            "when_made": config.ETSY_WHEN_MADE,
            "taxonomy_id": int(config.ETSY_TAXONOMY_ID) if config.ETSY_TAXONOMY_ID else None,
            "shipping_profile_id": int(config.ETSY_SHIPPING_PROFILE_ID) if config.ETSY_SHIPPING_PROFILE_ID else None,
            "return_policy_id": int(config.ETSY_RETURN_POLICY_ID) if config.ETSY_RETURN_POLICY_ID else None,
            "tags": listing_copy.get("tags", [])[:13],
            "materials": listing_copy.get("materials", [])[:13],
            "sku": sku,
            "is_supply": False,
        }

        if ETSY_DRY_RUN:
            print(f"    [dry-run] would POST {self.base_url}/shops/{self.shop_id}/listings")
            print(f"    [dry-run] payload: {payload}")
            return f"dry_run_listing_{sku}"

        response = requests.post(
            f"{self.base_url}/shops/{self.shop_id}/listings",
            headers=self._headers(),
            json=payload,
            timeout=30,
        )
        if response.status_code >= 300:
            print(f"    Etsy API error {response.status_code}: {response.text}")
            return None

        listing_id = str(response.json()["listing_id"])
        print(f"    Draft listing created: {listing_id} (state=draft, not published)")
        return listing_id

    def upload_listing_image(self, listing_id: str, image_path: str, rank: int = 1) -> bool:
        if ETSY_DRY_RUN:
            print(f"    [dry-run] would upload image {Path(image_path).name} (rank {rank})")
            return True

        with open(image_path, "rb") as f:
            response = requests.post(
                f"{self.base_url}/shops/{self.shop_id}/listings/{listing_id}/images",
                headers={
                    "x-api-key": self.api_key,
                    "Authorization": f"Bearer {self._refresh_access_token()}",
                },
                data={"rank": rank},
                files={"image": f},
                timeout=60,
            )
        if response.status_code >= 300:
            print(f"    Image upload error {response.status_code}: {response.text}")
            return False
        return True

    def set_size_variations(self, listing_id: str, sku: str, sized_files: Dict[str, str], size_prices: Dict[str, float]) -> bool:
        """Sets up one SKU + price + quantity per poster size via the Inventory API."""
        products = []
        for size_label in config.POSTER_SIZES_INCHES:
            products.append({
                "sku": f"{sku}_{size_label}",
                "property_values": [{
                    "property_id": 100,  # Etsy's built-in "Size" property
                    "property_name": "Size",
                    "values": [size_label.replace("x", " x ") + " in"],
                }],
                "offerings": [{
                    "price": size_prices.get(size_label, size_prices.get("5x7", 0)),
                    "quantity": 999,
                    "is_enabled": True,
                }],
            })

        payload = {"products": products, "price_on_property": [100], "quantity_on_property": [], "sku_on_property": [100]}

        if ETSY_DRY_RUN:
            print(f"    [dry-run] would PUT inventory for listing {listing_id}: "
                  f"{len(products)} size variations")
            return True

        response = requests.put(
            f"{self.base_url}/shops/{self.shop_id}/listings/{listing_id}/inventory",
            headers=self._headers(),
            json=payload,
            timeout=30,
        )
        if response.status_code >= 300:
            print(f"    Inventory/variations error {response.status_code}: {response.text}")
            return False
        return True

    def publish_listing(self, listing_id: str) -> bool:
        """NOT called anywhere in the pipeline — provided for when you're
        ready to publish programmatically instead of clicking Publish
        yourself in the Etsy dashboard."""
        response = requests.patch(
            f"{self.base_url}/shops/{self.shop_id}/listings/{listing_id}",
            headers=self._headers(),
            json={"state": "active"},
            timeout=30,
        )
        return response.status_code < 300


def build_and_create_listings(
    products: List[Dict],
    listing_copies: Dict[str, Dict],
    sized_images: Dict[str, Dict[str, str]],
) -> Dict[str, Optional[str]]:
    print("\n" + "=" * 60)
    print("PHASE 4b: ETSY DRAFT LISTING CREATION")
    print("=" * 60)
    if ETSY_DRY_RUN:
        print("\n  ETSY_DRY_RUN=true — no listings will actually be created on Etsy.")
        print("  Set ETSY_DRY_RUN=false once OAuth + taxonomy/shipping IDs are configured.\n")

    client = EtsyDraftClient()
    results = {}

    for product in products:
        sku = product["sku"]
        listing_copy = listing_copies.get(sku)
        sizes = sized_images.get(sku)
        if not listing_copy or not sizes:
            print(f"\n  Skipping {sku}: missing listing copy or sized images")
            results[sku] = None
            continue

        size_prices = product.get("size_prices", {})
        base_price = size_prices.get("5x7", product.get("base_price", 19.99))

        listing_id = client.create_draft_listing(sku, listing_copy, base_price)
        if not listing_id:
            results[sku] = None
            continue

        # Primary listing photo: the largest size reads well as the main image
        main_image = sizes.get("30x40") or next(iter(sizes.values()))
        client.upload_listing_image(listing_id, main_image, rank=1)
        client.set_size_variations(listing_id, sku, sizes, size_prices)

        results[sku] = listing_id

    created = sum(1 for v in results.values() if v)
    print(f"\nCreated {created}/{len(products)} draft listings "
          f"(review and publish manually in your Etsy shop)")
    return results
