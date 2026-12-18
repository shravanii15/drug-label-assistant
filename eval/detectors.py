"""Cheap detectors that flag an answer as suspect, using only the answer and the label text it cited.

No model is called. Each detector returns True when it thinks the answer is NOT safe to show as is.
"""
from __future__ import annotations

import re

STOP = set("""this that with from have been were will would should could their there which when what does into than then them they also
about other only used uses use take taken taking patients patient people person should must your you for and are the not may can who
more most some such these those each both any all one two three has had its it's however including include includes following""".split())
STRAY = re.compile(r"\(\s*note\b|\bnote:|in plain words|for a patient|in simple words|as per your request|short sentences|i've|i have kept|let me know|rephrase", re.I)
HARD_ANS = re.compile(r"\b(should not|must not|do not|don't|never)\b", re.I)
HARD_QUOTE = re.compile(r"contraindicat|\bavoid|do not|should not|must not|not recommended|should not be used|prohibit", re.I)
SOFT_QUOTE = re.compile(r"caution|monitor|may |might|could|consider|no clinically significant|does not appear|not altered", re.I)


def strip_markers(text: str) -> str:
    return re.sub(r"\s*\[[\d,\s]+\]", "", text)


def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in STOP]


def stem(w: str) -> str:
    return w[:5]


def grounding(answer: str, quotes: list[str], drug: str) -> float:
    """Share of the answer's content words (first five letters) that also appear in the cited text. 1.0 means fully covered."""
    pool = {stem(w) for q in quotes for w in words(q)}
    drug_stems = {stem(w) for w in words(drug)}
    mine = [stem(w) for w in words(strip_markers(answer)) if stem(w) not in drug_stems]
    return 1.0 if not mine else sum(w in pool for w in mine) / len(mine)


def stray_text(answer: str) -> bool:
    return bool(STRAY.search(answer))


def overstated(answer: str, quotes: list[str]) -> bool:
    """The answer says 'should not' but the label only says 'monitor' or 'use caution' and never uses a hard word."""
    q = " ".join(quotes)
    return bool(HARD_ANS.search(answer)) and bool(SOFT_QUOTE.search(q)) and not HARD_QUOTE.search(q)


def word_count(answer: str) -> int:
    return len(strip_markers(answer).split())
