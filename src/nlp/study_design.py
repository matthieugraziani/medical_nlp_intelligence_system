"""Explainable, rule-based classification of scientific study designs.

This module describes publication type only. It does not grade evidence quality,
risk of bias, clinical validity, or suitability for an individual patient.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable


def _normalize(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value.casefold())
    plain = "".join(
        character for character in normalized
        if not unicodedata.combining(character)
    )
    return re.sub(r"[^a-z0-9]+", " ", plain).strip()


_RULES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "meta_analysis",
        "Méta-analyse",
        ("meta analysis", "meta analyses", "meta-analysis", "meta-analyses"),
    ),
    (
        "systematic_review",
        "Revue systématique",
        ("systematic review", "systematic literature review"),
    ),
    (
        "randomized_controlled_trial",
        "Essai contrôlé randomisé",
        (
            "randomized controlled trial",
            "randomised controlled trial",
            "randomized clinical trial",
            "randomised clinical trial",
            "random allocation",
        ),
    ),
    (
        "clinical_trial",
        "Essai clinique",
        ("clinical trial", "phase i trial", "phase ii trial", "phase iii trial"),
    ),
    (
        "cohort_study",
        "Étude de cohorte",
        ("cohort study", "prospective cohort", "retrospective cohort"),
    ),
    (
        "case_control_study",
        "Étude cas-témoins",
        ("case control study", "case-control study"),
    ),
    (
        "diagnostic_accuracy_study",
        "Étude de précision diagnostique",
        (
            "diagnostic accuracy",
            "diagnostic test accuracy",
            "sensitivity and specificity",
        ),
    ),
    (
        "case_report",
        "Cas clinique publié",
        ("case report", "case reports", "rapport de cas", "cas clinique"),
    ),
    (
        "case_series",
        "Série de cas",
        ("case series", "case-series"),
    ),
    (
        "observational_study",
        "Étude observationnelle",
        ("observational study", "cross sectional study", "cross-sectional study"),
    ),
    (
        "preclinical_study",
        "Étude préclinique",
        ("in vitro", "animal model", "murine model", "preclinical study"),
    ),
)


def classify_study_design(
    *,
    title: str,
    text: str,
    source: str,
    publication_types: Iterable[str] = (),
) -> dict[str, object]:
    """Return a descriptive study-design label and the explicit matching reason."""
    normalized_types = [_normalize(str(item)) for item in publication_types]
    normalized_text = _normalize(" ".join((title, text, *normalized_types)))

    if source == "ClinicalTrials.gov":
        design = "clinical_trial_registry"
        label = "Enregistrement d'essai clinique"
        reasons = ["Notice issue du registre public ClinicalTrials.gov"]
    else:
        matched: tuple[str, str, tuple[str, ...]] | None = None
        for rule in _RULES:
            key, _, patterns = rule
            if any(_normalize(pattern) in normalized_text for pattern in patterns):
                matched = rule
                break

        if matched:
            design, label, patterns = matched
            matched_pattern = next(
                pattern for pattern in patterns
                if _normalize(pattern) in normalized_text
            )
            reasons = [f"Indice explicite détecté : {matched_pattern}"]
        elif source.casefold() == "arxiv":
            design = "preprint"
            label = "Prépublication"
            reasons = ["Source de prépublication : ArXiv"]
        elif any(value in normalized_types for value in ("journal article", "article")):
            design = "journal_article_unspecified"
            label = "Article scientifique — type non précisé"
            reasons = ["Type de publication PubMed générique, sans plan d'étude identifié"]
        else:
            design = "unknown"
            label = "Type non déterminé"
            reasons = ["Aucun indice explicite de plan d'étude détecté"]

    return {
        "study_design": design,
        "study_design_label": label,
        "study_design_reasons": reasons,
        "study_design_method": "deterministic_rules_v1",
    }
