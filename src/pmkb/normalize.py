"""Arabic text utilities: light cleanup for display, and a separate search normalizer.

Design rule (see docs/architecture.md): the raw OCR text is never mutated. Functions in
this module always return new strings; the pipeline stores raw, cleaned and search forms
separately.
"""
from __future__ import annotations

import re
import unicodedata

TASHKEEL = "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0653\u0654\u0655\u0656\u0657\u0658\u0670"
TATWEEL = "\u0640"
ARABIC_LETTERS_RE = re.compile(r"[\u0621-\u064a\u066e-\u06d3\u06fa-\u06ff]")
ARABIC_DIACRITICS_RE = re.compile("[" + re.escape(TASHKEEL) + "]")
ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
EXT_ARABIC_INDIC = "۰۱۲۳۴۵۶۷۸۹"
DIGITS_TRANS = str.maketrans(ARABIC_INDIC + EXT_ARABIC_INDIC, "0123456789" * 2)

ZERO_WIDTH_RE = re.compile("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff\u00ad]")
CONTROL_RE = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
SPACES_RE = re.compile(r"[ \t\u00a0\u2000-\u200a\u202f\u205f]+")


def strip_tashkeel(text: str) -> str:
    """Remove harakat and tatweel (does not touch letters)."""
    return ARABIC_DIACRITICS_RE.sub("", text).replace(TATWEEL, "")


def strip_tatweel(text: str) -> str:
    return text.replace(TATWEEL, "")


def normalize_digits(text: str) -> str:
    return text.translate(DIGITS_TRANS)


def arabic_ratio(text: str) -> float:
    letters = [c for c in text if not c.isspace() and c not in ".,;:!?()[]{}«»\"'-"]
    if not letters:
        return 0.0
    arabic = sum(1 for c in letters if ARABIC_LETTERS_RE.match(c) or c in TASHKEEL)
    return arabic / len(letters)


def clean_ocr_text(text: str) -> str:
    """Conservative display cleanup for OCR output.

    Removes control/zero-width characters and stray tatweel, collapses horizontal spaces,
    trims trailing spaces per line and collapses 3+ blank lines. Keeps all letters,
    diacritics, punctuation, digits and line breaks so nothing lexical is lost.
    """
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = ZERO_WIDTH_RE.sub("", text)
    text = CONTROL_RE.sub("", text)
    text = strip_tatweel(text)
    out_lines = []
    blank = 0
    for line in text.split("\n"):
        line = SPACES_RE.sub(" ", line).strip()
        if line:
            blank = 0
            out_lines.append(line)
        else:
            blank += 1
            if blank <= 1:
                out_lines.append("")
    return "\n".join(out_lines).strip()


def normalize_arabic_search(text: str) -> str:
    """Aggressive normalization used ONLY for the search index and dictionary matching.

    Unifies alef/hamza forms, ta marbuta, alef maqsura, removes tashkeel/tatweel,
    normalizes digits and punctuation, lowercases Latin, collapses whitespace.
    """
    return _normalize_search_with_map(text)[0]


def normalize_with_map(text: str) -> tuple[str, list[int]]:
    """Same output as `normalize_arabic_search`, plus a map from each normalized

    character index to its index in the original string. Used to inspect the raw
    (diacritized) form of a normalized dictionary match for homograph disambiguation.
    """
    return _normalize_search_with_map(text)


def _normalize_search_with_map(orig: str) -> tuple[str, list[int]]:
    if not orig:
        return "", []
    # Per-character NFKC keeps original character offsets valid even when a
    # compatibility character expands to several characters.
    stage: list[tuple[str, int]] = []
    for i, ch in enumerate(orig):
        for nch in unicodedata.normalize("NFKC", ch):
            if ZERO_WIDTH_RE.match(nch):
                continue
            if ord(nch) < 32 and nch not in "\n\r\t":
                nch = " "
            stage.append((nch, i))
    # Strip tashkeel and tatweel
    stage = [(ch, i) for ch, i in stage
             if ch not in TASHKEEL and ch != TATWEEL and not ("\u064b" <= ch <= "\u065f") and ch != "\u0670"]
    conv: list[tuple[str, int]] = []
    for ch, i in stage:
        if ch in "إأآٱٲٳ":
            ch = "ا"
        elif ch in ("ى", "ئ"):
            ch = "ي"
        elif ch == "ؤ":
            ch = "و"
        elif ch == "ة":
            ch = "ه"
        elif ch == "ء":
            continue
        elif ch == "ک":
            ch = "ك"
        elif ch == "ی":
            ch = "ي"
        elif "٠" <= ch <= "٩":
            ch = str(ord(ch) - ord("٠"))
        elif ch in "۰۱۲۳۴۵۶۷۸۹":
            ch = str("۰۱۲۳۴۵۶۷۸۹".index(ch))
        elif ch.isalnum() or ch == "_":
            if "A" <= ch <= "Z":
                ch = ch.lower()
        else:
            ch = " "
        conv.append((ch, i))
    out: list[str] = []
    imap: list[int] = []
    prev_space = True
    for ch, i in conv:
        if ch == " ":
            if prev_space:
                continue
            out.append(" ")
            imap.append(i)
            prev_space = True
        else:
            out.append(ch)
            imap.append(i)
            prev_space = False
    while out and out[-1] == " ":
        out.pop()
        imap.pop()
    return "".join(out), imap


def normalize_for_match(text: str) -> str:
    """Normalization variant optimized for entity dictionary matching.

    Keeps word boundaries but also splits common attached prefixes later in matcher.
    """
    return normalize_arabic_search(text)


def word_tokens(text: str) -> list[str]:
    """Arabic/Latin word tokens (with diacritics removed), preserving original letters."""
    text = strip_tashkeel(text)
    return re.findall(r"[\u0621-\u064aA-Za-z0-9]+", text)


def count_arabic_words(text: str) -> int:
    return len(re.findall(r"[\u0621-\u064a]+", strip_tashkeel(text)))


def split_sentences(text: str) -> list[str]:
    """Split Arabic prose into sentences on ., ؟, !, ؛ and newlines (keeps punctuation)."""
    if not text:
        return []
    chunks = re.split(r"(?<=[.!؟?؛])\s+|\n+", text)
    return [c.strip() for c in chunks if c and c.strip()]


def strip_promo_lines(text: str) -> str:
    """Remove publisher running headers/footers and page-number-only lines from cleaned OCR."""
    out = []
    for line in text.split("\n"):
        s = strip_tashkeel(line).strip()
        if re.fullmatch(r"\d{1,4}", normalize_digits(s)):
            continue
        out.append(line)
    return "\n".join(out).strip()
