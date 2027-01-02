"""
config/sources.py — Configuration des sources RSS et des règles de scoring
===========================================================================
Centralise les URLs, mots-clés et palettes couleurs PDF.
Aucune logique métier : uniquement des constantes.
"""

# ================================================================
#  MODULE 1 — SOURCES TECHWATCH
# ================================================================
TECH_SOURCES: dict[str, list[dict]] = {
    "PubMed": [
        {
            "theme": "Radiologie / Imagerie medicale",
            "url": "https://pubmed.ncbi.nlm.nih.gov/rss/search/?term=radiology+medical+imaging+AI&limit=20&sort=date",
        },
        {
            "theme": "Oncologie",
            "url": "https://pubmed.ncbi.nlm.nih.gov/rss/search/?term=oncology+deep+learning+diagnosis&limit=20&sort=date",
        },
        {
            "theme": "IA medicale generale",
            "url": "https://pubmed.ncbi.nlm.nih.gov/rss/search/?term=artificial+intelligence+clinical+medicine&limit=20&sort=date",
        },
        {
            "theme": "Neurologie",
            "url": "https://pubmed.ncbi.nlm.nih.gov/rss/search/?term=neurology+neuroimaging+machine+learning&limit=20&sort=date",
        },
        {
            "theme": "Tumeurs cerebrales & IRM",
            "url": "https://pubmed.ncbi.nlm.nih.gov/rss/search/1P5xyB4cY7nR?term=brain+tumor+MRI&limit=20&sort=date",
        },
    ],
    "ArXiv": [
        {"theme": "Traitement image medicale (eess.IV)", "url": "https://rss.arxiv.org/rss/eess.IV"},
        {"theme": "Machine Learning medical (cs.LG)", "url": "https://rss.arxiv.org/rss/cs.LG"},
        {"theme": "Computer Vision medical (cs.CV)", "url": "https://rss.arxiv.org/rss/cs.CV"},
    ],
    "Google Scholar": [
        {"theme": "Radiologie IA - Scholar", "url": ""},
        {"theme": "Oncologie IA - Scholar", "url": ""},
    ],
    "ClinicalTrials": [
        {
            "theme": "Essais IA & Radiologie",
            "url": (
                "https://clinicaltrials.gov/api/v2/studies"
                "?format=rss&query.term=artificial+intelligence+radiology"
                "&filter.overallStatus=RECRUITING&pageSize=20"
            ),
        },
        {
            "theme": "Essais IA & Oncologie",
            "url": (
                "https://clinicaltrials.gov/api/v2/studies"
                "?format=rss&query.term=deep+learning+oncology"
                "&filter.overallStatus=RECRUITING&pageSize=20"
            ),
        },
        {
            "theme": "Essais IA & Neurologie",
            "url": (
                "https://clinicaltrials.gov/api/v2/studies"
                "?format=rss&query.term=AI+neurology+brain"
                "&filter.overallStatus=RECRUITING&pageSize=20"
            ),
        },
    ],
}

TECH_KEYWORDS: list[str] = [
    "AI", "deep learning", "neural network", "transformer",
    "segmentation", "detection", "glioblastoma", "FDA", "CE mark",
    "randomized", "multicenter", "prospective", "benchmark",
]

TECH_SOURCE_COLORS: dict[str, tuple[int, int, int]] = {
    "PubMed": (41, 128, 185),
    "ArXiv": (192, 57, 43),
    "Google Scholar": (39, 174, 96),
    "ClinicalTrials": (142, 68, 173),
}


# ================================================================
#  MODULE 2 — SOURCES REGULATORY WATCH
# ================================================================
REG_SOURCES: dict[str, list[dict]] = {
    "FDA": [
        {
            "theme": "MedWatch — alertes de sécurité",
            "user_agent": "Mozilla/5.0 (compatible; MedicalWatchBot/0.1; +https://github.com/matthieugraziani/medical_nlp_intelligence_system)",
            "url": "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/medwatch/rss.xml",
            "fallback_urls": [
                "https://www.fda.gov/AboutFDA/ContactFDA/StayInformed/RSSFeeds/MedWatch/rss.xml",
            ],
        },
        {
            "theme": "Communiqués FDA",
            "user_agent": "Mozilla/5.0 (compatible; MedicalWatchBot/0.1; +https://github.com/matthieugraziani/medical_nlp_intelligence_system)",
            "url": "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/press-releases/rss.xml",
        },
        {
            "theme": "Rappels FDA",
            "user_agent": "Mozilla/5.0 (compatible; MedicalWatchBot/0.1; +https://github.com/matthieugraziani/medical_nlp_intelligence_system)",
            "url": "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/recalls/rss.xml",
        },
    ],
    "CE/MDR": [
        {
            "theme": "Reglements DM & IVDR",
            "url": "https://eur-lex.europa.eu/tools/rss.do?other=&type=qry&query=MDR+dispositifs+medicaux+intelligence+artificielle&lg=fr&collection=eu-law",
        },
        {
            "theme": "AI Act - Secteur medical",
            "url": "https://eur-lex.europa.eu/tools/rss.do?other=&type=qry&query=AI+Act+dispositifs+medicaux&lg=fr&collection=eu-law",
        },
    ],
    "HAS": [
        {
            "theme": "Recommandations & Referentiels",
            "url": "https://www.has-sante.fr/feed/Rss2.jsp?id=p_3081452",
        },
        {
            "theme": "Avis Dispositifs medicaux",
            "url": "https://www.has-sante.fr/feed/Rss2.jsp?id=p_3081446",
        },
    ],
    "ANSM": [
        {
            "theme": "Decisions & Alertes",
            "url": "https://ansm.sante.fr/rss/actualites",
        },
    ],
    "IMDRF": [
        {
            "theme": "Documents et lignes directrices",
            "url": "https://www.imdrf.org/documents.xml",
            "timeout": 25.0,
            "max_retries": 1,
        },
        {
            "theme": "Consultations réglementaires",
            "url": "https://www.imdrf.org/consultations.xml",
            "timeout": 25.0,
            "max_retries": 1,
        },
        {
            "theme": "Groupes de travail",
            "url": "https://www.imdrf.org/working-groups.xml",
            "timeout": 25.0,
            "max_retries": 1,
        },
        {
            "theme": "Actualités IMDRF",
            "url": "https://www.imdrf.org/news-events/news.xml",
            "timeout": 25.0,
            "max_retries": 1,
        },
        {
            "theme": "Événements IMDRF",
            "url": "https://www.imdrf.org/news-events/events.xml",
            "timeout": 25.0,
            "max_retries": 1,
        },
    ],
}

REG_KEYWORDS_CRITICAL: list[str] = [
    "recall", "rappel", "urgent", "safety alert", "alerte securite",
    "suspension", "retrait du marche", "market withdrawal", "incident grave",
]
REG_KEYWORDS_HIGH: list[str] = [
    "510(k)", "PMA", "De Novo", "clearance", "approval", "approbation",
    "MDR", "IVDR", "CE marking", "marquage CE", "AI Act", "certification",
]
REG_KEYWORDS_MEDIUM: list[str] = [
    "artificial intelligence", "intelligence artificielle",
    "deep learning", "machine learning", "algorithm", "radiology",
    "radiologie", "oncologie", "neurologie", "medical device",
    "dispositif medical", "SaMD", "guidance", "guideline", "referentiel",
]

CRITICAL_SOURCES: set[str] = set()

REG_SOURCE_COLORS: dict[str, tuple[int, int, int]] = {
    "FDA": (41, 128, 185),
    "CE/MDR": (39, 174, 96),
    "HAS": (231, 76, 60),
    "ANSM": (230, 126, 34),
    "IMDRF": (142, 68, 173),
}

REG_PRIORITY_LABELS: dict[int, str] = {
    5: "CRITIQUE",
    4: "HAUTE",
    3: "MOYENNE",
    2: "FAIBLE",
    1: "INFO",
}
