"""Pick the sentences of a label that answer each of the four questions.

Nothing is written by a model. Every sentence returned is copied from the label
(after removing section-number references such as "( 2.1 )" and "[see Warnings
and Precautions (5.2)]"), so the text cannot say something the label does not.
What can still go wrong is choosing the wrong sentences, and that is what the
evaluation measures.
"""
from __future__ import annotations

import re

ABBR = ["e.g.", "i.e.", "vs.", "approx.", "U.S.", "Dr.", "No.", "St.", "Inc.", "approx", "mL.", "etc."]
DOSE_UNIT = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:mg|mcg|microgram|g|mL|units?|IU|tablets?|capsules?|mEq|mg/kg|mcg/kg)\b", re.I)
HOW = re.compile(r"\b(?:once daily|twice daily|once a day|twice a day|empty stomach|with food|with meals|at bedtime|in the morning|by mouth|orally|swallow)\b", re.I)
USE_CUE = re.compile(r"\b(?:indicated|indication|is used|are used|used (?:for|to|in)|for the (?:treatment|relief|prevention|management)|treatment of)\b", re.I)
DOSE_WORD = re.compile(r"\b(?:once|twice|daily|every|recommended|starting|usual|initial|maintenance|maximum|day)\b", re.I)
AVOID_WORD = re.compile(r"\b(?:avoid|should not|do not|must not|contraindicated|not recommended|increase|decrease|reduce|raise|lower|concomitant|coadminist|co-administ|inhibitor|inducer|monitor)\w*", re.I)
HEADING = re.compile(r"^\s*\d{0,2}\s*(?:DRUG INTERACTIONS|CONTRAINDICATIONS|INDICATIONS\s*(?:AND|&)\s*USAGE|DOSAGE\s*(?:AND|&)\s*ADMINISTRATION)\s*[:\-]?\s*", re.I)


def clean(text: str) -> str:
    t = re.sub(r"\s+", " ", text or "").strip()
    t = HEADING.sub("", t)
    t = re.sub(r"\[\s*see[^\]]*\]", "", t, flags=re.I)
    t = re.sub(r"\(\s*see[^()]*(?:\([^()]*\)[^()]*)*\)", "", t, flags=re.I)
    t = re.sub(r"\(\s*\d+(?:\.\d+)*(?:\s*[,;\-]\s*\d+(?:\.\d+)*)*\s*\)", "", t)
    t = re.sub(r"\b\d{1,2}\.\d{1,2}\s+(?=[A-Z][a-z])", "", t)
    t = re.sub(r"\s*[\u2022\ufffd\u25cf\u00b7]\s*", ". ", t)
    t = re.sub(r"\s+([.,;:])", r"\1", t)
    t = re.sub(r"(?:\.\s*){2,}", ". ", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def sentences(text: str) -> list[str]:
    t = clean(text)
    for i, a in enumerate(ABBR):
        t = t.replace(a, a.replace(".", "\u2024"))
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", t)
    out, seen = [], set()
    for p in parts:
        p = p.replace("\u2024", ".").strip()
        key = re.sub(r"[^a-z0-9]+", " ", p.lower()).strip()
        if len(p.split()) < 5 or key in seen:
            continue
        seen.add(key)
        out.append(p if re.search(r"[.!?]$", p) else p + ".")
    return out


def _no_repeat(text: str, window: int = 90) -> str:
    """Highlights boxes repeat the section; cut the text where a stretch of it starts over, at a sentence end."""
    for i in range(window, len(text) - window):
        first = text.find(text[i:i + window])
        if first != i:
            head = text[:i].rstrip(" ,;:")
            ends = [m.end() for m in re.finditer(r"[.!?](?=\s|$)", head)]
            if ends:
                return head[:ends[-1]]
            return text
    return text


def _take(items: list[str], limit: int) -> str:
    chosen, used = [], 0
    for s in items:
        if chosen and used + len(s) > limit:
            break
        if not chosen and len(s) > limit:
            cut = s[:limit].rsplit(" ", 1)[0].rstrip(",;:")
            chosen.append(cut + "\u2026")
            break
        chosen.append(s)
        used += len(s) + 1
    return _no_repeat(" ".join(chosen))


def pick(qid: str, text: str) -> str:
    """The answer for one question from one label section ("" when the section is empty)."""
    ss = sentences(text)
    if not ss:
        return ""
    if qid == "use":
        said = [x for x in ss[:12] if USE_CUE.search(x)]
        return _take((said or ss)[:3], 380)
    if qid == "avoid":
        return _take(ss[:4], 480)
    head = ss[:150]
    if qid == "dose":
        scored = [(i, s) for i, s in enumerate(head)
                  if HOW.search(s) or (DOSE_UNIT.search(s) and DOSE_WORD.search(s))
                  or (i < 8 and re.search(r"\b(?:dose|dosage|dosing)\b", s, re.I))]
        if not scored:
            return _take(ss[:2], 420)
        return _take([s for _, s in sorted(scored)[:3]], 520)
    if qid == "interactions":
        hits = [s for s in head if AVOID_WORD.search(s) and "full prescribing information" not in s.lower()]
        return _take(hits[:4] or ss[:2], 520)
    raise ValueError(qid)


def answers_for(sections: dict[str, str]) -> dict[str, str]:
    names = {"use": "indications_and_usage", "dose": "dosage_and_administration",
             "avoid": "contraindications", "interactions": "drug_interactions"}
    return {q: pick(q, sections.get(s, "")) for q, s in names.items()}
