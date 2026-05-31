---
phase: 01-baseline-generation
plan: 02
type: execute
wave: 1
depends_on: []
files_modified:
  - src/pixel_converter.py
  - tests/test_pixel_converter.py
autonomous: true
requirements:
  - PIX-01
  - PIX-02
  - PIX-04
must_haves:
  truths:
    - "A 1024x1024 RGBA image downscaled to 64x64 has hard pixel edges with no anti-aliasing"
    - "The two-step downscale (Lanczos to 4x target, then NEAREST to final) is used for all sizes"
    - "An alpha-threshold pass clears sub-128 alpha pixels to fully transparent before downscaling"
    - "Palette extraction returns a list of RGB tuples with no duplicates"
    - "Palette-quantized images use exact palette colors when color-picked (no drift)"
    - "High-res master bytes are returned separately so PIX-04 can save them without re-downloading"
  artifacts:
    - path: "src/pixel_converter.py"
      provides: "PixelConverter.convert(), PaletteExtractor.extract()"
      exports: ["PixelConverter", "PaletteExtractor"]
    - path: "tests/test_pixel_converter.py"
      provides: "Unit tests for NEAREST downscale, alpha threshold, palette extraction"
  key_links:
    - from: "PixelConverter.convert"
      to: "Image.resize with Image.Resampling.NEAREST"
      via: "two-step: Lanczos to 4x then NEAREST to target"
      pattern: "Resampling\\.NEAREST"
    - from: "PaletteExtractor.extract"
      to: "LAB color space"
      via: "convert to LAB before color distance computation"
      pattern: "LAB|oklab|colorsys"
---

<objective>
Build and validate the pixel art conversion pipeline: alpha-threshold, two-step downscale,
palette extraction, and palette quantization. This is pure Pillow — no network, no API key.

Purpose: The pixel art pipeline is the core differentiator. It must be validated in isolation
before UI or API work layers on top. A broken palette lock discovered post-launch is a crisis.

Output: src/pixel_converter.py with PixelConverter and PaletteExtractor; test suite that
verifies NEAREST resampling, dither=NONE, alpha threshold, and LAB-space palette matching.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/phases/01-baseline-generation/01-CONTEXT.md
@CLAUDE.md

<interfaces>
<!-- Contracts this plan exports. Wave 2+ plans import these. -->

src/pixel_converter.py exports:

  GRID_SIZES: list[str] = ["32x32", "64x64", "128x128"]
  DEFAULT_GRID: str = "64x64"

  class PixelConverter:
    def convert(
        self,
        image_bytes: bytes,
        grid_size: str = "64x64",
        alpha_threshold: int = 128
    ) -> tuple[Image.Image, Image.Image]:
      # Returns (pixel_art_image, master_image)
      # pixel_art_image: RGBA PIL Image at target resolution with hard pixel edges
      # master_image: RGBA PIL Image at 1024x1024 (original resolution, for PIX-04 storage)
      # grid_size format: "WxH" e.g. "64x64"
      # Raises ValueError if grid_size is not in GRID_SIZES

  class PaletteExtractor:
    def extract(self, image: Image.Image, max_colors: int = 32) -> list[tuple[int, int, int]]:
      # Returns list of (R, G, B) tuples, no duplicates, sorted by luminance
      # Uses image.quantize(colors=max_colors, dither=Image.Dither.NONE) then getpalette()

    def apply_palette(
        self,
        image: Image.Image,
        palette_colors: list[tuple[int, int, int]]
    ) -> Image.Image:
      # Applies locked palette to image using LAB-space nearest-color matching
      # Returns new RGBA Image with pixels replaced by nearest palette entry
      # Uses manual LAB distance (no scikit-image; no colormath dependency)
</interfaces>
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: PixelConverter — alpha threshold and two-step downscale</name>
  <files>
    src/pixel_converter.py,
    tests/__init__.py,
    tests/test_pixel_converter.py
  </files>
  <read_first>
    CLAUDE.md (pixel art pipeline section: NEAREST resampling, dither=NONE, two-step downscale,
    alpha-threshold pass, what NOT to use — LANCZOS for final step, Floyd-Steinberg dither)
    .planning/research/SUMMARY.md (P2: LAB color space requirement, P4: alpha-threshold and
    two-step downscale rationale)
  </read_first>
  <behavior>
    - Test 1: convert() with a 1024x1024 RGBA synthetic image at grid_size="64x64" returns
      a (pixel_art, master) tuple where pixel_art.size == (64, 64) and master.size == (1024, 1024)
    - Test 2: pixel_art.mode == "RGBA"
    - Test 3: A pixel with alpha=50 (below threshold 128) in the input becomes alpha=0 in the output
    - Test 4: A pixel with alpha=200 (above threshold 128) in the input retains non-zero alpha
    - Test 5: convert() with invalid grid_size="16x16" raises ValueError
    - Test 6: Two-step downscale is used — an intermediate Image.resize call at 4x the target
      size (256x256 for a 64x64 output) occurs before the final NEAREST resize
    - Test 7: Final downscale uses Image.Resampling.NEAREST (not LANCZOS, not BILINEAR)
  </behavior>
  <action>
    Create tests/__init__.py as empty file.

    Write failing tests in tests/test_pixel_converter.py first (RED phase). Each test
    should be independently runnable. Use PIL.Image to create synthetic test images (solid
    color RGBA images are sufficient).

    Then implement PixelConverter in src/pixel_converter.py (GREEN phase):
    - GRID_SIZES = ["32x32", "64x64", "128x128"]
    - DEFAULT_GRID = "64x64"
    - convert() parses grid_size string to (width, height) integers
    - Alpha-threshold pass: img.point(lambda a: 0 if a < alpha_threshold else a, 'L') on
      the alpha channel only — extract alpha via img.split()[3], threshold it, then
      recombine via Image.merge("RGBA", (r, g, b, new_alpha))
    - Two-step downscale: intermediate = img.resize((w*4, h*4), Image.Resampling.LANCZOS);
      final = intermediate.resize((w, h), Image.Resampling.NEAREST)
    - master_image is the original image after alpha-threshold but before any downscale
    - Do NOT use Image.Resampling.LANCZOS for the final step
    - Do NOT use Image.Dither.FLOYDSTEINBERG anywhere
    - Do NOT import numpy, opencv, or wand
  </action>
  <verify>
    <automated>cd "C:\Users\yosef wolf\Desktop\sprite_maker" && python -m pytest tests/test_pixel_converter.py -x -v</automated>
  </verify>
  <acceptance_criteria>
    - All 7 behavior tests pass
    - src/pixel_converter.py contains "Resampling.NEAREST" (not LANCZOS as final step)
    - src/pixel_converter.py does NOT contain "FLOYDSTEINBERG" or "LANCZOS" as the final resize call
    - src/pixel_converter.py does NOT import numpy, cv2, or wand
    - convert("64x64") output pixel_art.size == (64, 64)
    - convert("128x128") output pixel_art.size == (128, 128)
  </acceptance_criteria>
  <done>All pytest tests pass; pixel art output has verifiably hard pixel edges.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: PaletteExtractor — LAB-space color matching</name>
  <files>
    src/pixel_converter.py,
    tests/test_pixel_converter.py
  </files>
  <read_first>
    .planning/research/SUMMARY.md (P2: LAB color space pitfall; Open Questions: LAB color
    matching approach — manual 15-line implementation preferred over scikit-image or colormath)
    CLAUDE.md (palette extraction and storage section)
  </read_first>
  <behavior>
    - Test 8: extract() on a solid red RGBA image returns a palette list containing at
      least one tuple close to (255, 0, 0)
    - Test 9: extract() returns a list of tuples, each tuple has length 3, all values are
      integers in range [0, 255]
    - Test 10: extract() returns no duplicate tuples
    - Test 11: apply_palette() on an image containing only pixels from the given palette
      returns an image where all pixels are in the palette (exact color match)
    - Test 12: apply_palette() output is RGBA mode
    - Test 13: LAB distance function is used — applying a palette of [(255,0,0), (0,0,255)]
      to an image with a pixel at (200, 50, 50) maps it to (255, 0, 0) not (0, 0,255)
      (closer in LAB space to red than blue)
  </behavior>
  <action>
    Add PaletteExtractor class to src/pixel_converter.py (no new files).

    extract() implementation:
    - Convert image to "P" mode via quantize(colors=max_colors, dither=Image.Dither.NONE)
    - Call getpalette() which returns a flat list [R0, G0, B0, R1, G1, B1, ...]
    - Reshape into list of (R, G, B) tuples, strip trailing (0,0,0) entries beyond actual
      color count, deduplicate, sort by luminance (0.299*R + 0.587*G + 0.114*B)

    apply_palette() implementation using manual LAB conversion (no external dependencies):
    - sRGB to linear RGB: c_linear = (c/255)**2.2 for each channel
    - Linear RGB to XYZ (D65 illuminant — standard 3x3 matrix multiply)
    - XYZ to LAB: L = 116*f(Y/Yn)-16, a = 500*(f(X/Xn)-f(Y/Yn)), b = 200*(f(Y/Yn)-f(Z/Zn))
      where f(t) = t**(1/3) if t > 0.008856 else 7.787*t + 16/116; Xn=0.9505, Yn=1.000, Zn=1.089
    - For each pixel, compute CIE76 distance to each palette color in LAB space, pick nearest
    - Return new RGBA image with pixel values replaced by nearest palette entry
    - For efficiency: precompute LAB values of all palette colors before pixel iteration;
      use Image.getdata() to iterate pixels in bulk; use Image.putdata() to write results
    - Do NOT import scikit-image, colormath, or numpy
  </action>
  <verify>
    <automated>cd "C:\Users\yosef wolf\Desktop\sprite_maker" && python -m pytest tests/test_pixel_converter.py -x -v -k "palette or extract or apply"</automated>
  </verify>
  <acceptance_criteria>
    - All 6 new behavior tests (8-13) pass alongside the existing 7
    - src/pixel_converter.py does NOT import scikit-image, colormath, or numpy
    - apply_palette uses CIE76 LAB distance (confirmed by presence of XYZ matrix values or
      "LAB" variable names in the implementation)
    - apply_palette returns an RGBA Image where every pixel matches an exact palette entry
      (verified by Test 11)
    - Running "python -m pytest tests/" exits with code 0
  </acceptance_criteria>
  <done>All 13 tests pass; palette lock produces exact color matches in LAB space.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| image_bytes input → Pillow | Raw bytes from network or disk; Pillow's open() is the parser boundary |

## STRIDE Threat Register

| Threat ID | Category | Component | Disposition | Mitigation Plan |
|-----------|----------|-----------|-------------|-----------------|
| T-02-01 | Tampering | PixelConverter.convert image_bytes | mitigate | Wrap Image.open(BytesIO(image_bytes)) in try/except; raise ValueError("Invalid image data") on UnidentifiedImageError |
| T-02-02 | Denial of Service | Very large image input | accept | This is a local tool; images come from DALL-E (always 1024x1024); no untrusted resize targets |
| T-02-SC | Tampering | No new pip installs in this plan | accept | No new packages added; all Pillow APIs are stdlib-equivalent for this tool |
</threat_model>

<verification>
Full test suite:
  python -m pytest tests/test_pixel_converter.py -v

Spot-check palette lock with a real image (run after plan is complete):
  python -c "
from src.pixel_converter import PixelConverter, PaletteExtractor
from PIL import Image
import io, pathlib
# Create a 32x32 solid blue test image
img = Image.new('RGBA', (1024, 1024), (30, 100, 200, 255))
buf = io.BytesIO(); img.save(buf, 'PNG'); buf.seek(0)
pc = PixelConverter()
pixel_art, master = pc.convert(buf.read(), '32x32')
pe = PaletteExtractor()
palette = pe.extract(pixel_art)
locked = pe.apply_palette(pixel_art, palette)
pixels = list(locked.getdata())
unique_colors = set((p[0], p[1], p[2]) for p in pixels)
assert unique_colors.issubset(set(palette)), 'Palette leak!'
print('PASS — palette lock holds')
"
</verification>

<success_criteria>
- python -m pytest tests/test_pixel_converter.py exits with code 0 (13 tests, all passing)
- No numpy, scikit-image, colormath imports in src/pixel_converter.py
- Palette lock spot-check passes: all pixels in apply_palette output are exact palette entries
- Both classes are importable: from src.pixel_converter import PixelConverter, PaletteExtractor
</success_criteria>

<output>
Create .planning/phases/01-baseline-generation/01-02-SUMMARY.md when done.
</output>
