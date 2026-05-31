---
phase: 01-baseline-generation
plan: 03
type: execute
wave: 2
depends_on:
  - "01-01"
files_modified:
  - src/ui/__init__.py
  - src/ui/api_key_screen.py
  - src/app.py
autonomous: true
requirements:
  - API-01
must_haves:
  truths:
    - "On first launch with no ~/.env key, the API key setup screen is shown instead of the main view"
    - "User can enter an API key, click Save, and the key is written to ~/.env as OPENAI_API_KEY=<value>"
    - "On subsequent launches the setup screen is not shown — the main view appears directly"
    - "API key is never displayed after being entered (masked input)"
    - "A key that does not start with sk- shows an inline validation error without saving"
  artifacts:
    - path: "src/ui/api_key_screen.py"
      provides: "ApiKeyScreen CTkFrame widget"
      exports: ["ApiKeyScreen"]
    - path: "src/app.py"
      provides: "Updated SpriteMakerApp with _check_api_key_on_start() gating logic"
  key_links:
    - from: "SpriteMakerApp.__init__"
      to: "ApiKeyScreen"
      via: "_check_api_key_on_start() shows ApiKeyScreen if key absent"
      pattern: "_check_api_key_on_start"
    - from: "ApiKeyScreen save callback"
      to: "~/.env"
      via: "write OPENAI_API_KEY=<value> line to Path.home() / '.env'"
      pattern: "Path.home"
user_setup:
  - service: openai
    why: "API key required for all generation features"
    env_vars:
      - name: OPENAI_API_KEY
        source: "platform.openai.com -> API keys -> Create new secret key"
---

<objective>
Build the API key first-run setup screen. When the app launches without a stored key, the
user sees a centered card prompting them to enter their key. After saving, the key is
persisted to ~/.env and the main view is shown.

Purpose: API-01 compliance — a first-time user cannot use any generation feature until
their key is stored. The key is saved to ~/.env (home dir), never the project folder.

Output: src/ui/api_key_screen.py + updated src/app.py with gating logic.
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

<interfaces>
<!-- From Plan 01 (skeleton) — ApiKeyScreen must integrate with this -->

src/app.py (existing):
  class SpriteMakerApp(ctk.CTk):
    result_queue: queue.Queue
    executor: ThreadPoolExecutor
    session_cost: float
    def _poll_queue(self) -> None
    def _dispatch_api_call(self, fn: Callable, *args) -> None
    # Plan 03 adds:
    #   self.api_key: str  (set from ~/.env or from ApiKeyScreen callback)
    #   def _check_api_key_on_start(self) -> None
    #   def _on_api_key_saved(self, key: str) -> None

<!-- New interface this plan creates -->

src/ui/api_key_screen.py exports:
  class ApiKeyScreen(ctk.CTkFrame):
    def __init__(self, master, on_key_saved: Callable[[str], None])
    # on_key_saved is called with the validated key string when user clicks Save
    # The screen writes the key to ~/.env before calling on_key_saved
</interfaces>
</context>

<tasks>

<task type="auto">
  <name>Task 1: ApiKeyScreen widget</name>
  <files>
    src/ui/__init__.py,
    src/ui/api_key_screen.py
  </files>
  <read_first>
    .planning/phases/01-baseline-generation/01-UI-SPEC.md (API Key Setup Screen section:
    layout, 420x240 card, FONT_HEADING, FONT_BODY, FONT_LABEL, FONT_CAPTION, colors,
    copywriting contract for all text strings)
    .planning/phases/01-baseline-generation/01-CONTEXT.md (D-09: key saved to ~/.env)
    .planning/phases/01-baseline-generation/01-01-SUMMARY.md (existing app.py patterns)
  </read_first>
  <action>
    Create src/ui/__init__.py as empty file.

    Create src/ui/api_key_screen.py implementing ApiKeyScreen as a ctk.CTkFrame.
    The widget renders itself as a centered card on the parent window. Key details:

    Visual layout (per UI-SPEC):
    - Outer frame: 420x240px, fg_color="#16213e" (secondary surface), corner_radius=12
    - Title CTkLabel: text="Welcome to Sprite Maker", font=CTkFont(size=18, weight="bold"),
      text_color="#e0e0e0"
    - Body CTkLabel: text from Copywriting Contract: "Paste your OpenAI API key below.
      It will be saved to your home directory and never shared. You can find your key at
      platform.openai.com.", font=CTkFont(size=13, weight="normal"), text_color="#e0e0e0",
      wraplength=380
    - Key entry: CTkEntry, width=360, show="*" (masked), placeholder_text="sk-...",
      font=CTkFont(size=13, weight="normal")
    - Error label: CTkLabel, text="", text_color="#c0392b", font=CTkFont(size=12),
      height=16 (always occupies space to prevent layout shift)
    - Save button: CTkButton, text="Save Key and Continue", fg_color="#e94560",
      hover_color="#0f3460", font=CTkFont(size=12, weight="normal"),
      width=360, height=36, command=self._on_save_clicked

    _on_save_clicked logic:
    - Reads key = self.key_entry.get().strip()
    - Validates: if not key.startswith("sk-") — sets error_label text to "That doesn't
      look like a valid OpenAI key. Keys start with sk-." and returns without saving
    - If valid: writes key to Path.home() / ".env" as line "OPENAI_API_KEY=<key>\n"
      (if file exists, read it and replace/append the OPENAI_API_KEY line; do not delete
      other env vars that may exist)
    - Calls self.on_key_saved(key) callback
    - Do NOT print, log, or display the key value after validation

    Placement: The widget is placed (not packed) in the parent using place(relx=0.5,
    rely=0.5, anchor="center") so it floats centered over the window background.
  </action>
  <verify>
    <automated>cd "C:\Users\yosef wolf\Desktop\sprite_maker" && python -c "from src.ui.api_key_screen import ApiKeyScreen; print('import OK')"</automated>
  </verify>
  <acceptance_criteria>
    - ApiKeyScreen imports without error
    - src/ui/api_key_screen.py does NOT contain any line that prints or logs the API key value
    - The entry widget uses show="*" — confirmed by grep for 'show="*"' in the file
    - Validation rejects a key that does not start with "sk-" (error label text set, on_key_saved not called)
    - Validation accepts "sk-abc123" and writes OPENAI_API_KEY=sk-abc123 to ~/.env
    - If ~/.env already exists with other variables, those lines are preserved after save
    - Error label always occupies layout space (height=16) regardless of whether error is showing
  </acceptance_criteria>
  <done>ApiKeyScreen renders as specified; save writes to ~/.env; invalid keys show inline error.</done>
</task>

<task type="auto">
  <name>Task 2: Wire API key gating into SpriteMakerApp</name>
  <files>
    src/app.py
  </files>
  <read_first>
    src/app.py (read the full file — this task modifies the existing skeleton app)
    .planning/phases/01-baseline-generation/01-CONTEXT.md (D-09 first-run behavior)
    .planning/phases/01-baseline-generation/01-01-SUMMARY.md
  </read_first>
  <action>
    Modify src/app.py to add API key gating. Changes:

    1. Add import: from src.ui.api_key_screen import ApiKeyScreen

    2. In __init__, after window configuration and before _poll_queue starts:
       - self.api_key: str = os.environ.get("OPENAI_API_KEY", "")
       - Call self._check_api_key_on_start()

    3. Add _check_api_key_on_start(self) -> None:
       - If self.api_key is empty string:
         - Instantiate ApiKeyScreen(master=self, on_key_saved=self._on_api_key_saved)
         - Place it centered via screen.place(relx=0.5, rely=0.5, anchor="center")
         - Store as self.api_key_screen = screen
       - Else: do nothing (main view shows normally — Test API button already in place)

    4. Add _on_api_key_saved(self, key: str) -> None:
       - self.api_key = key
       - Re-instantiate DalleClient with new key (self.dalle_client = DalleClient(key))
       - Destroy the api_key_screen: self.api_key_screen.destroy()
       - Update status_label to "API key saved. Ready."

    5. Update the DalleClient instantiation in __init__ to use self.api_key (may be empty
       string on first run — DalleClient can be instantiated with empty key; calls will fail
       until key is set, which is correct behavior)

    Do NOT change the threading model, _poll_queue, or window geometry.
  </action>
  <verify>
    <automated>cd "C:\Users\yosef wolf\Desktop\sprite_maker" && python -c "import src.app; print('import OK')"</automated>
  </verify>
  <acceptance_criteria>
    - src/app.py imports without error after changes
    - _check_api_key_on_start is defined and called in __init__
    - _on_api_key_saved is defined and destroys api_key_screen widget
    - src/app.py does NOT call widget.configure() from any background thread (all updates
      go through result_queue and _poll_queue)
    - Manual test: run with no OPENAI_API_KEY in ~/.env — setup screen appears centered;
      entering "sk-test123" and clicking Save writes the line and replaces screen with main view
  </acceptance_criteria>
  <done>
    App shows setup screen when no key found; after saving, setup screen disappears and
    app is ready for generation.
  </done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| User text input → ~/.env write | Raw key string from CTkEntry; validated before disk write |
| ~/.env read on launch | File in user home dir; loaded via python-dotenv |

## STRIDE Threat Register

| Threat ID | Category | Component | Disposition | Mitigation Plan |
|-----------|----------|-----------|-------------|-----------------|
| T-03-01 | Information Disclosure | ApiKeyScreen._on_save_clicked | mitigate | Key string never printed, logged, or formatted into any output; show="*" on entry widget prevents shoulder-surfing |
| T-03-02 | Tampering | ~/.env write (upsert logic) | mitigate | Read existing file lines, replace OPENAI_API_KEY line only, write back — other env vars preserved; no path traversal possible (hardcoded Path.home() / ".env") |
| T-03-03 | Spoofing | Key format validation | mitigate | Validate key.startswith("sk-") before accepting; display error inline; do not accept empty string |
| T-03-04 | Information Disclosure | Key in memory after app close | accept | Local desktop tool; OS manages process memory; no additional mitigation warranted |
</threat_model>

<verification>
Test 1 — First run (no key):
  1. Delete ~/.env (or rename temporarily)
  2. python main.py
  3. API key setup screen appears centered — PASS
  4. Enter "invalid-key", click Save — error label shows "That doesn't look like a valid OpenAI key." — PASS
  5. Enter "sk-testkey123", click Save — ~/.env written, screen disappears — PASS
  6. python main.py again — setup screen does NOT appear — PASS

Test 2 — Key format validation:
  python -c "
from pathlib import Path
import tempfile, os
# Simulate: does save preserve other vars?
test_env = Path(tempfile.mktemp(suffix='.env'))
test_env.write_text('OTHER_VAR=hello\n')
# Manually test the upsert logic here
"
</verification>

<success_criteria>
- API key setup screen displays when OPENAI_API_KEY is absent from ~/.env
- Setup screen does not display when key is present
- Key written to ~/.env under OPENAI_API_KEY; other variables in ~/.env are preserved
- Invalid key (not starting sk-) shows inline error, does not write to disk
- No API key value appears in any log output, print statement, or widget text after entry
</success_criteria>

<output>
Create .planning/phases/01-baseline-generation/01-03-SUMMARY.md when done.
</output>
