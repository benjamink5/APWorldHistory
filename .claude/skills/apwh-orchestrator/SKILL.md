---
name: apwh-orchestrator
description: "Coordinates every multi-agent job on the AP World History study materials. It routes to unit-builder (new unit or stage), unit-summary (summaries and unit PDFs), the review-and-fix flow (fact-checker → user picks → materials-fixer → re-verify), and the MCQ blind review. It also owns the shared rules: the task board, report checks, script checks, Git, and the PR description. Use it whenever a request will spawn agents or touch several topics or file families, e.g. \"Unit 6 자료 만들어줘\", \"Unit 4 사실 검토해줘\", \"오류 찾아서 고쳐줘\", \"이 오류들 고쳐줘\", \"MCQ 검토\", and for follow-ups: \"다시 실행\", \"일부만 다시\", \"남은 오류도 고쳐줘\", \"이어서 해줘\". Not for one-file edits, single questions, essay grading (essay-grader), or a single PDF (md-to-pdf)."
---

# AP World History orchestrator

The main session is the **leader**. It reads requests, fills briefs, spawns agents, keeps the task board, checks reports against the files, runs the script checks, talks to the user in Korean, and handles Git. Agents do the writing, reviewing and fixing. The leader doesn't write materials itself during a multi-agent job. When the leader writes, it reviews its own work with the same blind spots, and the parallel work stalls behind it.

## Runtime (checked 2026-12-05)

- **Agents have no names.** `Agent` has no `name` parameter, so record each agent's ID on the task board and use it to call the agent back with `SendMessage`.
- **No task-list tool.** `TaskCreate` doesn't exist, so the task board is the file `_workspace/tasks.md`.
- **`Workflow` needs consent.** Use it only when the user asks for a workflow in their own words. This pointer choosing the skill is not consent.
- **Agents report to the leader.** Agents don't message each other. Their final message is the report, and the leader passes on what the next role needs. Agents can't address each other without names, and every hand-off here is a file anyway.

## Team

| Role | `subagent_type` | Procedure | Writes |
|---|---|---|---|
| Topic writer | `topic-writer` | briefs 1, 2, 6 (via `unit-builder`, `unit-summary`) | the topic's materials |
| Fact checker (read-only) | `fact-checker` | brief 7 | `_workspace/review/` |
| Fixer | `materials-fixer` | brief 8 | the unit's materials, `_workspace/fixes/` |
| MCQ blind reviewer (read-only) | `mcq-blind-reviewer` | brief 4 §4 | `_workspace/review/` |

Script checks: `check-materials`, plus `fix_kr_bold.py` and `combine_pdfs.py` from `unit-summary`.

## Step 0: what is this request?

1. **Existing work:** read `_workspace/tasks.md` if it exists.
   - If its job matches the request ("이어서", "일부만 다시", "남은 오류도"), continue it. Re-run only the rows that are `todo`, `blocked` or named by the user.
   - If it's a different, finished job, move it to `_workspace/archive/<date>_<job>/` and start a new board.
2. **Git:** run `git status --short` and `git branch --show-current`. Follow CLAUDE.md Git: if there is uncommitted work, ask before switching. Otherwise start from an up-to-date main (`git switch main && git pull`) and create a feature branch named for the job. PRs get merged between sessions, so never assume which branch is checked out.
3. **Route:**

| Request | Flow |
|---|---|
| New unit, or the next stage of one ("Unit 6 자료", "교재 반영", "마인드맵", "MCQ") | `unit-builder` skill. Its writers are `topic-writer`, and its stage 4 review is `mcq-blind-reviewer` |
| Summaries or unit PDFs ("요약 노트", "Summary PDF") | `unit-summary` skill (writers: `topic-writer`) |
| Check facts or coverage ("사실 검토", "오류 찾아줘", "CED 빠진 것") | Review flow below, steps R1–R3 |
| Fix a list ("이 오류들 고쳐줘") | Review flow, from step R4. If the list has no correct facts, ask, or run R1 on just those items |
| Is a test fair ("MCQ 검토") | Blind review below |

Before spawning, tell the user the plan in one line: the agent count and the files they will write. Ask first if it's over about 15 agents, or if the work would be thrown away later (for example, summaries of stage-1 notes that are about to get the textbook).

## Task board: `_workspace/tasks.md`

```
# Job: <one line> · branch <name> · started <date>
Runtime: Agent name param: no · TaskCreate: no · SendMessage: yes
| ID | Task | Owner (role / agent ID) | Depends on | Status | Output |
```

- **Status values:** `todo`, `doing`, `done`, or `blocked(<reason>)`. Only the leader edits the board: agents report one status line, and the leader updates the row.
- **The board survives the session.** A new session can resume from the file.

## Review flow

**R1. Assign the review.** Group topics as brief 7 says: 2 per agent for full notes, 3–4 for short imported notes. Fill brief 7, spawn all the `fact-checker`s in one message, and add one board row each.

**R2. Merge the findings.** As the reports arrive:
- Merge them into `_workspace/review/U<N>_findings.md`, renumbering the IDs `U<N>-01…`, and drop duplicates.
- Spot-check every Blocking item before showing it. Open the cited `file:line`, and for a textbook conflict check the OCR. A wrong Blocking item would be fixed in many files.
- Demote anything you can't confirm.

**R3. The user picks.** Show a short Korean table per unit: ID, grade, the claim → the standard account, and the number of locations. Ask which to fix. The user picks on purpose (they did for Units 3–5), so don't pre-select. The approved list, with the correct facts, becomes `_workspace/review/U<N>_approved.md`.

**R4. Fix.** Fill brief 8 for each unit with the approved items and their correct facts. Spawn one `materials-fixer` per unit, all in one message.

**R5. Verify** (generation-verification, at most 2 rounds):
1. **Scripts:** `check.py --unit <N> --strict` must show 0 errors and the same warning count as the fixer's baseline, plus `--render`.
2. **Leader spot check:** look at every edited test question (is exactly one option still correct, and does the key agree?) and every new ⚠️ note (is the textbook's version first?). Last time, Q14 needed this check, and so did the Safavid date that had silently overwritten the textbook.
3. **Re-verify:** spawn a fresh `fact-checker` in re-verify mode (brief 7) with the approved list and the fix report. Send items marked `not fixed` or `partly fixed` back to the same fixer, by ID with `SendMessage`. After 2 rounds, report what's left to the user instead of looping.

**R6. Finish.**
- Rebuild the summary PDFs if any summary changed: `combine_pdfs.py <N> --remove-topic-pdfs` (`unit-summary` step 5).
- Report in Korean: the fixes per unit, the checks, what was deliberately left out (for example a textbook quote kept in a test), and any errors found but not approved.

## Blind review

Spawn `mcq-blind-reviewer` with the EN question file path and brief 4 §4. Compare its table with the key.
- **Disagreements, or "two defensible" flags:** those questions must be rewritten (brief 4).
- **After a rewrite:** spawn a *fresh* reviewer. The old one has seen the earlier version.

## Data hand-offs

- **Files are the hand-off:** agents write `_workspace/review/…`, `_workspace/fixes/…`, or the materials themselves. They report one line, and the leader updates the board. Big tables never go through messages, because messages get summarized and files don't.
- **Freeze between phases:** once R2 starts, don't send more work to the R1 checkers. Once R5 starts, the fixer only gets re-verify items, so the list being checked doesn't move.
- **Output locations:** `Output/` holds the user's PDFs and `Output/pr-description.md`. `_workspace/` holds working files. Both are gitignored.

## Errors

| Situation | What to do |
|---|---|
| An agent fails or returns nothing | Retry once with the same brief. Then mark it `blocked` and tell the user |
| A permission denial or blocked write | Don't retry it and don't route around it. Ask the user (CLAUDE.md) |
| A report claims something the files don't show | Treat the file as truth. Send the agent the specific mismatch once; then fix it yourself in a final pass |
| Agents disagree on something the brief should settle | Decide, edit the brief (it's what the next unit reuses), and normalize the outliers |
| `check.py` regresses after the agents finish | Find which agent's files cause it (the board's output column), and send those back once |

## Git and the PR

- Commit and push only when the user asks, and say which branch the commit landed on.
- After every push, write `Output/pr-description.md` for the branch's whole diff against main (CLAUDE.md Git rule). List only checks that were actually run.

## Test scenarios

**Normal: "Unit 4 사실 검토하고 고쳐줘"**
1. Step 0: no board, so start one, and create the branch `unit4-fact-fixes`.
2. R1: 8 short topics → 2 `fact-checker`s (4.1–4.4, 4.5–4.8).
3. R2: the merged findings show 12 items. The leader spot-checks the 4 Blocking items.
4. R3: the user picks 7.
5. R4: one `materials-fixer` for Unit 4.
6. R5: `check.py` matches the 43-warning baseline. The leader checks the edited questions. Round 1 of the re-verify finds 1 item `partly fixed`; it goes back to the fixer by ID; round 2 shows all fixed.
7. R6: the summaries changed, so the leader recombines the Unit 4 PDFs and reports. When asked, it commits, pushes, and writes `Output/pr-description.md`.

**Error: a fixer silently overwrites a textbook claim**
- In R5 the leader's spot check sees a ⚠️-worthy claim replaced outright. The textbook OCR, or a "textbook date" label, shows the textbook is the source.
- The leader sends the fixer that specific item by ID. The fixer restores the textbook's version with the family's ⚠️ wording.
- If the fixer is unavailable, the leader adds the ⚠️ note in a final pass and records it in the report.

**Error: the blind reviewer tries to open the key**
- The `no-answer-keys.sh` hook blocks the read.
- The reviewer continues from the question file and notes the block in its report. Nothing else changes.
