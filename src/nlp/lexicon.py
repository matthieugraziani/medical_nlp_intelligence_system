"""Small, transparent starter lexicons for medical concept extraction.

This is a seed vocabulary for prototyping, not a validated clinical terminology.
Extend it with curated terminology resources before production use.
"""

MEDICAL_CONCEPTS: dict[str, dict[str, object]] = {
    "glioblastoma": {
        "label": "Glioblastome",
        "aliases": ("glioblastoma", "glioblastome", "GBM"),
    },
    "glioma": {
        "label": "Gliome",
        "aliases": ("glioma", "gliome"),
    },
    "brain_tumor": {
        "label": "Tumeur cérébrale",
        "aliases": ("brain tumor", "brain tumour", "tumeur cérébrale", "tumeur cerebrale"),
    },
    "magnetic_resonance_imaging": {
        "label": "IRM",
        "aliases": ("MRI", "IRM", "magnetic resonance imaging", "imagerie par résonance magnétique"),
    },
    "radiotherapy": {
        "label": "Radiothérapie",
        "aliases": ("radiotherapy", "radiothérapie", "radiation therapy"),
    },
    "immunotherapy": {
        "label": "Immunothérapie",
        "aliases": ("immunotherapy", "immunothérapie"),
    },
    "clinical_trial": {
        "label": "Essai clinique",
        "aliases": ("clinical trial", "clinical study", "essai clinique", "étude clinique"),
    },
    "adverse_event": {
        "label": "Événement indésirable",
        "aliases": ("adverse event", "effet indésirable", "événement indésirable"),
    },
    "medical_device": {
        "label": "Dispositif médical",
        "aliases": ("medical device", "dispositif médical", "dispositif medical"),
    },
}

TOPIC_TERMS: dict[str, tuple[str, ...]] = {
    "oncology": (
        "glioblastoma", "glioblastome", "glioma", "gliome", "brain tumor",
        "brain tumour", "tumeur cérébrale", "cancer", "oncology", "oncologie",
    ),
    "medical_imaging": (
        "MRI", "IRM", "magnetic resonance imaging", "imagerie médicale",
        "imagerie medicale", "radiology", "radiologie", "segmentation", "scanner",
    ),
    "clinical_research": (
        "clinical trial", "clinical study", "essai clinique", "étude clinique",
        "randomized", "randomisé", "cohort", "cohorte",
    ),
    "regulatory_safety": (
        "adverse event", "effet indésirable", "événement indésirable",
        "medical device", "dispositif médical", "MDR", "FDA", "ANSM", "vigilance",
    ),
}
