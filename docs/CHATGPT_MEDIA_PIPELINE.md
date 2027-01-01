# ChatGPT GIF & Video Pipeline

**Project:** SAM  
**Primary role:** Delivery-control and GitHub evidence visualization pipeline

This repository includes a project-aware prompt builder, a delivery-manifest validator, a local frame-sequence assembler, unit tests and a dedicated CI check.

## What this adds

- Builds ChatGPT prompts from this repository's domain, continuity locks and quality gates.
- Produces a loop-focused GIF brief or a structured video shot/keyframe brief.
- Validates media manifests, dimensions, frame rate, duration, loop settings and safe relative paths.
- Assembles numbered PNG keyframes into an optimized GIF or a silent MP4 using FFmpeg.
- Keeps project-specific constraints in `config/chatgpt-media-pipeline.v1.json`.

The Python utility is local and dependency-free for prompt building and validation. It does **not** call ChatGPT, upload media or require an API key.

## ChatGPT workflow

1. Build a prompt for the requested deliverable:

   ```bash
   python tools/chatgpt_media.py prompt --profile config/chatgpt-media-pipeline.v1.json --kind gif --brief "Describe the motion and subject"
   python tools/chatgpt_media.py prompt --profile config/chatgpt-media-pipeline.v1.json --kind video --brief "Describe the story and audience" --duration 30
   ```

2. Paste the generated brief into ChatGPT. For a GIF, ask ChatGPT to return an actual looping GIF and review the loop, subject consistency and playback speed. GIF creation in ChatGPT Images 2.6 is rolling out by account; when unavailable, use the returned keyframe plan instead.
3. For video, use ChatGPT to develop the visual bible, storyboard, shot list, keyframe prompts and edit plan. Render the shots with an authorized video provider or generate consistent still keyframes and assemble them locally. Do not mark a plan as a rendered video.
4. Keep generated files, reference inputs and delivery manifests as separate, traceable assets.

Official ChatGPT GIF guidance: https://help.openai.com/en/articles/11084440-images-in-chatgpt  
ChatGPT release notes: https://help.openai.com/en/articles/6825453-chatgpt-release-notes

## Local frame assembly

Place consecutively numbered PNG frames in a directory:

```text
frames/
  frame_0001.png
  frame_0002.png
  frame_0003.png
```

Then assemble:

```bash
python tools/chatgpt_media.py assemble --frames-dir frames --kind gif --fps 12 --size 720x720 --output dist/preview.gif
python tools/chatgpt_media.py assemble --frames-dir frames --kind video --fps 24 --size 1280x720 --output dist/preview.mp4
```

FFmpeg must be installed and available on `PATH`. The MP4 path is intentionally silent; audio tracks and audio-specific processing are outside this shared utility. The assembler refuses non-consecutive frames, symbolic links, unexpected extensions and accidental overwrites. Use `--overwrite` only when replacement is deliberate.

## Delivery manifest

Create a JSON manifest and validate it before publishing:

```json
{
  "schema_version": 1,
  "project": "SAM",
  "media_type": "gif",
  "title": "Approved loop",
  "prompt": "The reviewed ChatGPT generation prompt",
  "outputs": [
    {
      "path": "dist/preview.gif",
      "format": "gif",
      "width": 720,
      "height": 720,
      "duration_seconds": 4,
      "fps": 12,
      "loop": true
    }
  ]
}
```

```bash
python tools/chatgpt_media.py validate --profile config/chatgpt-media-pipeline.v1.json --manifest media-manifest.json
python tools/chatgpt_media.py validate --profile config/chatgpt-media-pipeline.v1.json --manifest media-manifest.json --check-files
python -m unittest discover -s tests -p "test_chatgpt_media_pipeline.py" -v
```

## Project-specific continuity and review

- Pull-request eligibility and required review/status-check evidence
- Merge-queue planning, guarded auto-merge and remote reconciliation
- Decision receipts, audit trails and delivery dashboards

### Continuity locks

- Do not expose credentials, private repository names or unredacted user data in generated visuals.
- An accepted auto-merge request is not the same as a completed merge.
- Every status shown must be tied to a timestamped evidence snapshot.

### Quality gates

- Distinguish eligible, queued, requested, merged and failed states.
- Never fabricate green checks, approvals or merge outcomes.
- Keep audit evidence and human approval boundaries visible.

## Capability boundary

ChatGPT can create looping GIFs where the GIF feature is enabled. A storyboard, keyframe pack, prompt or validated render plan is not a playable video. The former Sora API is retired; this pipeline does not call `/v1/videos` or rely on Sora SDK methods. A real video file must come from a currently available, explicitly configured renderer or from the local frame assembler, and must pass the manifest/file checks before being called complete.

No credentials are stored in this repository. Reference media stays local until a user deliberately provides it to ChatGPT or to an authorized rendering provider.
