"""Rebuild beef_lines.txt from a cloned PACK-BIBLE-S1 folder, offline and on demand.

usage: python build_beef.py /path/to/PACK-BIBLE-S1 [beef_lines.txt]

Nothing is censored and no line is cut. Credits, headers, links and housekeeping lines are dropped and duplicates
removed. The bot does the same thing by itself on first use, so this is only needed for a manual rebuild.
"""
import glob, os, re, sys, random

import beef


def main():
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else beef._FILE
    seen, keys, lines = set(), set(), []
    for f in sorted(glob.glob(os.path.join(src, "*.txt")) + glob.glob(os.path.join(src, "*.md"))):
        try:
            raw = open(f, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for chunk in beef._chunks(raw):
            c = beef._clean(chunk)
            if not c:
                continue
            k = re.sub(r"[^a-z0-9]+", "", c.lower())
            if len(k) < 8 or k in seen or k[:60] in keys:
                continue
            seen.add(k)
            keys.add(k[:60])
            lines.append(c)
    random.Random(7).shuffle(lines)
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(len(lines), "lines ->", out)


if __name__ == "__main__":
    main()