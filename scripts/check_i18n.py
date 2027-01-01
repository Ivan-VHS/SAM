#!/usr/bin/env python3
"""Validate translation catalog parity, metadata and placeholder safety."""
from __future__ import annotations
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ["en", "uk", "ru", "zh-Hans", "es", "fr", "de", "pt-BR", "ja", "ko", "ar", "hi", "tr", "it", "pl"]
PLACEHOLDER = re.compile(r"\{([A-Za-z][A-Za-z0-9_]*)\}")
RTL = {"ar"}

def fail(message: str) -> None:
    print(f"i18n: ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)

def main() -> None:
    catalog_path = ROOT / "i18n" / "catalogs.v1.json"
    manifest_path = ROOT / "i18n" / "manifest.v1.json"
    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read localization contract: {exc}")
    if catalog.get("schema") != "dak.i18n-catalog-set/v1":
        fail("unsupported catalog schema")
    if catalog.get("sourceLocale") != "en" or manifest.get("sourceLocale") != "en":
        fail("English must remain the source locale")
    locales = catalog.get("locales")
    if not isinstance(locales, dict):
        fail("locales must be an object")
    if list(locales.keys()) != EXPECTED:
        fail(f"expected locale order/list {EXPECTED}, got {list(locales.keys())}")
    source = locales.get("en", {}).get("messages", {})
    if not source:
        fail("English source catalog is empty")
    source_keys = set(source)
    for tag in EXPECTED:
        bundle = locales[tag]
        if not isinstance(bundle.get("name"), str) or not bundle["name"].strip():
            fail(f"{tag}: missing display name")
        direction = "rtl" if tag in RTL else "ltr"
        if bundle.get("direction") != direction:
            fail(f"{tag}: expected direction {direction}")
        expected_status = "source" if tag == "en" else "machine-draft"
        if bundle.get("status") != expected_status:
            fail(f"{tag}: status must be {expected_status}; never claim unreviewed text is complete")
        messages = bundle.get("messages")
        if not isinstance(messages, dict) or set(messages) != source_keys:
            missing = sorted(source_keys - set(messages or {}))
            extra = sorted(set(messages or {}) - source_keys)
            fail(f"{tag}: key mismatch; missing={missing}, extra={extra}")
        for key, text in messages.items():
            if not isinstance(text, str) or not text.strip() or "\ufffd" in text:
                fail(f"{tag}:{key}: empty or malformed translation")
            if unicodedata.normalize("NFC", text) != text:
                fail(f"{tag}:{key}: text must be NFC-normalized")
            if PLACEHOLDER.findall(source[key]) != PLACEHOLDER.findall(text):
                fail(f"{tag}:{key}: placeholder set differs from English source")
    if manifest.get("translatedLocales") != EXPECTED:
        fail("manifest translatedLocales must match the 15 catalog tags")
    if manifest.get("catalogMessageCount") != len(source_keys):
        fail("manifest catalogMessageCount does not match the English source catalog")
    print(f"i18n: OK — {len(EXPECTED)} locale packs, {len(source_keys)} stable message IDs, identical key coverage.")
    print("i18n: Translation state is machine-draft pending native-speaker review; do not label it release-complete.")

if __name__ == "__main__":
    main()
