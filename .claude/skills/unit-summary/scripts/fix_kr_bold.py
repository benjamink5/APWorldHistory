#!/usr/bin/env python3
"""Find and fix Korean bold that GitHub (CommonMark/GFM) leaves unclosed.

usage: python3 -I .claude/skills/unit-summary/scripts/fix_kr_bold.py [--fix] FILE...

GitHub doesn't close bold when the closing ** comes right after punctuation and right
before a letter, e.g. **악바르 (Akbar)**는 or **"기독교의 섬"**이라고. It prints the **
literally. Pandoc, which makes the PDFs, renders both forms, so only the Markdown on
GitHub shows the problem.

Without --fix, it lists the broken spans and exits 1 if there are any. With --fix it
rewrites them:
  **악바르 (Akbar)**는          → **악바르** (Akbar)는          English parentheses moved out
  **"그림자 칼리프 (Shadow caliph)"**로 → "**그림자 칼리프** (Shadow caliph)"로   quotes moved out too
  **50%에서 90%**가             → **50%에서 90%가**            last resort: particle moved in
Anything else is listed as "unresolved" for a hand fix. Fenced code blocks are skipped.
If pandoc is installed, it also confirms the result renders with no literal ** on GitHub.
"""
import re, shutil, subprocess, sys, unicodedata

QUOTES = [('"', '"'), ("'", "'"), ("“", "”"), ("‘", "’"), ("『", "』"), ("「", "」"), ("《", "》"), ("〈", "〉")]


def is_punct(ch):
    return bool(ch) and unicodedata.category(ch)[0] in "PS"


def is_letter(ch):
    return bool(ch) and unicodedata.category(ch)[0] in "LN"


def is_hangul(ch):
    return bool(ch) and ("가" <= ch <= "힣" or "ㄱ" <= ch <= "ㆎ")


def split_trailing_paren(inner):
    """'악바르 (Akbar)' → ('악바르', ' (Akbar)'); handles one level of nesting. None if no trailing ' (...)'."""
    if not inner.endswith(")"):
        return None
    depth = 0
    for i in range(len(inner) - 1, -1, -1):
        c = inner[i]
        if c == ")":
            depth += 1
        elif c == "(":
            depth -= 1
            if depth == 0:
                head = inner[:i]
                if head.endswith(" ") and head.strip():
                    return head.rstrip(" "), " " + inner[i:]
                return None
    return None


def fix_span(inner, after, mk="**"):
    """Return (replacement for <mk>inner<mk>, chars of `after` consumed) or None."""
    sp = split_trailing_paren(inner)
    if sp:
        return f"{mk}{sp[0]}{mk}{sp[1]}", 0
    for o, c in QUOTES:
        if inner.startswith(o) and inner.endswith(c) and len(inner) > len(o) + len(c):
            core = inner[len(o):-len(c)]
            sp = split_trailing_paren(core)
            if sp:
                return f"{o}{mk}{sp[0]}{mk}{sp[1]}{c}", 0
            # the closing quote is punctuation, so ** before it closes even after "." or "?"
            return f"{o}{mk}{core}{mk}{c}", 0
    m = re.match(r"[가-힣]+", after)
    if m:
        return f"{mk}{inner}{m.group(0)}{mk}", len(m.group(0))
    return None


def scan_line(line):
    """Yield (start, end, inner, kind, marker) for each bold (**) or bold-italic (***) span
    that GitHub would leave unclosed."""
    for mk, rx in (("**", r"(?<!\*)\*\*(?!\*)"), ("***", r"(?<!\*)\*\*\*(?!\*)")):
        yield from scan_marker(line, mk, rx)


def scan_marker(line, mk, rx):
    w = len(mk)
    pos = [m.start() for m in re.finditer(rx, line)]
    for a, b in zip(pos[0::2], pos[1::2]):
        inner = line[a + w:b]
        before, after = line[a - 1] if a else "", line[b + w] if b + w < len(line) else ""
        if not inner or inner != inner.strip():
            continue
        bad_close = is_punct(inner[-1]) and is_letter(after)
        bad_open = is_punct(inner[0]) and is_letter(before)
        if bad_close or bad_open:
            yield a, b + w, inner, "close" if bad_close else "open", mk


def process(path, fix):
    text = open(path, encoding="utf-8").read()
    out, found, fixed, unresolved, fence = [], 0, 0, [], False
    for no, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith("```"):
            fence = not fence
        if fence or "**" not in line:
            out.append(line)
            continue
        spans = sorted(scan_line(line))
        found += len(spans)
        if not fix or not spans:
            for _, _, inner, kind, mk in spans:
                print(f"{path}:{no}: {kind}: {mk}{inner}{mk}")
            out.append(line)
            continue
        new, last = [], 0
        for a, b, inner, kind, mk in spans:
            r = fix_span(inner, line[b:], mk) if kind == "close" and a >= last else None
            if r is None:
                unresolved.append((no, mk + inner + mk))
                continue
            rep, eat = r
            new.append(line[last:a] + rep)
            last = b + eat
            fixed += 1
        new.append(line[last:])
        out.append("".join(new))
    if fix and fixed:
        open(path, "w", encoding="utf-8").write("\n".join(out))
    for no, span in unresolved:
        print(f"{path}:{no}: unresolved: {span}")
    return found, fixed, len(unresolved)


def gfm_literal(paths):
    if not shutil.which("pandoc"):
        return None
    n = 0
    for p in paths:
        html = subprocess.run(["pandoc", "-f", "gfm", "-t", "html", p], capture_output=True, text=True).stdout
        n += re.sub(r"<code>.*?</code>|<pre.*?</pre>", "", html, flags=re.S).count("**")
    return n


if __name__ == "__main__":
    args = sys.argv[1:]
    fix = "--fix" in args
    files = [a for a in args if a != "--fix"]
    if not files:
        sys.exit(__doc__)
    tf = tx = tu = 0
    for f in files:
        a, b, c = process(f, fix)
        tf, tx, tu = tf + a, tx + b, tu + c
    print(f"{len(files)} file(s): {tf} broken span(s)" + (f", {tx} fixed, {tu} unresolved" if fix else ""))
    g = gfm_literal(files)
    if g is not None:
        print(f"GitHub render check: {g} literal ** left")
    sys.exit(1 if (tu if fix else tf) or g else 0)
