# Stack Research

**Project:** Sprite Maker (local pixel art sprite generator for Godot developers)
**Researched:** 2026-05-31
**Note on sources:** WebSearch, WebFetch, and Bash were unavailable in this research session.
All findings are from training data (knowledge cutoff August 2025). Confidence levels reflect this limitation.

---

## Recommended Stack

| Layer | Library | Version | Rationale |
|-------|---------|---------|-----------|
| UI | CustomTkinter | 5.x | Modern-looking tkinter wrapper, zero extra dependencies, Windows-native, easiest image display via CTkImage |
| Image processing | Pillow (PIL Fork) | 10.x | Industry standard; Image.NEAREST resize, quantize(), paste() — everything needed is built in |
| OpenAI integration | openai | 1.x (>= 1.30) | Official Python SDK; supports DALL-E 3 images endpoint and GPT-4o vision in one package |
| API key storage | python-dotenv | 1.x | De-facto standard for local .env key management; keeps secrets out of code |
| HTTP/image download | requests | 2.x | Download generated image URLs returned by OpenAI API before saving to disk |
| Packaging/deps | uv or pip + venv | latest | uv is significantly faster for dependency resolution on Windows; either works |

Supporting libraries to add when needed (not day-one):

| Library | Purpose | When |
|---------|---------|------|
| numpy | Fast pixel array manipulation for palette operations | If Pillow quantize() proves too slow for large sheets |
| Pillow-SIMD | Drop-in Pillow replacement with SIMD acceleration | Only if resize performance becomes a bottleneck |

---

## UI Framework Decision

**Recommendation: CustomTkinter**

### Framework Comparison

| Framework | Windows look | Image display | Complexity | Verdict |
|-----------|-------------|---------------|------------|---------|
| tkinter (raw) | Dated/ugly | CTkImage-less; PhotoImage only (PNG ok) | Low | Skip — too much manual styling work |
| CustomTkinter | Modern flat dark/light | CTkImage wraps Pillow images natively; HiDPI aware | Low-Medium | **Pick this** |
| PyQt6 / PySide6 | Excellent | QPixmap, excellent quality | High | Overkill; LGPL/GPL licensing questions for redistribution |
| Kivy | Good for touch | Works but API is non-obvious | High | Wrong target (mobile-first) |
| Gradio (local) | Web-based in browser | Good image widgets | Medium | Not a desktop app — runs a local web server, feels wrong for a creative tool with frame-by-frame approval flow |
| Streamlit (local) | Web-based in browser | Good image display | Low | Same problem as Gradio; stateless model fights the approval workflow |
| Dear PyGui | Very fast (GPU) | Excellent image display | Medium | Good alternative but smaller community; harder to package on Windows |

**Why CustomTkinter wins for this project:**

1. Image display: `CTkImage` accepts a Pillow `Image` object directly — no conversion step. Displaying a 32x32 sprite scaled up for preview is two lines of code.
2. Windows compatibility: Built on tkinter which ships with CPython on Windows — zero extra installs for end users.
3. The frame-by-frame approval flow (show image, user clicks Approve/Reject/Regenerate) maps naturally onto a simple widget grid, not a web page model.
4. No subprocess or server to manage — the UI is just the Python process.
5. CustomTkinter's `CTkScrollableFrame` handles the "show 5 options" grid cleanly.

**Tradeoff to accept:** CustomTkinter is not as polished as a Qt app. Acceptable given the target user (solo hobbyist) and the local-only constraint.

**If the project grows significantly:** Migrate to PyQt6 or PySide6. The Pillow image pipeline is framework-agnostic so the migration only touches UI code.

---

## Pixel Art Pipeline

### The Core Problem

AI image generators output high-resolution, anti-aliased, full-color images. True pixel art requires:
1. Alignment to a pixel grid (every "pixel" is an exact NxN block of output pixels)
2. A locked, limited color palette (8–32 colors)
3. Hard edges — no anti-aliasing blurring between pixel cells

### Recommended Pillow Pipeline (exact approach)

```python
from PIL import Image

def convert_to_pixel_art(
    source_image: Image.Image,
    target_grid: int,          # 16, 32, 64 — target pixel art resolution
    palette_size: int,         # 8, 16, 32 — number of colors
    locked_palette: Image.Image | None = None,  # baseline palette image, or None
) -> Image.Image:

    # Step 1: Downscale with NEAREST to the pixel art grid
    # NEAREST = no interpolation, no blending — creates the hard pixel grid
    small = source_image.resize(
        (target_grid, target_grid),
        resample=Image.Resampling.NEAREST
    )

    # Step 2: Quantize to limited palette
    if locked_palette is not None:
        # Use baseline image's quantized palette — critical for animation consistency
        palette_source = locked_palette.quantize(colors=palette_size)
        result = small.quantize(palette=palette_source, dither=Image.Dither.NONE)
    else:
        # First time: derive palette from this image
        result = small.quantize(colors=palette_size, dither=Image.Dither.NONE)

    # Step 3: Convert back to RGBA for downstream use (sprite sheets need alpha)
    return result.convert("RGBA")
```

Key decisions inside the pipeline:

**`Image.Resampling.NEAREST` (not LANCZOS, not BICUBIC)**
NEAREST assigns each output pixel the value of the nearest input pixel — no blending whatsoever. LANCZOS and BICUBIC produce smooth gradients which destroy pixel art crispness. This is the single most important choice in the pipeline.

**`dither=Image.Dither.NONE`**
Dithering (Floyd-Steinberg by default) scatters error pixels to smooth color transitions. That creates "noise" patterns that are not true pixel art — it breaks the clean flat color blocks that define the Stardew Valley aesthetic. Always disable it.

**`quantize(palette=...)` with locked source**
Pillow's `quantize()` accepts a `palette` argument that is another quantized `Image`. Passing the baseline image's quantized form forces every subsequent frame to use the exact same color entries. This is the palette-lock mechanism — it directly solves the #1 consistency requirement from PROJECT.md.

**Storing the high-res master**
Save the original AI output (1024x1024 DALL-E output) as a PNG alongside the pixel art. The downscale and quantize steps are destructive. Keeping the master means the user can change grid size from 16x16 to 32x32 or adjust palette size without paying for another API call.

### Preview Upscaling (display only)

For UI display, upscale the pixel art output back to screen size using NEAREST — this keeps the blocky pixel appearance in the preview:

```python
preview = pixel_art_image.resize((256, 256), resample=Image.Resampling.NEAREST)
```

LANCZOS or BILINEAR here would blur the preview, making it look wrong.

### Palette Extraction and Storage

Extract the locked palette after baseline quantization:

```python
def extract_palette_colors(quantized_image: Image.Image, palette_size: int) -> list[tuple[int,int,int]]:
    palette_data = quantized_image.getpalette()  # flat list: [R,G,B, R,G,B, ...]
    return [
        (palette_data[i], palette_data[i+1], palette_data[i+2])
        for i in range(0, palette_size * 3, 3)
    ]
```

Save palette as JSON alongside the project so it survives app restarts.

### Are There Better Alternatives to Raw Pillow?

Short answer: No — for this specific pipeline, Pillow is the right tool.

Examined alternatives:

- **pixelate (various PyPI packages named this)**: Thin wrappers around Pillow that do essentially the same resize-and-quantize. They add a dependency for no gain since we need fine control over palette-locking.
- **opencv-python**: More powerful image processing, but the equivalent nearest-neighbor downscale (`cv2.resize(..., interpolation=cv2.INTER_NEAREST)`) and palette quantization (`cv2.kmeans`) would require more code for no benefit. OpenCV is a large install (~100MB) vs Pillow (~3MB). Reject.
- **wand (ImageMagick binding)**: Would work, but requires a separate ImageMagick installation on Windows — extra friction for users. Reject.
- **numpy direct**: You can do the pixel art conversion purely with numpy array slicing (block-average / NEAREST equivalent), but it duplicates functionality Pillow handles correctly. Only worth it if profiling reveals a bottleneck.

**Verdict:** Pillow is the right choice. The pipeline above covers everything in the requirements without external dependencies beyond what's already needed.

---

## OpenAI Integration

### DALL-E 3 vs GPT-4o Image Generation

| Dimension | DALL-E 3 | GPT-4o image gen |
|-----------|---------|-----------------|
| API endpoint | `images.generate` | `responses` (with image output) |
| Prompt following | Strong; designed for detailed text-to-image | Excellent; GPT-4o understands nuanced prompts better |
| Style control | Good; accepts style modifiers | Better; can interpret reference image + text together |
| Reference image input | Not natively (DALL-E 3 generate = text only) | Yes — multimodal; can take both text + image |
| Output resolution | 1024x1024 standard | 1024x1024 (same tier) |
| Cost (approx) | ~$0.04/image (standard) | Higher; billed as tokens + image output |
| Consistency across calls | Moderate; no native "use this style" parameter | Better with explicit reference image in prompt |
| Availability | GA, stable | GA as of 2025 |

**Recommendation: Start with DALL-E 3, add GPT-4o for baseline-driven generation.**

Rationale:

- **Initial generation (5 options from text description):** Use DALL-E 3. The `n=4` parameter (DALL-E 3 supports up to 1 image per call, so you need 5 sequential or parallel calls) gives you the 5-option batch. It is cheaper per image and the endpoint is straightforward.
- **Animation frame generation (from locked baseline):** Use GPT-4o vision. Send the baseline pixel art + the animation instruction ("same character, walking pose, frame 2"). GPT-4o's multimodal understanding of the reference image will better preserve character identity across frames. This directly addresses the "no drift" requirement.
- **Note on DALL-E 3 and n parameter:** DALL-E 3 via the `images.generate` endpoint only supports `n=1`. Generating 5 options requires 5 API calls. Run them concurrently with `asyncio` / `ThreadPoolExecutor` to keep latency acceptable.

### API Key Storage

**Use python-dotenv with a local .env file. Do not use the system keyring as a first choice.**

Rationale for this project:

A `.env` file in the project's data directory (e.g., `~/.sprite_maker/.env`) is:
- Simple to explain to a non-technical hobbyist user
- Not committed to source control (`.gitignore` the file)
- Readable by python-dotenv with one call: `load_dotenv()`
- Cross-platform (Windows, macOS, Linux)

```python
# On first run, prompt user to enter API key in UI, then write:
import os
from pathlib import Path
from dotenv import load_dotenv, set_key

CONFIG_DIR = Path.home() / ".sprite_maker"
ENV_FILE = CONFIG_DIR / ".env"

def save_api_key(key: str):
    CONFIG_DIR.mkdir(exist_ok=True)
    set_key(str(ENV_FILE), "OPENAI_API_KEY", key)

def load_api_key() -> str | None:
    load_dotenv(ENV_FILE)
    return os.getenv("OPENAI_API_KEY")
```

**Do not store the API key in:**
- The application's source directory (risk of accidental commit)
- Windows Registry (overkill, complicates debugging)
- A plain text config.json with no path protection (functionally equivalent to .env but not standard)

**Optional upgrade:** Use the `keyring` library to store in Windows Credential Manager. This encrypts the key at rest with the user's Windows login. Worth adding later if users ask for it, but adds complexity for initial version.

### OpenAI Python SDK Usage (1.x pattern)

```python
from openai import OpenAI
import base64, httpx

client = OpenAI(api_key=load_api_key())

# DALL-E 3 single image generation
response = client.images.generate(
    model="dall-e-3",
    prompt="pixel art character, 2D game sprite, ...",
    size="1024x1024",
    quality="standard",  # or "hd" for $0.08
    n=1,
    response_format="url",  # or "b64_json" to skip download step
)
image_url = response.data[0].url

# GPT-4o vision for animation frames (reference-image-guided)
# Encode baseline image as base64
with open("baseline.png", "rb") as f:
    b64 = base64.b64encode(f.read()).decode()

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{
        "role": "user",
        "content": [
            {"type": "text", "text": "Generate a walking pose frame 2 for this character..."},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
        ]
    }],
    # Note: GPT-4o vision returns text by default — for image output
    # use the newer "gpt-4o-image" variant or the responses API with image output
    # Verify current model name at https://platform.openai.com/docs/models
)
```

**Important caveat (LOW confidence):** OpenAI's GPT-4o image output API was in active development through 2025. The exact model name (`gpt-4o`, `gpt-4o-2024-11-20`, or a specific image-output variant) and the exact request format for image generation output (vs vision/text) should be verified against the current OpenAI docs before implementation. The pattern above is directionally correct but specific parameter names may have changed.

---

## Sprite Sheet Assembly

### Layout Convention (Godot-Compatible)

Godot's `SpriteFrames` resource and `AnimatedSprite2D` node consume sprite sheets as a grid where each row is one animation and each column is one frame. The standard layout:

```
Row 0: idle    [frame0] [frame1] [frame2] [frame3]
Row 1: walk    [frame0] [frame1] [frame2] [frame3]
Row 2: attack  [frame0] [frame1] [frame2] [frame3]
```

All frames must be the same pixel art grid size (e.g., 32x32).

### Pillow Assembly Code

```python
from PIL import Image

def assemble_sprite_sheet(
    animations: dict[str, list[Image.Image]],  # {"idle": [img, img, ...], "walk": [...]}
    frame_size: int,  # e.g., 32
    output_path: str,
) -> Image.Image:
    animation_names = list(animations.keys())
    rows = len(animation_names)
    cols = max(len(frames) for frames in animations.values())

    sheet_w = cols * frame_size
    sheet_h = rows * frame_size

    sheet = Image.new("RGBA", (sheet_w, sheet_h), (0, 0, 0, 0))  # transparent background

    for row_idx, anim_name in enumerate(animation_names):
        for col_idx, frame in enumerate(animations[anim_name]):
            x = col_idx * frame_size
            y = row_idx * frame_size
            # Ensure frame is exactly frame_size x frame_size
            frame_resized = frame.resize((frame_size, frame_size), Image.Resampling.NEAREST)
            sheet.paste(frame_resized, (x, y))

    sheet.save(output_path, format="PNG", optimize=False)
    # optimize=False preserves pixel-exact colors; PNG compression still applies
    return sheet
```

**Key details:**
- Use `RGBA` mode with a transparent background — sprites often have transparent pixels around the character. Godot reads PNG alpha channels natively.
- `optimize=False` avoids any lossy PNG optimization that could alter palette-mapped colors (PNG itself is lossless, but optimizer can reorder palette entries in indexed PNGs in ways that confuse downstream tools).
- Save metadata alongside the sheet: a JSON file with animation names, frame counts, and frame_size so Godot import settings can be pre-configured or the tool can re-open the project later.

### Metadata File (recommended companion to the PNG)

```json
{
  "sprite_sheet": "character_spritesheet.png",
  "frame_size": 32,
  "animations": {
    "idle":   { "row": 0, "frames": 4 },
    "walk":   { "row": 1, "frames": 4 },
    "attack": { "row": 2, "frames": 6 }
  },
  "palette_size": 16,
  "generated": "2026-05-31"
}
```

---

## What NOT to Use

| Tool | Why Not |
|------|---------|
| **Streamlit / Gradio** | Both run a local web server and open a browser tab. The frame-by-frame approval workflow (approve this frame before generating the next) is badly served by Streamlit's stateless/rerun model. State management becomes complex and unnatural. CustomTkinter gives a persistent stateful UI with zero server overhead. |
| **PyQt6 / PySide6** | Technically excellent, but the GPL/LGPL licensing is a concern if the project is ever distributed, and the setup complexity (Qt designer, signals/slots, moc) is disproportionate for this scope. Switch to it if the project grows to require a complex multi-window layout. |
| **opencv-python for pixel art conversion** | ~100MB install, adds a C++ dependency, the pixel art pipeline is 10 lines of Pillow. No benefit justifies the overhead. |
| **Stable Diffusion / local AI** | Already excluded in PROJECT.md. Correct call — GPU requirement, model download, setup friction all contradict the "no-GPU hobbyist" target user. |
| **SQLite for project storage** | Overkill for this data shape. Project state is a small JSON file (baseline image path, palette, animation list, frame paths). Use JSON + filesystem directories. Add SQLite only if you need search/query across many projects. |
| **DALL-E 2** | Superseded by DALL-E 3. Lower quality, smaller context window for prompts, no HD option. Do not use. |
| **`Image.Resampling.LANCZOS` for downscaling** | This is the most common pixel art mistake. LANCZOS produces high-quality smooth downscales — exactly what destroys pixel art crispness. Always use NEAREST for pixel art. |
| **`dither=Image.Dither.FLOYDSTEINBERG`** (Pillow default) | Floyd-Steinberg dithering scatters error pixels to approximate missing colors. Produces noisy, non-pixel-art output. Always pass `dither=Image.Dither.NONE`. |

---

## Confidence

| Recommendation | Confidence | Notes |
|---------------|------------|-------|
| CustomTkinter for UI | HIGH | Stable library, well-documented, Windows-native. Not a cutting-edge choice — established as of 2024-2025. |
| Pillow for pixel art pipeline | HIGH | Core Pillow APIs (resize, quantize, paste) have been stable for years. The NEAREST + NONE-dither pattern is well-established. |
| `Image.Resampling.NEAREST` + `dither=NONE` | HIGH | This is the canonical correct approach for pixel art conversion; no ambiguity. |
| DALL-E 3 for initial generation | HIGH | DALL-E 3 GA, stable API, pricing matches PROJECT.md estimates ($0.04/image). |
| GPT-4o for baseline-driven frame gen | MEDIUM | GPT-4o vision is GA. The image *output* (not just vision input) API was evolving through 2025; exact endpoint/model name needs verification against current OpenAI docs before implementation. |
| python-dotenv for API key storage | HIGH | De-facto standard pattern, stable, simple. |
| Sprite sheet Pillow assembly | HIGH | Standard `Image.new` + `paste` pattern; nothing exotic. |
| Palette lock via `quantize(palette=...)` | MEDIUM | The API exists and works in Pillow 9.x+; behavior with RGBA sources needs testing — may require convert to "P" mode first. Verify in a spike before building the full pipeline around it. |
| uv for dependency management | MEDIUM | uv is the emerging standard for fast Python installs (2024+) but pip+venv works fine and is more familiar. Either is valid. |

---

## Key Risks to Verify in Phase 1

1. **Pillow `quantize(palette=...)` with RGBA images**: Test that palette-locking works correctly when source images have transparency. The quantize method may require converting to RGB first, then re-applying the alpha channel separately.
2. **DALL-E 3 `n=1` limit**: Confirm the 5-option batch requires 5 sequential or concurrent API calls. Use `concurrent.futures.ThreadPoolExecutor` to parallelize them.
3. **GPT-4o image output API**: Verify current model name and whether image *generation* output (not just vision *input*) is available via the standard `chat.completions` endpoint or requires a separate `responses` API. Check OpenAI docs at implementation time.
4. **CustomTkinter HiDPI on Windows 11**: Test on 125%/150% DPI scaling. `CTkImage` is designed to handle this but verify the pixel art preview (upscaled NEAREST) renders crisp and not blurry at non-100% DPI.
