# Domain Pitfalls

**Domain:** Pixel art sprite generator (DALL-E 3 + Pillow + Python desktop + Godot export)
**Researched:** 2026-05-31
**Confidence:** MEDIUM — network research tools unavailable; findings drawn from training knowledge
(OpenAI API docs August 2025, Pillow 10.x, Godot 4.x, Python 3.11+). Flag for live verification
before implementation.

---

## Critical Pitfalls

Mistakes that cause rewrites or major user-facing failures.

---

### Pitfall 1: Blocking API calls freeze the UI (no progress feedback)

**What goes wrong:** DALL-E 3 generation takes 10-30 seconds per image. If the API call runs
on the main thread (the default in a naive Tkinter implementation), the entire window freezes
— the title bar stops responding, buttons do nothing, and the window turns white on Windows.
Users assume the app has crashed and force-quit it, wasting the API call and the cost.

**Why it happens:** Tkinter's event loop is single-threaded. Any blocking call on the main
thread starves the event loop. The openai Python library's synchronous client (`OpenAI()`)
blocks until the response arrives.

**Consequences:** Terrible UX on the most frequent action in the app. If users force-quit
mid-generation, the cost is still charged (the API call was already submitted). Repeat
occurrences destroy trust in the tool.

**Prevention:**
- Run all API calls in a background thread (`threading.Thread`) or use `asyncio` + an async
  Tkinter bridge.
- Show a spinner or animated progress bar on the main thread while the background thread works.
- Use a thread-safe queue to pass results back to the main thread (Tkinter is not thread-safe;
  never call `widget.configure()` from a background thread directly).
- The pattern: `thread.start()` → update UI with spinner → background thread posts result to
  `queue.Queue` → main thread polls queue via `root.after(100, check_queue)`.

**Detection (warning sign):** During development, generate 5 images and try clicking any
button during the wait. If the window freezes, the threading model is wrong.

**Phase:** Core pipeline (Phase 1 / baseline generation). Fix before any other UI work — this
is the foundation.

---

### Pitfall 2: Palette quantization destroys color identity between frames

**What goes wrong:** When the baseline palette is locked and applied to subsequent animation
frames via `Image.quantize(palette=baseline_img)`, Pillow does nearest-color matching in raw
RGB space. RGB distance is not perceptually uniform — a color that looks "close" in RGB can
look very different to the human eye. Result: the sword that was bright yellow in the baseline
comes out muddy orange in frame 3 because a different palette slot won the nearest-RGB race.

**Why it happens:** Pillow's forced-palette quantization uses Euclidean distance in RGB
(R, G, B) space. The perceptual distance between colors (how different they look) is better
captured by LAB or HSL space. A pure yellow (255, 255, 0) and a warm white (255, 240, 180)
are 82 units apart in RGB but look very similar; a yellow (255, 255, 0) and a green-yellow
(200, 255, 0) are 55 units apart in RGB but look distinct.

**Consequences:** Frames in the same animation have visually inconsistent colors despite using
the "same palette." The entire palette-locking feature — the core value proposition — appears
broken to the user.

**Prevention:**
- Convert to LAB color space before nearest-palette matching (use `colormath` or `scikit-image`
  for the distance calculation, then map back to the palette index).
- Alternatively: after forced quantization, do a post-pass that checks each color in the
  output against the baseline frame; if a color appears in the baseline that is visually close
  but was assigned differently, override.
- At minimum: use `dither=Image.Dither.NONE` when applying the locked palette (dithering
  introduces noise that breaks the clean pixel art look and makes consistency worse, not better).

**Detection:** Generate baseline + 3 animation frames. Open all four in an image editor and
use the color picker on what should be the "same" color across frames. If the RGB values
differ, quantization drift is occurring.

**Phase:** Pixel art conversion pipeline (Phase 1 / pipeline). Must be verified before the
consistency story can be validated.

---

### Pitfall 3: DALL-E 3 prompt rewriting silently breaks style

**What goes wrong:** DALL-E 3 has a built-in safety layer that rewrites the user's prompt
before generation. The revised prompt is returned in the API response as `data[0].revised_prompt`
but if the app discards it, the user has no idea why their "skeleton archer enemy" became
"an archer character in an elaborate costume." This rewriting is especially aggressive for:
- Characters with weapons (swords, bows, guns)
- Undead or horror themes (skeletons, zombies, ghosts with scary faces)
- Characters with very dark or shadowy color schemes
- Any prompt that mentions "dead," "kill," "attack," "blood," or similar combat language

The generation still succeeds (no error), so the app has no way to detect that the style
drifted due to prompt rewriting versus user expectation mismatch.

**Why it happens:** OpenAI's content policy applies to image generation. The safety system
rewrites prompts to remove policy-violating elements. For game character sprites, this fires
on combat-adjacent descriptions that are entirely normal in the game dev context.

**Consequences:** Users don't understand why results look wrong. They iterate more (spending
more money) trying to get results that the safety system will always rewrite away from.

**Prevention:**
- Always log and display `revised_prompt` to the user. Show it as "Actual prompt used:" in
  the generation panel so users can see when rewriting occurred.
- Provide prompt guidance in the UI: "Use 'warrior' not 'soldier with gun'; use 'enemy sprite'
  not 'monster that kills players'; use 'undead' not 'zombie.'"
- For game-safe phrasing, frame characters as "video game sprite," "fantasy game character,"
  "2D game asset" — this context shifts the safety system's interpretation.
- Do not attempt to circumvent the policy; work within it by adjusting vocabulary.

**Detection (warning sign):** If `response.data[0].revised_prompt != original_prompt`,
rewriting occurred. Log this at DEBUG level at minimum. A high rate of revisions (>30% of
generations) signals the prompt template needs adjustment.

**Phase:** Baseline generation (Phase 1). Prompt template design must account for this before
any user-facing iteration.

---

### Pitfall 4: Nearest-neighbor downscaling produces "dirty edge" artifacts

**What goes wrong:** DALL-E 3 always produces anti-aliased images — edges are smooth gradients,
not hard pixel boundaries. When this image is downscaled 32x-64x using nearest-neighbor
resampling, those gradient edges collapse into a row of noisy intermediate-color pixels that
don't belong to either the character or the background. At 16x16 output, this can consume
1-2 pixels of the sprite's outline with garbage colors that don't match the palette.

**Why it happens:** Nearest-neighbor resampling picks the value of the single nearest source
pixel for each destination pixel. On an anti-aliased edge, the chosen pixel may be a 50%
blend color — it gets assigned to the palette as a distinct color (wasting a palette slot) or
gets matched to the nearest palette color (creating a "halo" artifact around the character).

**Consequences:** Sprites look dirty or have a fringe around them. At small sizes (16x16),
the sprite is often unrecognizable. Palette slots are wasted on fringe colors.

**Prevention:**
- Before downscaling, apply a mild threshold pass: pixels with alpha below a cutoff (~128)
  get set to fully transparent; pixels above get set to fully opaque. This collapses the
  anti-aliased edge before resampling.
- Use a two-step downscale for large ratios: Lanczos to an intermediate size (~4x the target),
  then nearest-neighbor to the final size. This preserves more structure than a direct 64x jump.
- Generate at a high-res size (1024x1024) and ensure the subject fills the frame — a character
  that occupies 200x200px of a 1024px image gives worse results than one that fills 800x800px.
- Prompt for "centered character, white or transparent background, full body visible" to
  maximize subject coverage.

**Detection:** After conversion, zoom in 800% on the sprite edges in any image editor. If you
see colors that are not in your palette adjacent to the character outline, dirty edges are
present.

**Phase:** Pixel art conversion pipeline (Phase 1). Test with multiple downscale ratios before
committing to the approach.

---

### Pitfall 5: Sprite sheet layout breaks Godot's SpriteFrames importer

**What goes wrong:** Godot's AnimatedSprite2D requires a sprite sheet where every frame is
exactly the same size, and the sheet is a regular grid (no gaps, no partial rows, consistent
margins). Common mistakes:

1. **Off-by-one frame size**: If frame size is computed as `sheet_width // num_cols` and the
   sheet_width is not exactly divisible, frames are 1px too narrow or wide. Godot's importer
   will silently crop or skip pixels, making animations jitter.
2. **Non-transparent background on the sheet**: If frames are composited onto white instead of
   transparent (RGBA with A=0), the sprite will have a white box around it in-engine. Godot
   composites sprites over the game background — opaque white destroys that.
3. **Wrong file format**: Godot imports PNG correctly for sprites. JPEG introduces compression
   artifacts and has no alpha channel. WebP support varies by Godot version. Always export PNG.
4. **Partial final row**: If 7 frames are packed into a 4-column grid, the last row has 3 frames
   and 1 empty slot. Godot's grid importer counts (rows × cols) total frames, not actual frames,
   so it will try to use the empty slot as frame 8 — resulting in a blank frame in the animation.
5. **Sheet exceeds 16384px**: Godot's maximum texture size on most hardware is 16384x16384.
   Sprite sheets exceeding this in either dimension will fail to import or render incorrectly.

**Prevention:**
- Compute sheet dimensions in code: `sheet_width = frame_w * num_cols`, with `num_cols` chosen
  so that `num_cols * frame_w <= 16384`. Never use approximate divisions.
- Always export with `mode='RGBA'` and paste frames onto a transparent canvas
  (`Image.new('RGBA', (sheet_w, sheet_h), (0, 0, 0, 0))`).
- Pad the sheet to a full grid: if 7 frames and 4 columns, create an 8-frame sheet (2 rows × 4
  cols) and leave the last slot as transparent.
- Write the frame count, frame size, and column count to a sidecar `.json` or `.txt` file so
  Godot import settings can be set correctly without guessing.
- Always export as `.png` with `optimize=False` (Pillow's PNG optimizer can be slow and is
  not needed for game assets).

**Detection:** Import the exported PNG into a fresh Godot project using AnimatedSprite2D →
SpriteFrames → add frames from sprite sheet. If any frames are mis-aligned, the layout is wrong.
Do this test with every change to the export logic.

**Phase:** Export pipeline (Phase 2 / export). Must be validated against a real Godot project
before release.

---

## Moderate Pitfalls

---

### Pitfall 6: DALL-E 3 rate limits block batch generation

**What goes wrong:** DALL-E 3 standard quality has a rate limit of 5 images per minute (IPM)
on Tier 1 accounts (accounts with < $50 total spend). The tool generates 5 options per roll,
which is exactly the per-minute quota. If a user clicks "5 more like this" back-to-back, the
second batch hits the 429 rate-limit error immediately.

**Why it happens:** The openai Python client raises `openai.RateLimitError` on 429. The error
contains a `Retry-After` header indicating when to retry. Unhandled, this propagates as an
exception and shows either a crash or an unhelpful error.

**Prevention:**
- Catch `openai.RateLimitError` explicitly and display: "OpenAI rate limit reached. Waiting
  60 seconds before retrying..." with a countdown timer.
- Implement exponential backoff: first retry after 60s, second after 120s.
- For the initial Tier 1 scenario, generate 5 images sequentially with individual API calls
  (1 call → await → 1 call → await) rather than 5 concurrent calls. Sequential is slightly
  slower but stays under rate limits and gives incremental results (show each image as it
  arrives rather than showing all 5 at once after 30 seconds).
- Inform users in the settings/about screen that rate limits increase as their OpenAI account
  spends more (Tier 2 unlocks at $50 spend → higher IPM limits).

**Detection (warning sign):** During development, generate 5 options twice in quick succession.
If the second batch raises `RateLimitError`, the app needs rate-limit handling.

**Phase:** Baseline generation (Phase 1). Handle before any user testing.

---

### Pitfall 7: Tkinter PhotoImage garbage collection drops previews

**What goes wrong:** In Tkinter, if you set a `Label`'s image via `label.config(image=photo)`
but don't keep a Python reference to `photo` alive (e.g., it was a local variable in a
function that returned), the image disappears and the label shows blank. This is a known
Tkinter quirk — the Tk widget holds a reference at the Tk layer but Python's garbage collector
doesn't know about it and collects the Python `PhotoImage` object.

**Prevention:**
- Always store `PhotoImage` objects as instance variables on a persistent object (the window
  class), not as local variables: `self.preview_image = ImageTk.PhotoImage(pil_image)`.
- For a gallery of 5 generated images, keep a list: `self.gallery_photos = [...]`.
- When updating the gallery, reassign the list (don't just append to a temporary).

**Detection (warning sign):** An image preview that shows correctly sometimes but appears blank
after certain UI actions is almost always a garbage-collection issue.

**Phase:** UI layer (Phase 1). Simple fix but easy to miss during rapid prototyping.

---

### Pitfall 8: Frame-to-frame drift even with identical prompts

**What goes wrong:** DALL-E 3 is a non-deterministic model. Sending the same prompt twice
produces two different images. For animation frames, "walk cycle frame 2" and "walk cycle
frame 3" generated with nearly identical prompts will have:
- Different character proportions (head size, limb length vary ±5-15%)
- Different facing angles (a "3/4 view" character may face more or less left)
- Different lighting/shadow placement
- Different saturation and brightness in the high-res master (amplified after quantization)

This is not fixable at the prompt level alone. The two-stage pipeline mitigates the color
dimension (palette locking handles hue consistency) but cannot fix proportion drift, which
is visible even after pixel art conversion.

**Prevention:**
- Frame-by-frame approval (already in PROJECT.md requirements) is the correct mitigation —
  it prevents a bad frame from being built upon.
- Guide users to re-generate rejected frames rather than accepting a "close enough" one that
  will create continuity problems.
- For walk cycles and action animations, recommend keeping frame counts low (4-6 frames) until
  the user has validated the approach — 12-frame animations multiply the drift problem.
- Consider adding a visual diff overlay in the approval UI: show the current frame side-by-side
  with the baseline at the same scale so the user can see proportion changes before approving.

**Detection (warning sign):** Export a 4-frame walk cycle and view it as an animation in
Godot. Any "bobbing" of the head or "stretching" of limbs between frames that doesn't match
the intended motion is proportion drift.

**Phase:** Animation pipeline (Phase 2). Approval UI design must account for this.

---

### Pitfall 9: API cost spikes from unrestricted iteration

**What goes wrong:** A user who gets attached to iteration ("one more roll, this one will be
perfect") can easily spend $2-5 in a single session without realizing it. At $0.04/image and
5 images/roll:
- 10 rolls to find a baseline: $2.00
- 4 animations × 6 frames × 1 re-roll average per frame: $4.80
- Total session: ~$7 for one character

For a hobbyist who loaded $5 of OpenAI credits, this causes their API key to fail mid-session
with an opaque "insufficient quota" error.

**Prevention:**
- Show a running cost estimate in the UI, updated after every API call. Display as:
  "Session cost: ~$0.40 | Estimated remaining credit: ~$4.60"
- Require a confirmation dialog before generating: "This will generate 5 images (~$0.20).
  Proceed?" with a checkbox for "don't ask again this session."
- Expose the "use GPT-4o-mini vision instead of GPT-4o" option for style analysis calls —
  GPT-4o-mini vision is ~20x cheaper for the same comparison task.
- Store the high-res master prominently: "Re-convert with new settings (FREE) or Re-generate
  from AI ($0.20)?" to prevent accidental expensive regenerations.

**Detection (warning sign):** During dogfooding, track total API spend per user session. If a
single character session exceeds $5, the UX is not providing enough cost friction.

**Phase:** Baseline generation UI (Phase 1). Cost display should be present from the first
working prototype.

---

### Pitfall 10: Python packaging produces a broken or enormous Windows executable

**What goes wrong:** PyInstaller bundles Python + all dependencies into a single executable or
directory. With Pillow and the openai library, the bundle is 100-200MB. Issues:

1. **Missing DLLs**: Pillow's imaging codecs (JPEG, PNG, WebP) are loaded via C extensions.
   PyInstaller sometimes misses them, producing "decoder JPEG not available" errors at runtime
   that don't occur during development.
2. **Antivirus false positives**: PyInstaller-generated executables are frequently flagged by
   Windows Defender because the self-extracting archive pattern matches malware signatures.
   Users see a security warning and don't run the app.
3. **Slow startup**: The onefile mode must decompress to a temp directory on every launch,
   adding 5-15 seconds to startup on slower machines.
4. **OpenSSL issues**: The openai library requires TLS for API calls. PyInstaller bundles
   OpenSSL, but version mismatches with the system's WinSock layer can cause SSL handshake
   failures.

**Prevention:**
- For a hobbyist-targeted tool, prefer distributing as a Python script + `requirements.txt`
  with a `run.bat` launcher. This avoids the entire packaging problem: users install Python
  once (from python.org, which adds Python to PATH on Windows), then double-click `run.bat`.
- If packaging is required, use `--onedir` mode (not `--onefile`) and ship as a zip. Slower
  to distribute but faster to start and less likely to trigger antivirus.
- Test the packaged executable on a clean Windows VM (no Python installed) before any release.
- Add `--hidden-import PIL._imaging` and `--collect-all PIL` to the PyInstaller spec to catch
  missing Pillow codecs.

**Detection (warning sign):** Test on a machine that has never had Python installed. If any
import fails at runtime that worked in development, PyInstaller's hook missed a dependency.

**Phase:** Distribution (final phase). But the decision between script distribution vs.
packaging should be made in Phase 1 to avoid a late rewrite of build scripts.

---

## Minor Pitfalls

---

### Pitfall 11: 16x16 output is below DALL-E 3's practical floor

**What goes wrong:** A 16x16 sprite has 256 pixels total. After the two-stage pipeline,
there is simply not enough resolution to convey a recognizable character. DALL-E 3's smallest
generation size is 1024x1024 — a 64x downscale means every 64x64 block in the source collapses
to a single pixel. Any facial detail, finger, or accessory smaller than 64px in the source
disappears entirely.

**Prevention:**
- Set 32x32 as the minimum recommended grid size in the UI, with 16x16 available but marked
  "experimental — results may be unrecognizable."
- For 16x16, suggest the user prompt for "silhouette-style character, bold simple shapes, no
  fine detail" to get results that survive the extreme downscale.
- The intermediate downscale step (Lanczos to 4x target, then nearest-neighbor) is more
  important at small sizes — document this in the pipeline code.

**Detection (warning sign):** Generate a character at 16x16. If you can't identify what it is
without reading the prompt, the size is below the practical floor.

**Phase:** Pixel art conversion pipeline (Phase 1). Document this constraint in the UI copy.

---

### Pitfall 12: Dithering on palette application breaks the pixel art aesthetic

**What goes wrong:** Pillow's `Image.quantize()` defaults to Floyd-Steinberg dithering when
applying a palette. For natural photographs, dithering improves perceived quality. For pixel
art, dithering adds random noise that destroys the clean, intentional look — it scatters
off-palette pixels across the image in a pattern that reads as "blurry" at game resolution.

**Prevention:**
- Always pass `dither=Image.Dither.NONE` when calling `quantize()` for pixel art output.
- If the user wants dithering as a stylistic choice (some pixel art styles use it
  intentionally), expose it as an opt-in setting, not the default.

**Detection (warning sign):** Zoom in on any flat-color area (background, clothing) in the
output. If you see scattered pixels of slightly different colors, dithering is active.

**Phase:** Pixel art conversion pipeline (Phase 1). One-line fix; add to the pipeline checklist.

---

### Pitfall 13: GPT-4o vision called on every frame multiplies cost

**What goes wrong:** If GPT-4o vision is used to analyze each generated frame for consistency
with the baseline (comparing colors, proportions, style), and this happens on every generation
attempt (not just on approval), costs multiply quickly. At $0.005-0.01 per vision call and
3 re-generations per frame average, a 6-frame animation generates 18 vision calls = $0.09-0.18
in vision costs alone on top of generation costs.

**Prevention:**
- Use GPT-4o vision only when the user explicitly requests "check consistency" or on final
  approval, not on every generated image.
- Use `gpt-4o-mini` for vision tasks instead of `gpt-4o` — the quality difference for style
  comparison is negligible; the cost difference is 10-20x.
- Cache the baseline analysis (the vision call that extracts style features) — do it once when
  the baseline is locked, store the result, and compare subsequent frames against the cached
  description without re-analyzing the baseline each time.

**Phase:** Animation pipeline (Phase 2). Design the vision call strategy before implementing.

---

### Pitfall 14: High-res master images consume significant disk space

**What goes wrong:** Each DALL-E 3 generation produces a 1024x1024 PNG, typically 1-3MB per
image. If the user generates 10 rolls of 5 options each (exploring baselines), that's 50 images
= 50-150MB. If they approve and regenerate multiple animation frames, total project storage for
one character can reach 200-500MB.

**Prevention:**
- Store only approved images as high-res masters — discard unapproved roll options after the
  session (or after the user moves past the baseline-selection step).
- Provide a "Clean up unapproved images" action in project settings.
- Document expected storage in the project folder structure so users aren't surprised.
- Consider offering a "delete high-res masters after conversion" option for users who only
  care about the final pixel art output.

**Phase:** Project management / storage (Phase 1). Set the policy in the data model early.

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| Baseline generation UI | Blocking API call freezes window | Thread all API calls; show spinner |
| Baseline generation UI | No rate limit handling → crash on rapid re-roll | Catch RateLimitError; show countdown |
| Baseline generation UI | Revised prompt not shown → user confusion | Always display `revised_prompt` |
| Baseline generation UI | No cost display → unexpected spend | Running cost estimate from first build |
| Pixel art conversion | Dithering on by default → noisy output | `dither=Image.Dither.NONE` |
| Pixel art conversion | RGB-space palette matching → color drift | LAB-space nearest-color matching |
| Pixel art conversion | Dirty edge artifacts at small sizes | Alpha-threshold + two-step downscale |
| Pixel art conversion | 16x16 output unrecognizable | Label as experimental; recommend 32x32 min |
| Animation pipeline | Proportion drift not caught before approval | Side-by-side diff vs. baseline in approval UI |
| Animation pipeline | Vision called every frame → cost spike | Vision on approval only; use gpt-4o-mini |
| Animation pipeline | Short frame count assumption | Document 4-6 frame recommendation for early testing |
| Export pipeline | Partial row in sprite sheet → wrong frame count | Always pad to full grid |
| Export pipeline | White background instead of transparent | Always use RGBA with transparent canvas |
| Export pipeline | Off-by-one frame dimensions | Integer math only; assert frame_w * num_cols == sheet_w |
| Distribution | PyInstaller breaks Pillow codecs | Test on clean Windows VM; use --collect-all PIL |
| Distribution | Antivirus blocks PyInstaller executable | Consider script + run.bat distribution instead |

---

## Confidence Notes

- **DALL-E 3 rate limits (Tier 1: 5 IPM):** MEDIUM — accurate as of August 2025 training data.
  Verify at platform.openai.com/docs/guides/rate-limits before implementation; limits change
  as OpenAI updates tiers.
- **DALL-E 3 prompt rewriting behavior:** HIGH — `revised_prompt` in API response is
  well-documented and stable behavior.
- **Pillow quantization behavior:** HIGH — `Image.Dither.NONE`, `Image.quantize()` API is
  stable across Pillow 9.x/10.x.
- **Godot sprite sheet requirements:** MEDIUM — based on Godot 4.x AnimatedSprite2D behavior.
  Verify against current Godot docs; the importer UI changed between 3.x and 4.x.
- **PyInstaller + Pillow packaging:** MEDIUM — general pattern is stable; specific hidden
  imports may differ on Pillow 11.x if released.
- **Cost estimates:** MEDIUM — DALL-E 3 pricing ($0.04/image standard 1024x1024) accurate as
  of August 2025. Verify at openai.com/pricing before publishing any UI cost estimates.
