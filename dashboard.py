"""Streamlit dashboard for the local incremental medical watch database."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from scripts.track_medical_watch import build_incremental_report
from src.reporting.watch_analytics import build_watch_analytics
from src.nlp.feedback import WatchFeedbackStore
from src.nlp.relevance import RelevanceNaiveBayes, predict_relevance_records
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
st.caption(
    "Veille scientifique, essais cliniques, réglementation et marchés publics"
)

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
            with st.spinner("Collecte des sources scientifiques et réglementaires..."):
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

    source_status = last_report.get("source_status", {})
    source_errors = last_report.get("source_errors", {})
    if source_status:
        st.subheader("État des sources")
        status_rows = []
        for source, status in sorted(source_status.items()):
            messages = [
                f"{key}: {value}"
                for key, value in source_errors.items()
                if key == source or key.startswith(f"{source} /")
            ]
            status_rows.append(
                {
                    "Source": source,
                    "Statut": status,
                    "Détail": " | ".join(messages),
                }
            )
        st.dataframe(
            pd.DataFrame(status_rows),
            use_container_width=True,
            hide_index=True,
        )

    if last_report.get("events"):
        with st.expander("Nouveautés et mises à jour détectées"):
            st.dataframe(
                pd.DataFrame(last_report["events"]),
                use_container_width=True,
                hide_index=True,
            )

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

_RELEVANCE_MODEL = Path(
    os.getenv(
        "MEDICAL_WATCH_RELEVANCE_MODEL",
        str(_REPOSITORY_ROOT / "models" / "medical-relevance-naive-bayes.json"),
    )
)
relevance_model_loaded = False
relevance_model_error = None
if _RELEVANCE_MODEL.exists():
    try:
        relevance_model = RelevanceNaiveBayes.load(_RELEVANCE_MODEL)
        records = predict_relevance_records(relevance_model, records)
        relevance_model_loaded = True
    except (OSError, ValueError, KeyError) as exc:
        relevance_model_error = type(exc).__name__

feedback_store = WatchFeedbackStore(_DATABASE)
saved_feedback = feedback_store.list_feedback(limit=5000)
reviewed_count = sum(item["relevance"] in {"relevant", "not_relevant"} for item in saved_feedback)
analytics = build_watch_analytics(records)
st.subheader("Indicateurs de veille")
metric_columns = st.columns(5)
metric_columns[0].metric("Notices en base", analytics["total_records"])
metric_columns[1].metric("Sources représentées", len(analytics["source_counts"]))
metric_columns[2].metric("Notices avec documents associés", analytics["linked_records"])
metric_columns[3].metric("Notices évaluées par un humain", reviewed_count)
metric_columns[4].metric("Modèle de pertinence", "Chargé" if relevance_model_loaded else "Absent")
if relevance_model_error:
    st.warning(f"Modèle de pertinence ignoré : {relevance_model_error}.")
elif not relevance_model_loaded:
    st.caption("Aucun modèle ML local chargé. Les prédictions apparaîtront après entraînement d'un modèle à partir des annotations humaines.")

chart_columns = st.columns(3)
source_frame = pd.DataFrame.from_dict(
    analytics["source_counts"], orient="index", columns=["Notices"]
)
if not source_frame.empty:
    chart_columns[0].caption("Notices par source")
    chart_columns[0].bar_chart(source_frame)
priority_frame = pd.DataFrame.from_dict(
    analytics["priority_counts"], orient="index", columns=["Notices"]
)
if not priority_frame.empty:
    chart_columns[1].caption("Répartition des priorités heuristiques")
    chart_columns[1].bar_chart(priority_frame)
design_frame = pd.DataFrame.from_dict(
    analytics["study_design_counts"], orient="index", columns=["Notices"]
)
if not design_frame.empty:
    chart_columns[2].caption("Types d'étude identifiés")
    chart_columns[2].bar_chart(design_frame)

trend_sources = list(analytics["monthly_by_source"])
if trend_sources:
    selected_trend_source = st.selectbox(
        "Tendance mensuelle — une source à la fois",
        trend_sources,
        key="watch_trend_source",
    )
    monthly_frame = pd.DataFrame(
        analytics["monthly_by_source"][selected_trend_source]
    ).rename(columns={"month": "Mois", "count": "Notices"})
    if not monthly_frame.empty:
        st.line_chart(monthly_frame.set_index("Mois"))
    st.caption(
        "Les séries sont séparées par source : les dates de publication, de début "
        "d'essai et de mise à jour réglementaire ne décrivent pas le même événement."
    )

search_text = st.text_input("Rechercher dans les notices")
filter_columns = st.columns(5 if relevance_model_loaded else 4)
sources = sorted({str(item.get("source", "")) for item in records})
selected_source = filter_columns[0].selectbox("Source", ["Toutes"] + sources)
min_score = filter_columns[1].slider("Score de priorité minimum", 0, 100, 0)
all_topics = sorted(
    {
        str(topic.get("topic"))
        for item in records
        for topic in item.get("topics", [])
        if isinstance(topic, dict) and topic.get("topic")
    }
)
selected_topics = filter_columns[2].multiselect("Thématiques", all_topics)
all_designs = sorted({str(item.get("study_design_label")) for item in records if item.get("study_design_label")})
selected_design = filter_columns[3].selectbox("Type d’étude", ["Tous"] + all_designs)
selected_ml_relevance = "Toutes"
if relevance_model_loaded:
    selected_ml_relevance = filter_columns[4].selectbox(
        "Pertinence ML (exp.)", ["Toutes", "Pertinent", "Non pertinent"]
    )

filtered = []
for record in records:
    if selected_source != "Toutes" and record.get("source") != selected_source:
        continue
    if int(record.get("priority_score", 0)) < min_score:
        continue
    if selected_design != "Tous" and record.get("study_design_label") != selected_design:
        continue
    if relevance_model_loaded and selected_ml_relevance != "Toutes":
        expected_prediction = "relevant" if selected_ml_relevance == "Pertinent" else "not_relevant"
        if record.get("ml_relevance_prediction") != expected_prediction:
            continue
    record_topics = {
        str(topic.get("topic"))
        for topic in record.get("topics", [])
        if isinstance(topic, dict) and topic.get("topic")
    }
    if selected_topics and not set(selected_topics).intersection(record_topics):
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
        "Type d’étude": item.get("study_design_label", ""),
        "Pertinence ML (exp.)": item.get("ml_relevance_prediction", ""),
        "Score relatif ML": round(float(item.get("ml_relevance_score", 0.0)), 3) if relevance_model_loaded else "",
        "Priorité": item.get("priority_label", ""),
        "Score": item.get("priority_score", 0),
        "Première détection": item.get("first_seen", ""),
        "Dernière détection": item.get("last_seen", ""),
    }
    for item in filtered
]
dataframe = pd.DataFrame(rows)
st.dataframe(dataframe, use_container_width=True, hide_index=True)
if not dataframe.empty:
    st.download_button(
        "Exporter la sélection en CSV",
        data=dataframe.to_csv(index=False).encode("utf-8-sig"),
        file_name="medical-watch-selection.csv",
        mime="text/csv",
    )

if filtered:
    choices = {
        f"{item.get('source')} | {item.get('source_id')} | {item.get('title')}": item
        for item in filtered
    }
    selected_label = st.selectbox("Détail d'une notice", list(choices))
    selected_record = choices[selected_label]
    if selected_record.get("url"):
        st.markdown(f"[Ouvrir la notice source]({selected_record['url']})")
    if relevance_model_loaded:
        with st.expander("Prédiction du modèle de pertinence (expérimental)"):
            st.write("Classe prédite :", selected_record.get("ml_relevance_prediction"))
            model_scores = pd.DataFrame.from_dict(
                selected_record.get("ml_relevance_scores", {}),
                orient="index",
                columns=["Score relatif"],
            )
            st.bar_chart(model_scores)
            st.caption("Scores relatifs non calibrés, à vérifier par un humain.")
    st.write("Raisons du classement")
    for reason in selected_record.get("priority_reasons", []):
        st.write(f"- {reason}")
    related_records = selected_record.get("related_records", [])
    if related_records:
        with st.expander(f"Documents potentiellement associés ({len(related_records)})"):
            st.caption(
                "Liens documentaires candidats fondés sur des concepts médicaux et des termes "
                "communs ; ils ne prouvent aucune relation clinique."
            )
            for related in related_records:
                st.write(f"{related.get('source')} — {related.get('title')}")
                st.caption(
                    f"Score de rapprochement lexical : {related.get('relation_score', 0)}/100"
                )
                for reason in related.get("relation_reasons", []):
                    st.write(f"- {reason}")
                if related.get("url"):
                    st.markdown(f"[Ouvrir la source]({related['url']})")
    existing_feedback = feedback_store.get_feedback(
        str(selected_record.get("source", "")),
        str(selected_record.get("source_id", "")),
    )
    relevance_labels = {
        "À évaluer": "needs_review",
        "Pertinent": "relevant",
        "Non pertinent": "not_relevant",
    }
    reverse_relevance = {value: label for label, value in relevance_labels.items()}
    current_relevance = reverse_relevance.get(
        (existing_feedback or {}).get("relevance", "needs_review"),
        "À évaluer",
    )
    detected_topics = {
        str(topic.get("topic"))
        for topic in selected_record.get("topics", [])
        if isinstance(topic, dict) and topic.get("topic")
    }
    topic_options = sorted(
        detected_topics | set((existing_feedback or {}).get("topic_labels", []))
    )
    with st.expander("Évaluer cette notice", expanded=False):
        st.caption(
            "Cette évaluation sert à améliorer le tri documentaire. "
            "N'ajoutez aucune donnée patient ni information clinique identifiable dans les notes."
        )
        with st.form(
            key=f"feedback-{selected_record.get('source')}-{selected_record.get('source_id')}"
        ):
            relevance_label = st.selectbox(
                "Pertinence documentaire",
                list(relevance_labels),
                index=list(relevance_labels).index(current_relevance),
            )
            topic_labels = st.multiselect(
                "Thématiques confirmées",
                topic_options,
                default=(existing_feedback or {}).get("topic_labels", []),
            )
            reviewer_note = st.text_area(
                "Note de revue (facultative, sans donnée patient)",
                value=(existing_feedback or {}).get("reviewer_note", ""),
                max_chars=2000,
            )
            submitted = st.form_submit_button("Enregistrer l'évaluation")
        if submitted:
            feedback_store.save_feedback(
                str(selected_record.get("source", "")),
                str(selected_record.get("source_id", "")),
                relevance_labels[relevance_label],
                topic_labels=topic_labels,
                reviewer_note=reviewer_note,
            )
            st.success("Évaluation enregistrée dans la base locale.")
    with st.expander("Métadonnées complètes"):
        st.json(selected_record)
elif records:
    st.info("Aucune notice ne correspond aux filtres sélectionnés.")
