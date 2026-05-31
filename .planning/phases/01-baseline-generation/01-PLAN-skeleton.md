---
phase: 01-baseline-generation
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - main.py
  - requirements.txt
  - .env.example
  - src/__init__.py
  - src/repository.py
  - src/api_client.py
  - src/app.py
autonomous: true
requirements:
  - BASE-01
  - API-01
  - API-02
deferred:
  - BASE-02: Reference image upload deferred per CONTEXT.md D-01. No file picker, no image input path in Phase 1.
must_haves:
  truths:
    - "python main.py opens a 1400x900 dark-theme window titled Sprite Maker without crashing"
    - "A background-thread DALL-E 3 call completes without freezing the window"
    - "The downloaded image is saved to disk in the project folder"
    - "project.json manifest is written with correct fields"
    - "The UI status label updates via queue.Queue + tkinter.after — never from the background thread directly"
  artifacts:
    - path: "src/repository.py"
      provides: "ProjectRepository.create(), ProjectRepository.save_manifest()"
      exports: ["ProjectRepository"]
    - path: "src/api_client.py"
      provides: "DalleClient.generate_one() returning (url, revised_prompt)"
      exports: ["DalleClient"]
    - path: "src/app.py"
      provides: "SpriteMakerApp (CTk subclass), _poll_queue(), _dispatch_api_call()"
      exports: ["SpriteMakerApp"]
    - path: "main.py"
      provides: "entry point: load_dotenv(), SpriteMakerApp().mainloop()"
  key_links:
    - from: "src/app.py _dispatch_api_call"
      to: "ThreadPoolExecutor"
      via: "executor.submit(callable)"
      pattern: "executor\\.submit"
    - from: "ThreadPoolExecutor worker"
      to: "queue.Queue"
      via: "result_queue.put(result)"
      pattern: "result_queue\\.put"
    - from: "src/app.py _poll_queue"
      to: "UI label"
      via: "app.after(100, self._poll_queue)"
      pattern: "after\\(100"
---

<objective>
Build the Walking Skeleton: project folder structure, repository, DALL-E client, and the
threading scaffold that proves all layers connect. This plan is the foundation every
subsequent plan builds on.

Purpose: Validate that CustomTkinter + ThreadPoolExecutor + queue.Queue + openai SDK all
work together correctly before any feature-complete UI is built on top.

Output: A runnable main.py with a skeleton test button that makes a real DALL-E 3 call on
a background thread and saves the result to disk — without freezing the window.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/phases/01-baseline-generation/01-CONTEXT.md
@.planning/phases/01-baseline-generation/01-SKELETON.md
@CLAUDE.md

<interfaces>
<!-- Contracts established by this plan. Later plans import these directly. -->

src/repository.py exports:
  class ProjectRepository:
    BASE_DIR: Path = Path.home() / "sprite_maker_projects"
    def create(self, name: str) -> Path
      # Creates ~/sprite_maker_projects/{name}/ + subfolders + empty project.json
      # Returns project root Path. Raises ValueError if name fails validation.
    def save_manifest(self, project_root: Path, data: dict) -> None
      # Writes data as JSON to project_root/project.json (utf-8, indent=2)
    def load_manifest(self, project_root: Path) -> dict
      # Reads and returns project.json as dict

src/api_client.py exports:
  class DalleClient:
    def __init__(self, api_key: str)
    def generate_one(self, prompt: str, size: str = "1024x1024") -> tuple[str, str]
      # Returns (image_url, revised_prompt). Raises openai.RateLimitError on 429.
    def download_image(self, url: str) -> bytes
      # Downloads image bytes via requests.get over HTTPS. Raises ValueError if
      # Content-Type is not image/*.
    def vision_prompt(self, image_b64: str, instruction: str) -> str
      # Calls GPT-4o with the base64-encoded PNG and instruction text.
      # Returns the text response (new DALL-E prompt) stripped of whitespace.
      # Uses model="gpt-4o", messages with image_url content block.

src/app.py exports:
  class SpriteMakerApp(ctk.CTk):
    result_queue: queue.Queue
    executor: ThreadPoolExecutor
    session_cost: float
    dalle_client: DalleClient  # Persistent instance; set in __init__ via self.dalle_client = DalleClient(api_key)
    def _poll_queue(self) -> None
      # Called via self.after(100, self._poll_queue). Drains result_queue.
    def _dispatch_api_call(self, fn: Callable, *args) -> None
      # Submits fn(*args) to executor; fn must put result into result_queue.
</interfaces>
</context>

<tasks>

<task type="auto">
  <name>Task 1: Project scaffold and repository module</name>
  <files>
    requirements.txt,
    .env.example,
    src/__init__.py,
    src/repository.py
  </files>
  <read_first>
    CLAUDE.md (tech stack decisions — exact library versions and what NOT to use)
    .planning/phases/01-baseline-generation/01-CONTEXT.md (D-06, D-07 project folder/JSON schema)
  </read_first>
  <action>
    Create requirements.txt listing: customtkinter>=5.0, Pillow>=10.0, openai>=1.30,
    python-dotenv>=1.0, requests>=2.0. No other packages.

    Create .env.example with a single line: OPENAI_API_KEY=sk-your-key-here. This file IS
    committed; the real .env (in home dir) is not.

    Create src/__init__.py as an empty file to make src a package.

    Create src/repository.py implementing ProjectRepository as specified in the interfaces
    block above. Key implementation details:
    - BASE_DIR = Path.home() / "sprite_maker_projects" (not a project-local path)
    - create(name) must validate name with regex r'^[a-zA-Z0-9_-]+$' and raise ValueError
      with message "Project name must contain only letters, numbers, hyphens, and underscores."
      if it does not match (per UI-SPEC validation rule and D-06)
    - create(name) creates subfolders: masters/, pixel/, animations/, sheets/
    - create(name) writes an initial project.json with fields: name (str), grid_size (str,
      default "64x64"), created (ISO-8601 UTC timestamp), baseline_pixel_path (null),
      baseline_master_path (null), description (null), revised_prompt (null),
      session_cost_log (empty list)
    - save_manifest writes with json.dump(..., indent=2, ensure_ascii=False)
    - No external dependencies beyond stdlib (pathlib, json, re, datetime)
  </action>
  <verify>
    <automated>cd "C:\Users\yosef wolf\Desktop\sprite_maker" && python -c "from src.repository import ProjectRepository; r = ProjectRepository(); p = r.create('test-skeleton'); import json; d = json.loads((p / 'project.json').read_text()); assert d['name'] == 'test-skeleton'; assert (p / 'masters').is_dir(); print('PASS')"</automated>
  </verify>
  <acceptance_criteria>
    - requirements.txt exists and contains exactly these packages: customtkinter, Pillow, openai, python-dotenv, requests
    - .env.example contains the line OPENAI_API_KEY=sk-your-key-here
    - src/repository.py: ProjectRepository.create("test-skeleton") creates ~/sprite_maker_projects/test-skeleton/ with masters/, pixel/, animations/, sheets/ subdirs
    - project.json contains keys: name, grid_size, created, baseline_pixel_path, baseline_master_path, description, revised_prompt, session_cost_log
    - create("invalid name!") raises ValueError
    - load_manifest returns the same dict that save_manifest wrote
  </acceptance_criteria>
  <done>Repository module passes inline verify command; all acceptance criteria met.</done>
</task>

<task type="auto">
  <name>Task 2: DALL-E client and threading scaffold</name>
  <files>
    src/api_client.py,
    src/app.py,
    main.py
  </files>
  <read_first>
    CLAUDE.md (OpenAI SDK 1.x patterns, DALL-E 3 endpoint, what NOT to use)
    .planning/phases/01-baseline-generation/01-CONTEXT.md (D-08 threading requirement, D-09 API key)
    .planning/phases/01-baseline-generation/01-UI-SPEC.md (window spec: 1400x900, dark mode, dark-blue theme, color hex values)
  </read_first>
  <action>
    Create src/api_client.py implementing DalleClient as specified in the interfaces block.
    Key implementation details:
    - Constructor stores api_key and creates openai.OpenAI(api_key=api_key) client instance
    - generate_one calls client.images.generate(model="dall-e-3", prompt=prompt, n=1,
      size=size, response_format="url") — n=1 is mandatory (DALL-E 3 does not support n>1)
    - Returns (response.data[0].url, response.data[0].revised_prompt)
    - download_image calls requests.get(url, timeout=30) with stream=False, checks
      response.headers["Content-Type"].startswith("image/"), raises ValueError if not,
      returns response.content as bytes
    - vision_prompt(image_b64, instruction): calls client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": [
          {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_b64}"}},
          {"type": "text", "text": instruction}
        ]}]
      ) and returns response.choices[0].message.content.strip()
    - Do NOT log or print the api_key anywhere in this file

    Create src/app.py implementing SpriteMakerApp as specified in the interfaces block.
    This is the skeleton version only — a minimal window with one test button. Key details:
    - Subclasses ctk.CTk
    - __init__ calls: ctk.set_appearance_mode("dark"), ctk.set_default_color_theme("dark-blue")
    - Window: title("Sprite Maker"), geometry("1400x900"), resizable(False, False)
    - Creates self.result_queue = queue.Queue()
    - Creates self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=6)
    - session_cost: float = 0.0
    - Accepts api_key: str as constructor argument and creates
      self.dalle_client = DalleClient(api_key) as a persistent instance attribute.
      Store api_key as self.api_key as well so Plan 03 (API key setup) can update it.
      Both attributes are set in __init__ before the window is shown.
    - Skeleton UI: a CTkLabel status_label at the top showing "Ready", and a CTkButton
      "Test API" that calls _dispatch_api_call
    - _dispatch_api_call(fn, *args): calls self.executor.submit(fn, *args); the submitted
      fn is responsible for putting a result dict into self.result_queue
    - _poll_queue: drains result_queue with result_queue.get_nowait() in a try/except
      queue.Empty block, updates status_label.configure(text=...) for each result, then
      calls self.after(100, self._poll_queue) to reschedule
    - _poll_queue is started in __init__ via self.after(100, self._poll_queue)
    - The "Test API" button's command triggers a background worker that calls
      DalleClient.generate_one with a fixed test prompt, downloads the image, saves it to
      ~/sprite_maker_projects/test-project/masters/test.png, and puts
      {"status": "done", "path": str(path)} into result_queue — all on the background thread
    - Never call status_label.configure() from the background thread — only from _poll_queue
    - fg_color for "Test API" button: "#e94560"; hover_color: "#0f3460" (per UI-SPEC)
    - Window background (fg_color): "#1a1a2e" (per UI-SPEC dominant color)

    Create main.py as the entry point:
    - Calls load_dotenv(dotenv_path=Path.home() / ".env") to load API key
    - Reads os.environ.get("OPENAI_API_KEY", "")
    - Instantiates SpriteMakerApp(api_key=key)
    - Calls app.mainloop()
    - If key is empty string, still launches app (API key setup screen is Plan C; skeleton
      launches regardless)
  </action>
  <verify>
    <automated>cd "C:\Users\yosef wolf\Desktop\sprite_maker" && python -c "import src.api_client; import src.app; print('imports OK')"</automated>
  </verify>
  <acceptance_criteria>
    - src/api_client.py: DalleClient(api_key="x").generate_one is callable without import error
    - src/api_client.py: api_key is never printed, logged, or included in any string format that reaches stdout or stderr
    - src/app.py: SpriteMakerApp imports without error; result_queue is a queue.Queue instance; executor is a ThreadPoolExecutor instance
    - src/app.py: _poll_queue reschedules itself via self.after(100, ...) — grep confirms "after(100" appears in the method body
    - main.py: load_dotenv is called with dotenv_path=Path.home() / ".env" — not the project directory
    - Running "python main.py" with a valid OPENAI_API_KEY in ~/.env opens the window and the Test API button triggers a background thread call (verified by watching window remain responsive)
  </acceptance_criteria>
  <done>
    All imports succeed. main.py launches window. Manual test: click "Test API", window stays responsive during generation, status label updates to "Done — saved", test.png written to disk.
  </done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| ~/.env → app | API key loaded from user home dir; never from project folder (risk of accidental commit) |
| background thread → UI | Results cross thread boundary only via queue.Queue; direct widget.configure() from bg thread is forbidden |
| DALL-E response URL → disk | Image URL is HTTPS from OpenAI; content-type validated before writing bytes to disk |

## STRIDE Threat Register

| Threat ID | Category | Component | Disposition | Mitigation Plan |
|-----------|----------|-----------|-------------|-----------------|
| T-01-01 | Information Disclosure | DalleClient.__init__ | mitigate | api_key stored only as instance var; never passed to print(), logging, or format strings; no repr override |
| T-01-02 | Information Disclosure | main.py environment read | mitigate | os.environ.get("OPENAI_API_KEY") value never echoed to console; dotenv_path points to ~/.env not project dir |
| T-01-03 | Tampering | requests.get(url) image download | mitigate | Validate response Content-Type starts with "image/" before writing bytes; reject otherwise |
| T-01-04 | Tampering | project folder name | mitigate | ProjectRepository.create validates name against r'^[a-zA-Z0-9_-]+$' before creating any filesystem path |
| T-01-05 | Denial of Service | ThreadPoolExecutor max_workers | accept | max_workers=6 caps concurrent calls; no cost circuit breaker in skeleton (user confirmation dialog added in Plan F) |
| T-01-SC | Tampering | pip install (requirements.txt) | mitigate | All 5 packages are well-established GA libraries; slopcheck — customtkinter (known), Pillow (known), openai (known), python-dotenv (known), requests (known) |
</threat_model>

<verification>
Manual end-to-end skeleton check (see SKELETON.md for full 7-step procedure):
1. pip install -r requirements.txt
2. python main.py — window opens at 1400x900, dark theme, no crash
3. Click "Test API" — status label changes to "Generating...", window remains draggable
4. Wait for completion — status label changes to "Done — saved"
5. Check ~/sprite_maker_projects/test-project/masters/test.png exists and is a valid PNG
6. Check ~/sprite_maker_projects/test-project/project.json is valid JSON with required fields
</verification>

<success_criteria>
- Walking skeleton is fully operational per SKELETON.md 7-step verification
- No import errors from any src/ module
- API call runs on background thread (window never freezes)
- Image saved to disk with correct path structure
- project.json written with all D-07 required fields
</success_criteria>

<output>
Create .planning/phases/01-baseline-generation/01-01-SUMMARY.md when done.
</output>
