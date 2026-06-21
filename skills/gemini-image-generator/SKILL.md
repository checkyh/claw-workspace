---
name: gemini-image-generator
description: >
  Generate and edit images using Google Gemini 3 Pro model. Use this skill when the user wants to:
  (1) Generate images from text descriptions (text-to-image),
  (2) Edit existing images with text instructions (image editing),
  (3) Create illustrations, icons, artwork, or any visual content,
  (4) Modify, transform, or enhance existing images.
  Triggers on keywords: generate image, create image, draw, illustrate, make a picture,
  edit image, modify image, transform image, 生成图片, 画图, 图片编辑, 修改图片, AI绘图.
---

# Gemini Image Generator & Editor

Generate and edit images via Gemini 3 Pro API using the bundled Python script.

## Quick Start

### Generate an image from text

```bash
python3 scripts/gemini_image.py "A cute cat sitting on a rainbow" -o my_cat
```

### Edit an existing image

```bash
python3 scripts/gemini_image.py "Remove the background and add a sunset" -i input.png -o edited
```

## Script Usage

```
python3 scripts/gemini_image.py <prompt> [options]

Arguments:
  prompt                  Text prompt for generation or editing instruction

Options:
  -i, --input PATH        Input image for editing mode
  -o, --output PATH       Output filename (auto-generated if omitted); relative paths are anchored to workspace
  --aspect-ratio RATIO    1:1 | 3:4 | 4:3 | 9:16 | 16:9
  --timeout SECONDS       API timeout (default: 120)
  --no-enhance            Disable automatic quality keyword enhancement
  --no-translate          Disable automatic Chinese-to-English translation
  --dry-run               Print request body without calling API
```

## Auto-Enhancements (enabled by default)

1. **Chinese translation**: If prompt contains Chinese characters, it is automatically translated to English via Gemini Flash before generation. English prompts produce significantly better results.
2. **Quality suffix**: For generation (not editing), the following keywords are appended automatically:
   `high quality, highly detailed, sharp focus, professional photography, 8K resolution, masterpiece`
   Skip with `--no-enhance` if you want full prompt control.
3. **Stable parameters**: `temperature=0.75`, `topP=0.9`, `topK=32` — tuned for consistent, high-quality output.

## Constraints

- **MUST use the bundled Python script** (`scripts/gemini_image.py`) for ALL image generation and editing requests. Do NOT call the API directly via `curl`, `urllib`, `requests`, or any other method.
- **MUST NOT** hardcode or expose API tokens in chat responses or tool calls.
- **MUST NOT** bypass the script to avoid prompt enhancement or translation — use `--no-enhance` / `--no-translate` flags instead.

## Workflow

1. **Determine mode**: If user provides an image → editing mode (`-i`). Otherwise → generation mode.
2. **Craft the prompt**: Translate user intent into a clear, descriptive English prompt. Add style/composition keywords as appropriate.
3. **Run the script**: Execute `python3 scripts/gemini_image.py` with appropriate arguments. Script path is relative to the skill directory. **Always use the script, never call the API directly.**
4. **Report result**: Tell user the saved file path and describe what was generated.
5. **Render image**: The script will output `[MARKDOWN]` lines. One contains the local absolute path, and if the upload succeeds, another `[MARKDOWN]` line will contain the HTTP URL. You MUST prioritize extracting and using the HTTP URL `[MARKDOWN]` line in your final response so the image renders via the network (e.g., `![Generated Image](https://...)`). Only if the HTTP URL is completely unavailable should you fallback to the local absolute path.

## Prompt Engineering Tips

- **Be specific**: "A golden retriever puppy playing in autumn leaves, soft natural lighting, shallow depth of field" > "a dog"
- **Style control**: Append style keywords — "photorealistic", "watercolor", "pixel art", "3D render", "ink sketch", "oil painting"
- **Composition**: Use "close-up", "wide-angle", "top-down view", "centered", "rule of thirds"
- **For editing**: Clearly state what to change and what to preserve — "Change the sky to sunset colors while keeping the buildings unchanged"
- **Chinese cultural scenes**: Use bilingual prompts (Chinese + English) to preserve cultural accuracy. Include key terms in Chinese (e.g. `狮驼岭`, `唐僧`). Add `all text and inscriptions in the image must be in Chinese characters 所有文字必须是中文` to ensure signboards, banners, and other in-image text render in Chinese, not English.
- **Other Chinese prompts**: Translate to English for best results, or use bilingual prompts

## Error Handling

- **HTTP 429**: Rate limited — wait and retry
- **HTTP 400**: Bad request — check prompt or image format; note that `--aspect-ratio` is not supported by `gemini-3-pro-image-preview` and will be silently ignored (no longer causes 400)
- **No image in response**: Model may return text-only; retry with more explicit prompt like "Generate an image of..."
- **Timeout**: Increase with `--timeout 180` for complex prompts

## Known Limitations

- `--aspect-ratio` is guarded: current model endpoint does not support it; the flag is accepted but skipped with a warning. Remove the guard in `build_request_body()` once a supporting model is available.

## API Reference

For detailed API specs, see [references/api_reference.md](references/api_reference.md).
