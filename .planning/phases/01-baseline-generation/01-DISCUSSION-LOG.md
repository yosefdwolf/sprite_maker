# Phase 1: Baseline Generation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-05-31
**Phase:** 1-Baseline Generation
**Areas discussed:** Reference image path, Generation progress display, "5 more like this" strategy, Project naming at lock time, Grid size selection UX

---

## Reference Image Path

| Option | Description | Selected |
|--------|-------------|----------|
| GPT-4o Vision describe → DALL-E 3 | GPT-4o analyzes the reference image, produces a text description, feeds DALL-E 3 | |
| GPT-4o image gen directly | Use GPT-4o image generation (which accepts image input) instead of DALL-E 3 when reference is provided | |
| Defer to a later phase | Text-only in Phase 1; reference image upload added in a future phase | ✓ |

**User's choice:** Defer to a later phase
**Notes:** Phase 1 is text-only. BASE-02 explicitly deferred. When eventually implemented, the note in CONTEXT.md captures the DALL-E 3 image-input limitation for the future implementer.

---

## Generation Progress Display

| Option | Description | Selected |
|--------|-------------|----------|
| Progressive reveal | 5 placeholder tiles appear immediately; each fills in as its DALL-E call completes | ✓ |
| Wait then show all | Spinner while all 5 generate in parallel, then all 5 appear at once | |

**User's choice:** Progressive reveal (5 placeholders, fill in one-by-one)
**Notes:** Aligns with the "window never freezing" success criterion — user gets visual feedback immediately and sees progress as it happens.

---

## "5 More Like This" Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Same prompt re-run | Re-run the original prompt with a new seed — cheap, less targeted | |
| GPT-4o Vision analysis | GPT-4o Vision analyzes the selected image, derives a new DALL-E 3 prompt capturing why the user liked it (~$0.005 extra) | ✓ |

**User's choice:** GPT-4o Vision analysis → new DALL-E 3 prompt

**Follow-up — what should GPT-4o extract?**

| Option | Description | Selected |
|--------|-------------|----------|
| Full visual description | Everything — character traits, colors, style, pose, art style | |
| Style traits only | Art style signals only; combine with original text description | |
| You decide | Leave exact GPT-4o prompt wording to planner/researcher | ✓ |

**Notes:** User delegated the GPT-4o prompt design to researcher/planner. Pattern is locked (GPT-4o Vision analyzes → DALL-E 3), details are researcher's call.

---

## Project Naming at Lock Time

| Option | Description | Selected |
|--------|-------------|----------|
| Auto-name from description | Project folder auto-derived from the text description — no dialog | |
| User types name in dialog | User enters a project name in a dialog when locking the baseline | ✓ |

**User's choice:** User types project name in dialog at lock time
**Notes:** Explicit user control over naming. Dialog appears when user clicks "Lock baseline."

---

## Grid Size Selection UX

**Source:** PIX-01 requirement — "before or during baseline selection." Claude made a recommendation; user did not push back.

| Option | Description | Selected |
|--------|-------------|----------|
| Segmented control from start | Visible before generation starts, changeable until baseline locked | ✓ (Claude's recommendation, accepted) |

**Notes:** Standard options 32x32, 64x64, 128x128. Whether to allow a custom entry left to planner.

---

## Claude's Discretion

- **GPT-4o Vision "5 more like this" prompt wording** — user said "you decide". Researcher/planner determines what to instruct GPT-4o to extract.
- **Custom grid size entry** — planner decides.
- **Project folder naming convention** — planner decides (flat name, slugified, or UUID).

## Deferred Ideas

- **BASE-02 (reference image upload)** — user explicitly deferred to a future phase. When it arrives: DALL-E 3 doesn't accept images, so implementation will require GPT-4o Vision describe-then-generate or GPT-4o image gen directly.
