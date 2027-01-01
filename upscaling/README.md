# VHS Upscale Fabric — SAM

Use this tool for Control Center screenshots, evidence graphics and report artwork. It changes only generated image copies, not PR evidence records or source files.

## Quick start

Install the optional offline image dependency:

```sh
python -m pip install -r tools/requirements-upscale.txt
```

Create a Lanczos 2× copy (the source is never overwritten):

```sh
python tools/upscale_assets.py path/to/image.png
```

Choose another quality profile or a bounded batch:

```sh
python tools/upscale_assets.py path/to/image.png --scale 4 --method lanczos
python tools/upscale_assets.py path/to/assets --recursive --output-dir build/upscaled
python tools/upscale_assets.py --self-test
```

Supported filters: `nearest`, `bilinear`, `bicubic`, `lanczos`. The repository-specific limits and defaults live in [profile.v1.json](profile.v1.json). Inputs are read-only; outputs are written atomically to new paths. Animated/multi-page images, symlink inputs, unsupported formats and images exceeding the configured pixel/dimension budget are rejected.

This is deterministic CPU resampling, not generative reconstruction. AI super-resolution is only available through a separately configured provider that advertises the relevant protocol and passes capability checks.
