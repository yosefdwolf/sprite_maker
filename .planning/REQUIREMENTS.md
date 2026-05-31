# Requirements — Sprite Maker

## v1 Requirements

### Project Library (LIB)

- [ ] **LIB-01**: User can see all previous sprite projects on a home/library screen as a grid of cards, each showing the baseline sprite thumbnail and project name
- [ ] **LIB-02**: User can start a new sprite project from the library screen via a visible + button
- [ ] **LIB-03**: User can open an existing project from the library to view its sprites and add new animations
- [ ] **LIB-04**: User can delete a project from the library

### Baseline Generation (BASE)

- [ ] **BASE-01**: User can describe a character (or any asset — block, animal, building, etc.) in text to start generation
- [ ] **BASE-02**: User can upload a sketch or reference image alongside a text description to guide generation
- [ ] **BASE-03**: Tool generates 5 pixel art options at once for the user to review
- [ ] **BASE-04**: User can pick a favorite option and generate 5 more similar options (iterate until satisfied)
- [ ] **BASE-05**: User can lock one image as the baseline — this image drives all subsequent animation generation for the project

### Pixel Art Pipeline (PIX)

- [ ] **PIX-01**: User sets the sprite grid size per project (e.g. 32x32, 64x64) before or during baseline selection
- [ ] **PIX-02**: Tool converts AI-generated high-res images to true pixel art via nearest-neighbor downscaling with no anti-aliasing (NEAREST resampling, dither disabled)
- [ ] **PIX-03**: Color palette is extracted from the locked baseline and applied to every subsequent frame — all animation frames use the exact same color entries as the baseline
- [ ] **PIX-04**: High-res master image is stored for every generated frame so the user can re-convert with different grid settings without regenerating from the API

### Animation Generation (ANIM)

- [ ] **ANIM-01**: User can request a named animation from the baseline (idle, walk, attack, jump, hurt, death, or a custom name)
- [ ] **ANIM-02**: Tool suggests a default frame count per animation type (idle: 4, walk: 8, attack: 6, jump: 4, hurt: 3, death: 6) but user can override the count
- [ ] **ANIM-03**: Frames are generated one at a time; user must approve each frame before the next is generated
- [ ] **ANIM-04**: User can reject a frame and get a newly generated replacement for the same position in the animation
- [ ] **ANIM-05**: User can see the current frame displayed alongside the baseline sprite at game resolution (not just at generation resolution) during the approval step

### Export (EXP)

- [ ] **EXP-01**: User can export all approved frames for an animation as a single sprite sheet PNG with a transparent background and integer-exact frame dimensions
- [ ] **EXP-02**: User can export a Godot 4 .tres SpriteFrames resource file for a completed animation, eliminating manual frame setup in the Godot editor

### Cost & API (API)

- [ ] **API-01**: First-run setup screen prompts the user to enter their OpenAI API key, which is saved securely to the user's home directory (not the project folder)
- [ ] **API-02**: Running session cost estimate is displayed in the UI at all times, updated after each API call
- [ ] **API-03**: Cost estimate is shown before each generation action (e.g. "This will generate 5 images — estimated cost: $0.20") and requires confirmation
- [ ] **API-04**: The prompt DALL-E actually used (the revised_prompt field from the API response) is displayed to the user so safety rewrites are visible

---

## v2 Requirements (Deferred)

- Palette size picker — user manually sets max color count (e.g. 16 or 32) per project
- Individual frame PNG export — export frames as separate files instead of a sheet
- Aseprite-compatible JSON atlas sidecar — for users who want to refine in Aseprite
- Onion-skin preview — show previous frame as a ghost behind the current frame during approval
- Visual similarity score — automated SSIM check between frames to flag consistency drift before user approval
- Bulk animation generation — generate all frames of an animation without per-frame approval (faster, less control)
- Multiple export layouts — choose between horizontal strip, grid, or packed atlas

---

## Out of Scope

- Godot editor plugin — standalone tool only; not embedded in Godot
- Local AI / Stable Diffusion — no GPU requirement; OpenAI API only
- Vector art or non-pixel styles — pixel art output only
- Online hosting or multi-user — local tool, single user
- Manual pixel editing — this tool generates, not edits; Aseprite is the complement for that
- 16x16 sprite size — below the practical quality floor for AI-generated pixel art; minimum recommended is 32x32

---

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| BASE-01 | Phase 1 — Baseline Generation | Pending |
| BASE-02 | Phase 1 — Baseline Generation | Pending |
| BASE-03 | Phase 1 — Baseline Generation | Pending |
| BASE-04 | Phase 1 — Baseline Generation | Pending |
| BASE-05 | Phase 1 — Baseline Generation | Pending |
| PIX-01 | Phase 1 — Baseline Generation | Pending |
| PIX-02 | Phase 1 — Baseline Generation | Pending |
| PIX-04 | Phase 1 — Baseline Generation | Pending |
| API-01 | Phase 1 — Baseline Generation | Pending |
| API-02 | Phase 1 — Baseline Generation | Pending |
| API-03 | Phase 1 — Baseline Generation | Pending |
| API-04 | Phase 1 — Baseline Generation | Pending |
| ANIM-01 | Phase 2 — Animation Pipeline & Export | Pending |
| ANIM-02 | Phase 2 — Animation Pipeline & Export | Pending |
| ANIM-03 | Phase 2 — Animation Pipeline & Export | Pending |
| ANIM-04 | Phase 2 — Animation Pipeline & Export | Pending |
| ANIM-05 | Phase 2 — Animation Pipeline & Export | Pending |
| PIX-03 | Phase 2 — Animation Pipeline & Export | Pending |
| EXP-01 | Phase 2 — Animation Pipeline & Export | Pending |
| EXP-02 | Phase 2 — Animation Pipeline & Export | Pending |
| LIB-01 | Phase 3 — Project Library | Pending |
| LIB-02 | Phase 3 — Project Library | Pending |
| LIB-03 | Phase 3 — Project Library | Pending |
| LIB-04 | Phase 3 — Project Library | Pending |
