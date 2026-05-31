import pathlib

content = """\
# Research Summary -- Sprite Maker

**Synthesized:** 2026-05-31
**Sources:** STACK.md, FEATURES.md, ARCHITECTURE.md, PITFALLS.md, PROJECT.md

---

## Recommended Stack

| Layer | Choice | Version | Rationale |
|-------|--------|---------|-----------|
| UI | CustomTkinter | 5.x | Ships with Python on Windows; CTkImage accepts Pillow images natively; frame-approval flow maps to stateful widget grid naturally; no server process |
| Image processing | Pillow | 10.x | Image.NEAREST resize + quantize(palette=..., dither=NONE) covers the entire pixel art pipeline; 3MB vs OpenCV 100MB |
| AI generation | openai SDK | >= 1.30 | Single package covers DALL-E 3 (images.generate) and GPT-4o vision (chat.completions) |
| API key storage | python-dotenv | 1.x | .env in ~/.sprite_maker/ -- simple to explain, not committable, cross-platform |
| Image download | requests | 2.x | Download DALL-E URL responses before saving to disk |
| Deps | uv or pip+venv | latest | uv preferred for speed; either works |

**Deferred:** numpy (only if Pillow quantize proves slow at scale), PyInstaller (prefer script + run.bat for v1).

---

## Key Architecture Decisions

These four decisions shape everything else. Changing any one of them late would require partial rewrites.

### 1. Two-stage pipeline is the product

AI generates at 1024x1024, then Pillow downscales with Image.NEAREST, then quantizes to the locked palette with dither=NONE. This is not an implementation detail -- it is the core value proposition. The guarantee: no matter how much the AI drifts between frames, post-processing enforces exact palette compliance. All other consistency techniques (prompt engineering, GPT-4o style anchoring) are approximate; only the palette quantization step is deterministic.

Implication: PixelConverter and PaletteExtractor must be built and validated before any UI work. They are the foundation everything else rests on.

### 2. Project = folder + JSON manifest, no database

Each project lives at ~/sprite_maker_projects/<name>/ with a project.json manifest plus subfolders: masters/ (raw DALL-E PNGs, never deleted), pixel/ (converted pixel art), animations/<name>/ (approved frames), and sheets/ (assembled exports). The manifest stores the locked palette as hex values, baseline paths, animation frame status, and the DALL-E revised prompt per generation.

No SQLite. The data is primarily image files, not relational records. A folder is portable (zip and share), human-readable, and git-friendly if the user wants version control.

### 3. Background thread + queue.Queue for all API calls

DALL-E 3 takes 10-30 seconds per image. Every OpenAI call must run on a background thread. The main thread polls a queue.Queue via tkinter.after(100, poll) and updates the UI as results arrive. Do not use asyncio with tkinter -- the shim complexity is not worth it for this use case. Never call widget.configure() from a background thread.

This is non-negotiable. A frozen window is the single biggest trust-destroying UX failure possible for this app.

### 4. Serial frame approval state machine, never parallel

Only one animation frame is ever in-flight at a time: generate, show, user approves or rejects, then generate next. Parallel generation breaks the causal chain -- if frame N is rejected, frame N+1 (generated referencing N) is orphaned. The ApprovalStateMachine owns this flow exclusively; the UI only emits commands and renders state.

States: IDLE -> GENERATING_FRAME -> AWAITING_APPROVAL -> (repeat or) ASSEMBLING_SHEET.

---

## Table Stakes Features (must ship in v1)

Absence of any of these is a dealbreaker for the target user.

| Feature | Why Non-Negotiable |
|---------|-------------------|
| Text-to-sprite generation | Primary entry point; the tool has no unique value without it |
| True pixel art output (hard edges, grid-aligned, no blur) | The entire product premise -- AI pixel art that blurs on zoom is the named prior failure this tool solves |
| Locked color palette applied to every frame | The stated core differentiator; without it the tool is just another blurry AI generator |
| Configurable sprite size (16x16, 32x32, 64x64) | Every Godot project has a chosen tile size; mismatching it breaks the visual grid |
| Named animation support (idle, walk, attack, jump) | Users think in animation names, not frame indices |
| Frame-by-frame approval before next frame generates | Prevents compounding drift; users will not trust batch generation after one bad run |
| 5 options per roll + 5 more like this | Single-shot tools frustrate immediately; iteration is the core creative workflow |
| Project save/load with library home screen | Users need to return to work across sessions; the home screen is the app entry point |
| Sprite sheet PNG in Godot-compatible layout | No sheet = the tool is useless to its target user |
| Running cost estimate in UI | Hobbyists load $5 of credits; a surprise $7 session destroys trust permanently |
| Display DALL-E revised prompt | Safety rewrites happen silently; showing the actual prompt prevents user confusion and wasted spend |

---

## Differentiators (worth building)

Features that make this tool meaningfully better than Pixel Lab, Midjourney, or manual Aseprite work.

| Feature | Value | Complexity |
|---------|-------|------------|
| Store high-res master for free re-conversion | Change grid or palette size later without paying for regeneration; large DX win | Low |
| Godot JSON atlas export (character.json) | SpriteFrames setup without manual slicing; no competitor produces this | Medium |
| Godot .tres SpriteFrames export | Drag onto AnimatedSprite2D, zero configuration; no other AI tool produces this | Medium |
| Onion-skin preview during frame approval | Standard pixel animation review technique used in Aseprite; reveals positional drift instantly | Medium |
| Visual similarity score vs baseline | Non-artists cannot see subtle drift; an 87% match badge helps make better approval decisions | High |
| Palette size control (8, 16, 32 colors) | Match game art direction and visual complexity budget | Low |
| Dithering control (none / ordered / Floyd-Steinberg) | Power users care; default must be None for clean Stardew-style look | Low |
| Reference image upload as style anchor | Even a rough sketch dramatically improves result quality and intent-matching | Medium |
| Two-step downscale (Lanczos to 4x, then NEAREST) | Reduces dirty-edge artifacts, especially critical at 16x16 output | Low |
| GPT-4o-mini consistency pre-screen | Cheap auto-check before showing frame to user; catches obvious proportion drift | Medium |

The .tres SpriteFrames export is the single biggest differentiator in the market. No current tool produces it. It converts a 15-minute Godot manual setup into a drag-and-drop operation.

---

## Critical Pitfalls to Avoid

### P1: Blocking API calls freeze the window (architecture failure, rewrite risk)
Any synchronous OpenAI call on the main thread freezes the tkinter event loop for 10-30 seconds. Users assume crash, force-quit, and lose the API cost. Fix: all calls on background thread + queue.Queue from day one. Retrofitting threading into a synchronous UI already built around blocking calls is a partial rewrite.

### P2: Palette quantization in RGB space causes color drift (core feature appears broken)
Pillow quantize(palette=...) matches colors in RGB space, which is not perceptually uniform. A yellow sword in the baseline can map to muddy orange in frame 3 because a different palette slot wins the Euclidean-RGB race. This makes the palette-lock -- the core differentiator -- appear broken to users. Fix: use LAB color space for nearest-palette matching. Validate by color-picking the same region across 3+ frames before shipping.

### P3: DALL-E prompt rewriting silently corrupts style (invisible failure)
DALL-E 3 rewrites combat-adjacent prompts (weapons, undead, attack, kill) via its safety layer. Generation succeeds with no error but the result is not what the user asked for. Users iterate more -- spending money -- without understanding why. Fix: always display response.data[0].revised_prompt; build every prompt template around game-dev framing (2D game asset, fantasy game character, video game sprite).

### P4: NEAREST downscale creates dirty edge artifacts at small sizes (quality failure)
Anti-aliased 1024px AI output, collapsed 32x via nearest-neighbor, produces fringe pixels of intermediate colors that do not belong to the palette. At 16x16 this destroys 1-2 pixels of the sprite outline. Fix: alpha-threshold pass before downscaling (pixels below alpha 128 become fully transparent), plus two-step downscale (Lanczos to 4x the target, then NEAREST to final size).

### P5: Sprite sheet layout breaks Godot importer (export failure, user-visible)
Off-by-one frame dimensions, opaque-white backgrounds instead of RGBA-transparent, and partial final grid rows all cause silent Godot import failures -- animations jitter or render white boxes. Fix: integer-only dimension math (sheet_width = frame_w * num_cols), always Image.new(RGBA, ..., (0,0,0,0)), always pad to full grid, assert frame_w * num_cols == sheet_w. Validate by importing into a real Godot 4.x project before any user testing.

---

## Build Order Recommendation

Build in this order so there is always something runnable, and the core pipeline is validated before UI is layered on top.

**Phase 1 -- Core pipeline and baseline workflow**

1. ProjectRepository + AssetStore + folder layout -- everything else depends on save/load working correctly
2. PixelConverter + PaletteExtractor -- pure Pillow, no API key; unit-test NEAREST + dither=NONE; validate LAB-space color matching before touching the network
3. DalleClient (single image call) -- validate API integration in isolation; confirm n=1 limit and revised_prompt field
4. Background thread + queue.Queue wiring -- the async foundation must exist before any UI is built on top; this is the hardest piece to retrofit later
5. Concept browser UI -- generate 5 images, show as they arrive, pick one, lock baseline; first end-to-end user flow
6. Cost display + revised_prompt display -- add immediately to the concept browser; these prevent the two worst UX failures
7. Rate limit handling -- catch RateLimitError, show countdown timer; test by generating 5 options twice in rapid succession

**Phase 2 -- Animation pipeline and export**

8. ApprovalStateMachine -- build after the simpler concept flow is working; states are well-defined by this point
9. Frame approval UI with side-by-side baseline diff -- essential for non-artists to catch proportion drift before approving
10. SpriteSheetAssembler -- horizontal strip per animation; validate against a real Godot project immediately
11. JSON atlas export + .tres SpriteFrames export -- the differentiators; build after sheet layout is confirmed correct

**Phase 3 -- Polish and differentiators**

12. VisionReviewer (GPT-4o-mini consistency pre-screen) -- add after core loop is validated; use mini not full GPT-4o
13. Library home screen with project thumbnails
14. Outline style, dithering, and palette size controls
15. Reference image upload as style anchor
16. Distribution: script + run.bat (recommended for v1) vs PyInstaller --onedir

**Rationale:** The pixel art conversion pipeline is the core promise. Validating it in isolation (no network) means API failures and image failures are debuggable separately. The threading model must be correct before any UI is built, not after. Export validation against real Godot must happen before user testing -- a broken import discovered post-launch is a crisis.

---

## Open Questions Needing Verification

Spike these before committing to the approach that depends on them.

| Question | Risk if Wrong | How to Verify |
|----------|--------------|---------------|
| Does Pillow quantize(palette=baseline, dither=NONE) work correctly on RGBA images? | Palette-lock (core feature) silently broken | 10-line test: RGBA baseline to locked palette, apply to second RGBA image, color-pick to confirm exact matches |
| Does DALL-E 3 images.edits support DALL-E 3 quality or fall back to DALL-E 2? | Animation consistency strategy changes significantly if true image-to-image is available | Check OpenAI API docs at build time |
| GPT-4o image output: exact model name and endpoint for generating images (not just vision input)? | Wrong API call format breaks animation frame generation | Check current OpenAI model list; this endpoint was in active development through 2025 |
| DALL-E 3 Tier 1 rate limits (currently 5 IPM)? | Rate limit errors on rapid re-roll; UX broken without handling | Check platform.openai.com/docs/guides/rate-limits before shipping |
| CustomTkinter CTkImage at 125%/150% DPI on Windows 11: does NEAREST-upscaled pixel art stay crisp? | Blurry sprite previews undermine the pixel art premise | Test on a 1.25x DPI Windows machine before shipping |
| LAB color matching: colormath vs scikit-image vs manual implementation? | Wrong dependency choice adds 50MB to install or adds maintenance burden | Evaluate: scikit-image is large; colormath is small; manual LAB distance is ~15 lines and viable |
| At 16x16, does two-step downscale produce a recognizable sprite? | 16x16 may be below the practical floor; UI must warn users | Generate 5 test characters at 16x16 and assess recognizability |

---

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack (CustomTkinter, Pillow, openai SDK) | HIGH | Stable, well-documented libraries; no cutting-edge choices |
| Pixel art pipeline (NEAREST + dither=NONE) | HIGH | Canonical approach; Pillow API stable across 9.x/10.x |
| Palette-lock via quantize(palette=...) | MEDIUM | API exists and works; RGBA behavior needs a spike before building around it |
| DALL-E 3 for baseline generation | HIGH | GA, stable, pricing matches project estimates |
| GPT-4o for image output in animation frames | MEDIUM | Vision input is GA; image output endpoint was evolving through 2025; verify at build time |
| Project folder + JSON architecture | HIGH | Standard pattern for local creative tools; no exotic behavior |
| Background thread + queue.Queue pattern | HIGH | Canonical Python GUI async pattern; well-documented |
| Godot sprite sheet layout (horizontal strip) | HIGH | AnimatedSprite2D + SpriteFrames well-documented for Godot 4.x |
| Godot .tres SpriteFrames hand-generation | MEDIUM | Format is documented; needs a spike against a real Godot 4.x project to confirm |
| Animation frame count conventions | MEDIUM | Community norms, not hard requirements; treat as defaults users can override |
| Competitor landscape | MEDIUM | Products evolve fast; gap analysis accurate as of early 2026 |

**Overall confidence: MEDIUM-HIGH.** Stack, architecture, and conversion pipeline are on solid ground. Two areas need spikes before committing: (1) Pillow palette-lock behavior on RGBA images, and (2) the exact GPT-4o image-output API shape.
"""

out = r"C:\Users\yosef wolf\Desktop\sprite_maker\.planning\research\SUMMARY.md"
import pathlib
pathlib.Path(out).write_text(content, encoding="utf-8")
print("done")
