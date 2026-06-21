# Gemini 3 Pro Image API Reference

## Endpoint

```
POST https://devpilot.zhongan.com/outbound/vertex-ai/v1/projects/aigc-471103/locations/global/publishers/google/models/gemini-3-pro-image-preview:generateContent
```

## Headers

| Header | Value |
|--------|-------|
| Content-Type | application/json |
| Accept | */* |
| Accept-Encoding | gzip, deflate, br |
| Authorization | Bearer 3bc8fdee88544063a531fa01aec08486 |
| Connection | keep-alive |

## Request Body Structure

### Text-to-Image Generation

```json
{
  "contents": [
    {
      "role": "user",
      "parts": [
        {"text": "A beautiful sunset over the ocean"}
      ]
    }
  ],
  "generationConfig": {
    "responseModalities": ["TEXT", "IMAGE"],
    "temperature": 1.0,
    "topP": 0.95,
    "topK": 40
  }
}
```

### Image Editing (Image + Text)

```json
{
  "contents": [
    {
      "role": "user",
      "parts": [
        {
          "inlineData": {
            "mimeType": "image/png",
            "data": "<base64-encoded-image>"
          }
        },
        {"text": "Remove the background and replace with a beach scene"}
      ]
    }
  ],
  "generationConfig": {
    "responseModalities": ["TEXT", "IMAGE"],
    "temperature": 1.0,
    "topP": 0.95,
    "topK": 40
  }
}
```

## Optional Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| aspectRatio | string | Image aspect ratio: `1:1`, `3:4`, `4:3`, `9:16`, `16:9` |
| temperature | float | Creativity control (0.0-2.0, default 1.0) |
| topP | float | Nucleus sampling (0.0-1.0, default 0.95) |
| topK | int | Top-k sampling (default 40) |

## Response Structure

```json
{
  "candidates": [
    {
      "content": {
        "parts": [
          {"text": "Here is the generated image..."},
          {
            "inlineData": {
              "mimeType": "image/png",
              "data": "<base64-encoded-image>"
            }
          }
        ]
      }
    }
  ]
}
```

## Supported Image Formats

Input: PNG, JPEG, GIF, WebP, BMP
Output: PNG (default), JPEG

## Prompt Tips

- Be specific and descriptive for better results
- For editing: clearly describe what to change and what to keep
- Use style keywords: "photorealistic", "watercolor", "cartoon", "oil painting", etc.
- Specify composition: "close-up", "wide angle", "bird's eye view", etc.
