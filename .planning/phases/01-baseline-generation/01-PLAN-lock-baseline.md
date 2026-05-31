---
phase: 01-baseline-generation
plan: 05
type: execute
wave: 4
depends_on:
  - "01-04"
files_modified:
  - src/ui/project_name_dialog.py
  - src/app.py
  - src/ui/concept_browser.py
autonomous: true
requirements:
  - BASE-05
  - PIX-04
must_haves:
  truths:
    - "Clicking Lock Baseline opens a modal dialog prompting for a project name"
    - "Project name validation rejects empty strings and names with spaces or special chars"
    - "Valid name creates the project folder with masters/, pixel/, animations/, sheets/"
    - "Locked baseline pixel art PNG is saved to pixel/<name>.png"
    - "High-res master PNG is saved to masters/<name>.png (PIX-04)"
    - "project.json is written with all D-07 required fields"
    - "After locking, grid size control disables, non-locked tiles dim, locked tile shows success text"
    - "Status bar shows Baseline locked — project saved"
  artifacts:
    - path: "src/ui/project_name_dialog.py"
      provides: "ProjectNameDialog CTkToplevel modal"
      exports: ["ProjectNameDialog"]
    - path: "src/app.py"
      provides: "_on_baseline_lock_requested() fully implemented (replaces stub from Plan 04)"
  key_links:
    - from: "app._on_baseline_lock_requested"
      to: "ProjectNameDialog"
      via: "dialog.wait_for_result() blocks until user saves or cancels"
      pattern: "ProjectNameDialog"
    - from: "app._on_baseline_lock_requested"
      to: "ProjectRepository.create + save_manifest"
      via: "repository.create(name) then save bytes to masters/ and pixel/"
      pattern: "repository\\.create"
---

<objective>
Implement the Lock Baseline flow: project name dialog, project folder creation, saving
the pixel art and high-res master to disk, writing project.json, and updating the UI to
the locked state.

Purpose: This completes Phase 1 — the full user journey from description to saved project.
After this plan, a user can describe → generate → iterate → lock → save.

Output: ProjectNameDialog modal + fully implemented _on_baseline_lock_requested in app.py.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/phases/01-baseline-generation/01-CONTEXT.md
@.planning/phases/01-baseline-generation/01-UI-SPEC.md
@.planning/phases/01-baseline-generation/01-04-SUMMARY.md

<interfaces>
<!-- From prior plans — read the actual files before implementing -->

src/repository.py (Plan 01):
  class ProjectRepository:
    BASE_DIR: Path
    def create(self, name: str) -> Path
      # Creates ~/sprite_maker_projects/{name}/ + subfolders + initial project.json
      # Raises ValueError if name fails r'^[a-zA-Z0-9_-]+$' validation
    def save_manifest(self, project_root: Path, data: dict) -> None

src/ui/concept_browser.py (Plan 04):
  class ConceptBrowserFrame:
    tile_images: list[Image.Image | None]   # pixel art images by index
    tile_master_bytes: list[bytes | None]   # master image raw bytes by index
    tile_master_sizes: list[tuple | None]   # (width, height) of each master
    tile_master_modes: list[str | None]     # PIL mode string of each master
    tile_revised_prompts: list[str | None]  # revised prompts by index
    original_prompt: str                    # the last user-entered prompt
    def set_locked_state(self, locked_index: int) -> None
      # Dims non-locked tiles, shows success caption on locked tile, disables controls

<!-- New interface this plan creates -->

src/ui/project_name_dialog.py exports:
  class ProjectNameDialog(ctk.CTkToplevel):
    def __init__(self, master)
    def wait_for_result(self) -> str | None
      # Blocks (via wait_window) until dialog closes
      # Returns project name string if user clicked Save, None if cancelled
</interfaces>
</context>

<tasks>

<task type="auto">
  <name>Task 1: ProjectNameDialog modal</name>
  <files>
    src/ui/project_name_dialog.py
  </files>
  <read_first>
    .planning/phases/01-baseline-generation/01-UI-SPEC.md (Project Name Dialog section:
    360x180, title "Name Your Project", body copy, entry placeholder "e.g. wizard-blue",
    validation error copy, "Cancel" and "Save Project" button specs)
    .planning/phases/01-baseline-generation/01-CONTEXT.md (D-06: project name → folder name)
  </read_first>
  <action>
    Create src/ui/project_name_dialog.py implementing ProjectNameDialog as a CTkToplevel.

    Visual layout (per UI-SPEC):
    - Window: 360x180, not resizable, title "Name Your Project"
    - Center relative to parent: use update_idletasks() then calculate offset from parent
      geometry
    - Title CTkLabel: "Name Your Project", font=CTkFont(size=18, weight="bold"),
      text_color="#e0e0e0"
    - Body CTkLabel: "Choose a name for this project. This becomes the folder name on disk.",
      font=CTkFont(size=13, weight="normal"), text_color="#e0e0e0", wraplength=320
    - Name entry: CTkEntry, width=320, placeholder_text="e.g. wizard-blue",
      font=CTkFont(size=13, weight="normal")
    - Error label: CTkLabel, text="", text_color="#c0392b", font=CTkFont(size=12), height=16
    - Button row: "Cancel" CTkButton (fg_color="#16213e", text_color="#e0e0e0", width=150)
      + "Save Project" CTkButton (fg_color="#e94560", hover_color="#0f3460", width=150)
    - grab_set() to make it modal (blocks interaction with parent window)

    _on_save_clicked():
    - name = self.name_entry.get().strip()
    - If name is empty: set error label "Use only letters, numbers, hyphens, and underscores."
    - Validate against re.match(r'^[a-zA-Z0-9_-]+$', name): if no match, set error label
      "Use only letters, numbers, hyphens, and underscores."
    - If valid: self.result = name; self.destroy()

    _on_cancel_clicked():
    - self.result = None; self.destroy()

    wait_for_result():
    - self.result = None
    - self.wait_window(self)  # blocks until dialog is destroyed
    - return self.result
  </action>
  <verify>
    <automated>cd "C:\Users\yosef wolf\Desktop\sprite_maker" && python -c "from src.ui.project_name_dialog import ProjectNameDialog; print('import OK')"</automated>
  </verify>
  <acceptance_criteria>
    - ProjectNameDialog imports without error
    - _on_save_clicked validates with r'^[a-zA-Z0-9_-]+$' (regex present in file)
    - Empty name is rejected (error label text set, result not assigned)
    - "wizard-blue" passes validation (alphanumeric + hyphens allowed)
    - "wizard blue" fails validation (space not in allowed set)
    - "wizard/blue" fails validation (slash not in allowed set)
    - grab_set() is called in __init__ (grep confirms)
    - wait_for_result uses wait_window(self) to block
  </acceptance_criteria>
  <done>ProjectNameDialog modal renders correctly; validation rejects invalid names; wait_for_result returns name or None.</done>
</task>

<task type="auto">
  <name>Task 2: Lock baseline — save to disk and update UI state</name>
  <files>
    src/app.py,
    src/ui/concept_browser.py
  </files>
  <read_first>
    src/app.py (read full file — replacing the stub _on_baseline_lock_requested)
    src/ui/concept_browser.py (read full file — adding set_locked_state and storage fields)
    src/repository.py (read to confirm save_manifest signature)
    .planning/phases/01-baseline-generation/01-CONTEXT.md (D-06 project save flow, D-07
    project.json schema: name, grid_size, baseline_pixel_path, baseline_master_path,
    description, revised_prompt, session_cost_log)
    .planning/phases/01-baseline-generation/01-UI-SPEC.md (Baseline Locked interaction state)
  </read_first>
  <action>
    Update src/ui/concept_browser.py to add storage fields and set_locked_state method:

    In __init__, add storage lists (initialized to [None]*5):
    - self.tile_images: list = [None]*5       # PIL Image objects (pixel art)
    - self.tile_master_bytes: list = [None]*5  # raw PNG bytes for master
    - self.tile_master_sizes: list = [None]*5  # (w, h) tuples
    - self.tile_master_modes: list = [None]*5  # PIL mode strings
    - self.tile_revised_prompts: list = [None]*5
    - self.original_prompt: str = ""

    In update_tile, store the received data:
    - self.tile_images[index] = pixel_art
    - self.tile_master_bytes[index] = master_bytes
    - self.tile_master_sizes[index] = master_size
    - self.tile_master_modes[index] = master_mode
    - self.tile_revised_prompts[index] = revised_prompt

    In _on_generate_clicked, store prompt: self.original_prompt = prompt_entry.get().strip()

    Add set_locked_state(locked_index: int) -> None:
    - Iterate all 5 tile frames:
      - Non-locked tiles: configure(fg_color="#0d0d0d") or apply 50% opacity effect by
        placing a semi-transparent overlay CTkFrame on top (CTkFrame with fg_color="#1a1a2e"
        and bg_color="transparent" at 0.5 alpha is not directly possible in CTk; instead,
        set the tile's CTkLabel image to a darkened version via PIL ImageEnhance.Brightness)
        Simplest approach: for non-locked tiles, call the tile frame configure with
        border_color="#2a2a4e" and place a CTkLabel with text="" and fg_color="#1a1a2e90"
        over the tile at the same size — use place() with relwidth=1.0, relheight=1.0
      - Locked tile: add CTkLabel beneath it with text="Baseline locked",
        text_color="#27ae60", font=CTkFont(size=12)
    - Disable: grid_size segmented button, prompt entry, generate button, 5-more button, lock button

    Update src/app.py _on_baseline_lock_requested(index: int):
    - Retrieve selected image data from browser_frame:
      pixel_art = self.browser_frame.tile_images[index]
      master_bytes = self.browser_frame.tile_master_bytes[index]
      master_size = self.browser_frame.tile_master_sizes[index]
      master_mode = self.browser_frame.tile_master_modes[index]
      revised_prompt = self.browser_frame.tile_revised_prompts[index]
      original_prompt = self.browser_frame.original_prompt
      grid_size = self.browser_frame.get_grid_size()
    - If pixel_art is None: update status bar "No image selected." and return
    - Show ProjectNameDialog:
      dialog = ProjectNameDialog(self)
      project_name = dialog.wait_for_result()
      if project_name is None: return (user cancelled)
    - Create project folder: project_root = self.repository.create(project_name)
    - Save pixel art PNG: pixel_art.save(project_root / "pixel" / f"{project_name}.png")
    - Save master PNG: reconstruct master Image from bytes:
      master_img = Image.frombytes(master_mode, master_size, master_bytes)
      master_img.save(project_root / "masters" / f"{project_name}.png")
    - Build project.json data dict (D-07 schema):
      {
        "name": project_name,
        "grid_size": grid_size,
        "created": datetime.utcnow().isoformat() + "Z",
        "baseline_pixel_path": str(project_root / "pixel" / f"{project_name}.png"),
        "baseline_master_path": str(project_root / "masters" / f"{project_name}.png"),
        "description": original_prompt,
        "revised_prompt": revised_prompt,
        "session_cost_log": [{"event": "baseline_locked", "cost": round(self.session_cost, 4)}]
      }
    - Call self.repository.save_manifest(project_root, data)
    - Call self.browser_frame.set_locked_state(index)
    - Update status bar right: "Baseline locked — project saved"
  </action>
  <verify>
    <automated>cd "C:\Users\yosef wolf\Desktop\sprite_maker" && python -c "import src.app; import src.ui.concept_browser; print('imports OK')"</automated>
  </verify>
  <acceptance_criteria>
    - All imports succeed after modifications
    - _on_baseline_lock_requested is no longer a stub — it contains "ProjectNameDialog"
      and "repository.create" calls (grep confirms both)
    - project.json written contains all 8 D-07 fields: name, grid_size, created,
      baseline_pixel_path, baseline_master_path, description, revised_prompt, session_cost_log
    - baseline_pixel_path points to an actual existing PNG file after lock
    - baseline_master_path points to an actual existing PNG file after lock (PIX-04)
    - set_locked_state disables: grid size control, prompt entry, generate button,
      5-more button, lock button (5 widget state changes confirmed)
    - Status bar shows "Baseline locked — project saved" after successful lock
    - Cancelling the ProjectNameDialog (clicking Cancel) does NOT create any files or folders
  </acceptance_criteria>
  <done>
    Full lock baseline flow works: dialog appears, valid name accepted, files saved to disk,
    project.json written with all required fields, UI transitions to locked state.
  </done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| User project name input → filesystem path | Raw text from CTkEntry used to create folder; must be validated |
| PIL Image bytes → disk write | pixel art and master images written to disk |

## STRIDE Threat Register

| Threat ID | Category | Component | Disposition | Mitigation Plan |
|-----------|----------|-----------|-------------|-----------------|
| T-05-01 | Tampering | ProjectNameDialog name → path construction | mitigate | Validated against r'^[a-zA-Z0-9_-]+$' in both dialog (UI layer) and ProjectRepository.create (data layer); double validation prevents bypass if dialog is skipped programmatically |
| T-05-02 | Tampering | project_root path construction | mitigate | Path constructed as Path.home() / "sprite_maker_projects" / validated_name; no user-controlled path segments outside the name |
| T-05-03 | Information Disclosure | session_cost_log in project.json | accept | Cost log contains only float values; no API key, no personal data |
| T-05-04 | Denial of Service | Overwriting existing project name | accept | ProjectRepository.create will overwrite if folder exists (acceptable for v1); Phase 3 project library will surface this to user |
</threat_model>

<verification>
End-to-end lock baseline test:
1. python main.py
2. Generate 5 images (requires valid API key)
3. Click a tile to select it
4. Click "Lock Baseline"
5. ProjectNameDialog appears — type "test-lock-123", click Save
6. Check ~/sprite_maker_projects/test-lock-123/ exists
7. Check masters/test-lock-123.png exists and is a valid 1024x1024 PNG
8. Check pixel/test-lock-123.png exists and is a valid small PNG (32/64/128px)
9. Read project.json — confirm all 8 required fields present
10. UI: grid size disabled, locked tile shows "Baseline locked" in green, others dimmed
11. Status bar shows "Baseline locked — project saved"
12. Repeat with name "invalid name!" — dialog shows validation error, no files created

Filesystem path safety check:
  python -c "
from src.repository import ProjectRepository
r = ProjectRepository()
try:
    r.create('../escape-attempt')
    print('FAIL — should have raised')
except ValueError:
    print('PASS — path traversal rejected')
"
</verification>

<success_criteria>
- Lock baseline flow completes without errors for a valid project name
- Both pixel art and master image files written to correct paths
- project.json contains all 8 D-07 fields with non-null values
- Invalid project names (spaces, slashes, empty) are rejected by the dialog
- UI transitions to locked state: controls disabled, locked tile success indicator visible
- Cancelling the dialog leaves app in pre-lock state with no files created
</success_criteria>

<output>
Create .planning/phases/01-baseline-generation/01-05-SUMMARY.md when done.
</output>
