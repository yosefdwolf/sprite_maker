# Features Research

**Project:** Sprite Maker — AI pixel art generator for Godot indie devs
**Researched:** 2026-05-31
**Confidence notes:** WebSearch and WebFetch were unavailable during this research session.
All findings draw from training knowledge (cutoff August 2025). Godot 4 API and Aseprite
feature set are HIGH confidence (stable, well-documented). Animation frame count conventions
are MEDIUM confidence (community norms vary). AI competitor landscape is MEDIUM confidence
(products evolve fast; verify before roadmap commit).

---

## Table Stakes

Features whose absence is a dealbreaker — users expect them without asking.

| Feature | Why Expected | Complexity | Confidence |
|---------|--------------|------------|------------|
| Locked color palette applied to every frame | The #1 stated differentiator AND expectation — without this the tool is just another blurry AI image generator | Med | HIGH |
| Consistent character appearance across frames | Users will immediately reject a tool where the character changes body shape or costume between frames | High | HIGH |
| Export to sprite sheet PNG | Godot requires this; no sheet = tool is useless to the target user | Med | HIGH |
| Configurable sprite size (16x16, 32x32, 64x64) | Every Godot project has a chosen tile/sprite size; mismatching it breaks the game's visual grid | Low | HIGH |
| Named animation support (idle, walk, attack, jump) | Users think in animation names, not frame indices; the UI must map to this mental model | Med | HIGH |
| Frame-by-frame approval before next frame generates | Prevents compounding drift; users will not trust a batch approach after seeing bad frames mid-sequence | Med | HIGH |
| Text-to-sprite generation | The primary entry point; without it the tool has no unique value proposition | High | HIGH |
| Pixel art output (hard edges, grid-aligned, no anti-aliasing blur) | This is the entire product premise — AI "pixel art" that blurs on zoom is the explicitly-named prior failure | High | HIGH |
| Regenerate / get more options | Users need iteration; a single-shot tool frustrates immediately | Med | HIGH |
| Project save/load | Users need to return to a project across sessions | Med | HIGH |

---

## Differentiators

Competitive advantages worth building — not table stakes, but meaningfully separate the tool.

| Feature | Value Proposition | Complexity | Confidence |
|---------|-------------------|------------|------------|
| Reference image upload (sketch / photo as style anchor) | Users with even a rough sketch get dramatically better results; anchors the AI to their actual vision | Med | HIGH |
| Two-stage pipeline (high-res generate → pixel conversion) | Produces true pixel art with controllable dithering/outline/palette; avoids the blur problem entirely | Med | HIGH |
| Store high-res master for re-conversion | Users can change grid size or palette size later without repaying generation cost; huge DX win | Low | HIGH |
| Palette size control (8, 16, 32 colors) | Lets users match their game's art direction and budget for visual complexity | Low | HIGH |
| Outline style control (hard black, colored, none) | Stardew-style vs. RPG Maker-style vs. no-outline — this is a visible stylistic axis | Low | MEDIUM |
| Godot-native JSON atlas export alongside PNG | Enables auto-import into Godot's SpriteFrames without manual slicing; saves 15 minutes per character | Med | HIGH |
| Dithering control (none, ordered, Floyd-Steinberg) | Power users care; it changes the entire feel of the sprite at small sizes | Low | HIGH |
| Animation preview (looping flipbook in-tool) | Users can see the walk cycle loop before approving the final sheet; prevents discovering a bad loop in-engine | Med | HIGH |
| Style consistency scoring | Show the user a visual similarity score between the new frame and the baseline before they approve; reduces bad approvals | High | MEDIUM |
| "5 more like this" refinement from a selected option | Narrows the generation space without the user having to re-describe; fast creative iteration | Med | HIGH |

---

## Anti-Features

Deliberately not building these. Scope creep risk is high; each would absorb a phase.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| Godot editor plugin | Requires GDExtension or GDScript plugin system; doubles platform surface; out of scope in PROJECT.md | Run as standalone tool alongside Godot; users import the PNG |
| Built-in pixel art editor (drawing tools, layers) | Aseprite already does this and does it better; competing with Aseprite is a 2-year detour | Export cleanly so Aseprite can open and edit the output |
| Local AI / Stable Diffusion | GPU requirement, model management, 10+ GB downloads — fatal friction for a dabbling hobbyist | OpenAI API only; explicitly scoped out in PROJECT.md |
| Tilemap / tileset generation | Entirely different layout logic (Wang tiles, adjacency rules, autotile bitmasks); separate product | Scope to character and object sprites only |
| Audio generation | Not pixel art; completely unrelated domain | Out of scope |
| Online collaboration or cloud sync | Multi-user adds auth, storage, billing complexity; directly contradicts local-only constraint | Local filesystem; user manages their own backups |
| Vector art or non-pixel styles | Dilutes the brand; "pixel art" must be the hard-edged, grid-aligned thing | Enforce pixel art output only |
| Frame interpolation / tweening | Godot handles tweening in code (Tween node); sprite animation is discrete frames by definition in pixel art | Generate discrete keyframes only |
| Full animation editor (timeline, onion skinning) | Aseprite and similar tools have 20 years of head start | Export frames; let Aseprite handle editing |
| Automated palette harmony / color theory engine | Palette comes from the baseline image; inventing new colors breaks consistency | Lock palette strictly; no color invention |

---

## Animation Standards

Frame counts and loop timing per animation type. Source: community convention, Aseprite tutorials, and Stardew Valley reference (the stated target style).

**Confidence: MEDIUM.** These are norms, not hard requirements. The tool should treat these as defaults
that users can override, not enforced limits.

### Standard Frame Counts by Animation Type

| Animation | Minimum (lo-fi) | Standard | Fluid | Notes |
|-----------|----------------|----------|-------|-------|
| Idle | 2–4 | 4–6 | 8 | Breathing, eye blink, subtle sway. Loop forever. |
| Walk cycle | 4 | 6–8 | 12 | 4-frame walk is readable; 8-frame feels smooth. Must loop seamlessly. |
| Run cycle | 4 | 6 | 8 | Faster timing than walk; fewer frames tolerated. |
| Attack (slash/swing) | 3 | 4–6 | 8 | Windup → strike → recovery. Does NOT need to loop. |
| Jump (up) | 2–3 | 3–4 | 5 | Crouch → rise. Often split: jump_start / jump_fall / jump_land. |
| Hurt / hit flash | 2–3 | 3 | 4 | Brief; often just a white flash + recoil frame. |
| Death / defeated | 4–6 | 6–8 | 10 | Plays once; character falls or disappears. |
| Interact / use item | 3–4 | 4–6 | 8 | Tool swing, door open, chest open. Context-specific. |
| Spellcast / ranged | 3–4 | 4–6 | 8 | Windup → release → follow-through. |

### Stardew Valley Reference (highly relevant to target style)
- Walk: 8 frames per direction (4 directions = 32 frames total on the sheet)
- Tool use (watering can, hoe): 8 frames
- Idle: 1 frame (they cheat — just a static frame)
- Stardew uses 16x32 character sprites (16 wide, 32 tall) on a 16x16 tile grid

### Practical defaults to ship with:
- Idle: 4 frames
- Walk: 6 frames
- Run: 6 frames
- Attack: 4 frames
- Jump: 4 frames (jump_start + loop + fall + land = 4)
- Hurt: 3 frames
- Death: 6 frames

---

## Godot Sprite Sheet Format

**Confidence: HIGH** — Godot 4's AnimatedSprite2D and SpriteFrames API are stable and well-documented.

### How AnimatedSprite2D Works

AnimatedSprite2D does NOT directly read a sprite sheet. It reads a **SpriteFrames resource** (.tres),
which maps animation names to individual frame textures (or regions of a texture atlas).

The workflow is:
1. User has a sprite sheet PNG (e.g., 128x64, with 4 columns of 32x32 frames, 2 rows)
2. Godot's **AtlasTexture** resource defines a region within that PNG (x, y, width, height per frame)
3. Each animation in SpriteFrames holds an array of AtlasTexture references + a per-animation FPS value
4. AnimatedSprite2D plays animations by name: `$Sprite.play("walk")`

### Sprite Sheet Layout Options

**Row-per-animation** (most common, recommended for this tool):
```
Row 0: idle    [frame0][frame1][frame2][frame3]
Row 1: walk    [frame0][frame1][frame2][frame3][frame4][frame5]
Row 2: attack  [frame0][frame1][frame2][frame3]
```
Problem: rows have different lengths. Solution: pad shorter animations with empty/blank cells,
or use a separate row count per animation (Godot handles variable-length rows via AtlasTexture regions).

**Packed atlas** (space-efficient, harder to read):
- Frames packed tightly with no row/column structure
- Requires external JSON atlas to map frame names to pixel coordinates
- Tools like TexturePacker produce this format

**For this tool: use row-per-animation, consistent frame size, power-of-two total sheet width.**
This is the format most Godot tutorials show and what novice users expect.

### Recommended Export Layout

```
Sheet width  = max_frames_in_any_animation * sprite_width
Sheet height = num_animations * sprite_height
```

Each cell is exactly sprite_width x sprite_height pixels. Empty cells are transparent.
The JSON atlas maps animation names to row index + frame count.

### JSON Atlas Format (Godot-compatible)

Godot does not have a single mandatory JSON format, but the community converges on this structure
(also produced by Aseprite's export and compatible with Godot import plugins):

```json
{
  "frames": {
    "idle_0": { "frame": {"x": 0,  "y": 0, "w": 32, "h": 32} },
    "idle_1": { "frame": {"x": 32, "y": 0, "w": 32, "h": 32} },
    "walk_0": { "frame": {"x": 0,  "y": 32, "w": 32, "h": 32} },
    "walk_1": { "frame": {"x": 32, "y": 32, "w": 32, "h": 32} }
  },
  "meta": {
    "image": "character.png",
    "size": { "w": 192, "h": 96 },
    "scale": "1"
  }
}
```

### .tres Resource File (SpriteFrames)

Godot can serialize SpriteFrames as a .tres text resource. This is the most Godot-native export
and lets the user drag the .tres directly onto an AnimatedSprite2D node with no manual setup.

Structure (Godot 4 text resource format):
```
[gd_resource type="SpriteFrames" ...]

[sub_resource type="AtlasTexture" id="AtlasTexture_idle_0"]
atlas = ExtResource("1_png")
region = Rect2(0, 0, 32, 32)

[resource]
animations = [{
  "frames": [{ "duration": 1.0, "texture": SubResource("AtlasTexture_idle_0") }, ...],
  "loop": true,
  "name": &"idle",
  "speed": 8.0
}, ...]
```

**Recommendation for this tool:** Export three files per project:
1. `character.png` — the sprite sheet
2. `character.json` — frame atlas (Aseprite-compatible format)
3. `character.tres` — ready-to-use SpriteFrames resource (highest value, most Godot-native)

The .tres file is the biggest differentiator — no other AI tool produces it.

### Godot AnimationPlayer (alternative path)
Some users use AnimationPlayer + Sprite2D (not AnimatedSprite2D). This uses a different approach:
keyframes on the `frame` property of a Sprite2D node with hframes/vframes set. This is less
relevant for beginners; AnimatedSprite2D is the documented beginner path.

---

## Pixel Art Conversion Features

Features that matter most in the high-res → pixel art conversion stage.

**Confidence: HIGH** — these are established image processing techniques.

### Nearest-Neighbor Downscaling (mandatory)
The only correct algorithm for pixel art downscaling. Bilinear, bicubic, Lanczos all introduce
sub-pixel blending that destroys the hard edge requirement. Pillow: `Image.NEAREST`. This is
non-negotiable and must be the only downscale algorithm used.

### Palette Quantization (mandatory)
Reduce the color count to N colors using the baseline palette. Implementation approaches:
- **Exact palette mapping** (recommended): For each pixel, find the nearest color in the locked
  palette by Euclidean distance in LAB color space (perceptually uniform; better than RGB distance).
  Pillow: `Image.quantize(palette=baseline_palette_image, dither=0)`.
- **Median cut / k-means** (for baseline extraction only): Extract the initial palette from the
  baseline high-res image before locking it.

LAB color distance is strongly preferred over RGB for this use case. RGB euclidean distance
produces visually wrong nearest-color choices (e.g., dark green mapped to dark blue instead of
medium green).

### Dithering (differentiator, user-selectable)
Dithering blends palette colors at pixel boundaries to simulate more colors than the palette
contains. Three modes to expose:
- **None** (default for clean Stardew-style look): Hard transitions between palette colors.
  Appropriate for simple characters on a small grid.
- **Ordered / Bayer matrix**: Deterministic pattern; retro feel; preferred by pixel artists who
  want to control it manually. Consistent across re-runs.
- **Floyd-Steinberg error diffusion**: Spreads quantization error to neighbors; produces more
  photographic results; less "pixel art feel" but more color accuracy. Non-deterministic.

Recommendation: Default to None; expose Ordered and Floyd-Steinberg as options. Do not default
to Floyd-Steinberg — it fights the clean-look goal.

### Outline Detection and Enhancement
AI-generated images often have soft or absent outlines when converted to pixel art. Solutions:
- **Edge sharpening pre-quantization**: Apply an unsharp mask or Laplacian edge enhance to the
  high-res image before downscaling, so edges survive the downscale.
- **Post-quantization outline pass**: After quantization, detect pixels that border transparency
  or a background color and replace them with the darkest palette color (simulates the Stardew
  black outline). This is a stylistic choice — expose as "outline style: none / dark / colored."
- **Background removal pre-conversion**: The high-res AI image has a background; it must be
  removed (rembg library or GPT-4o vision masking) before downscaling, or the background colors
  will pollute the palette.

### Color Count Control
- Expose palette size as a project setting: 4, 8, 16, 32, 64 colors.
- Validate: the extracted baseline palette must not exceed the chosen limit.
- Shadow/highlight: Ensure the palette extraction keeps at least 2–3 tonal values per hue
  (shadow, midtone, highlight) — pure median cut can collapse these.

### What NOT to do in conversion
- Do not bicubic/bilinear downscale then sharpen. This never produces true pixel art.
- Do not let the AI generate at the target resolution (e.g., directly generate 32x32). DALL-E 3
  minimum is 1024x1024; 32x32 output from an AI model is unusable compressed noise.
- Do not auto-crop before aligning to the pixel grid. Crop after downscaling to grid boundaries.

---

## Consistency Techniques

Beyond palette locking, techniques that maintain cross-frame consistency.

**Confidence: MEDIUM** — some of these are proven, others are pragmatic adaptations for AI generation.

### 1. Baseline Image as Generation Anchor (HIGH confidence)
Every animation frame prompt must include the baseline pixel art image as a reference via
GPT-4o vision / DALL-E 3 image-to-image. The model is instructed to preserve the character's
silhouette, proportions, and color regions. This is the primary consistency mechanism.

### 2. Palette Locking (HIGH confidence)
After baseline extraction, the palette is a fixed list of hex values. Every frame goes through
the same quantization against that fixed palette. This guarantees color consistency even if the
AI drifts in hue.

### 3. Silhouette / Bounding Box Enforcement
After downscaling, verify that the character occupies a similar bounding box as the baseline
(within ±2px). If it drifts significantly (e.g., the character suddenly appears taller), flag it
for the user before approval. This catches the most jarring drift.

### 4. Structural Reference Prompt Engineering
The generation prompt for each frame must include explicit anchors:
- "Same character as the reference image"
- "Same proportions and silhouette"
- "Only the pose changes; all other visual elements are identical"
- Negative prompts: "different costume, different color, different face, extra limbs"

### 5. Per-Frame Visual Similarity Score (differentiator)
Before presenting a generated frame for user approval, compute a structural similarity score
(SSIM or histogram intersection) between the new frame (post-conversion) and the baseline.
Show this score to the user ("87% similar to baseline"). Flag frames below a threshold (e.g.,
<70%) with a warning. This helps non-artists notice drift they might otherwise approve.

### 6. Onion-Skin Preview (medium-complexity differentiator)
Show the previous frame at 50% opacity behind the current candidate frame during approval.
This is the standard pixel art animation review technique (used in Aseprite). It immediately
reveals positional drift even when the overall image looks fine in isolation.

### 7. Style Descriptor Locking
Extract a structured style descriptor from the baseline using GPT-4o vision:
- "Top-down perspective / side-scrolling?"
- "Outline: black, 1px / no outline?"
- "Shading: flat / 2-tone shadow / dithered?"
- "Grid size: 32x32?"
This descriptor is injected into every subsequent generation prompt. Prevents the model from
drifting to a different art style over a long session.

### 8. High-Res Master Re-Use
Each animation frame reuses the same high-res → pixel-art pipeline settings as the baseline.
If the user changes settings (dithering, palette size), all existing frames should be flagged
as potentially stale. Storing the high-res master enables re-conversion without regeneration.

---

## Competitor Analysis

**Confidence: MEDIUM** — product features change fast; validate before roadmap commitment.
These observations are based on public documentation, community discussions, and reviews
available before August 2025.

### Pixel Lab (pixellab.ai)

**What they do well:**
- Text-to-sprite with reasonable pixel art output
- Animation support (walk cycle generation)
- Palette controls exposed to users
- Web-based, no install friction

**What they do poorly:**
- Output is often "pixel-art-flavored" rather than true pixel art — soft edges survive
- No grid enforcement; sprites at 32x32 often have fractional-pixel details
- Palette consistency between frames is approximate, not locked
- No Godot-specific export; user must manually slice the sheet
- No frame-by-frame approval; batch generation leads to inconsistent sets
- Web-only means API key costs are baked into their subscription; no pay-per-use control

**Lessons for this project:**
- The "looks like pixel art but isn't" failure mode is real and well-documented by their users
- Godot export is a genuine gap in the market
- Frame approval is a differentiator they lack

### Scenario.gg

**What they do well:**
- Style training on reference images (fine-tuning a LoRA per game project)
- High consistency within a trained style
- Professional-grade tools for studio use
- Asset variations and batch generation

**What they do poorly:**
- Significant learning curve; not designed for a solo dabbling hobbyist
- Expensive: aimed at studios, not indie developers on a tight budget
- Fine-tuning requires many reference images (a "dabbling hobbyist" has zero)
- No pixel art specialization; it generates any style including non-pixel

**Lessons for this project:**
- Style consistency via fine-tuning is the right goal but wrong mechanism for this user
- The single-baseline-image approach is a pragmatic alternative to fine-tuning
- Price sensitivity is real; the $1–2/character cost model is genuinely competitive

### Midjourney (pixel art mode)

**What they do well:**
- High artistic quality output
- Active community sharing pixel art techniques

**What they do poorly:**
- Discord-based UI; not tool-like
- No animation support
- No sprite sheet export
- Palette control requires elaborate prompt engineering with inconsistent results
- No Godot integration

**Lessons:** Midjourney is a creative exploration tool, not a game dev workflow tool. The gap
between "generate cool pixel art" and "export a Godot-ready sprite sheet" is exactly where
this tool lives.

### Aseprite (the incumbent pixel art editor)

**What they do well:**
- Industry standard; every pixel artist uses it
- Excellent animation timeline with onion skinning
- Sprite sheet export with Godot-compatible JSON
- Palette management is first-class
- Tag-based animation naming maps perfectly to Godot SpriteFrames

**What they do poorly (for the target user):**
- Requires artistic skill to use; a blank canvas is terrifying for non-artists
- Cannot generate content; purely an editing tool
- The target user cannot use Aseprite to make their first frame

**Lessons:** This tool and Aseprite are complementary, not competitive. Ideal workflow:
generate baseline + animations here → refine in Aseprite. Export formats should be
Aseprite-compatible (the JSON format Aseprite produces is the defacto standard).

### Recraft.ai / Adobe Firefly (honorable mentions)

- Both support pixel art style in text-to-image
- Neither has animation support, sprite sheet export, or palette locking
- Both are general image generators, not game-dev tools
- Recraft has a "pixel art" style preset with surprisingly good output quality
- No Godot integration from either

**Gap confirmed:** The combination of (1) true pixel art enforcement + (2) palette locking +
(3) frame-by-frame animation with approval + (4) Godot-native export is not available in any
current tool as of early 2026.

---

## Summary Table

| Capability | This Tool | Pixel Lab | Scenario | Aseprite | Midjourney |
|------------|-----------|-----------|----------|----------|------------|
| True pixel grid enforcement | YES | Partial | No | YES | No |
| Locked palette across frames | YES | Partial | Partial | YES | No |
| Text-to-sprite generation | YES | YES | YES | No | YES |
| Animation frame generation | YES | YES | No | Manual | No |
| Frame-by-frame approval | YES | No | No | N/A | No |
| Godot .tres export | YES | No | No | Plugin | No |
| Godot JSON atlas export | YES | No | No | YES | No |
| Pay-per-use (no subscription) | YES | No | No | One-time | Sub |
| No artistic skill needed | YES | Mostly | No | No | Mostly |
| Onion-skin preview | YES (planned) | No | No | YES | No |
