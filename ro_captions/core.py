"""Core logic: clean words, group them into short captions, write SRT.

Everything here works on plain word lists, so it can be tested without
running a speech model.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

# Old cedilla letters -> correct Romanian comma-below letters.
CEDILLA_FIX = str.maketrans({"ş": "ș", "Ş": "Ș", "ţ": "ț", "Ţ": "Ț"})

# Common words speech models write without diacritics.
# Kept conservative: only words with a single, unambiguous fix.
DEFAULT_FIXES = {
    "si": "și",
    "sa": "să",
    "inca": "încă",
    "dupa": "după",
    "intr-un": "într-un",
    "intr-o": "într-o",
    "fara": "fără",
    "pana": "până",
    "asa": "așa",
    "multumesc": "mulțumesc",
    "buna": "bună",
    "frumoasa": "frumoasă",
    "dumneavoastra": "dumneavoastră",
    "tau": "tău",
    "sunteti": "sunteți",
    "stii": "știi",
    "stiu": "știu",
    "mananc": "mănânc",
    "romania": "România",
    "romaneste": "românește",
}

PUNCT_RE = re.compile(r"[^\w\-ăâîșțĂÂÎȘȚ']", re.UNICODE)


@dataclass
class Word:
    text: str
    start: float
    end: float


@dataclass
class Caption:
    text: str
    start: float
    end: float


def load_fixes(path: str | Path | None) -> dict[str, str]:
    """Default diacritic fixes plus the user's own JSON dictionary.

    The JSON maps what the model writes to what it should be, e.g.
    {"nike": "Nike", "barbershop": "BarberShop", "frizerie": "frizerie"}.
    Keys are matched case-insensitively.
    """
    fixes = {k.lower(): v for k, v in DEFAULT_FIXES.items()}
    if path:
        user = json.loads(Path(path).read_text(encoding="utf-8"))
        fixes.update({k.lower(): v for k, v in user.items()})
    return fixes


def clean_word(text: str, fixes: dict[str, str]) -> str:
    """Strip punctuation, fix cedillas, apply the fix dictionary."""
    word = text.strip().translate(CEDILLA_FIX)
    word = PUNCT_RE.sub("", word).strip("-'")
    if not word:
        return ""
    fixed = fixes.get(word.lower())
    if fixed is None:
        return word
    # Keep a capital first letter if the speaker's word had one.
    if word[0].isupper() and fixed[0].islower():
        fixed = fixed[0].upper() + fixed[1:]
    return fixed


def apply_phrase_fixes(words: list[Word], fixes: dict[str, str]) -> list[Word]:
    """Merge multi-word mistakes, e.g. {"bar ber shop": "BarberShop"}."""
    phrases = {k: v for k, v in fixes.items() if " " in k}
    if not phrases:
        return words
    out: list[Word] = []
    i = 0
    while i < len(words):
        for key, value in sorted(phrases.items(), key=lambda kv: -len(kv[0])):
            n = len(key.split())
            chunk = " ".join(w.text.lower() for w in words[i:i + n])
            if chunk == key:
                out.append(Word(value, words[i].start, words[i + n - 1].end))
                i += n
                break
        else:
            out.append(words[i])
            i += 1
    return out


def clean_words(words: list[Word], fixes: dict[str, str]) -> list[Word]:
    cleaned = [Word(clean_word(w.text, fixes), w.start, w.end) for w in words]
    cleaned = [w for w in cleaned if w.text]
    return apply_phrase_fixes(cleaned, fixes)


def group_captions(
    words: list[Word],
    max_words: int = 3,
    max_chars: int = 18,
    pause: float = 0.6,
) -> list[Caption]:
    """Group words into short captions of 1 to max_words words.

    A new caption starts when the current one is full, would get too
    long, or the speaker pauses longer than `pause` seconds.
    """
    captions: list[Caption] = []
    current: list[Word] = []
    for w in words:
        if current:
            text_len = len(" ".join(x.text for x in current + [w]))
            gap = w.start - current[-1].end
            if len(current) >= max_words or text_len > max_chars or gap > pause:
                captions.append(_to_caption(current))
                current = []
        current.append(w)
    if current:
        captions.append(_to_caption(current))
    return captions


def _to_caption(words: list[Word]) -> Caption:
    return Caption(" ".join(w.text for w in words), words[0].start, words[-1].end)


def close_gaps(captions: list[Caption], min_duration: float = 0.25) -> list[Caption]:
    """Each caption stays on screen until the next one starts: no flicker."""
    for cur, nxt in zip(captions, captions[1:]):
        cur.end = nxt.start
    for c in captions:
        if c.end - c.start < min_duration:
            c.end = c.start + min_duration
    # Fix any overlap the minimum duration created.
    for cur, nxt in zip(captions, captions[1:]):
        if cur.end > nxt.start:
            nxt.start = cur.end
            nxt.end = max(nxt.end, nxt.start + 0.01)
    return captions


def apply_case(captions: list[Caption], case: str) -> list[Caption]:
    for c in captions:
        if case == "upper":
            c.text = c.text.upper()
        elif case == "lower":
            c.text = c.text.lower()
    return captions


def _ts(seconds: float) -> str:
    ms = int(round(max(seconds, 0) * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def to_srt(captions: list[Caption]) -> str:
    blocks = [
        f"{i}\n{_ts(c.start)} --> {_ts(c.end)}\n{c.text}\n"
        for i, c in enumerate(captions, 1)
    ]
    return "\n".join(blocks)
