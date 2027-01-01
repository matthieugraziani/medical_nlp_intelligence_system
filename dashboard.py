"""Streamlit dashboard for the local incremental medical watch database."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from scripts.track_medical_watch import build_incremental_report
from src.sources.watch_store import MedicalWatchStore

_REPOSITORY_ROOT = Path(__file__).resolve().parent
_DATABASE = Path(
    os.getenv(
        "MEDICAL_WATCH_DATABASE",
        str(_REPOSITORY_ROOT / "data" / "medical_watch.sqlite3"),
    )
)

st.set_page_config(
    page_title="Medical NLP Intelligence",
    page_icon=":microscope:",
    layout="wide",
)
st.title("Medical NLP Intelligence System")
st.caption("Veille scientifique, réglementaire et technologique multi-source")

st.warning(
    "Les scores et catégories sont des indicateurs heuristiques de tri. "
    "Ils ne mesurent pas le niveau de preuve et ne constituent pas un avis médical."
)

with st.sidebar:
    st.header("Nouvelle collecte")
    query = st.text_input("Requête", value="glioblastoma AND MRI")
    retmax = st.number_input("Nombre maximal de publications PubMed", 1, 1000, 100)
    page_size = st.number_input("Taille des pages ClinicalTrials.gov", 1, 1000, 100)
    max_trials = st.number_input("Nombre maximal d'essais", 1, 10000, 100)
    rss_limit = st.number_input("Entrées par flux RSS", 1, 1000, 20)

    if st.button("Lancer la collecte", type="primary", use_container_width=True):
        if not query.strip():
            st.error("La requête ne peut pas être vide.")
        else:
            with st.spinner("Interrogation des sources scientifiques, réglementaires et RSS..."):
                try:
                    st.session_state["last_watch_report"] = build_incremental_report(
                        query,
                        database=_DATABASE,
                        retmax=int(retmax),
                        page_size=int(page_size),
                        max_trials=int(max_trials),
                        rss_limit=int(rss_limit),
                    )
                    st.success("Collecte terminée.")
                except Exception as exc:
                    st.error(f"Échec de la collecte : {exc}")

last_report: dict[str, Any] | None = st.session_state.get("last_watch_report")
if last_report:
    counts = last_report["change_counts"]
    columns = st.columns(4)
    columns[0].metric("Notices vérifiées", last_report["checked_count"])
    columns[1].metric("Nouvelles", counts["new"])
    columns[2].metric("Mises à jour", counts["updated"])
    columns[3].metric("Sans changement", counts["unchanged"])
    for source, message in last_report.get("source_errors", {}).items():
        st.warning(f"Source indisponible — {source} : {message}")

st.subheader("Base de veille")
if not _DATABASE.exists():
    st.info(
        "Aucune base locale trouvée. Lancez une collecte depuis la barre latérale "
        "ou importez l'artifact de veille GitHub Actions dans data/."
    )
    st.stop()

try:
    records = MedicalWatchStore(_DATABASE).list_records(limit=5000)
except (OSError, ValueError) as exc:
    st.error(f"Impossible de lire la base de veille : {exc}")
    st.stop()

if not records:
    st.info("La base est vide. Lancez une collecte pour importer les premières notices.")
    st.stop()

search_text = st.text_input("Rechercher dans les notices")
sources = sorted({str(item.get("source", "")) for item in records})
selected_source = st.selectbox("Source", ["Toutes"] + sources)

filtered = []
for record in records:
    if selected_source != "Toutes" and record.get("source") != selected_source:
        continue
    searchable = " ".join(
        (
            str(record.get("title", "")),
            str(record.get("text", "")),
            str(record.get("metadata", {})),
        )
    ).casefold()
    if search_text.casefold() not in searchable:
        continue
    filtered.append(record)

st.caption(f"{len(filtered)} notice(s) affichée(s) sur {len(records)} en base.")
rows = [
    {
        "Source": item.get("source", ""),
        "Identifiant": item.get("source_id", ""),
        "Titre": item.get("title", ""),
        "Date source": item.get("date", ""),
        "Priorité": item.get("priority_label", ""),
        "Score": item.get("priority_score", 0),
        "Première détection": item.get("first_seen", ""),
        "Dernière détection": item.get("last_seen", ""),
    }
    for item in filtered
]
st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

if filtered:
    choices = {
        f"{item.get('source')} | {item.get('source_id')} | {item.get('title')}": item
        for item in filtered
    }
    selected_label = st.selectbox("Détail d'une notice", list(choices))
    selected_record = choices[selected_label]
    if selected_record.get("url"):
        st.markdown(f"[Ouvrir la notice source]({selected_record['url']})")
    st.write("Raisons du classement")
    for reason in selected_record.get("priority_reasons", []):
        st.write(f"- {reason}")
    with st.expander("Métadonnées complètes"):
        st.json(selected_record)
