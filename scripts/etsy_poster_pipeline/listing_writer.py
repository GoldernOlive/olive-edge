"""Phase 4a: write SEO-optimized Etsy listing copy with GPT."""
import json
from typing import Dict, List, Optional

import requests

import config


class ListingWriter:
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("OPENAI_API_KEY is not set")
        self.api_key = api_key
        self.base_url = "https://api.openai.com/v1"

    def generate_listing(self, product: Dict) -> Optional[Dict]:
        """
        product: {'name', 'category', 'materials': [...], 'features': [...],
                  'base_price': float}  (base_price = price for the smallest
                  size; per-size prices are scaled in pipeline.py)
        """
        print(f"\n  Writing listing for: {product['name']}")

        size_list = ", ".join(config.POSTER_SIZES_INCHES.keys())
        prompt = f"""You are an expert Etsy listing writer specialising in wall art / poster prints.
Create a compelling, SEO-optimized Etsy listing for a print-on-demand poster.

Product Name: {product['name']}
Category: {product.get('category', 'Wall Art')}
Materials: {', '.join(product.get('materials', ['Premium matte poster paper']))}
Features: {', '.join(product.get('features', []))}
Available sizes: {size_list} (inches)

Return ONLY a JSON object, no markdown, no explanation:
{{
  "title": "SEO-optimized title (max 140 chars)",
  "description": "Detailed 2-3 paragraph description mentioning the available sizes and that it's a print-on-demand poster",
  "tags": ["tag1", ... up to 13 tags, each max 20 chars, Etsy-style keyword phrases],
  "materials": ["material1", "material2"]
}}"""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "gpt-4",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
            "max_tokens": 1000,
        }

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60,
            )
        except requests.RequestException as e:
            print(f"    Request failed: {e}")
            return None

        if response.status_code != 200:
            print(f"    GPT API error {response.status_code}: {response.text}")
            return None

        content = response.json()["choices"][0]["message"]["content"]
        json_start, json_end = content.find("{"), content.rfind("}") + 1
        if json_start < 0 or json_end <= json_start:
            print("    No JSON found in GPT response")
            return None

        try:
            listing = json.loads(content[json_start:json_end])
        except json.JSONDecodeError as e:
            print(f"    Failed to parse GPT response as JSON: {e}")
            return None

        print("    Listing copy generated")
        return listing

    def batch_generate(self, products: List[Dict]) -> Dict[str, Dict]:
        print("\n" + "=" * 60)
        print("PHASE 4a: LISTING COPY GENERATION")
        print("=" * 60)

        results = {}
        for product in products:
            listing = self.generate_listing(product)
            if listing:
                results[product["sku"]] = listing
                out_file = config.LISTINGS_DIR / f"{product['sku']}_listing.json"
                out_file.write_text(json.dumps(listing, indent=2))
                print(f"    Saved: {out_file.name}")

        print(f"\nGenerated {len(results)}/{len(products)} listings")
        return results
