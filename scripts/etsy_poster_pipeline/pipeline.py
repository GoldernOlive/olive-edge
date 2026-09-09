#!/usr/bin/env python3
"""
Etsy Poster Automation Pipeline
================================
Design (DALL-E) -> resize into 5x7 / 16x20 / 24x36 / 30x40 with SKU filenames
-> push sized files to PrintShrimp -> write Etsy listing copy -> create a
DRAFT Etsy listing with size variations (never auto-published — you review
and hit Publish yourself in the Etsy dashboard).

Usage:
    python pipeline.py                  # run full pipeline on products.json
    python pipeline.py --phase 1        # artwork generation only
    python pipeline.py --phase 2        # + resizing (re-generates artwork first)
    python pipeline.py --products my_products.json

See README.md for setup (env vars, PrintShrimp/Etsy stubs, DPI notes).
"""
import argparse
import json
import sys
from pathlib import Path

import config
import etsy_draft
import image_generator
import listing_writer
import poster_resizer
import printshrimp_uploader


def slugify_sku(name: str, index: int) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in name.upper())
    slug = "-".join(filter(None, slug.split("-")))
    return f"{slug}-{index:03d}"


def load_products(path: str) -> list:
    products = json.loads(Path(path).read_text())
    for i, p in enumerate(products, start=1):
        p.setdefault("sku", slugify_sku(p["name"], i))
        # Simple linear price scaling across sizes if not explicitly given
        if "size_prices" not in p:
            base = p.get("base_price", 19.99)
            p["size_prices"] = {
                "5x7": round(base, 2),
                "16x20": round(base * 1.8, 2),
                "24x36": round(base * 2.8, 2),
                "30x40": round(base * 3.6, 2),
            }
    return products


def run(products: list, max_phase: int) -> None:
    config.setup_directories()

    print("\n" + "=" * 60)
    print("ETSY POSTER AUTOMATION PIPELINE")
    print("=" * 60)

    raw_images = image_generator.ImageGenerator(config.OPENAI_API_KEY).batch_generate(products)
    if max_phase == 1 or not raw_images:
        return

    sized_images = poster_resizer.process_batch(raw_images)
    if max_phase == 2:
        return

    printshrimp_uploader.PrintShrimpUploader(
        config.PRINTSHRIMP_API_KEY, config.PRINTSHRIMP_BASE_URL
    ).batch_upload(sized_images)
    if max_phase == 3:
        return

    listing_copies = listing_writer.ListingWriter(config.OPENAI_API_KEY).batch_generate(products)

    etsy_draft.build_and_create_listings(products, listing_copies, sized_images)

    print("\n" + "=" * 60)
    print("PIPELINE COMPLETE")
    print("=" * 60)
    print(f"\nRaw artwork:    {config.RAW_IMAGES_DIR}")
    print(f"Sized posters:  {config.SIZED_IMAGES_DIR}")
    print(f"Listing copy:   {config.LISTINGS_DIR}")
    print("\nDraft listings are on Etsy now — review and Publish manually when ready.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--products", default="products.json", help="Path to products JSON file")
    parser.add_argument("--phase", type=int, default=0, choices=[0, 1, 2, 3, 4],
                         help="Run up to this phase only (0 = full pipeline)")
    args = parser.parse_args()

    products_path = Path(args.products)
    if not products_path.exists():
        sample = Path(__file__).parent / "products.sample.json"
        print(f"'{args.products}' not found. Copy {sample.name} to {args.products} "
              f"and edit it, then re-run.")
        sys.exit(1)

    products = load_products(str(products_path))
    run(products, max_phase=args.phase or 4)


if __name__ == "__main__":
    main()
