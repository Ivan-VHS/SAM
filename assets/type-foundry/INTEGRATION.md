# VHS Type Foundry 150

Use the shared type system maintained in Ivan-VHS/DAK. Once [DAK PR #563](https://github.com/Ivan-VHS/DAK/pull/563) is merged and the build publishes the archive, install it locally:

```bash
python scripts/install_vhs_type_foundry.py --destination assets/type-foundry
```

The installer uses only Python's standard library and validates the 150-family catalogue, 150 TTFs and 150 WOFF2s before extraction. It stores a local copy for application packaging; no runtime CDN is needed.

Web UI: import local `fonts.css` and use `.vhs-font-001` … `.vhs-font-150`. Qt: use `QFontDatabase::addApplicationFont`. Win32: use process-private `AddFontResourceExW`. Package only selected faces.

Use this collection for identity, banners, launch screens, headers and compact labels, not dense copy or code. Test Cyrillic fallback, metrics, clipping and high-DPI scaling in the target UI. Retain `OFL.txt` for redistribution. Full kerning/hinting and linguistic review remain release QA.
