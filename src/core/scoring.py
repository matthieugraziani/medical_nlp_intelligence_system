"""
src/core/scoring.py — Calcul des scores de priorité
=====================================================
Scoring heuristique des contenus scientifiques et réglementaires.
Les scores sont des aides au tri, pas une évaluation clinique ou juridique.
"""

import re
import unicodedata

from config.sources import (
    REG_KEYWORDS_CRITICAL,
    REG_KEYWORDS_HIGH,
    REG_KEYWORDS_MEDIUM,
    REG_PRIORITY_LABELS,
    TECH_KEYWORDS,
)


def _normalize(text: str) -> str:
    """Normalise la casse et les accents pour comparer les mots-clés."""
    normalized = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _contains_keyword(text: str, keyword: str) -> bool:
    """Recherche un mot-clé comme terme, sans correspondance au milieu d'un mot."""
    normalized_keyword = _normalize(keyword)
    pattern = re.escape(normalized_keyword).replace(r"\ ", r"\s+")
    return re.search(rf"(?<!\w){pattern}(?!\w)", text) is not None


def tech_priority(title: str, summary: str) -> int:
    """Calcule un score de priorité technologique compris entre 1 et 5."""
    text = _normalize(f"{title} {summary}")
    matches = sum(_contains_keyword(text, keyword) for keyword in TECH_KEYWORDS)
    return min(1 + matches, 5)


def priority_stars(score: int) -> str:
    """Retourne une représentation visuelle bornée sur cinq niveaux."""
    bounded_score = max(1, min(int(score), 5))
    return "*" * bounded_score + "-" * (5 - bounded_score)


def reg_priority(title: str, summary: str, source: str) -> tuple[int, str]:
    """
    Classe la criticité à partir du contenu, jamais du seul nom de la source.

    Niveau 5 : signal critique explicite (rappel, retrait, alerte de sécurité).
    Niveau 4 : signal réglementaire élevé (approbation, certification).
    Niveau 3 : sujet réglementaire ou médical pertinent.
    Niveau 1 : aucun signal reconnu.

    Ce score heuristique doit être vérifié par un humain avant toute décision.
    """
    del source  # Conservé dans la signature pour compatibilité avec les agents.
    text = _normalize(f"{title} {summary}")

    if any(_contains_keyword(text, keyword) for keyword in REG_KEYWORDS_CRITICAL):
        score = 5
    elif any(_contains_keyword(text, keyword) for keyword in REG_KEYWORDS_HIGH):
        score = 4
    elif any(_contains_keyword(text, keyword) for keyword in REG_KEYWORDS_MEDIUM):
        score = 3
    else:
        score = 1

    return score, REG_PRIORITY_LABELS[score]
