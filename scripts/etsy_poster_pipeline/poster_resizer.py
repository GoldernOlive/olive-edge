"""Phase 2: resize base artwork into the 4 poster sizes, aspect-correct.

Each target size (5x7, 16x20, 24x36, 30x40) has a different aspect ratio, so
a naive stretch-resize would visibly warp the artwork. Instead we center-crop
to the target ratio first ("resize cover"), then scale to exact pixel size.
"""
from pathlib import Path
from typing import Dict

from PIL import Image

import config


def _resize_cover(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    src_w, src_h = img.size
    target_ratio = target_w / target_h
    src_ratio = src_w / src_h

    if src_ratio > target_ratio:
        # source is relatively wider than target -> crop the sides
        new_w = round(src_h * target_ratio)
        offset = (src_w - new_w) // 2
        box = (offset, 0, offset + new_w, src_h)
    else:
        # source is relatively taller than target -> crop top/bottom
        new_h = round(src_w / target_ratio)
        offset = (src_h - new_h) // 2
        box = (0, offset, src_w, offset + new_h)

    return img.crop(box).resize((target_w, target_h), Image.Resampling.LANCZOS)


def resize_for_all_sizes(raw_image_path: str, sku: str) -> Dict[str, str]:
    """Returns {size_label: sized_file_path}, filenames are SKU_SIZE.jpg."""
    img = Image.open(raw_image_path).convert("RGB")
    outputs = {}

    for size_label, (target_w, target_h) in config.poster_sizes_pixels().items():
        sized = _resize_cover(img, target_w, target_h)
        filename = f"{sku}_{size_label}.jpg"
        output_path = config.SIZED_IMAGES_DIR / filename
        sized.save(output_path, "JPEG", quality=95, dpi=(config.PRINT_DPI, config.PRINT_DPI))
        outputs[size_label] = str(output_path)
        print(f"    {size_label}: {filename} ({target_w}x{target_h}px @ {config.PRINT_DPI}dpi)")

    return outputs


def process_batch(raw_images: Dict[str, str]) -> Dict[str, Dict[str, str]]:
    """raw_images: {sku: raw_image_path}. Returns {sku: {size_label: sized_path}}."""
    print("\n" + "=" * 60)
    print("PHASE 2: POSTER SIZE RESIZING")
    print("=" * 60)

    results = {}
    for sku, raw_path in raw_images.items():
        print(f"\n  Resizing: {sku}")
        results[sku] = resize_for_all_sizes(raw_path, sku)

    print(f"\nResized {len(results)} artworks into {len(config.POSTER_SIZES_INCHES)} sizes each")
    return results
