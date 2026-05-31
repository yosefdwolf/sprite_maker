# Sprite Maker

## What This Is

A local Python desktop tool that helps Godot game developers generate consistent 2D pixel art sprites without artistic skill. Users start from a text description or a reference image, iterate through AI-generated options until they lock in a baseline, then generate named animations frame-by-frame — with approval at each frame — before exporting everything as a Godot-ready sprite sheet PNG.

## Core Value

A locked baseline image drives every animation frame: same palette, same style, same character — no drift between frames.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] User can start a new sprite project by describing the character in text (optionally uploading a sketch or reference image)
- [ ] Tool generates 5 pixel art options at a time; user can iterate ("5 more like this") until satisfied
- [ ] User locks one image as the baseline; this image drives all future generation for that project
- [ ] Color palette is extracted from the baseline and locked — all frames reuse the same colors
- [ ] User defines style per project: grid size (16x16, 32x32, 64x64, etc.), palette size, outline style
- [ ] Two-stage pipeline: AI generates high-res concept → nearest-neighbor downscale + palette quantization converts it to true pixel art
- [ ] High-res master image stored so user can re-convert with different settings without regenerating
- [ ] User can request named animations (idle, walk, attack, jump, etc.) from a baseline
- [ ] Animations are generated frame-by-frame; user approves each frame before the next is generated
- [ ] Approved animation frames export as a single sprite sheet PNG (Godot-compatible layout)
- [ ] Works for any asset type: characters, blocks, animals, buildings, environment tiles

### Out of Scope

- Godot editor plugin — standalone tool run alongside Godot, not embedded in it
- Local AI / Stable Diffusion — requires GPU setup, too much friction for a dabbling hobbyist
- Vector art or non-pixel styles — pure pixel art output only
- Online hosting or multi-user — local tool only

## Context

- Target user: solo indie game developer learning Godot, no artistic background
- Reference game: Stardew Valley pixel art style (clean outlines, limited palette, readable at small sizes)
- The biggest prior-art failure: other AI tools generate "pixel art" that blurs when downscaled because they don't actually respect a pixel grid or locked palette — this project solves that with the two-stage pipeline
- OpenAI API required: DALL-E 3 for image generation ($0.04/image standard), GPT-4o vision for style analysis (~$0.005–0.01/call)
- Realistic cost: ~$1–2 per full character (baseline + 3–4 animations); ~$3–6/month for light hobbyist use

## Constraints

- **Tech stack**: Python — good image libraries (Pillow), easy OpenAI integration, no GPU required
- **AI backend**: OpenAI API only (DALL-E 3 + GPT-4o vision) — user must supply their own API key
- **Platform**: Runs locally on Windows (user's primary OS for Godot development)
- **Budget**: Pay-per-use OpenAI API; no subscription, no free tier — user loads credits manually ($5 minimum)

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Two-stage pipeline (generate high-res → convert to pixel art) | AI can't reliably generate true pixel art at small sizes; converting from high-res gives us control over grid and palette | — Pending |
| Lock palette from baseline image | Ensures every animation frame uses the same colors — the #1 visual consistency requirement | — Pending |
| Frame-by-frame approval for animations | Prevents consistency drift from compounding — catch a bad frame before it becomes 6 bad frames | — Pending |
| Store high-res master alongside pixel art output | Allows re-conversion with different settings (grid size, palette size) without paying for regeneration | — Pending |
| OpenAI API over local Stable Diffusion | Zero GPU requirement, simple API key setup, appropriate for a dabbling hobbyist | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-05-31 after initialization*
