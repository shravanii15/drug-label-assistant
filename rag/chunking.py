"""Split label section text into overlapping chunks the assistant can search.

Why chunk: a label section can be 30,000 characters long. The assistant searches
for the few passages that answer a question, so each passage must be small enough
to be specific and large enough to make sense on its own. Chunks follow sentence
boundaries, so a warning is never cut in the middle of a sentence, and each chunk
repeats the end of the one before it so a fact at a boundary is not lost.

The result is deterministic: the same text always gives the same chunks and ids.
"""
from __future__ import annotations

import hashlib
import re

TARGET_WORDS = 180   # aim for about this many words per chunk
MAX_WORDS = 260      # a single sentence longer than this is split by words
OVERLAP_WORDS = 30   # trailing words repeated at the start of the next chunk

_PARAGRAPH = re.compile(r"\n\s*\n")
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\[\"'])")


def split_sentences(text: str) -> list[str]:
    """Sentences in order. Paragraph breaks always end a sentence."""
    sentences: list[str] = []
    for paragraph in _PARAGRAPH.split(text.strip()):
        flat = " ".join(paragraph.split())
        if not flat:
            continue
        sentences.extend(s for s in _SENTENCE.split(flat) if s)
    return sentences


def _split_long(sentence: str, max_words: int) -> list[str]:
    words = sentence.split()
    return [" ".join(words[i:i + max_words]) for i in range(0, len(words), max_words)]


def chunk_text(
    text: str,
    target: int = TARGET_WORDS,
    max_words: int = MAX_WORDS,
    overlap: int = OVERLAP_WORDS,
) -> list[str]:
    """Return chunks of about `target` words that follow sentence boundaries."""
    pieces: list[str] = []
    for sentence in split_sentences(text):
        if len(sentence.split()) > max_words:
            pieces.extend(_split_long(sentence, max_words))
        else:
            pieces.append(sentence)

    chunks: list[str] = []
    current: list[str] = []
    current_words = 0
    new_words = 0  # words in `current` that are not just overlap from the last chunk
    for piece in pieces:
        n = len(piece.split())
        if current and current_words + n > target:
            chunks.append(" ".join(current))
            tail: list[str] = []
            tail_words = 0
            for previous in reversed(current):
                pn = len(previous.split())
                if tail_words + pn > overlap:
                    break
                tail.insert(0, previous)
                tail_words += pn
            current, current_words, new_words = tail, tail_words, 0
        current.append(piece)
        current_words += n
        new_words += n
    if current and new_words > 0:
        chunks.append(" ".join(current))
    return chunks


def chunk_id(label_key: str, section_name: str, index: int) -> str:
    """Stable id: the same label, section and position always give the same id."""
    raw = f"{label_key}|{section_name}|{index}".encode("utf-8")
    return hashlib.sha1(raw).hexdigest()[:16]


def embed_text(drug: str, section_name: str, text: str) -> str:
    """The text that is embedded: a short header so the vector knows its context."""
    return f"Drug: {drug}. Section: {section_name.replace('_', ' ')}. {text}"
