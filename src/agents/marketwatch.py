"""
src/agents/marketwatch.py — Agent MarketWatch
=============================================
Point d'entrée de la veille concurrentielle.
Aucune donnée concurrentielle n'est inventée : le connecteur reste à implémenter.
"""

import os

import pandas as pd

from src.core.logger import get_logger
from src.core.settings import settings

log = get_logger(__name__)

_MARKET_COLUMNS = ["name", "status", "funding", "regulation", "priority"]


def marketwatch_agent() -> pd.DataFrame:
    """
    Retourne un DataFrame concurrentiel vide tant qu'une source vérifiable
    n'est pas configurée. Les colonnes sont conservées pour le reporting.
    """
    log.warning(
        "MarketWatch indisponible : aucune source concurrentielle vérifiable "
        "n'est configurée. Aucun concurrent fictif ne sera exporté."
    )
    df = pd.DataFrame(columns=_MARKET_COLUMNS)
    df.to_csv(
        os.path.join(settings.data_dir, "market.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    return df
