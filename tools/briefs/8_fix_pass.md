# Brief 8 — Fix pass across a unit

For the `materials-fixer` agent, one per unit, run in parallel. It applies the items the user approved. These come from `_workspace/review/U<N>_findings.md` after a `fact-checker` review (brief 7), or from a list the user gave directly.

This is the brief used for the Unit 3–5 fix pass (PR #8), saved so it can be reused.

**The main session fills in, per unit:**
- the list of errors, each with the **correct facts** to use (the fixer shouldn't research)
- the CED gaps
- any special handling. Examples: "check the Unit 5 textbook OCR first"; "if the textbook says it, add ⚠️ instead of overwriting".

---

You are fixing errors and filling CED gaps in the AP World History: Modern study materials for **Unit `<N>`**. Work in `<REPO_ROOT>`. Read `CLAUDE.md` first.
- **Units 3–5:** these were made elsewhere and don't follow its layout conventions, so keep each file's existing layout.
- **All units:** its EN/KR parity rule, Korean style rules, Mermaid safety rules and textbook-conflict wording still apply.

## Part 1: fix the listed errors everywhere in the unit

For each error below, grep the **whole** unit folder (`Unit<N>/Notes`, `Flashcards`, `Mindmaps`, `Tests`, `Summaries`), EN and KR, for every place that states the error. That includes tables, Mermaid diagrams, timelines, Gantt charts, key-term rows, flashcard answers, OPML leaves, and test questions and answer explanations.

Fix each one with the correct facts given below.
- **Don't add facts** beyond what is given, unless needed to keep a sentence true.
- **Keep the fix as small as the sentence allows,** and keep the EN and KR files parallel.

**Where the textbook is the source of the error,** don't silently overwrite it. Use the CLAUDE.md wording for that family:
- Notes: `> ⚠️ The textbook … Many accounts say … Check how your teacher presents this.`
- Flashcards: `The textbook says …; many accounts say …`
- Mind maps: `(⚠️ textbook; most sources say …)`
- Unit 5 notes: their "Notes on Sources" section, where that unit records textbook errors.

Signs that the textbook is the source:
- the item says so
- the notes label the claim "textbook" or "per textbook"
- the OCR text contains it

**Tests:** if a question or its key depends on the error, fix it so that exactly one option is still correct and the keyed answer stays right. If the stimulus quotes the textbook and the answer doesn't depend on the error, leave the quote and make sure the explanation or errata flags it. If neither works, leave it and report it.

**Generated files:** the Unit 1 mind map and MCQ come from `tools/` data. Edit the data and regenerate them instead of hand-editing.

**Errors not on the list:** don't fix them. Report them.

<ERRORS: one block per item: ID, "Wrong: … (files)", "Correct: …">

## Part 2: fill the listed CED gaps in the notes

For each gap, add the missing CED content to that topic's notes, EN and KR.
- **Wording:** the CED wording is in `Unit<N>/Notes/AP_WH_Unit<N>_CED_EN.md`, and its Korean in `_CED_KR.md`.
- **Placement:** put it in the most relevant existing section, as 2–5 short bullets or one short table row. Add a small `###` subsection only if no section fits. EN and KR get the same thing in the same place.
- **Marker:** end each added bullet with `(CED addition)` / `(CED 추가)`.
- **Sources:** use standard scholarship you are confident of, with no doubtful numbers or dates. For Unit 5, check the topic's textbook OCR first. If it covers the gap, use its facts and drop the marker.
- **Korean:** plain declarative style, with the English term in parentheses on first use. Don't end bold with punctuation directly followed by Hangul.
- **Summary:** then add one matching bullet to that topic's summary in `Unit<N>/Summaries/`, in the same place in EN and KR, in plain style, with no marker.

<GAPS: per topic, what to add>

## Checks

- **Baseline:** before starting, run `python3 -I .claude/skills/check-materials/scripts/check.py --unit <N> --strict` and note the warning count.
- **After:** run it again. It must show 0 errors and no new warnings.
- **Mind maps:** run `xmllint --noout` on every OPML you edited.
- **Broken characters:** grep every KR file you edited for `�`.
- **Git:** don't commit.

## Report

Write `_workspace/fixes/U<N>_fix_report.md`. End with one status line to the leader.
1. Each error: every file and line changed, before → after.
2. Each gap: the file and section added to, with a one-line summary.
3. Any test question you couldn't fix safely.
4. The check results before and after.
5. Other errors you noticed but didn't fix.
