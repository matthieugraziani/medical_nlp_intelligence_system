"""Tests for the deterministic medical NLP baseline."""

from src.nlp import MedicalNLP


def test_extracts_medical_concepts_with_original_offsets() -> None:
    text = "Une IRM explore une tumeur cérébrale."

    mentions = MedicalNLP().extract_mentions(text)

    assert [mention.concept_id for mention in mentions] == [
        "magnetic_resonance_imaging",
        "brain_tumor",
    ]
    for mention in mentions:
        assert text[mention.start : mention.end] == mention.text


def test_accent_insensitive_matching() -> None:
    mentions = MedicalNLP().extract_mentions("La tumeur cerebrale est suivie.")

    assert len(mentions) == 1
    assert mentions[0].concept_id == "brain_tumor"
    assert mentions[0].text == "tumeur cerebrale"


def test_topic_classification_returns_explainable_evidence() -> None:
    topics = MedicalNLP().classify_topics(
        "Clinical trial on glioblastoma using MRI segmentation."
    )

    by_name = {topic.topic: topic for topic in topics}
    assert "oncology" in by_name
    assert "clinical_research" in by_name
    assert "medical_imaging" in by_name
    assert "glioblastoma" in by_name["oncology"].matches
    assert 0.0 < by_name["oncology"].score <= 1.0


def test_empty_or_unrelated_text_returns_no_predictions() -> None:
    pipeline = MedicalNLP()

    assert pipeline.analyze("").mentions == ()
    assert pipeline.analyze("A sunny day in the garden.").topics == ()
