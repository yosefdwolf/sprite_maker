---
phase: 01-baseline-generation
plan: 04
type: execute
wave: 3
depends_on:
  - "01-01"
  - "01-02"
  - "01-03"
files_modified:
  - src/ui/concept_browser.py
  - src/generation_worker.py
  - src/app.py
autonomous: true
requirements:
  - BASE-01
  - BASE-03
  - BASE-04
  - PIX-01
  - PIX-02
  - API-02
  - API-03
  - API-04
must_haves:
  truths:
    - "User types a description, sees a cost confirmation dialog (~$0.20), confirms, and 5 tiles start loading"
    - "Each tile fills in as its individual DALL-E call completes (progressive reveal, not wait-then-show-all)"
    - "Each tile shows the DALL-E revised_prompt beneath it (truncated to 2 lines)"
    - "Clicking a tile selects it with a 2px accent border; clicking another deselects the previous"
    - "5 More Like This button is disabled until a tile is selected, enabled after selection"
    - "Grid size segmented control shows 32x32, 64x64, 128x128 with 64x64 as default"
    - "Window never freezes during any API call — all 5 parallel calls are on background threads"
    - "Session cost updates in status bar after each tile completes"
  artifacts:
    - path: "src/ui/concept_browser.py"
      provides: "ConceptBrowserFrame: tile grid, prompt input, Generate 5 button, 5 More Like This button, grid size control"
      exports: ["ConceptBrowserFrame"]
    - path: "src/generation_worker.py"
      provides: "GenerationWorker: orchestrates 5 parallel DALL-E calls + GPT-4o vision for 5-more-like-this"
      exports: ["GenerationWorker"]
  key_links:
    - from: "ConceptBrowserFrame _on_generate_clicked"
      to: "GenerationWorker.generate_5"
      via: "app._dispatch_api_call(worker.generate_5, prompt)"
      pattern: "_dispatch_api_call"
    - from: "GenerationWorker.generate_5"
      to: "result_queue"
      via: "result_queue.put({'type': 'tile_result', 'index': i, ...})"
      pattern: "result_queue\\.put"
    - from: "app._poll_queue"
      to: "ConceptBrowserFrame.update_tile"
      via: "browser_frame.update_tile(index, pixel_art, revised_prompt, master_bytes, master_size, master_mode)"
      pattern: "update_tile"
---

<objective>
Build the concept browser: the main generation view where users describe a character,
generate 5 pixel art options with progressive reveal, see revised prompts, and iterate
using "5 More Like This". This is the primary user-facing workflow for Phase 1.

Purpose: First complete vertical slice — text description → API calls → pixel art display
→ iteration. Delivers BASE-01, BASE-03, BASE-04, PIX-01, PIX-02, API-02, API-03, API-04
in a single runnable screen.

Output: src/ui/concept_browser.py + src/generation_worker.py + updated src/app.py to
mount the concept browser as the main view.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/phases/01-baseline-generation/01-CONTEXT.md
@.planning/phases/01-baseline-generation/01-UI-SPEC.md
@.planning/phases/01-baseline-generation/01-01-SUMMARY.md
@.planning/phases/01-baseline-generation/01-02-SUMMARY.md
@.planning/phases/01-baseline-generation/01-03-SUMMARY.md

<interfaces>
<!-- From prior plans — executor must use these directly -->

src/repository.py (Plan 01):
  class ProjectRepository:
    def create(self, name: str) -> Path
    def save_manifest(self, project_root: Path, data: dict) -> None

src/api_client.py (Plan 01):
  class DalleClient:
    def generate_one(self, prompt: str, size: str = "1024x1024") -> tuple[str, str]
      # Returns (image_url, revised_prompt)
    def download_image(self, url: str) -> bytes

src/pixel_converter.py (Plan 02):
  GRID_SIZES: list[str] = ["32x32", "64x64", "128x128"]
  DEFAULT_GRID: str = "64x64"
  class PixelConverter:
    def convert(self, image_bytes: bytes, grid_size: str) -> tuple[Image.Image, Image.Image]
      # Returns (pixel_art_image, master_image)

src/app.py (Plan 01 + Plan 03):
  class SpriteMakerApp(ctk.CTk):
    result_queue: queue.Queue
    executor: ThreadPoolExecutor
    session_cost: float
    api_key: str
    dalle_client: DalleClient
    def _dispatch_api_call(self, fn: Callable, *args) -> None
    def _poll_queue(self) -> None

<!-- New interfaces this plan creates -->

src/generation_worker.py exports:
  DALLE3_COST_PER_IMAGE: float = 0.04  # USD, standard quality 1024x1024

  class GenerationWorker:
    def __init__(
        self,
        dalle_client: DalleClient,
        pixel_converter: PixelConverter,
        result_queue: queue.Queue,
        executor: ThreadPoolExecutor
    )
    def generate_5(self, prompt: str, grid_size: str) -> None
      # Submits 5 DalleClient.generate_one calls to executor in parallel
      # Each call puts {"type": "tile_result", "index": int, "pixel_art": Image,
      #                  "master_bytes": bytes, "revised_prompt": str,
      #                  "cost": float} into result_queue on completion
      # Puts {"type": "generation_complete"} when all 5 done
    def generate_5_more(self, selected_image: Image.Image, grid_size: str) -> None
      # Calls GPT-4o vision to get a new prompt from selected_image
      # Then calls generate_5 with the new prompt
      # Puts {"type": "vision_prompt_ready", "new_prompt": str} into result_queue first

src/ui/concept_browser.py exports:
  class ConceptBrowserFrame(ctk.CTkFrame):
    tile_images: list[Image.Image | None]        # length 5; pixel_art per tile (or None)
    tile_master_bytes: list[bytes | None]         # length 5; raw master image bytes (or None)
    tile_master_sizes: list[tuple[int,int] | None]# length 5; master image size (or None)
    tile_master_modes: list[str | None]           # length 5; master image mode e.g. "RGBA" (or None)
    tile_revised_prompts: list[str | None]         # length 5; revised prompt per tile (or None)
    original_prompt: str                           # the last user-entered prompt
    def __init__(self, master, app: SpriteMakerApp, worker: GenerationWorker,
                 on_baseline_lock: Callable[[int], None])
      # Initialize all four storage lists to [None]*5 in __init__
    def update_tile(self, index: int, pixel_art: Image.Image, revised_prompt: str,
                    master_bytes: bytes, master_size: tuple[int,int], master_mode: str) -> None
      # Called from main thread (via _poll_queue); updates tile display and stores master data
    def set_generating_state(self, is_generating: bool) -> None
      # Disables/enables controls during generation
    def get_selected_index(self) -> int | None
    def get_selected_image(self) -> Image.Image | None
    def get_grid_size(self) -> str
</interfaces>
</context>

<tasks>

<task type="auto">
  <name>Task 1: GenerationWorker — parallel DALL-E + GPT-4o vision orchestration</name>
  <files>
    src/generation_worker.py
  </files>
  <read_first>
    CLAUDE.md (DALL-E 3 n=1 constraint, ThreadPoolExecutor pattern, GPT-4o vision endpoint)
    .planning/phases/01-baseline-generation/01-CONTEXT.md (D-02 parallel calls, D-03 GPT-4o
    Vision for 5-more-like-this, D-04 GPT-4o runs on background thread, D-08 threading model)
    src/api_client.py (DalleClient interface — read the actual file)
    src/pixel_converter.py (PixelConverter interface — read the actual file)
  </read_first>
  <action>
    Create src/generation_worker.py implementing GenerationWorker as specified in the
    interfaces block.

    DALLE3_COST_PER_IMAGE = 0.04  (standard quality 1024x1024)

    generate_5(prompt, grid_size):
    - Build a pixel-art focused DALL-E prompt by wrapping the user prompt:
      full_prompt = f"2D pixel art game sprite, {prompt}, Stardew Valley style, clean outlines, limited palette, transparent background, white background" (game-dev framing per SUMMARY.md P3 to reduce safety rewrites)
    - Submit 5 futures to self.executor via self.executor.submit(_generate_single, i, full_prompt, grid_size) for i in range(5)
    - Each _generate_single(index, prompt, grid_size) call:
      - Calls self.dalle_client.generate_one(prompt) to get (url, revised_prompt)
      - Calls self.dalle_client.download_image(url) to get raw bytes
      - Calls self.pixel_converter.convert(image_bytes, grid_size) to get (pixel_art, master)
      - Puts {"type": "tile_result", "index": index, "pixel_art": pixel_art,
              "master_bytes": master.tobytes(), "master_size": master.size,
              "master_mode": master.mode, "revised_prompt": revised_prompt,
              "cost": DALLE3_COST_PER_IMAGE} into self.result_queue
      - On any exception: puts {"type": "tile_error", "index": index, "error": str(e)}
    - After all 5 futures complete (use concurrent.futures.as_completed):
      puts {"type": "generation_complete"} into result_queue

    generate_5_more(selected_image, grid_size):
    - Encodes selected_image (PIL Image) to base64 PNG:
      buf = io.BytesIO(); selected_image.save(buf, "PNG"); b64 = base64.b64encode(buf.getvalue()).decode()
    - Calls self.dalle_client.vision_prompt(b64, instruction) where instruction is:
      "You are a pixel art style analyst for a 2D game sprite tool. Analyze this pixel art sprite and write a DALL-E 3 image generation prompt (max 200 words) that would generate 5 similar sprites. Focus on: character type, color palette description, clothing/accessories, body proportions, art style. Frame it as a game asset generation request. Return only the prompt, no preamble."
    - vision_prompt() is defined on DalleClient (Plan 01); do NOT instantiate a bare openai
      client here — use self.dalle_client exclusively
    - Stores the returned string as new_prompt
    - Puts {"type": "vision_prompt_ready", "new_prompt": new_prompt} into result_queue
    - Then calls generate_5(new_prompt, grid_size) immediately (on same background thread)

    Key constraint: generate_5 and generate_5_more are NOT called directly — they are
    dispatched via app._dispatch_api_call. The methods themselves run on background threads.
    Do NOT call any tkinter widget methods from within GenerationWorker.
  </action>
  <verify>
    <automated>cd "C:\Users\yosef wolf\Desktop\sprite_maker" && python -c "from src.generation_worker import GenerationWorker, DALLE3_COST_PER_IMAGE; print('import OK'); print(f'cost per image: {DALLE3_COST_PER_IMAGE}')"</automated>
  </verify>
  <acceptance_criteria>
    - GenerationWorker imports without error
    - DALLE3_COST_PER_IMAGE == 0.04
    - generate_5 dispatches exactly 5 futures to executor (not sequential calls)
    - Each future puts a dict with keys "type", "index", "pixel_art", "master_bytes",
      "revised_prompt", "cost" into result_queue on success
    - On exception, puts dict with keys "type"="tile_error", "index", "error"
    - generate_5_more uses model="gpt-4o" for vision analysis
    - No widget method calls anywhere in this file (no .configure, no .pack, no .place)
    - src/generation_worker.py does NOT import customtkinter or tkinter
  </acceptance_criteria>
  <done>GenerationWorker imports cleanly; no tkinter imports; interfaces match spec.</done>
</task>

<task type="auto">
  <name>Task 2: ConceptBrowserFrame — tile grid, controls, and cost dialog</name>
  <files>
    src/ui/concept_browser.py,
    src/app.py
  </files>
  <read_first>
    .planning/phases/01-baseline-generation/01-UI-SPEC.md (FULL FILE — every widget spec,
    color value, font, spacing, copywriting, interaction state table)
    src/app.py (read current state — this task adds concept browser mounting)
    src/generation_worker.py (read the file just created in Task 1)
    .planning/phases/01-baseline-generation/01-CONTEXT.md (D-02, D-03, D-05, D-10, D-11, D-12)
  </read_first>
  <action>
    Create src/ui/concept_browser.py implementing ConceptBrowserFrame as specified in
    the interfaces block. This is the main generation view widget.

    Layout (per UI-SPEC ASCII diagram):
    - TOOLBAR row (48px): CTkSegmentedButton for grid size (left), CTkLabel "Project:" + CTkEntry for project name (right)
    - PROMPT BAR row (64px): CTkEntry full-width minus button, CTkButton "Generate 5"
    - TILE GRID area (~660px): 5 TileCard frames in a horizontal row with 16px gaps; beneath each tile: CTkLabel for revised_prompt; beneath that: row of per-tile buttons
    - ACTION ROW: CTkButton "5 More Like This" (disabled until selection) + CTkButton "Lock Baseline" (disabled until selection)
    - STATUS BAR (32px): pinned to window bottom, left label for session cost, right label for last action

    TileCard internal structure (implement as a method or nested widget, not a separate class):
    - CTkFrame: 256x256, border_width=2, border_color="#2a2a4e", fg_color="#16213e"
    - Contains a CTkLabel that shows either empty-state text or a CTkImage
    - Empty state: text="Your options will appear here", text_color="#888888", font=FONT_CAPTION
    - Loading state: text="Generating...", text_color="#888888"
    - Click handler on the frame: calls _on_tile_clicked(index)

    Font constants (define at module level, not inside __init__):
    - FONT_HEADING = CTkFont(size=18, weight="bold")
    - FONT_BODY = CTkFont(size=13, weight="normal")
    - FONT_LABEL = CTkFont(size=12, weight="normal")
    - FONT_CAPTION = CTkFont(size=12, weight="normal")

    _on_tile_clicked(index):
    - Sets self.selected_index = index
    - Updates all tile borders: selected gets border_color="#e94560"; others get "#2a2a4e"
    - Enables "5 More Like This" and "Lock Baseline" buttons

    _on_generate_clicked():
    - Reads prompt from prompt_entry; if empty, returns (button stays disabled)
    - Shows cost confirmation CTkToplevel (modal, 360x160):
      Title: "Confirm Generation"
      Body: f"This will generate 5 images using DALL-E 3. Estimated cost: ~$0.20. Continue?"
      Buttons: "Don't Generate" (secondary, fg_color="#16213e") + "Generate Images" (accent, fg_color="#e94560")
      Modal behavior: toplevel.grab_set(); wait for user response via StringVar or boolean flag
    - On "Generate Images": sets generating state (disables all controls), puts all 5 tile
      states to "Generating...", calls app._dispatch_api_call(worker.generate_5, prompt, grid_size)
    - On "Don't Generate": closes dialog, no action

    _on_5_more_clicked():
    - Shows same cost confirm dialog (same copy)
    - On confirm: calls app._dispatch_api_call(worker.generate_5_more, self.get_selected_image(), self.get_grid_size())

    update_tile(index, pixel_art, revised_prompt, master_bytes, master_size, master_mode):
    - Creates CTkImage(light_image=pixel_art, dark_image=pixel_art, size=(256,256))
    - Updates tile CTkLabel with image=ctk_image, text=""
    - Updates revised_prompt CTkLabel: use CTkLabel(wraplength=256, max_lines=2) so long
      prompts wrap naturally — do NOT truncate to a fixed character count
    - Stores pixel_art in self.tile_images[index]
    - Stores master_bytes in self.tile_master_bytes[index]
    - Stores master_size in self.tile_master_sizes[index]
    - Stores master_mode in self.tile_master_modes[index]
    - Stores revised_prompt in self.tile_revised_prompts[index]
    All five storage lists are initialized to [None]*5 in __init__ before any tiles load.
    In __init__, add:
    - self.tile_images: list = [None]*5
    - self.tile_master_bytes: list = [None]*5
    - self.tile_master_sizes: list = [None]*5
    - self.tile_master_modes: list = [None]*5
    - self.tile_revised_prompts: list = [None]*5
    - self.original_prompt: str = ""
    Also store the prompt in _on_generate_clicked: self.original_prompt = prompt_entry.get().strip()

    poll_queue result handling (add to app._poll_queue in src/app.py):
    - "tile_result": call browser_frame.update_tile(
          index, pixel_art, revised_prompt,
          master_bytes=msg["master_bytes"],
          master_size=msg["master_size"],
          master_mode=msg["master_mode"]
        );
      update session_cost += cost; update status bar left label "Session cost: $X.XX";
      update status bar right "Generating image {done_count} of 5..."
    - "generation_complete": call browser_frame.set_generating_state(False);
      update status bar right "5 images generated"
    - "tile_error": update that tile to show error text in red; update status bar right
      "Error — last generation failed"
    - "vision_prompt_ready": update status bar right "Analyzing style..."

    Mounting in src/app.py:
    - After _check_api_key_on_start, create self.pixel_converter = PixelConverter()
    - Create self.generation_worker = GenerationWorker(dalle_client, pixel_converter,
      result_queue, executor)
    - Create self.browser_frame = ConceptBrowserFrame(self, app=self, worker=self.generation_worker,
      on_baseline_lock=self._on_baseline_lock_requested)
    - Place browser_frame filling the window: browser_frame.pack(fill="both", expand=True)
    - Add stub _on_baseline_lock_requested(index: int) -> None that just logs to status bar
      "Lock baseline: Plan 05 will implement this"
    - Remove the old skeleton "Test API" button

    Session cost formatting: always display as "$X.XX" (2 decimal places). Initialize to "$0.00".
  </action>
  <verify>
    <automated>cd "C:\Users\yosef wolf\Desktop\sprite_maker" && python -c "from src.ui.concept_browser import ConceptBrowserFrame; import inspect; src = inspect.getsource(ConceptBrowserFrame); assert 'tile_images' in src, 'tile_images missing'; assert 'grab_set' in src, 'grab_set missing (cost dialog not modal)'; assert '256' in src, 'tile size 256 missing'; assert 'wraplength' in src, 'wraplength missing on revised_prompt label'; assert 'max_lines' in src, 'max_lines missing on revised_prompt label'; print('structural PASS')"</automated>
  </verify>
  <acceptance_criteria>
    - ConceptBrowserFrame imports without error
    - src/ui/concept_browser.py does NOT call widget.configure() or any CTk method from
      a background thread (all updates go through update_tile called by _poll_queue)
    - "Generate 5" button is disabled when prompt_entry is empty (verify by checking
      command logic or textvariable trace)
    - "5 More Like This" button is disabled at init (state="disabled") and enabled only
      after _on_tile_clicked
    - "Lock Baseline" button is disabled at init and enabled only after _on_tile_clicked
    - Grid size segmented control default value is "64×64"
    - Cost confirmation dialog uses grab_set() for modal behavior
    - update_tile creates CTkImage with size=(256,256) — grep confirms "size=(256, 256)"
      or "size=(256,256)"
    - Session cost in status bar formatted as "$X.XX" with 2 decimal places
    - revised_prompt CTkLabel uses wraplength=256 and max_lines=2 (no hard character truncation)
    - Running python main.py opens the full concept browser view (no crash, no import error)
  </acceptance_criteria>
  <done>
    Main window shows the full concept browser. Generate 5 works end-to-end: tiles fill
    in progressively, revised prompts appear beneath each tile, session cost updates.
    "5 More Like This" triggers GPT-4o vision analysis then new generation round.
  </done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| User prompt text → DALL-E API | User-typed prompt; no server-side sanitization needed (OpenAI handles safety) |
| GPT-4o vision response → new DALL-E prompt | AI-generated text from GPT-4o used as next prompt; content is game-dev framed |
| DALL-E response URL → image bytes → disk | URL from OpenAI API response; downloaded over HTTPS |

## STRIDE Threat Register

| Threat ID | Category | Component | Disposition | Mitigation Plan |
|-----------|----------|-----------|-------------|-----------------|
| T-04-01 | Elevation of Privilege | cost_confirmation dialog | accept | Dialog is the only cost guard; user can dismiss and not confirm; no additional circuit breaker in v1 (accepted per planning constraints) |
| T-04-02 | Information Disclosure | api_key in GenerationWorker | mitigate | Worker receives DalleClient instance, not raw api_key string; key never passes through worker layer |
| T-04-03 | Denial of Service | 5 parallel ThreadPoolExecutor calls | accept | max_workers=6 cap set in Plan 01; DALL-E rate limits (5 IPM) handled in Plan 06 (rate limit plan); note for now |
| T-04-04 | Tampering | Image bytes from download_image | mitigate | Content-Type validation in DalleClient.download_image (Plan 01); rejects non-image/* responses |
| T-04-05 | Tampering | Project name in toolbar CTkEntry | mitigate | ProjectRepository.create validates against r'^[a-zA-Z0-9_-]+$' before creating any path (Plan 01) |
</threat_model>

<verification>
Manual end-to-end concept browser test:
1. python main.py (with valid OPENAI_API_KEY in ~/.env)
2. App opens — full concept browser visible, 5 empty tiles showing "Your options will appear here"
3. Type "A tiny wizard in blue robes" in prompt entry — "Generate 5" button enables
4. Click "Generate 5" — cost confirm dialog appears with "~$0.20" text
5. Click "Generate Images" — all 5 tiles show "Generating...", controls disabled, window draggable
6. Watch tiles fill in one by one (progressive reveal) — each showing pixel art + revised_prompt
7. Session cost increments by $0.04 per tile in status bar
8. Click a tile — border turns red (#e94560), "5 More Like This" and "Lock Baseline" enable
9. Click "5 More Like This" — cost dialog appears, confirm — new round of 5 tiles generates
10. Verify window never freezes during any step
</verification>

<success_criteria>
- python main.py launches with full concept browser (no skeleton test button)
- 5 parallel DALL-E calls run without freezing the window
- Tiles update progressively via result_queue poll — not all at once
- revised_prompt displayed beneath each tile
- Session cost updates in status bar after each tile
- "5 More Like This" flow: GPT-4o analyzes selected image → generates 5 new variants
- All controls disable during generation and re-enable on completion
</success_criteria>

<output>
Create .planning/phases/01-baseline-generation/01-04-SUMMARY.md when done.
</output>
