"""Tests for deterministic and explainable study-design classification."""

from src.nlp.study_design import classify_study_design


def test_pubmed_publication_type_takes_precedence() -> None:
    result = classify_study_design(
        title="A synthetic oncology study",
        text="Methods and results.",
        source="PubMed",
        publication_types=["Randomized Controlled Trial"],
    )
    assert result["study_design"] == "randomized_controlled_trial"
    assert result["study_design_label"] == "Essai contrôlé randomisé"
    assert result["study_design_method"] == "deterministic_rules_v1"


def test_meta_analysis_is_detected_before_systematic_review() -> None:
    result = classify_study_design(
        title="Systematic review and meta-analysis",
        text="Synthetic review.",
        source="PubMed",
    )
    assert result["study_design"] == "meta_analysis"


def test_text_patterns_cover_french_accents_and_case_reports() -> None:
    result = classify_study_design(
        title="Rapport de cas clinique",
        text="Description d'un cas clinique.",
        source="PubMed",
    )
    assert result["study_design"] == "case_report"


def test_arxiv_defaults_to_preprint_only_when_no_design_is_detected() -> None:
    result = classify_study_design(
        title="New medical imaging method",
        text="A technical paper.",
        source="ArXiv",
    )
    assert result["study_design"] == "preprint"


def test_clinicaltrials_is_identified_as_registry_record() -> None:
    result = classify_study_design(
        title="Glioblastoma trial",
        text="Randomized study",
        source="ClinicalTrials.gov",
    )
    assert result["study_design"] == "clinical_trial_registry"


def test_unknown_design_is_not_guessed() -> None:
    result = classify_study_design(
        title="Glioblastoma MRI",
        text="A short synthetic abstract.",
        source="PubMed",
    )
    assert result["study_design"] == "unknown"
    assert result["study_design_label"] == "Type non déterminé"
