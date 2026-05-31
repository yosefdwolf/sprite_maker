<!-- GSD:project-start source:PROJECT.md -->
## Project

**Sprite Maker**

A local Python desktop tool that helps Godot game developers generate consistent 2D pixel art sprites without artistic skill. Users start from a text description or a reference image, iterate through AI-generated options until they lock in a baseline, then generate named animations frame-by-frame — with approval at each frame — before exporting everything as a Godot-ready sprite sheet PNG.

**Core Value:** A locked baseline image drives every animation frame: same palette, same style, same character — no drift between frames.

### Constraints

- **Tech stack**: Python — good image libraries (Pillow), easy OpenAI integration, no GPU required
- **AI backend**: OpenAI API only (DALL-E 3 + GPT-4o vision) — user must supply their own API key
- **Platform**: Runs locally on Windows (user's primary OS for Godot development)
- **Budget**: Pay-per-use OpenAI API; no subscription, no free tier — user loads credits manually ($5 minimum)
<!-- GSD:project-end -->

<!-- GSD:stack-start source:research/STACK.md -->
## Technology Stack

## Recommended Stack
| Layer | Library | Version | Rationale |
|-------|---------|---------|-----------|
| UI | CustomTkinter | 5.x | Modern-looking tkinter wrapper, zero extra dependencies, Windows-native, easiest image display via CTkImage |
| Image processing | Pillow (PIL Fork) | 10.x | Industry standard; Image.NEAREST resize, quantize(), paste() — everything needed is built in |
| OpenAI integration | openai | 1.x (>= 1.30) | Official Python SDK; supports DALL-E 3 images endpoint and GPT-4o vision in one package |
| API key storage | python-dotenv | 1.x | De-facto standard for local .env key management; keeps secrets out of code |
| HTTP/image download | requests | 2.x | Download generated image URLs returned by OpenAI API before saving to disk |
| Packaging/deps | uv or pip + venv | latest | uv is significantly faster for dependency resolution on Windows; either works |
| Library | Purpose | When |
|---------|---------|------|
| numpy | Fast pixel array manipulation for palette operations | If Pillow quantize() proves too slow for large sheets |
| Pillow-SIMD | Drop-in Pillow replacement with SIMD acceleration | Only if resize performance becomes a bottleneck |
## UI Framework Decision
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
## Pixel Art Pipeline
### The Core Problem
### Recommended Pillow Pipeline (exact approach)
### Preview Upscaling (display only)
### Palette Extraction and Storage
### Are There Better Alternatives to Raw Pillow?
- **pixelate (various PyPI packages named this)**: Thin wrappers around Pillow that do essentially the same resize-and-quantize. They add a dependency for no gain since we need fine control over palette-locking.
- **opencv-python**: More powerful image processing, but the equivalent nearest-neighbor downscale (`cv2.resize(..., interpolation=cv2.INTER_NEAREST)`) and palette quantization (`cv2.kmeans`) would require more code for no benefit. OpenCV is a large install (~100MB) vs Pillow (~3MB). Reject.
- **wand (ImageMagick binding)**: Would work, but requires a separate ImageMagick installation on Windows — extra friction for users. Reject.
- **numpy direct**: You can do the pixel art conversion purely with numpy array slicing (block-average / NEAREST equivalent), but it duplicates functionality Pillow handles correctly. Only worth it if profiling reveals a bottleneck.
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
- **Initial generation (5 options from text description):** Use DALL-E 3. The `n=4` parameter (DALL-E 3 supports up to 1 image per call, so you need 5 sequential or parallel calls) gives you the 5-option batch. It is cheaper per image and the endpoint is straightforward.
- **Animation frame generation (from locked baseline):** Use GPT-4o vision. Send the baseline pixel art + the animation instruction ("same character, walking pose, frame 2"). GPT-4o's multimodal understanding of the reference image will better preserve character identity across frames. This directly addresses the "no drift" requirement.
- **Note on DALL-E 3 and n parameter:** DALL-E 3 via the `images.generate` endpoint only supports `n=1`. Generating 5 options requires 5 API calls. Run them concurrently with `asyncio` / `ThreadPoolExecutor` to keep latency acceptable.
### API Key Storage
- Simple to explain to a non-technical hobbyist user
- Not committed to source control (`.gitignore` the file)
- Readable by python-dotenv with one call: `load_dotenv()`
- Cross-platform (Windows, macOS, Linux)
# On first run, prompt user to enter API key in UI, then write:
- The application's source directory (risk of accidental commit)
- Windows Registry (overkill, complicates debugging)
- A plain text config.json with no path protection (functionally equivalent to .env but not standard)
### OpenAI Python SDK Usage (1.x pattern)
# DALL-E 3 single image generation
# GPT-4o vision for animation frames (reference-image-guided)
# Encode baseline image as base64
## Sprite Sheet Assembly
### Layout Convention (Godot-Compatible)
### Pillow Assembly Code
- Use `RGBA` mode with a transparent background — sprites often have transparent pixels around the character. Godot reads PNG alpha channels natively.
- `optimize=False` avoids any lossy PNG optimization that could alter palette-mapped colors (PNG itself is lossless, but optimizer can reorder palette entries in indexed PNGs in ways that confuse downstream tools).
- Save metadata alongside the sheet: a JSON file with animation names, frame counts, and frame_size so Godot import settings can be pre-configured or the tool can re-open the project later.
### Metadata File (recommended companion to the PNG)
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
## Key Risks to Verify in Phase 1
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->
## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, or `.codex/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
