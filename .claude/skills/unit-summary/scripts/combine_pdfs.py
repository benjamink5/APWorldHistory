#!/usr/bin/env python3
"""Combine a unit's topic summaries into one bookmarked PDF per language.

usage: python3 -I .claude/skills/unit-summary/scripts/combine_pdfs.py 1 [2 ...] [--lang EN|KR] [--remove-topic-pdfs]

For each language:
  1. Topic PDFs (Output/Unit<N>/Summaries/AP_WH_<N>.<t>_Summary_<L>.pdf) are made with md-to-pdf
     when they are missing, or when the summary's content changed since the last combine
     (it compares a SHA-256 of each Markdown file with the manifest).
  2. They are joined in topic order (5.10 after 5.9) into AP_WH_Unit<N>_Summary_<L>.pdf, with
     one bookmark per topic: the summary's H1, minus the "AP World History: Modern — " prefix.
  3. The manifest Output/Unit<N>/Summaries/.summary_manifest.json records the hashes, so
     status.py can tell whether the combined PDF is current. Unlike file times, it isn't
     fooled by branch switches.
--remove-topic-pdfs deletes the topic PDFs afterwards, keeping only the combined ones.
They are rebuilt automatically next time they are needed. The merger is a small
Swift/PDFKit program, compiled once into ~/Library/Caches/unit-summary/.
"""
import glob, hashlib, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
MD2PDF = os.path.join(REPO, ".claude/skills/md-to-pdf/scripts/md2pdf.py")
CACHE = os.path.expanduser("~/Library/Caches/unit-summary")
SRC = os.path.join(HERE, "merge_pdfs.swift")
BIN = os.path.join(CACHE, "merge_pdfs")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def manifest_path(unit):
    return os.path.join(REPO, f"Output/Unit{unit}/Summaries/.summary_manifest.json")


def load_manifest(unit):
    try:
        return json.load(open(manifest_path(unit), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def merger():
    if not os.path.exists(BIN) or os.path.getmtime(BIN) < os.path.getmtime(SRC):
        os.makedirs(CACHE, exist_ok=True)
        subprocess.run(["swiftc", "-O", SRC, "-o", BIN], check=True)
    return BIN


def title(md):
    for line in open(md, encoding="utf-8"):
        if line.startswith("# "):
            return re.sub(r"^(AP World History: Modern|AP 세계사: 모던)\s*—\s*", "", line[2:].strip())
    return os.path.basename(md)


def summaries(unit, lang):
    mds = glob.glob(os.path.join(REPO, f"Unit{unit}/Summaries/AP_WH_{unit}.*_Summary_{lang}.md"))
    return sorted(mds, key=lambda p: int(re.search(rf"AP_WH_{unit}\.(\d+)_", p).group(1)))


def combine(unit, lang, remove):
    mds = summaries(unit, lang)
    if not mds:
        print(f"Unit {unit} {lang}: no summaries in Unit{unit}/Summaries/")
        return False
    odir = os.path.join(REPO, f"Output/Unit{unit}/Summaries")
    man = load_manifest(unit)
    old = man.get(lang, {})
    pdf_of = lambda md: os.path.join(odir, os.path.basename(md)[:-3] + ".pdf")
    key = lambda md: os.path.relpath(md, REPO)
    hashes = {key(md): sha(md) for md in mds}
    render = [md for md in mds if not os.path.exists(pdf_of(md)) or old.get(key(md)) != hashes[key(md)]]
    if render:
        print(f"Unit {unit} {lang}: making {len(render)} topic PDF(s)")
        r = subprocess.run([sys.executable, "-I", MD2PDF] + [key(m) for m in render],
                           cwd=REPO, capture_output=True, text=True)
        for l in (r.stdout + r.stderr).splitlines():
            if "mermaid #" in l or "rror" in l:
                print("  " + l.strip())
        if r.returncode or any(not os.path.exists(pdf_of(m)) for m in render):
            print("  md2pdf failed; not combining")
            return False
    args = []
    for md in mds:
        args += [title(md), pdf_of(md)]
    out = os.path.join(odir, f"AP_WH_Unit{unit}_Summary_{lang}.pdf")
    res = subprocess.run([merger(), out] + args, capture_output=True, text=True)
    if res.returncode:
        print(res.stderr.strip())
        return False
    *starts, count = res.stdout.split()
    tids = [re.search(r"_(\d+\.\d+)_", p).group(1) for p in args[1::2]]
    print(f"✓ {os.path.relpath(out, REPO)}  {count} pages, {len(mds)} topics")
    print("  starts: " + "  ".join(f"{t}→{s}" for t, s in zip(tids, starts)))
    man[lang] = hashes
    json.dump(man, open(manifest_path(unit), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if remove:
        for md in mds:
            os.remove(pdf_of(md))
        print(f"  removed {len(mds)} topic PDF(s)")
    return True


if __name__ == "__main__":
    a = sys.argv[1:]
    langs, remove = ["EN", "KR"], "--remove-topic-pdfs" in a
    a = [x for x in a if x != "--remove-topic-pdfs"]
    if "--lang" in a:
        i = a.index("--lang")
        langs = [a[i + 1].upper()]
        del a[i:i + 2]
    if not a:
        sys.exit(__doc__)
    ok = all([combine(int(u), l, remove) for u in a for l in langs])
    sys.exit(0 if ok else 1)
