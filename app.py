"""Version navigateur : streamlit run app.py"""
import time

import streamlit as st

import config
from recherche import MoteurBM25
from reformulation import MODES, reformuler

NOMS = {"local": "Modèle local (sur votre PC)", "api": "API gratuite (Groq)", "les_deux": "Les deux"}

st.title("Recherche BM25 + reformulation")


@st.cache_resource
def charger_moteur():
    return MoteurBM25(config.DOCUMENT)


moteur = charger_moteur()
st.caption(f"{len(moteur.paragraphes)} paragraphes indexés")

modes = list(MODES)
mode = st.radio(
    "Quel modèle voulez-vous utiliser ?",
    modes,
    index=modes.index(config.MODE) if config.MODE in modes else 0,
    format_func=NOMS.get,
    horizontal=True,
)
question = st.text_input("Votre question")

if st.button("Rechercher") and question.strip():
    debut = time.perf_counter()
    paragraphe, score = moteur.chercher(question)
    duree_ms = (time.perf_counter() - debut) * 1000

    if score <= 0:
        st.warning("Aucun paragraphe pertinent trouvé.")
    else:
        with st.spinner("Reformulation... (le premier lancement du modèle local télécharge 1,1 Go)"):
            reponses = reformuler(question, paragraphe, mode)
        for colonne, r in zip(st.columns(len(reponses)), reponses):
            with colonne:
                st.subheader(r.modele.split(" (")[0])
                if r.erreur:
                    st.error(r.erreur)
                else:
                    st.write(r.texte)
                st.caption(f"{r.modele} · {r.duree:.2f} s")
        st.subheader("Paragraphe trouvé par BM25")
        st.text(paragraphe)
        st.caption(f"Score {score:.4f} · {duree_ms:.2f} ms")
