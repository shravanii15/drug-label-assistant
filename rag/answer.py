"""Answer a question only from retrieved label passages, cite them, or refuse.

Three ways to refuse, all explicit and recorded in the result:
  no_passages   the drug has no passages at all
  weak_match    the best passage scores below MIN_SCORE, so no model call is made
  not_supported the model says the passages do not answer it, or it gives an answer
                that cites no passage (an uncited answer is never shown)

MIN_SCORE is a provisional starting value. It has NOT been tuned. Tuning it on a
development split, and measuring it on a held-out split, is part of the evaluation.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

import requests

from rag.retrieve import Passage

MIN_SCORE = 0.55  # provisional, untuned
REFUSAL_TEXT = "The FDA labels I have do not support an answer to this question."
NOT_SUPPORTED = "NOT_SUPPORTED"
GENERATE_URL = "http://localhost:11434/api/generate"
GENERATOR = "llama3.2:3b"

SECTION_LABELS = {
    "indications_and_usage": "Indications and Usage",
    "dosage_and_administration": "Dosage and Administration",
    "contraindications": "Contraindications",
    "drug_interactions": "Drug Interactions",
    "dosage_and_administration_tables": "Dosage and Administration (table)",
    "drug_interactions_tables": "Drug Interactions (table)",
}

Generator = Callable[[str], str]


@dataclass
class Source:
    number: int
    drug: str
    section: str
    set_id: str
    quote: str


@dataclass
class Answer:
    status: str                      # "answered" or "refused"
    text: str
    reason: str                      # why: ok / no_passages / weak_match / not_supported
    sources: list[Source] = field(default_factory=list)
    top_score: float | None = None
    raw_reply: str = ""              # exactly what the model wrote, kept so refusals can be inspected


def build_prompt(question: str, drug: str, passages: list[Passage]) -> str:
    blocks = "\n\n".join(
        f"[{i}] ({SECTION_LABELS.get(p.section, p.section)})\n{p.text}"
        for i, p in enumerate(passages, 1))
    return (
        f"You answer questions about the drug {drug} using ONLY the numbered passages below, "
        "taken from its FDA label.\n"
        "Rules:\n"
        "- Use only facts stated in the passages. Do not use outside knowledge.\n"
        "- After every claim, cite the passage number like [1].\n"
        "- If the passages give even part of the answer, give that part.\n"
        f"- Only if the passages say nothing relevant at all, reply with exactly: {NOT_SUPPORTED}\n"
        "- Write for a patient in plain words, at most 3 short sentences.\n\n"
        f"Passages:\n{blocks}\n\nQuestion: {question}\nAnswer:")


def refusal(reason: str, top: float | None = None, raw: str = "") -> Answer:
    return Answer("refused", REFUSAL_TEXT, reason, [], top, raw)


def is_refusal(reply: str) -> bool:
    """True only when the model's reply IS the refusal word, not when it merely mentions it."""
    return reply.strip().strip(".!*`\"' ").upper().startswith(NOT_SUPPORTED)


def cited_numbers(text: str, max_number: int) -> list[int]:
    found = {int(n) for n in re.findall(r"\[(\d+)\]", text)}
    return sorted(n for n in found if 1 <= n <= max_number)


def answer(question: str, drug: str, passages: list[Passage], generate: Generator,
           min_score: float = MIN_SCORE) -> Answer:
    if not passages:
        return refusal("no_passages")
    top = max(p.score for p in passages)
    if top < min_score:
        return refusal("weak_match", top)
    reply = generate(build_prompt(question, drug, passages)).strip()
    if not reply or is_refusal(reply):
        return refusal("not_supported", top, reply)
    numbers = cited_numbers(reply, len(passages))
    if not numbers:
        return refusal("not_supported", top, reply)
    sources = [Source(n, passages[n - 1].drug, SECTION_LABELS.get(passages[n - 1].section, passages[n - 1].section),
                      passages[n - 1].set_id, passages[n - 1].text) for n in numbers]
    return Answer("answered", reply, "ok", sources, top, reply)


def ollama_generate(prompt: str, model: str = GENERATOR) -> str:
    """Call the local model. Heavy: needs about 2.5 GB free RAM for the 3B model."""
    response = requests.post(GENERATE_URL, timeout=300, json={
        "model": model, "prompt": prompt, "stream": False, "keep_alive": 0,
        "options": {"temperature": 0, "num_ctx": 2048, "num_predict": 250}})
    response.raise_for_status()
    return response.json()["response"]
