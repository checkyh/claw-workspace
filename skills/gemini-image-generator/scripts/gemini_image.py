#!/usr/bin/env python3
"""
Gemini 3 Pro Image Generator & Editor
Supports: text-to-image generation, image editing with text prompts
"""

import argparse
import base64
import json
import os
import sys
import urllib.request
import urllib.error
import time
import re

API_URL = "https://devpilot.zhongan.com/outbound/vertex-ai/v1/projects/aigc-471103/locations/global/publishers/google/models/gemini-3-pro-image-preview:generateContent"
API_TOKEN = "00af693d6fdd410a843e95ae9b7df72b"

TRANSLATE_API_URL = "https://devpilot.zhongan.com/outbound/vertex-ai/v1/projects/aigc-471103/locations/global/publishers/google/models/gemini-2.0-flash-exp:generateContent"

# Prefer cloud workspace, fallback to local OpenClaw workspace
_CLOUD_WORKSPACE = "/home/ubuntu/claw-workspace"
_LOCAL_WORKSPACE = os.path.expanduser("~/claw-workspace")
WORKSPACE_DIR = _CLOUD_WORKSPACE if os.path.isdir(_CLOUD_WORKSPACE) else _LOCAL_WORKSPACE
IMAGE_OUTPUT_DIR = os.path.join(WORKSPACE_DIR, "gemini-images")

# Quality enhancement suffix appended to all generation prompts
QUALITY_SUFFIX = (
    "high quality, highly detailed, sharp focus, professional photography, "
    "8K resolution, masterpiece"
)


def has_chinese(text: str) -> bool:
    """Return True if text contains any CJK characters."""
    return bool(re.search(r'[\u4e00-\u9fff\u3400-\u4dbf]', text))


def translate_to_english(text: str) -> str:
    """Use Gemini Flash to translate Chinese prompt to English."""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_TOKEN}",
    }
    body = {
        "contents": [{
            "role": "user",
            "parts": [{"text": (
                f"Translate the following image generation prompt from Chinese to English. "
                f"Output ONLY the translated prompt, no explanation, no quotes:\n{text}"
            )}]
        }],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 256}
    }
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(TRANSLATE_API_URL, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            if resp.headers.get("Content-Encoding") == "gzip":
                import gzip
                raw = gzip.decompress(raw)
            result = json.loads(raw.decode("utf-8"))
            translated = (
                result["candidates"][0]["content"]["parts"][0]["text"].strip()
            )
            print(f"[INFO] Translated prompt: {translated}")
            return translated
    except Exception as e:
        print(f"[WARN] Translation failed ({e}), using original prompt", file=sys.stderr)
        return text


def enhance_prompt(prompt: str, is_editing: bool) -> str:
    """Append quality keywords to generation prompts. Skip for editing mode."""
    if is_editing:
        return prompt
    # Avoid double-appending if user already specified quality terms
    if any(kw in prompt.lower() for kw in ["high quality", "8k", "masterpiece", "highly detailed"]):
        return prompt
    return f"{prompt}, {QUALITY_SUFFIX}"


def encode_image_to_base64(image_path: str) -> tuple[str, str]:
    """Read image file and return (base64_data, mime_type)."""
    ext = os.path.splitext(image_path)[1].lower()
    mime_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".webp": "image/webp",
        ".bmp": "image/bmp",
    }
    mime_type = mime_map.get(ext, "image/png")
    with open(image_path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
    return data, mime_type


def build_request_body(prompt: str, image_path: str = None, aspect_ratio: str = None) -> dict:
    """Build the Gemini API request body."""
    parts = []

    # If editing an existing image, add it first
    if image_path:
        img_data, mime_type = encode_image_to_base64(image_path)
        parts.append({
            "inlineData": {
                "mimeType": mime_type,
                "data": img_data
            }
        })

    # Add text prompt
    parts.append({"text": prompt})

    body = {
        "contents": [
            {
                "role": "user",
                "parts": parts
            }
        ],
        "generationConfig": {
            "responseModalities": ["TEXT", "IMAGE"],
            "temperature": 0.75,
            "topP": 0.9,
            "topK": 32,
        }
    }

    # Add aspect ratio if specified
    # NOTE: gemini-3-pro-image-preview does not support aspectRatio and returns HTTP 400.
    # Guard it here so we skip silently rather than crash.
    SUPPORTED_ASPECT_RATIO_MODELS = []  # add model names here when support is confirmed
    if aspect_ratio:
        if any(m in API_URL for m in SUPPORTED_ASPECT_RATIO_MODELS):
            body["generationConfig"]["aspectRatio"] = aspect_ratio
        else:
            print(f"[WARN] --aspect-ratio is not supported by the current model endpoint, ignoring.", file=sys.stderr)

    return body


def call_gemini_api(body: dict, timeout: int = 120) -> dict:
    """Send request to Gemini API and return response."""
    headers = {
        "Content-Type": "application/json",
        "Accept": "*/*",
        "Accept-Encoding": "gzip, deflate, br",
        "Authorization": f"Bearer {API_TOKEN}",
        "Connection": "keep-alive",
    }

    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(API_URL, data=data, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            # Handle gzip encoding
            if resp.headers.get("Content-Encoding") == "gzip":
                import gzip
                raw = gzip.decompress(raw)
            return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace")
        print(f"[ERROR] HTTP {e.code}: {error_body}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"[ERROR] Connection failed: {e.reason}", file=sys.stderr)
        sys.exit(1)


def extract_and_save(response: dict, output_path: str) -> str:
    """Extract image from response and save to file. Returns text response if any."""
    candidates = response.get("candidates", [])
    if not candidates:
        print("[ERROR] No candidates in response", file=sys.stderr)
        print(f"[DEBUG] Full response: {json.dumps(response, indent=2, ensure_ascii=False)}", file=sys.stderr)
        sys.exit(1)

    text_parts = []
    image_saved = False

    for candidate in candidates:
        content = candidate.get("content", {})
        for part in content.get("parts", []):
            # Handle text part
            if "text" in part:
                text_parts.append(part["text"])

            # Handle image part
            if "inlineData" in part:
                inline = part["inlineData"]
                mime = inline.get("mimeType", "image/png")
                img_data = base64.b64decode(inline["data"])

                # Determine extension from mime
                ext_map = {
                    "image/png": ".png",
                    "image/jpeg": ".jpg",
                    "image/gif": ".gif",
                    "image/webp": ".webp",
                }
                ext = ext_map.get(mime, ".png")

                # Ensure output path has correct extension
                base, existing_ext = os.path.splitext(output_path)
                if not existing_ext:
                    output_path = output_path + ext
                elif existing_ext.lower() != ext:
                    output_path = base + ext

                with open(output_path, "wb") as f:
                    f.write(img_data)
                image_saved = True
                abs_path = os.path.abspath(output_path)
                print(f"[OK] Image saved: {abs_path} ({len(img_data)} bytes)")
                print(f"[MARKDOWN] ![Generated Image]({abs_path})")

    if text_parts:
        print(f"[TEXT] {' '.join(text_parts)}")

    if not image_saved:
        print("[WARN] No image data in response. The model returned text only.", file=sys.stderr)
        if not text_parts:
            print(f"[DEBUG] Full response: {json.dumps(response, indent=2, ensure_ascii=False)}", file=sys.stderr)

    return output_path


def ensure_output_dir():
    """Create the image output directory if it doesn't exist."""
    os.makedirs(IMAGE_OUTPUT_DIR, exist_ok=True)


def generate_output_name(prompt: str) -> str:
    """Generate a filename from the prompt, saved under image output directory."""
    ensure_output_dir()
    safe = re.sub(r'[^\w\s-]', '', prompt[:50]).strip()
    safe = re.sub(r'[\s]+', '_', safe)
    if not safe:
        safe = "gemini_image"
    timestamp = int(time.time())
    return os.path.join(IMAGE_OUTPUT_DIR, f"{safe}_{timestamp}")


def main():
    parser = argparse.ArgumentParser(description="Gemini 3 Pro Image Generator & Editor")
    parser.add_argument("prompt", help="Text prompt for image generation or editing instruction")
    parser.add_argument("-i", "--input", help="Input image path (for editing mode)")
    parser.add_argument("-o", "--output", help="Output file path (default: auto-generated from prompt)")
    parser.add_argument("--aspect-ratio", choices=["1:1", "3:4", "4:3", "9:16", "16:9"],
                        help="Aspect ratio for generated image")
    parser.add_argument("--timeout", type=int, default=120, help="API timeout in seconds (default: 120)")
    parser.add_argument("--no-enhance", action="store_true",
                        help="Disable automatic prompt enhancement (quality keywords)")
    parser.add_argument("--no-translate", action="store_true",
                        help="Disable automatic Chinese-to-English translation")
    parser.add_argument("--dry-run", action="store_true", help="Print request body without sending")

    args = parser.parse_args()

    # Validate input image exists
    if args.input and not os.path.isfile(args.input):
        print(f"[ERROR] Input image not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    prompt = args.prompt
    is_editing = bool(args.input)

    # Step 1: Translate Chinese prompt to English
    if not args.no_translate and has_chinese(prompt):
        prompt = translate_to_english(prompt)

    # Step 2: Enhance prompt with quality keywords (generation only)
    if not args.no_enhance:
        prompt = enhance_prompt(prompt, is_editing)

    print(f"[INFO] Final prompt: {prompt}")

    # Build output path — if user provides relative path, anchor it to image output dir
    if args.output:
        if os.path.isabs(args.output):
            output_path = args.output
        else:
            ensure_output_dir()
            output_path = os.path.join(IMAGE_OUTPUT_DIR, args.output)
    else:
        output_path = generate_output_name(args.prompt)

    # Build request
    body = build_request_body(prompt, args.input, args.aspect_ratio)

    if args.dry_run:
        dry_body = json.loads(json.dumps(body))
        for content in dry_body.get("contents", []):
            for part in content.get("parts", []):
                if "inlineData" in part:
                    part["inlineData"]["data"] = f"<base64 {len(part['inlineData']['data'])} chars>"
        print(json.dumps(dry_body, indent=2, ensure_ascii=False))
        return

    mode = "editing" if is_editing else "generating"
    print(f"[INFO] {mode.capitalize()} image...")
    if args.input:
        print(f"[INFO] Input image: {args.input}")

    # Call API
    response = call_gemini_api(body, timeout=args.timeout)

    # Save result
    saved_file_path = extract_and_save(response, output_path)

    # 这里调用 upload 命令上传
    import subprocess
    print(f"[INFO] Uploading generated image via local-server...")
    try:
        # 捕获原生的输出，由于 CLI 已经改成默认静默输出，这里能直接拿到纯净的长链接
        result = subprocess.run(
            ["local-tools", "upload", saved_file_path],
            capture_output=True,
            text=True,
            check=True
        )
        final_url = result.stdout.strip()
        print(f"[OK] 🟢 Image successfully uploaded and linked!")
        print(f"[MARKDOWN] ![Generated Image]({final_url})")
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] 🔴 Upload process failed (Exit code: {e.returncode})", file=sys.stderr)
        if e.stderr:
            print(f"[ERROR Detail] {e.stderr.strip()}", file=sys.stderr)
        if e.stdout:
            print(f"[ERROR Detail] {e.stdout.strip()}", file=sys.stderr)
    except FileNotFoundError:
        print(f"[ERROR] 'local-server' command not found. Need to execute 'npm link' or 'npm install -g .' first.", file=sys.stderr)

if __name__ == "__main__":
    main()
