"""Phase 3: push sized poster files to PrintShrimp for fulfillment.

STATUS: STUB. PrintShrimp's API contract (auth header shape, endpoint paths,
request/response schema) is only published inside their developer dashboard
after signup (see https://printshrimp.com/pages/api-integration) — it isn't
public, so it can't be wired up sight-unseen.

To finish this: sign up for a PrintShrimp account, copy their API docs (or
just the "create product" / "upload artwork" endpoint + an example request),
and update `_upload_one` below with the real request. Everything else in the
pipeline (image generation, resizing, SKU naming, Etsy draft creation)
already works independently of this file.

Until then, PRINTSHRIMP_DRY_RUN keeps this phase harmless: it logs exactly
what it would upload for each SKU/size without making a network call, so the
rest of the pipeline can be run and tested end-to-end.
"""
import os
from pathlib import Path
from typing import Dict

import requests

import config

PRINTSHRIMP_DRY_RUN = os.getenv("PRINTSHRIMP_DRY_RUN", "true").lower() != "false"


class PrintShrimpUploader:
    def __init__(self, api_key: str, base_url: str):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def _upload_one(self, sku: str, size_label: str, file_path: str) -> Dict:
        """Upload a single sized print file. Fill this in with the real
        PrintShrimp endpoint once you have their API docs.
        """
        if PRINTSHRIMP_DRY_RUN or not self.api_key:
            print(f"    [dry-run] would upload {Path(file_path).name} "
                  f"(sku={sku}_{size_label}) to {self.base_url}")
            return {"sku": f"{sku}_{size_label}", "status": "dry_run"}

        # --- Fill in once real docs are available. Example shape only: ---
        # headers = {"Authorization": f"Bearer {self.api_key}"}
        # with open(file_path, "rb") as f:
        #     response = requests.post(
        #         f"{self.base_url}/v1/artwork",
        #         headers=headers,
        #         data={"sku": f"{sku}_{size_label}", "size": size_label},
        #         files={"file": f},
        #         timeout=120,
        #     )
        # response.raise_for_status()
        # return response.json()
        raise NotImplementedError(
            "PrintShrimp API not yet wired up — set PRINTSHRIMP_DRY_RUN=true "
            "to test the rest of the pipeline, or fill in _upload_one() with "
            "PrintShrimp's real endpoint."
        )

    def upload_product(self, sku: str, sized_files: Dict[str, str]) -> Dict[str, Dict]:
        """sized_files: {size_label: file_path}. Returns {size_label: response}."""
        results = {}
        for size_label, file_path in sized_files.items():
            results[size_label] = self._upload_one(sku, size_label, file_path)
        return results

    def batch_upload(self, all_sized_files: Dict[str, Dict[str, str]]) -> Dict[str, Dict]:
        print("\n" + "=" * 60)
        print("PHASE 3: PRINTSHRIMP UPLOAD")
        print("=" * 60)
        if PRINTSHRIMP_DRY_RUN:
            print("\n  PRINTSHRIMP_DRY_RUN=true — no network calls will be made.")
            print("  Set PRINTSHRIMP_DRY_RUN=false once printshrimp_uploader.py "
                  "is wired up with real API details.\n")

        results = {}
        for sku, sized_files in all_sized_files.items():
            print(f"\n  Uploading: {sku}")
            results[sku] = self.upload_product(sku, sized_files)

        print(f"\nProcessed {len(results)} products for PrintShrimp")
        return results
