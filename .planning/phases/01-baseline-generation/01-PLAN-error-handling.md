---
phase: 01-baseline-generation
plan: 06
type: execute
wave: 5
depends_on:
  - "01-04"
  - "01-05"
files_modified:
  - src/generation_worker.py
  - src/ui/concept_browser.py
autonomous: true
requirements:
  - API-02
must_haves:
  truths:
    - "A RateLimitError from DALL-E shows a countdown timer in the status bar and retries automatically"
    - "A general API error (network, auth) shows the error message in the tile and status bar"
    - "Rate limit retry does not freeze the window — it runs on the background thread"
    - "After retry succeeds, the tile fills in normally"
    - "Session cost is not incremented for failed calls"
  artifacts:
    - path: "src/generation_worker.py"
      provides: "Updated _generate_single with RateLimitError retry + countdown"
      exports: ["GenerationWorker"]
  key_links:
    - from: "GenerationWorker._generate_single RateLimitError handler"
      to: "result_queue"
      via: "puts {'type': 'rate_limit', 'retry_after': int, 'index': int} each second"
      pattern: "rate_limit"
---

<objective>
Add resilient error handling for rate limits and API failures. Rate limit errors show
a countdown timer via queue messages; the retry runs on the background thread without
blocking the UI.

Purpose: DALL-E 3 rate limits (5 images per minute for Tier 1) are hit during normal use
when generating 5 options rapidly. Without handling, the app silently fails. This plan
makes failures transparent and recoverable.

Output: Updated GenerationWorker with retry logic + countdown messaging; updated
ConceptBrowserFrame to render error states in tiles.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/phases/01-baseline-generation/01-CONTEXT.md
@.planning/phases/01-baseline-generation/01-04-SUMMARY.md
@.planning/research/SUMMARY.md

<interfaces>
<!-- From Plan 04 — read the actual files -->

result_queue message types already defined in Plan 04:
  {"type": "tile_result", ...}
  {"type": "tile_error", "index": int, "error": str}
  {"type": "generation_complete"}

New message types this plan adds:
  {"type": "rate_limit_countdown", "index": int, "seconds_remaining": int}
    # Put once per second during retry wait period
  {"type": "tile_retry_started", "index": int}
    # Put when retry attempt begins after waiting
</interfaces>
</context>

<tasks>

<task type="auto">
  <name>Task 1: Rate limit retry and error message wiring</name>
  <files>
    src/generation_worker.py,
    src/ui/concept_browser.py
  </files>
  <read_first>
    src/generation_worker.py (read full file — modifying _generate_single)
    src/ui/concept_browser.py (read full file — adding rate_limit_countdown and
    tile_retry_started handling)
    .planning/research/SUMMARY.md (DALL-E 3 rate limit note: 5 IPM Tier 1)
    CLAUDE.md (OpenAI SDK 1.x error types: openai.RateLimitError)
  </read_first>
  <action>
    Update src/generation_worker.py _generate_single method to add retry logic:

    Wrap the generate_one call in a retry loop (max 2 attempts):
    - Attempt 1: call self.dalle_client.generate_one(prompt)
    - If openai.RateLimitError is raised:
      - Extract retry_after seconds from the exception; if not available, default to 60
      - Put {"type": "rate_limit_countdown", "index": index, "seconds_remaining": retry_after}
        into result_queue
      - Sleep loop: for each second from retry_after down to 1:
        - time.sleep(1)
        - Put {"type": "rate_limit_countdown", "index": index, "seconds_remaining": countdown_val}
      - Put {"type": "tile_retry_started", "index": index} into result_queue
      - Attempt 2: call generate_one again
      - If second attempt also raises: put tile_error with "Rate limit exceeded. Try again later."
        do NOT increment cost; re-raise so generate_5's as_completed loop handles it
    - If any other exception (openai.AuthenticationError, requests.ConnectionError, etc.):
      - Put {"type": "tile_error", "index": index, "error": str(e)} into result_queue
      - Do NOT put cost into the tile_error dict (cost only goes in tile_result)

    Update src/ui/concept_browser.py to add display handling for new message types.
    Add to the message routing in app._poll_queue (edit the poll_queue result handling
    block that was added to app.py in Plan 04):

    For "rate_limit_countdown": call browser_frame.show_tile_countdown(index, seconds_remaining)
    For "tile_retry_started": call browser_frame.show_tile_retrying(index)

    Add these two methods to ConceptBrowserFrame:

    show_tile_countdown(index: int, seconds_remaining: int) -> None:
    - Updates the tile's CTkLabel to show text f"Rate limited\nRetrying in {seconds_remaining}s..."
    - text_color="#888888" (muted text, not red — it's informational, not a failure yet)
    - Updates status bar right: f"Rate limit — retrying tile {index+1} in {seconds_remaining}s"

    show_tile_retrying(index: int) -> None:
    - Updates tile CTkLabel to text "Retrying...", text_color="#888888"

    For "tile_error" (already handled in Plan 04 — verify and update if needed):
    - Tile CTkLabel text: "Generation failed", text_color="#c0392b" (destructive red)
    - Status bar right: "Error — last generation failed" (per UI-SPEC copywriting)

    Note: show_tile_countdown and show_tile_retrying are called from _poll_queue on the
    main thread — safe to call widget.configure() from these methods.
  </action>
  <verify>
    <automated>cd "C:\Users\yosef wolf\Desktop\sprite_maker" && python -c "from src.generation_worker import GenerationWorker; import inspect; src = inspect.getsource(GenerationWorker); assert 'RateLimitError' in src; assert 'rate_limit_countdown' in src; print('PASS')"</automated>
  </verify>
  <acceptance_criteria>
    - RateLimitError is imported and caught in _generate_single
    - rate_limit_countdown message is put into queue once per second during wait
    - seconds_remaining starts at retry_after (or 60 if not available) and counts down
    - tile_retry_started message is put before the second attempt
    - Second attempt failure puts tile_error with no cost field
    - time.sleep is called on the background thread (never on the main thread)
    - show_tile_countdown updates tile label text containing "Retrying in {N}s"
    - show_tile_retrying updates tile label to "Retrying..."
    - tile_error renders with text_color="#c0392b" in the tile
    - src/generation_worker.py does NOT import tkinter (no UI dependency in worker)
  </acceptance_criteria>
  <done>
    Rate limit retry is transparent: countdown shows in tile and status bar, retry runs
    on background thread, tile fills in normally if retry succeeds.
  </done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| RateLimitError.response headers | retry-after header from OpenAI; numeric value used for sleep duration |

## STRIDE Threat Register

| Threat ID | Category | Component | Disposition | Mitigation Plan |
|-----------|----------|-----------|-------------|-----------------|
| T-06-01 | Denial of Service | Unbounded retry loop | mitigate | Max 2 attempts hard-coded; after second failure puts tile_error and exits; no infinite retry |
| T-06-02 | Denial of Service | retry_after value from API | mitigate | Cap sleep at 120 seconds maximum: retry_after = min(int(retry_after or 60), 120) |
| T-06-03 | Information Disclosure | Error message content | accept | str(e) from OpenAI SDK error is surfaced to user; acceptable for developer-targeted tool; no credentials in standard OpenAI error messages |
</threat_model>

<verification>
Simulated rate limit test (does not require real API call):
  python -c "
import queue, concurrent.futures, time
from unittest.mock import MagicMock, patch
import openai

q = queue.Queue()
executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)

# Patch DalleClient to raise RateLimitError on first call, succeed on second
call_count = [0]
def fake_generate(*args, **kwargs):
    call_count[0] += 1
    if call_count[0] == 1:
        raise openai.RateLimitError('rate limit', response=MagicMock(), body={})
    return ('http://example.com/img.png', 'revised prompt')

from src.generation_worker import GenerationWorker
from src.api_client import DalleClient
from src.pixel_converter import PixelConverter

mock_client = MagicMock(spec=DalleClient)
mock_client.generate_one.side_effect = fake_generate
mock_client.download_image.return_value = b'fake bytes'

mock_converter = MagicMock(spec=PixelConverter)
from PIL import Image
mock_converter.convert.return_value = (Image.new('RGBA', (64,64)), Image.new('RGBA', (1024,1024)))

worker = GenerationWorker(mock_client, mock_converter, q, executor)
# Run one call synchronously to test error path
try:
    worker._generate_single(0, 'test prompt', '64x64')
except:
    pass
msgs = []
while not q.empty():
    msgs.append(q.get_nowait()['type'])
print('Messages:', msgs)
assert 'rate_limit_countdown' in msgs or 'tile_error' in msgs
print('PASS')
"

Verify no freeze: run python main.py, generate 5 images in rapid succession twice — window
should remain draggable during any rate limit countdown.
</verification>

<success_criteria>
- RateLimitError caught; countdown messages emitted to queue (one per second)
- Retry happens after countdown without any UI thread sleep
- Window stays responsive during countdown (all sleep on background thread)
- Second failure shows tile error in red; cost not charged for failed tiles
- General API errors (non-rate-limit) show error text in tile immediately
</success_criteria>

<output>
Create .planning/phases/01-baseline-generation/01-06-SUMMARY.md when done.
</output>
