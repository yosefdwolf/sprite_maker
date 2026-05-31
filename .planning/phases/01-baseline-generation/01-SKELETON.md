# Walking Skeleton — Phase 1: Baseline Generation

**Written:** 2026-05-31
**Phase:** 01-baseline-generation

---

## What the Skeleton Proves

The Walking Skeleton is the thinnest possible end-to-end slice that confirms all major
architectural layers connect correctly before any feature-complete UI is layered on top.

When the skeleton plan (01-PLAN-skeleton.md) is complete, the following must all be true
simultaneously in a single running session:

1. **App window opens** — `python main.py` launches a 1400x900 CustomTkinter dark-theme window
   with the title "Sprite Maker" without crashing or import errors.
2. **Project folder layout is writable** — A call to `ProjectRepository.create("test-project")`
   creates `~/sprite_maker_projects/test-project/` with `masters/`, `pixel/`, `animations/`,
   and `sheets/` subdirectories plus a `project.json` manifest on disk.
3. **A real OpenAI API call can be made from a background thread** — Pressing a skeleton
   "Test API" button dispatches a single DALL-E 3 call via `ThreadPoolExecutor`; the window
   does not freeze during the 10-30 second call; the result URL is received and logged to the
   status bar label via `queue.Queue` + `tkinter.after(100, poll)`.
4. **A file is saved to disk from the API result** — The downloaded image (via `requests.get`)
   is saved to `~/sprite_maker_projects/test-project/masters/test.png` without error.
5. **The UI thread never blocks** — The window remains draggable and responsive during step 3.

---

## What the Skeleton Explicitly Excludes

These are deferred to later plans and MUST NOT appear in the skeleton plan:

- No pixel art conversion (NEAREST downscale, palette quantization) — that is Plan B
- No API key setup screen — skeleton assumes a valid key exists in `~/.env`
- No tile grid, no concept browser, no prompt input UI
- No cost dialog, no revised_prompt display
- No "5 More Like This", no "Lock Baseline"
- No project naming dialog
- No rate limit handling
- The "Test API" button in the skeleton is a scaffold that will be replaced by the full
  concept browser UI in Wave 3 plans

---

## Architecture Decisions Recorded by the Skeleton

These decisions are locked in by the skeleton and subsequent phases build on them without
renegotiating.

| Decision | Value |
|----------|-------|
| UI framework | CustomTkinter 5.x, dark mode, dark-blue theme |
| Window geometry | 1400x900, `resizable(False, False)` |
| Threading model | `concurrent.futures.ThreadPoolExecutor` + `queue.Queue` + `app.after(100, self._poll_queue)` |
| API SDK | `openai` >= 1.30, `client.images.generate(model="dall-e-3", ...)` |
| Image download | `requests.get(url)` over HTTPS, write bytes to disk |
| Project root | `~/sprite_maker_projects/<name>/` |
| Project subfolders | `masters/`, `pixel/`, `animations/`, `sheets/` |
| Manifest filename | `project.json` (schema defined in D-07) |
| API key source | `~/.env` loaded via `python-dotenv` `load_dotenv()` |
| Module layout | `src/` package: `repository.py`, `pixel_converter.py`, `api_client.py`, `app.py`, `ui/` |

---

## How to Verify the Skeleton "Works"

```
1. python main.py                          # window opens — no crash
2. Click "Test API" button in skeleton UI  # status bar changes to "Generating..."
3. Wait 10-30 seconds                      # window remains draggable the whole time
4. Status bar changes to "Done — saved"    # result received via queue
5. Open ~/sprite_maker_projects/           # test-project/ folder exists
6. Open test-project/masters/test.png      # valid image file on disk
7. Open test-project/project.json          # valid JSON with name, grid_size, created fields
```

If any step fails, the skeleton is not complete. Do not proceed to Wave 2 plans until all
7 checks pass.
