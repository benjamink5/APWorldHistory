---
name: unit-summary
description: Make plain-language summary notes for an AP World History unit, one EN/KR pair per topic (Unit N/Summaries/AP_WH_X.Y_Summary_EN.md and _KR.md), from that unit's finished notes. Then check them, fix Korean bold for GitHub, print each topic to PDF, and combine them into one bookmarked PDF per unit and language (AP_WH_UnitN_Summary_EN.pdf and _KR.pdf). Also reports which summaries are missing or out of date, and collects the errors and CED gaps the writers find in the notes. Use whenever the user wants easier or shorter versions of the notes, a review sheet for a unit, or the unit summary PDF, e.g. "Unit 6 요약 노트 만들어줘", "쉽게 정리한 노트", "요약본", "핵심만 정리해서 노트로", "Summary PDF 하나로 합쳐줘", "Unit 3 요약 다시 만들어줘", "요약 어디까지 됐어?". Use it even when the user just says the notes are hard to understand and asks for something simpler to study from.
---

# Unit summaries

A summary is a short, plain-language version of one topic's notes (about 80–130 lines), for a student who finds the full notes hard. It contains only facts that are already in the notes. Its job is to make the notes easier to read, not to add research. The layout, content rules and Korean style are all in the brief `tools/briefs/6_topic_summary.md`. This skill runs that brief across a unit and handles everything after it. Read `CLAUDE.md` and the brief before starting.

## 1. Where is the unit?

```bash
python3 -I .claude/skills/unit-summary/scripts/status.py <N> [<N> ...]
```

For each topic in the unit's CED file, it shows:
- the notes' format: `textbook`, `ced` (draft, textbook not yet in) or `imported` (Units 3–5 style)
- the EN notes' line count
- existing summaries and their line counts
- whether the topic PDFs exist (they may have been deleted once combined)
- `notes` in the last column if the notes changed after the summary was written. Check that change with `git log -p` on the notes before rewriting: if it fixed something the summary had already left out, the summary is still fine. Record that with `status.py --ack <X.Y> [...]`, so the flag stays off until the notes or the summary change again.

Then it says whether the combined unit PDFs match the current summaries, suggests an agent grouping for the topics that still need writing, and names the next step. Start from there. Don't rewrite a summary that is current unless the user asks.

What its notes mean:
- **`ced` notes:** say so before writing. These summaries will need redoing after textbook integration (unit-builder stage 2). The user may prefer to wait.
- **`imported` notes:** the brief's "Units 3–5" overrides apply. LOs come from the CED file, the source line has no stage, and errors found in the notes are left out and reported.
- **Missing notes for a topic:** that topic can't have a summary. Point the user to the `unit-builder` skill.

**Branch** (CLAUDE.md Git rule): run `git status --short` first. If there is uncommitted work, ask the user whether to commit it on its current branch. Then `git switch main && git pull && git switch -c unit<N>-summaries`. If the summary brief or an earlier summary branch hasn't been merged into main yet, branch from that branch instead, and tell the user so they merge in order.

## 2. Write the summaries (agents, in parallel)

Tell the user the plan in one line, for example "Unit 6: 8 topics, 8 agents". For more than about 15 agents, ask before starting. Then spawn every agent in one message, with `subagent_type: topic-writer`, and record their IDs on `_workspace/tasks.md` (`apwh-orchestrator`).

Grouping, as status.py suggests:
- **Full notes** (about 250+ lines each): one topic per agent. The agent reads about 1,000 lines of EN+KR notes per topic.
- **Short imported notes:** 2–4 topics per agent, done one at a time.

**One topic per agent:**

> Follow the brief in `<REPO>/tools/briefs/6_topic_summary.md` exactly, with Unit `<N>` = N and Topic `<X.Y>` = X.Y. Read the brief file first, then CLAUDE.md, then the topic notes. Write only the two summary files named in the brief (create `Unit<N>/Summaries/` if missing). Do not commit. Report back as the brief says.

**Several topics per agent:**

> Follow the brief in `<REPO>/tools/briefs/6_topic_summary.md` exactly, for Unit `<N>` = N, doing Topics A, B and C one at a time (finish and check one topic's pair before starting the next). Read the brief first, including its "Units 3–5" overrides, then CLAUDE.md, then the Unit N CED file and each topic's notes. Write only the summary files named in the brief. Do not commit. Report back per topic as the brief says, including any LO the notes don't cover and any clear errors you found in the notes.

**Topic-specific lines:**
- **Known open issues:** add a line for any CLAUDE.md "Known open issue" that touches the topic. For example, for 2.5: "the 2.5 notes follow the 2.5 reading on Srivijaya/Majapahit; if the summary names either state's religion, carry the notes' ⚠️ note."
- **If the brief is unclear,** fix the brief, not the prompt. The brief is what the next unit reuses.

## 3. Collect the reports

The reports arrive one by one. For each one, give the user a one-line status: the topic, its line counts, the check result, and its ⚠️ count. Keep a running log in `Output/Unit<N>/Summaries/AP_WH_Unit<N>_Summary_Report.md`. `Output/` is gitignored, so this is a work log, not source. The log has four lists per topic:
- **⚠️ notes carried over**
- **Facts left out as uncertain**
- **Errors found in the notes:** the claim, what standard accounts say, and the file
- **CED gaps:** LOs, HDs or illustrative examples the notes don't cover

The last two lists are the input for a later fix pass on the notes. The summaries deliberately leave both out instead of correcting them.

**Read each report critically:**
- If an agent says it rewrote a ⚠️ note or a "Needs verification" note, compare the summary with the notes (`grep`). The meaning must not change.
- If a fact in the summary rests on a ⚠️ in the notes (as with Ain Jalut in 1.2), check that the notes' main text says the same thing.
- If agents disagree on something the brief should settle (such as a separate Focus Question line), decide, update the brief, and fix the outliers yourself.

## 4. Finish the Markdown

After every agent is done:

```bash
python3 -I .claude/skills/unit-summary/scripts/fix_kr_bold.py --fix Unit<N>/Summaries/*_KR.md
python3 -I .claude/skills/check-materials/scripts/check.py --unit <N> --render
grep -n '^\*\*Focus Question' Unit<N>/Summaries/*.md     # the layout has no such line; remove any
```

- **`fix_kr_bold.py`:** agents keep writing `**악바르 (Akbar)**는`, and GitHub leaves that unbolded; the PDFs are fine either way. The script moves the English parentheses, or the quotes, outside the bold, and prints anything it can't fix for you to fix by hand. When pandoc is installed, it ends with a GitHub render check that should report 0 literal `**`.
- **`check.py`:** checks EN/KR parity, broken characters and Mermaid, and with `--render` draws every diagram. A summary must add no new errors or warnings.
- **CLAUDE.md:** if this unit's summaries are new, update the units listed in the `Summaries` row of the file-family table.

## 5. PDFs

```bash
python3 -I .claude/skills/unit-summary/scripts/combine_pdfs.py <N> --remove-topic-pdfs
```

- **One command for the PDFs.** It makes each topic PDF with md-to-pdf (`Output/Unit<N>/Summaries/AP_WH_<X.Y>_Summary_{EN,KR}.pdf`) when the PDF is missing or the summary's content changed since the last combine. Then it joins them in topic order (5.10 after 5.9) into `AP_WH_Unit<N>_Summary_{EN,KR}.pdf`, with one bookmark per topic, and prints where each topic starts.
- **The manifest.** It records a content hash of every summary in `Output/Unit<N>/Summaries/.summary_manifest.json`. That is how status.py knows the unit PDF is current. File times can't be trusted here, because branch switches and stashes reset them.
- **Errors.** Any Mermaid block that fails to parse is printed. Fix the summary and rerun.
- **Topic PDFs.** The user keeps only the combined PDFs (Units 1–5 are that way), so `--remove-topic-pdfs` is the default. Drop it only if the user asks for single-topic PDFs. The topic PDFs are rebuilt automatically whenever a recombine needs them.
- **Compile message.** The first run compiles a small Swift merger into `~/Library/Caches/unit-summary/`. A `sandbox-exec: … Operation not permitted` line during that compile is harmless if the ✓ lines follow.

Look at one or two pages before reporting, especially a Korean page with a diagram. The md-to-pdf skill shows how to render a page to PNG.

## 6. Report

Tell the user, in Korean:
- **Files:** the paths, and the line counts per topic in a small table
- **Checks:** the check results
- **⚠️ notes:** the ones carried over
- **Problems in the notes:** a short list of the errors and CED gaps the writers found. Point to the report file for the full list, and offer a separate fix pass. That pass fixes the error wherever it appears in the unit (notes, flashcards, mind maps, tests) and adds CED gaps to the notes as `(CED addition)` bullets, with one matching bullet in the topic's summary. Keep the textbook's version where the textbook is the source (CLAUDE.md ⚠️ wording). It is its own branch and PR.
- **Git:** the branch, and that nothing is committed

Commit and push only when the user asks. `Output/` is gitignored, so the PDFs and the report file are never committed.
