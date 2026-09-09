"""Phase 1: generate base poster artwork with DALL-E."""
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional

import requests
from PIL import Image

import config


class ImageGenerator:
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("OPENAI_API_KEY is not set")
        self.api_key = api_key
        self.base_url = "https://api.openai.com/v1"

    def generate_image(self, prompt: str, sku: str) -> Optional[str]:
        """Generate one base artwork image. Returns the saved file path."""
        print(f"\n  Generating artwork for: {sku}")
        print(f"    Prompt: {prompt[:80]}...")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": config.DALLE_MODEL,
            "prompt": prompt,
            "n": 1,
            "size": config.DALLE_SIZE,
            "quality": config.DALLE_QUALITY,
        }

        try:
            response = requests.post(
                f"{self.base_url}/images/generations",
                headers=headers,
                json=payload,
                timeout=120,
            )
        except requests.RequestException as e:
            print(f"    Request failed: {e}")
            return None

        if response.status_code != 200:
            print(f"    DALL-E API error {response.status_code}: {response.text}")
            return None

        image_url = response.json()["data"][0]["url"]

        try:
            img_response = requests.get(image_url, timeout=60)
            img_response.raise_for_status()
            img = Image.open(BytesIO(img_response.content)).convert("RGB")
        except (requests.RequestException, OSError) as e:
            print(f"    Download/decode failed: {e}")
            return None

        filename = f"{sku}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = config.RAW_IMAGES_DIR / filename
        img.save(filepath)
        print(f"    Saved: {filename}")
        return str(filepath)

    def batch_generate(self, products: List[Dict]) -> Dict[str, str]:
        """products: [{'sku': str, 'prompt': str, ...}]. Returns {sku: raw_image_path}."""
        print("\n" + "=" * 60)
        print("PHASE 1: ARTWORK GENERATION")
        print("=" * 60)

        results = {}
        for product in products:
            path = self.generate_image(product["prompt"], product["sku"])
            if path:
                results[product["sku"]] = path

        print(f"\nGenerated {len(results)}/{len(products)} artworks")
        return results
