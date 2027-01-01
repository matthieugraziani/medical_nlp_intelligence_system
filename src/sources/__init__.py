"""External scientific and regulatory data source connectors."""

from src.sources.clinicaltrials import ClinicalTrial, ClinicalTrialsClient
from src.sources.pubmed import PubMedArticle, PubMedClient

__all__ = [
    "ClinicalTrial",
    "ClinicalTrialsClient",
    "PubMedArticle",
    "PubMedClient",
]
