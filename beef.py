"""Text bank for !autobeef / !autobeef1 / !autobeef2 (lines live in beef_lines.txt).

The bank is built from the PACK-BIBLE-S1 text pack (github.com/nullsx/PACK-BIBLE-S1). Nothing is censored and no
line is cut: the pack's paragraphs are taken whole, credits / headers / links are dropped, and duplicates are
removed. The built bank is cached in beef_lines.txt next to this file, so the download happens once; after that
the file is used, and a bundled starter bank covers the very first seconds.

pick(key, context): a random line that has not been used yet for this key (key = chat + person). When the
context (the other person's message) shares words with some lines, those are preferred. When every line has been
used for that key the deck is reshuffled, so repeats only happen after the whole bank is gone through.
"""
import os, random, re, threading

_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "beef_lines.txt")
_RAW = "https://raw.githubusercontent.com/nullsx/PACK-BIBLE-S1/main/"
_PACK = ("pack_bible.txt", "OFFENDERS_PACKING_BIBLE.txt", "Calms_Pack_Bible_1.txt", "Pack_Bible_4_1_1.txt",
         "Lurks_Pack_Bible.txt", "goonie_bible_1.txt", "42Packing_Bible-1-1.txt", "Pack_bible_1.txt",
         "joke_bible.txt", "SLUPIN_PACK_BIBLE_FOR_GODS.txt", "TAI_LUNGPACKBIBLE.txt", "steezy_pack_bible.txt",
         "SW_Pack_Bible_2.txt", "SW_Pack_Bible_3.txt", "kyicks_mini_bible.txt", "Packingbible.txt", "pack.md")
_STOP = set("the a an and or but to of in on at is are was were be i you u me my your ur yo ya it its that this "
            "with for from as so do dont just like im he she they we what how why who not no yes boy bro".split())
# Lines that are credits, headers, links or housekeeping instead of an actual pack line.
_JUNK = re.compile(r"https?://|www\.|\.com\b|t\.me|discord\.gg|@[a-z0-9_.]{2,}|"
                   r"packed by|packing bible|pack bible|bible by|made by|compiled|credits?|shoutout|shout out|"
                   r"all rights|copyright|part\s*\d+\b|volume\s*\d+\b|edition\b|"
                   r"^(ig|yt|tg|dc|dcs|note|notes|info|source|sources|update|updated)\s*[:\-]", re.I)
_LOCK = threading.Lock()
_USED = {}          # key -> set of line indexes already sent
_LINES = None
_BUILDING = False


def _clean(text):
    """One raw chunk -> a clean pack line, or None when it is useless."""
    c = text.replace("\r", " ").replace("\n", " ")
    c = c.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'").replace("\u2018", "'")
    c = re.sub(r"\s+", " ", c).strip()
    c = re.sub(r"^[\s\-\u2022*_>`~#|]+", "", c)                 # bullets, quotes, markdown
    c = re.sub(r"^\d+\s*[.)\-:]\s*", "", c)                     # numbering
    c = re.sub(r"^[A-Za-z .'\-]{2,20}:\s+", "", c, count=1)      # "ig: ..." style prefixes
    c = c.strip(" \t\"'`-~_*|")
    if not 12 <= len(c) <= 1200:
        return None
    if _JUNK.search(c):
        return None
    if sum(ch.isalpha() for ch in c) < len(c) * 0.6:            # mostly symbols/numbers: not a pack line
        return None
    if len(set(c.lower().split())) < 3:                          # "yeah yeah yeah"
        return None
    return c


def _chunks(raw):
    """A pack file -> candidate lines. Bullet files are one line each, everything else is one paragraph each."""
    if len(re.findall(r"^\s*[-*\u2022]", raw, re.M)) > 20:
        return [l for l in raw.split("\n") if l.strip()]
    return [p for p in re.split(r"\n\s*\n", raw)]


def _build():
    """Download the whole pack, clean it, drop duplicates and write the bank. Never raises."""
    global _LINES, _BUILDING
    with _LOCK:
        if _BUILDING:
            return
        _BUILDING = True
    try:
        import requests
        seen, keys, out = set(), set(), []
        for name in _PACK:
            try:
                r = requests.get(_RAW + name, timeout=45)
                if r.status_code != 200:
                    continue
                raw = r.text
            except Exception:
                continue
            for chunk in _chunks(raw):
                c = _clean(chunk)
                if not c:
                    continue
                k = re.sub(r"[^a-z0-9]+", "", c.lower())
                if len(k) < 8 or k in seen:
                    continue
                short = k[:60]
                if short in keys:                    # near duplicate that only differs at the end
                    continue
                seen.add(k)
                keys.add(short)
                out.append(c)
        if len(out) < 50:
            return
        random.Random(7).shuffle(out)
        tmp = _FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("\n".join(out) + "\n")
        os.replace(tmp, _FILE)
        _LINES = out
    except Exception:
        pass
    finally:
        with _LOCK:
            _BUILDING = False


def lines():
    global _LINES
    if _LINES is None:
        try:
            got = [l.strip() for l in open(_FILE, encoding="utf-8") if l.strip()]
        except OSError:
            got = []
        _LINES = got
        if len(got) < 200:                 # starter bank or nothing: fetch the real one in the background
            threading.Thread(target=_build, daemon=True).start()
    return _LINES


def _words(s):
    return {w for w in re.findall(r"[a-z]{3,}", (s or "").lower()) if w not in _STOP}


LONG_MAX = 900       # longer than this the engine would split it into two messages, so it is never picked
SHORT_MAX = 150      # characters: up to this is a "small" line, above it a "big" one (lines are never cut)


def pick(key, context="", size="short"):
    """size: "short" (whole lines of SHORT_MAX characters or less) or "long" (whole lines above that)."""
    bank = lines()
    if not bank:
        return ""
    pool = [i for i, l in enumerate(bank) if len(l) <= LONG_MAX and (len(l) <= SHORT_MAX) == (size != "long")]
    if not pool:
        pool = [i for i, l in enumerate(bank) if len(l) <= LONG_MAX] or list(range(len(bank)))
    key = (key, size)
    with _LOCK:
        used = _USED.setdefault(key, set())
        if all(i in used for i in pool):
            used.clear()
        free = [i for i in pool if i not in used]
        if not free:
            free = list(pool)
        ctx = _words(context)
        choice = None
        if ctx:
            scored = [(len(ctx & _words(bank[i])), i) for i in free]
            best = max(s for s, _ in scored)
            if best > 0:
                choice = random.choice([i for s, i in scored if s == best])
        if choice is None:
            choice = random.choice(free)
        used.add(choice)
        if len(_USED) > 500:
            _USED.pop(next(iter(_USED)))
        return bank[choice]


def count():
    return len(lines())


def forget(prefix):
    with _LOCK:
        for k in [k for k in _USED if str(k).startswith(prefix)]:
            _USED.pop(k, None)