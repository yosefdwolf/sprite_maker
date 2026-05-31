# Phase 1: Baseline Generation - Context

**Gathered:** 2026-05-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Working end-to-end flow: user describes a character in text, generates 5 pixel art options (with progressive reveal), iterates via "5 more like this" until satisfied, picks a grid size, locks one image as the baseline, names and saves the project to disk — all without the window freezing. Includes API key first-run setup, running session cost display, and cost confirmation before each generation.

**Out of scope for Phase 1:** Reference image upload (BASE-02) — deferred. No animation, no export, no library screen.

</domain>

<decisions>
## Implementation Decisions

### Input & Generation Flow
- **D-01:** Phase 1 is text-only input. BASE-02 (reference image upload) is deferred to a future phase — no file picker, no image input path in Phase 1.
- **D-02:** 5 DALL-E 3 calls run in parallel (ThreadPoolExecutor). UI shows 5 placeholder tiles immediately when generation starts; each tile fills in as its individual call completes (progressive reveal, not wait-then-show-all).

### "5 More Like This" Iteration
- **D-03:** When the user selects an option and clicks "5 more like this", GPT-4o Vision analyzes the selected image and produces a new DALL-E 3 prompt based on what it sees. The exact GPT-4o instruction wording is left to the researcher/planner (see Claude's Discretion).
- **D-04:** The GPT-4o Vision call runs on a background thread like all other API calls. The result is a new text prompt fed directly into the next round of 5 DALL-E 3 calls.

### Grid Size Selection
- **D-05:** Grid size (PIX-01) is a segmented control visible from the start of the project, before any generation. User can change it at any time until the baseline is locked. Standard options: 32x32, 64x64, 128x128. Exact options and whether to allow a custom entry left to planner.

### Project Naming & Save
- **D-06:** When the user clicks "Lock baseline", a dialog prompts them to type a project name. The project folder is created under a `projects/` directory using the user-supplied name. The locked baseline pixel art, its high-res master (PIX-04), and a project metadata JSON are saved there.
- **D-07:** Project metadata JSON stores: project name, grid size, baseline pixel art path, baseline high-res master path, the original text description, the DALL-E revised_prompt, and a running session cost log.

### Threading & UI
- **D-08:** All OpenAI API calls (DALL-E 3, GPT-4o Vision) run on background threads via ThreadPoolExecutor. Results are posted back to the UI via a thread-safe queue. The main thread never blocks.

### API Key Setup
- **D-09:** First-run: if no API key is stored, show a setup screen before any generation can happen. Key is saved to `~/.env` (user home directory, not project folder). Loaded via python-dotenv on every app launch.

### Cost & Transparency
- **D-10:** Running session cost shown in a persistent status bar, updated after every API call.
- **D-11:** Before each generation action, show a cost estimate dialog ("This will generate 5 images — estimated cost: ~$0.20") requiring user confirmation.
- **D-12:** DALL-E `revised_prompt` (the prompt DALL-E actually used) is displayed beneath each generated image tile so safety rewrites are visible.

### Claude's Discretion
- Exact GPT-4o Vision prompt for "5 more like this" analysis — user said "you decide". Researcher/planner should determine what to instruct GPT-4o to extract (style traits, character description, full visual description, or a combination).
- Custom grid size entry (beyond the standard 32/64/128 options) — planner decides based on complexity vs value.
- Exact folder structure under `projects/` — planner decides (flat name vs slugified name vs UUID).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements & Roadmap
- `.planning/REQUIREMENTS.md` — Full Phase 1 requirement specs: BASE-01 through BASE-05, PIX-01, PIX-02, PIX-04, API-01 through API-04
- `.planning/ROADMAP.md` — Phase 1 goal, success criteria (5 items), dependency chain
- `.planning/PROJECT.md` — Core value statement, constraints, key decisions, out-of-scope list

### Tech Stack & Architecture
- `CLAUDE.md` — Complete tech stack decisions: CustomTkinter for UI, Pillow for pixel art pipeline, OpenAI SDK 1.x usage patterns, DALL-E 3 vs GPT-4o tradeoff table, sprite sheet assembly, what NOT to use. **Critical reading before any implementation decisions.**

### No external ADRs or specs — requirements fully captured in references above.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- None — greenfield project, no existing code.

### Established Patterns
- None yet. Phase 1 establishes the baseline patterns for all future phases.

### Integration Points
- Phase 1 output (project JSON + baseline images in `projects/`) is the contract that Phase 2 reads — planner should design the save format with Phase 2's needs in mind (palette lock, animation frame storage).

</code_context>

<specifics>
## Specific Ideas

- Stardew Valley pixel art style is the visual reference: clean outlines, limited palette, readable at small sizes. This should inform any test prompts used during development.
- The DALL-E revised_prompt display is a transparency feature the user explicitly wants — not optional, not a debug toggle.
- The "window never freezing" success criterion is the threading non-negotiable from STATE.md — any synchronous API call on the main thread is a rewrite-level failure.

</specifics>

<deferred>
## Deferred Ideas

- **BASE-02 — Reference image upload**: User uploads a sketch or reference image alongside text to guide generation. Deferred to a future phase. When implemented, note that DALL-E 3 does not accept image input — will require GPT-4o Vision to describe the image → DALL-E 3, or GPT-4o image generation directly.

</deferred>

---

*Phase: 1-Baseline Generation*
*Context gathered: 2026-05-31*
