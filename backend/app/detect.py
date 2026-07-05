"""Move detection — the Watcher stand-in.

Compares the live-enriched current employer against the stored last-known
employer. Company-name normalization avoids trivial false positives
("Acme Inc." vs "acme inc").
"""
from __future__ import annotations

import re

from .models import Champion, Move

_SUFFIXES = {"inc", "llc", "ltd", "corp", "co", "limited", "gmbh", "plc", "sa"}


def normalize_company(name: str) -> str:
    tokens = re.sub(r"[^\w\s]", " ", (name or "").lower()).split()
    tokens = [t for t in tokens if t not in _SUFFIXES]
    return " ".join(tokens).strip()


def current_employer_of(person_payload: dict) -> str:
    return (person_payload or {}).get("current_employer", "").strip()


def detect_move(champion: Champion, current_employer: str) -> Move:
    moved = bool(current_employer) and normalize_company(current_employer) != normalize_company(
        champion.last_known_employer
    )
    return Move(
        champion=champion,
        old_employer=champion.last_known_employer,
        new_employer=current_employer,
        moved=moved,
    )