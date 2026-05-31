# Roadmap — Sprite Maker

## Phases

- [ ] **Phase 1: Baseline Generation** - Working end-to-end flow from text prompt to locked pixel art baseline, with cost display, API key setup, and project persistence
- [ ] **Phase 2: Animation Pipeline & Export** - Full frame-by-frame approval loop, palette enforcement across all frames, sprite sheet assembly, and Godot export files
- [ ] **Phase 3: Project Library** - Home screen showing all saved projects as cards with open, create, and delete actions

---

## Phase Details

### Phase 1: Baseline Generation
**Goal:** A user can describe a sprite, generate pixel art options, iterate until satisfied, lock a baseline, and have the project saved to disk — all without the window ever freezing
**Mode:** mvp
**Depends on:** Nothing (first phase)
**Requirements:** BASE-01, BASE-02, BASE-03, BASE-04, BASE-05, PIX-01, PIX-02, PIX-04, API-01, API-02, API-03, API-04
**Success Criteria:**
1. A first-time user is prompted for their OpenAI API key before any generation can happen, and the key persists across restarts without re-entry
2. User types a character description, confirms the cost estimate dialog, and sees 5 pixel art options appear one by one without the window freezing
3. User clicks "5 more like this" on any option and receives 5 new variants; the DALL-E revised prompt is visible for each result
4. User picks a grid size (32x32, 64x64, etc.), locks one image as the baseline, and the pixel art output has hard edges with no anti-aliasing blur
5. The running session cost updates in the UI after every API call, and the locked baseline plus its high-res master are saved to disk in the project folder
**Plans:** 6 plans in 5 waves

**Wave 1** *(independent — run in parallel)*
- [ ] 01-PLAN-skeleton.md — Walking skeleton: project folder layout, DalleClient, threading scaffold
- [ ] 01-PLAN-pixel-pipeline.md — PixelConverter + PaletteExtractor: NEAREST downscale, LAB palette lock

**Wave 2** *(blocked on Wave 1)*
- [ ] 01-PLAN-api-key-setup.md — API key first-run setup screen and ~/.env persistence

**Wave 3** *(blocked on Wave 2)*
- [ ] 01-PLAN-concept-browser.md — Concept browser: 5 tiles, progressive reveal, 5-more-like-this, cost dialog

**Wave 4** *(blocked on Wave 3)*
- [ ] 01-PLAN-lock-baseline.md — Lock baseline flow: project name dialog, save to disk, UI locked state

**Wave 5** *(blocked on Wave 4)*
- [ ] 01-PLAN-error-handling.md — Rate limit retry with countdown + API error display

**Cross-cutting constraints:**
- All OpenAI API calls MUST use ThreadPoolExecutor + queue.Queue — never on main thread
- LAB-space palette matching (not RGB) in all palette operations
- Alpha-threshold pass before NEAREST downscale in all pixel art conversion
**UI hint:** yes

### Phase 2: Animation Pipeline & Export
**Goal:** A user can generate named animations frame-by-frame with palette enforcement, approve or reject each frame against the baseline, then export a Godot-ready sprite sheet and .tres SpriteFrames file
**Mode:** mvp
**Depends on:** Phase 1
**Requirements:** ANIM-01, ANIM-02, ANIM-03, ANIM-04, ANIM-05, PIX-03, EXP-01, EXP-02
**Success Criteria:**
1. User requests an "idle" animation, accepts or overrides the suggested frame count, and the first frame generates without the window freezing
2. Each generated frame is displayed side-by-side with the baseline at game resolution before the user approves or rejects it; the next frame only generates after the user acts
3. A rejected frame is replaced by a new generation in the same position; previously approved frames are unaffected
4. Every approved animation frame uses the exact same color values as the baseline — color-picking the same region across multiple frames returns identical hex values
5. User exports a completed animation and receives a transparent-background sprite sheet PNG with integer-exact frame dimensions and a Godot 4 .tres SpriteFrames file that can be dragged onto an AnimatedSprite2D with zero manual configuration
**Plans:** TBD
**UI hint:** yes

### Phase 3: Project Library
**Goal:** A user can see all their past sprite projects on a home screen, open any project to continue work, start a new one, or delete one they no longer need
**Mode:** mvp
**Depends on:** Phase 2
**Requirements:** LIB-01, LIB-02, LIB-03, LIB-04
**Success Criteria:**
1. When the app launches, the user sees a grid of cards — one per saved project — each showing the baseline sprite thumbnail and project name
2. User clicks the + button, enters a project name, and lands in the baseline generation screen with a fresh project
3. User clicks an existing project card and lands back in that project's state with all previously approved frames intact
4. User deletes a project from the library and its card disappears; the project folder is removed from disk
**Plans:** TBD
**UI hint:** yes

---

## Progress Table

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Baseline Generation | 0/6 | Planned | - |
| 2. Animation Pipeline & Export | 0/? | Not started | - |
| 3. Project Library | 0/? | Not started | - |
