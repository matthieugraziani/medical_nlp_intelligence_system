"""Small, transparent starter lexicons for medical concept extraction.

This is a seed vocabulary for prototyping, not a validated clinical terminology.
Extend it with curated terminology resources before production use.
"""

MEDICAL_CONCEPTS: dict[str, dict[str, object]] = {
    "glioblastoma": {"label": "Glioblastome", "aliases": ("glioblastoma", "glioblastome", "GBM")},
    "glioma": {"label": "Gliome", "aliases": ("glioma", "gliome")},
    "brain_tumor": {"label": "Tumeur cérébrale", "aliases": ("brain tumor", "brain tumour", "tumeur cérébrale", "tumeur cerebrale")},
    "renal_tumor": {"label": "Tumeur rénale", "aliases": ("renal tumor", "renal tumour", "tumeur rénale", "tumeur renale")},
    "nephroblastoma": {"label": "Néphroblastome", "aliases": ("nephroblastoma", "néphroblastome", "nephroblastome", "tumeur de Wilms")},
    "recurrence": {"label": "Récidive", "aliases": ("recurrence", "récidive", "recidive")},
    "nephrectomy": {"label": "Néphrectomie", "aliases": ("nephrectomy", "néphrectomie", "nephrectomie")},
    "magnetic_resonance_imaging": {"label": "IRM", "aliases": ("MRI", "IRM", "magnetic resonance imaging", "imagerie par résonance magnétique")},
    "computed_tomography": {"label": "Scanner", "aliases": ("CT scan", "computed tomography", "scanner", "tomodensitométrie")},
    "radiotherapy": {"label": "Radiothérapie", "aliases": ("radiotherapy", "radiothérapie", "radiation therapy")},
    "immunotherapy": {"label": "Immunothérapie", "aliases": ("immunotherapy", "immunothérapie")},
    "vincristine": {"label": "Vincristine", "aliases": ("vincristine",)},
    "dactinomycin": {"label": "Dactinomycine", "aliases": ("dactinomycin", "dactinomycine", "actinomycin D")},
    "doxorubicin": {"label": "Doxorubicine", "aliases": ("doxorubicin", "doxorubicine")},
    "clinical_trial": {"label": "Essai clinique", "aliases": ("clinical trial", "clinical study", "essai clinique", "étude clinique")},
    "adverse_event": {"label": "Événement indésirable", "aliases": ("adverse event", "effet indésirable", "événement indésirable")},
    "medical_device": {"label": "Dispositif médical", "aliases": ("medical device", "dispositif médical", "dispositif medical")},
}

TOPIC_TERMS: dict[str, tuple[str, ...]] = {
    "oncology": ("glioblastoma", "glioblastome", "glioma", "gliome", "brain tumor", "brain tumour", "tumeur cérébrale", "néphroblastome", "nephroblastoma", "tumeur de Wilms", "tumeur rénale", "cancer", "oncology", "oncologie"),
    "medical_imaging": ("MRI", "IRM", "magnetic resonance imaging", "imagerie médicale", "imagerie medicale", "radiology", "radiologie", "segmentation", "scanner", "computed tomography", "tomodensitométrie"),
    "oncology_treatment": ("vincristine", "dactinomycine", "dactinomycin", "doxorubicine", "doxorubicin", "radiothérapie", "radiotherapy", "immunothérapie", "immunotherapy", "néphrectomie", "nephrectomy"),
    "clinical_research": ("clinical trial", "clinical study", "essai clinique", "étude clinique", "randomized", "randomisé", "cohort", "cohorte"),
    "regulatory_safety": ("adverse event", "effet indésirable", "événement indésirable", "medical device", "dispositif médical", "MDR", "FDA", "ANSM", "vigilance"),
}
