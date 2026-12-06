#!/usr/bin/env python3
"""Show where a unit's topic summaries stand, and how to split the work among agents.

usage: python3 -I .claude/skills/unit-summary/scripts/status.py 3 [4 ...]
       python3 -I .claude/skills/unit-summary/scripts/status.py --ack 5.1 [5.2 ...]

--ack records that you checked a topic whose notes changed after its summary, and the
summary needs no rewrite (e.g. the notes fixed an error the summary had already left out).
It stores a hash of the current EN+KR notes and summaries in
Output/Unit<N>/Summaries/.summary_manifest.json ("checked"). The "notes" flag stays off
until either the notes or the summary changes again.

Reads only. For each topic in the unit's CED file it reports:
  notes      the notes' format: textbook (standard, textbook incorporated), ced (standard,
             textbook not yet in), imported (Units 3-5 style), or — (missing)
  lines      EN notes line count
  summary    EN/KR summary line counts, or —
  pdf        whether Output/ has the topic PDFs (EN/KR); they may be deleted once combined
  newer      "notes" if the notes changed after the summary was written (re-summarize)
Then whether the combined unit PDFs match the current summaries (by content hash, from the
manifest combine_pdfs.py writes), a suggested agent grouping for the topics still missing, and the next step.
"""
import glob, hashlib, json, os, re, subprocess, sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
SHORT_NOTES = 200  # EN notes under this many lines are grouped 2-4 topics per agent
GROUP_BUDGET = 450  # max EN note lines one agent reads when grouping short notes


def rel(p):
    return os.path.relpath(p, REPO)


def git_dirty():
    out = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--untracked-files=all"],
                         capture_output=True, text=True).stdout
    return {line[3:].strip() for line in out.splitlines()}


DIRTY = None


def changed_at(path):
    """Last change time: mtime if the file has uncommitted changes, else its last commit time."""
    global DIRTY
    if DIRTY is None:
        DIRTY = git_dirty()
    r = rel(path)
    if r in DIRTY or any(r.startswith(d) for d in DIRTY if d.endswith("/")):
        return os.path.getmtime(path)
    out = subprocess.run(["git", "-C", REPO, "log", "-1", "--format=%ct", "--", r],
                         capture_output=True, text=True).stdout.strip()
    return float(out) if out else os.path.getmtime(path)


def lines(path):
    with open(path, encoding="utf-8") as f:
        return sum(1 for _ in f)


def notes_format(path):
    if not os.path.exists(path):
        return "—"
    head = open(path, encoding="utf-8").read(1500)
    if "Textbook incorporated" in head:
        return "textbook"
    if "Textbook not yet incorporated" in head:
        return "ced"
    return "imported"


def topics(unit):
    ced = os.path.join(REPO, f"Unit{unit}/Notes/AP_WH_Unit{unit}_CED_EN.md")
    if not os.path.exists(ced):
        return None
    out = []
    for m in re.finditer(r"^## Topic (\d+\.\d+) (.+)$", open(ced, encoding="utf-8").read(), re.M):
        out.append((m.group(1), m.group(2).strip()))
    return out


def group(todo):
    """One topic per agent for full notes; pack short notes 2-4 per agent within a line budget."""
    groups, cur, cur_lines = [], [], 0
    for tid, n, fmt in todo:
        if fmt != "imported" or n >= SHORT_NOTES:
            groups.append([tid])
            continue
        if cur and (len(cur) == 4 or cur_lines + n > GROUP_BUDGET):
            groups.append(cur)
            cur, cur_lines = [], 0
        cur.append(tid)
        cur_lines += n
    if cur:
        groups.append(cur)
    return groups


def manifest(unit):
    return os.path.join(REPO, f"Output/Unit{unit}/Summaries/.summary_manifest.json")


def pair_hash(tid):
    unit = tid.split(".")[0]
    files = [os.path.join(REPO, f"Unit{unit}/{d}/AP_WH_{tid}_{k}_{l}.md")
             for d, k in (("Notes", "Notes"), ("Summaries", "Summary")) for l in ("EN", "KR")]
    h = hashlib.sha256()
    for f in files:
        h.update(open(f, "rb").read() if os.path.exists(f) else b"-")
    return h.hexdigest()


def load(unit):
    try:
        return json.load(open(manifest(unit), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ack(tids):
    for tid in tids:
        unit = tid.split(".")[0]
        m = load(unit)
        m.setdefault("checked", {})[tid] = pair_hash(tid)
        os.makedirs(os.path.dirname(manifest(unit)), exist_ok=True)
        json.dump(m, open(manifest(unit), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"{tid}: marked as checked (notes and summary as they are now)")


def report(unit):
    tl = topics(unit)
    print(f"\n=== Unit {unit} ===")
    if tl is None:
        print(f"  No CED file (Unit{unit}/Notes/AP_WH_Unit{unit}_CED_EN.md). Summaries need it for LOs.")
        return
    print(f"  {'topic':<6} {'notes':<9} {'lines':>5}  {'summary EN/KR':<14} {'pdf':<10} newer")
    todo, fmts, renote = [], set(), set()
    for tid, title in tl:
        nen = os.path.join(REPO, f"Unit{unit}/Notes/AP_WH_{tid}_Notes_EN.md")
        fmt = notes_format(nen)
        fmts.add(fmt)
        n = lines(nen) if os.path.exists(nen) else 0
        s = {l: os.path.join(REPO, f"Unit{unit}/Summaries/AP_WH_{tid}_Summary_{l}.md") for l in ("EN", "KR")}
        p = {l: os.path.join(REPO, f"Output/Unit{unit}/Summaries/AP_WH_{tid}_Summary_{l}.pdf") for l in ("EN", "KR")}
        have = all(os.path.exists(s[l]) for l in s)
        summ = "/".join(str(lines(s[l])) if os.path.exists(s[l]) else "—" for l in ("EN", "KR"))
        pdf = "yes" if all(os.path.exists(p[l]) for l in p) else "—"
        newer = ""
        if have and fmt != "—":
            nkr = nen.replace("_EN.md", "_KR.md")
            if max(changed_at(nen), changed_at(nkr)) > min(changed_at(s["EN"]), changed_at(s["KR"])) \
                    and load(unit).get("checked", {}).get(tid) != pair_hash(tid):
                newer = "notes"
                renote.add(tid)
        print(f"  {tid:<6} {fmt:<9} {n:>5}  {summ:<14} {pdf:<10} {newer}")
        if fmt != "—" and (not have or newer):
            todo.append((tid, n, fmt))
        if fmt == "—":
            print(f"         ↳ no notes for {tid}; nothing to summarize")

    comb = [os.path.join(REPO, f"Output/Unit{unit}/Summaries/AP_WH_Unit{unit}_Summary_{l}.pdf") for l in ("EN", "KR")]
    mds = glob.glob(os.path.join(REPO, f"Unit{unit}/Summaries/AP_WH_{unit}.*_Summary_*.md"))
    comb_ok = False
    if not all(os.path.exists(c) for c in comb):
        print("  combined PDFs: —")
    else:
        try:
            man = json.load(open(os.path.join(REPO, f"Output/Unit{unit}/Summaries/.summary_manifest.json"), encoding="utf-8"))
        except (OSError, ValueError):
            man = None
        if man is None:
            print("  combined PDFs: yes, but built before the manifest existed; rerun combine_pdfs.py to be sure")
        else:
            cur = {rel(m): hashlib.sha256(open(m, "rb").read()).hexdigest() for m in mds}
            built = {**man.get("EN", {}), **man.get("KR", {})}
            changed = [k for k in cur if built.get(k) != cur[k]] + [k for k in built if k not in cur]
            comb_ok = not changed
            print("  combined PDFs: " + ("current" if comb_ok else f"stale ({len(changed)} summary file(s) differ from the last combine)"))
    pdf_next = bool(mds) and not comb_ok
    if "ced" in fmts:
        print("  note: some notes are CED drafts (textbook not yet in). Their summaries will need redoing after stage 2.")
    if "imported" in fmts:
        print("  note: imported notes (Units 3-5 style). The brief's 'Units 3-5' overrides apply.")
    if todo:
        g = group(todo)
        print(f"  to write or check: {len(todo)} topic(s) → {len(g)} agent(s): " + "  ".join("+".join(x) for x in g))
        if any(t[0] in renote for t in todo):
            print("  'notes' = the notes changed after the summary. Check that change first (git log -p); "
                  "if the summary already avoids it, run status.py --ack <topic> instead of rewriting.")
        print("  next: spawn the agents (SKILL.md step 2)")
    elif pdf_next:
        print("  next: PDFs (SKILL.md step 5: combine_pdfs.py makes any missing topic PDFs itself)")
    elif not mds:
        print("  next: nothing to do (no notes)")
    else:
        print("  next: nothing; summaries and PDFs are current")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--ack":
        ack(sys.argv[2:])
        sys.exit(0)
    for a in sys.argv[1:]:
        report(int(a))
