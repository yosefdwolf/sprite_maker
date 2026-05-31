# Architecture Research

**Project:** Sprite Maker
**Researched:** 2026-05-31
**Confidence:** HIGH on structure/async/storage; MEDIUM on cross-frame consistency (depends on OpenAI API capabilities that shift)

---

## Project State Model

**Recommendation: a project folder containing a single `project.json` manifest plus subfolders for assets.**

Do not use SQLite. The data is mostly files (images), not relational records. SQLite adds a dependency and query complexity with no benefit at this scale.

### Folder layout

```
~/sprite_maker_projects/
  my_goblin/
    project.json          ← single source of truth for all project metadata
    masters/              ← high-res PNG outputs from DALL-E (never deleted)
      concept_01.png
      concept_02.png
      baseline.png        ← symlink or copy of whichever concept was locked
    pixel/                ← converted pixel art PNGs (re-generatable from masters)
      baseline_32x32.png
    animations/
      idle/
        frame_000.png     ← approved pixel art frames
        frame_001.png
        frame_002.png
      walk/
        frame_000.png
    sheets/
      idle_sheet.png      ← assembled sprite sheet exports
      idle_sheet.json     ← Godot-compatible metadata (frame size, count, layout)
```

### `project.json` schema

```json
{
  "version": 1,
  "name": "my_goblin",
  "created_at": "2026-05-31T10:00:00Z",
  "settings": {
    "grid_size": 32,
    "palette_size": 16,
    "outline_style": "dark"
  },
  "palette": ["#1a1a2e", "#16213e", "#0f3460", "..."],
  "baseline": {
    "master_path": "masters/baseline.png",
    "pixel_path": "pixel/baseline_32x32.png",
    "locked_at": "2026-05-31T10:05:00Z",
    "generation_prompt": "...",
    "dalle_revised_prompt": "..."
  },
  "animations": {
    "idle": {
      "status": "in_progress",
      "frame_count_target": 4,
      "frames": [
        { "index": 0, "master": "masters/idle_000.png", "pixel": "animations/idle/frame_000.png", "approved": true },
        { "index": 1, "master": "masters/idle_001.png", "pixel": "animations/idle/frame_001.png", "approved": false }
      ]
    }
  }
}
```

**Why this model:**
- The folder is the project — zip it and it's portable
- JSON is human-readable and git-friendly if users want version control
- No separate DB process to manage
- Re-generating pixel art from masters requires only reading files and the palette field — no DB queries
- The `dalle_revised_prompt` field (DALL-E 3 always returns the prompt it actually used) is stored per-baseline and per-frame, which is the primary consistency handle

**Confidence: HIGH** — this is the standard pattern for local creative tools (e.g., Aseprite project files, Krita project folders).

---

## Consistency Strategy (Cross-Frame)

This is the hardest problem in the project. There are three layers to it.

### Layer 1: DALL-E 3 text-only generation (concept phase)

DALL-E 3 does not support true image-to-image generation. The `/images/generations` endpoint takes only a text prompt. The `/images/edits` endpoint (which accepts an image) uses DALL-E 2, not DALL-E 3, and produces noticeably lower quality.

**Consequence:** You cannot pass frame N as a pixel reference and ask for frame N+1. Consistency must come from prompt engineering.

**Confidence: HIGH** — this is a documented API constraint as of the training cutoff. Verify at launch that DALL-E 3 still has no image-in endpoint, as OpenAI adds features frequently.

### Layer 2: Prompt engineering strategy

The revised prompt that DALL-E 3 returns for the baseline image is more reliable than the user's original prompt because DALL-E internally elaborates it. Store and reuse this revised prompt verbatim.

For animation frames, construct the prompt in three layers:

```
[Identity anchor]   "A 32x32 pixel art sprite of {baseline_revised_prompt}."
[Style lock]        "Same palette: {hex_colors_csv}. Same outline weight. Same perspective (orthographic side view). Stardew Valley style."
[Motion delta]      "Frame {N} of {total} of the idle animation. {specific_pose_description}."
[Negative prompt]   Not supported by DALL-E 3 natively — encode as "Avoid: blending, anti-aliasing, gradients, extra limbs."
```

The palette hex list embedded in the prompt is the most powerful consistency lever available without image input. DALL-E 3 will approximate the colors, and then palette quantization in Layer 3 enforces exact compliance.

### Layer 3: Post-processing enforces exact consistency (most important)

**This is where visual consistency is actually guaranteed.** The two-stage pipeline means:

1. DALL-E generates a 1024x1024 PNG (always, that is the minimum size it outputs)
2. Pillow downscales to the target pixel size using `Image.NEAREST` resampling (nearest-neighbor, no blending)
3. Pillow quantizes to the locked palette using `image.quantize(palette=baseline_palette_image, dither=0)`

Step 3 is deterministic. No matter how much color drift DALL-E introduces, the output is mapped to the exact palette locked from the baseline. This is the architectural guarantee the project makes and the reason the two-stage pipeline is the core value proposition.

### GPT-4o Vision as a quality gate

Use GPT-4o vision (not DALL-E) after each pixel art conversion to validate:
- "Does this frame match the style of the baseline? Score 1-10 on: palette match, proportions, outline consistency."
- If score is below threshold, surface to user with the critique so they can regenerate.

This is cheap (~$0.005/call) and catches obvious drift before user approval.

**Practical summary:**
- Prompt engineering: approximate consistency
- Palette quantization: exact color consistency (guaranteed)
- GPT-4o review: catch proportion/style drift before user sees it
- User approval: final gate

---

## Component Boundaries

Four clean layers. No layer calls down more than one level.

```
┌─────────────────────────────────────────────────────┐
│                   UI Layer                          │
│  (tkinter or PyQt — renders state, emits commands)  │
│  ProjectView, ConceptBrowser, FrameApprovalView,    │
│  AnimationManagerView, ExportView                   │
└───────────────────┬─────────────────────────────────┘
                    │ commands / events
┌───────────────────▼─────────────────────────────────┐
│               Application Layer                     │
│  (orchestrates workflows, owns state machine)       │
│  ProjectController, GenerationQueue,                │
│  ApprovalStateMachine, ExportOrchestrator           │
└──────┬───────────────────────┬───────────────────── ┘
       │                       │
┌──────▼──────────┐  ┌─────────▼───────────────────── ┐
│  Generation     │  │  Image Processing Layer         │
│  Layer          │  │  (pure Pillow, no network)      │
│  (OpenAI API)   │  │  PaletteExtractor,              │
│  DalleClient,   │  │  PixelConverter,                │
│  VisionReviewer │  │  SpriteSheetAssembler           │
└──────┬──────────┘  └─────────┬───────────────────── ┘
       │                       │
┌──────▼───────────────────────▼───────────────────── ┐
│               Storage Layer                         │
│  (reads/writes project folder, no business logic)   │
│  ProjectRepository (load/save project.json),        │
│  AssetStore (read/write image files)                │
└─────────────────────────────────────────────────────┘
```

### Key boundary rules

| Rule | Reason |
|------|--------|
| UI layer never calls OpenAI directly | Testability; UI must stay responsive |
| Image Processing layer has zero network calls | Pure functions, easily unit-tested |
| Generation layer knows nothing about files | It returns bytes/PIL Images, never writes |
| Application layer owns all state transitions | Single source of truth for approval state |
| Storage layer never calls Generation layer | Prevents circular deps |

---

## Data Flow

### Concept Generation Flow

```
User types description
  → UI emits GenerateConceptsCommand(prompt, count=5)
  → ProjectController enqueues 5 DalleGenerationTask objects
  → GenerationQueue runs tasks on background thread (one at a time, serially)
  → Each task: DalleClient.generate() → returns PIL Image + revised_prompt
  → Each result: PixelConverter.convert(image, settings) → pixel PIL Image
  → Each result posted to UI thread via queue.Queue + tkinter.after() poll
  → UI renders thumbnail in ConceptBrowser as each arrives (not batch)
```

### Baseline Lock Flow

```
User clicks "Lock This One"
  → UI emits LockBaselineCommand(concept_index)
  → ProjectController:
      - PaletteExtractor.extract(pixel_image, n_colors=settings.palette_size)
      - ProjectRepository.save_baseline(master_img, pixel_img, palette, prompt)
      - Updates project.json
  → UI transitions to AnimationManagerView
```

### Frame Generation Flow

```
User requests animation "idle", 4 frames
  → UI emits StartAnimationCommand("idle", frame_count=4)
  → ApprovalStateMachine enters WAITING_FOR_FRAME_0
  → GenerationQueue enqueues single FrameTask(animation="idle", index=0)
  → Task runs: build prompt from baseline prompt + palette + frame pose description
  → DalleClient.generate() → VisionReviewer.score() → PixelConverter.convert()
  → Result posted to UI → FrameApprovalView shows frame + AI critique score
  → User clicks Approve or Reject
      Approve → ApprovalStateMachine records frame, enqueues index+1 (if more remain)
      Reject  → ApprovalStateMachine re-enqueues index (same frame, regenerate)
  → When all frames approved → ExportOrchestrator.assemble_sheet("idle")
```

---

## Async Handling

**Pattern: Background thread + queue.Queue + tkinter.after() polling loop.**

Do NOT use asyncio with tkinter. Tkinter has its own event loop and cannot be driven by asyncio without a compatibility shim that adds unnecessary complexity for this use case.

### Concrete implementation

```python
# In ProjectController.__init__
self._task_queue: queue.Queue = queue.Queue()
self._result_queue: queue.Queue = queue.Queue()
self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
self._worker_thread.start()

def _worker_loop(self):
    """Runs forever on background thread. Pulls tasks, posts results."""
    while True:
        task = self._task_queue.get()
        if task is None:  # shutdown sentinel
            break
        try:
            result = task.execute()  # blocking OpenAI call, fine here
            self._result_queue.put(Result(task=task, value=result))
        except Exception as e:
            self._result_queue.put(Result(task=task, error=e))

# In UI root window
def _poll_results(self):
    """Called by tkinter.after() every 100ms on main thread."""
    while not self._result_queue.empty():
        result = self._result_queue.get_nowait()
        self._dispatch_result(result)
    self.after(100, self._poll_results)  # reschedule
```

### Why this pattern

| Concern | Answer |
|---------|--------|
| Why not asyncio? | Tkinter is not async-aware; bridging adds shims (asyncio + tkinter via loop.run_in_executor) that are harder to reason about than the thread + queue pattern |
| Why not one thread per request? | OpenAI rate limits; serial execution is safer and simpler for this use case |
| Why daemon=True? | Worker thread dies automatically when main window closes, no cleanup required |
| Why poll at 100ms? | Responsive to human perception (<100ms feels instant), no busy-wait |
| PyQt alternative? | If PyQt6 is chosen instead of tkinter, use QThread + signals/slots instead of queue.Queue — same conceptual separation, different mechanism |

**If PyQt6 is chosen:** Replace `queue.Queue + after()` with `QThread` + `pyqtSignal`. The worker emits signals; the UI slot updates widgets. This is more idiomatic for Qt and handles thread safety automatically.

**Confidence: HIGH** — thread + queue + polling is the canonical Python GUI async pattern documented across CPython, tkinter, and PyQt official sources.

---

## Frame Approval Queue

The approval queue is a state machine, not a literal queue. Only one frame is ever in-flight at a time (by design from the project requirements).

### States

```
IDLE
  │ StartAnimationCommand(name, count)
  ▼
GENERATING_FRAME(animation, index)
  │ frame arrives in result_queue
  ▼
AWAITING_APPROVAL(animation, index, frame_data)
  │ user clicks Approve
  ├──────────────────────── more frames remain?
  │                              YES → GENERATING_FRAME(animation, index+1)
  │                              NO  → ASSEMBLING_SHEET(animation)
  │ user clicks Reject
  ▼
GENERATING_FRAME(animation, index)  ← same index, regenerated
```

### What the state machine stores

```python
@dataclass
class ApprovalState:
    animation_name: str
    total_frames: int
    current_index: int
    pending_frame: FrameData | None   # the frame awaiting user decision
    approved_frames: list[FrameData]  # frames already approved in order
    status: Literal["generating", "awaiting_approval", "assembling", "done"]
```

### Why serial-only (never parallel)

Generating frame N+1 before N is approved would require the consistency prompt for N+1 to reference N — but if the user rejects N, N+1 is now based on a frame that does not exist in the project. Serial generation keeps the causal chain clean.

---

## Sprite Sheet Layout Algorithm

**Recommendation: single horizontal strip per animation, with a JSON sidecar.**

### Layout

```
idle_sheet.png:
┌────────┬────────┬────────┬────────┐
│ frame0 │ frame1 │ frame2 │ frame3 │
└────────┴────────┴────────┴────────┘
Width  = frame_width × frame_count
Height = frame_height (single row)
```

Each animation gets its own sheet file. Do not pack multiple animations into one sheet at this stage — Godot imports individual sheets cleanly, and packing multiple animations requires an atlas metadata format that adds complexity without benefit for an MVP.

### Assembly algorithm

```python
def assemble_sheet(frames: list[PIL.Image], frame_size: tuple[int, int]) -> PIL.Image:
    w, h = frame_size
    sheet = PIL.Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.paste(frame, (i * w, 0))
    return sheet
```

This is 10 lines. No external library needed. Pillow's paste() handles RGBA correctly with transparent backgrounds.

### JSON sidecar (Godot-compatible metadata)

```json
{
  "animation": "idle",
  "frame_width": 32,
  "frame_height": 32,
  "frame_count": 4,
  "fps": 8,
  "layout": "horizontal_strip",
  "sheet_file": "idle_sheet.png"
}
```

Godot's SpriteFrames node can be configured manually using this metadata. A future milestone could auto-generate a `.tres` resource file from it.

### Why not a packed atlas?

Texture packing (e.g., using rectpack or Pillow-based bin packing) is appropriate when multiple animations share one GPU texture for performance. At 32x32 pixel art, texture size is irrelevant — even 20 animations × 8 frames fits in 5120×32 px, well under any GPU limit. Keep it simple.

**Confidence: HIGH** — horizontal strip is the standard Godot sprite sheet format; single-row layout is what AnimatedSprite2D expects from a SpriteFrames resource.

---

## Suggested Build Order

Build in this order to always have something runnable and to validate the core pipeline early.

| Step | What to Build | Why This Order |
|------|--------------|----------------|
| 1 | Storage layer: `ProjectRepository`, `AssetStore`, folder layout | Every other layer depends on being able to save/load projects |
| 2 | Image Processing layer: `PixelConverter`, `PaletteExtractor` | Pure Pillow code, no API key needed, unit-testable immediately |
| 3 | Generation layer: `DalleClient` (single image) | Validate the API integration with a minimal call before building around it |
| 4 | Application layer: `ProjectController` + background thread/queue | Wire storage + generation together without UI |
| 5 | UI: concept browser (generate 5, pick one, lock) | First user-visible workflow; validates the full pipeline end-to-end |
| 6 | Application layer: `ApprovalStateMachine` | State machine is well-defined at this point; build it after the simpler flow works |
| 7 | UI: frame approval view | Depends on state machine |
| 8 | Image Processing layer: `SpriteSheetAssembler` | Last piece; depends on having approved frames |
| 9 | UI: export view + metadata sidecar | Final step; everything else must work first |
| 10 | `VisionReviewer` (GPT-4o quality gate) | Enhancement layer; add after core loop is validated |

The VisionReviewer is deliberately last because it adds latency and cost. Validate that users find the approval flow valuable before adding AI-assisted pre-screening.

---

## Open Questions / Verification Needed

| Question | Status | Action |
|----------|--------|--------|
| Does DALL-E 3 support image input as of ship date? | Unverified at runtime | Check `/images/edits` endpoint and whether DALL-E 3 is available there; if yes, passing the pixel baseline as a reference image is a significant consistency upgrade |
| tkinter vs PyQt6 UI framework decision | Not made in PROJECT.md | PyQt6 gives richer widgets (image thumbnails, custom canvas) at the cost of a larger dependency; tkinter ships with Python but looks dated. Recommend deciding in STACK.md. |
| OpenAI rate limits for DALL-E 3 | Context-dependent on user's tier | Tier 1 is 5 images/minute; serial generation stays under that, but worth surfacing in UI when throttled |
| Godot `.tres` SpriteFrames auto-generation | Out of scope for MVP | If users request it, the JSON sidecar contains all needed data to generate it |
