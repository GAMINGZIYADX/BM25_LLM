"""Version navigateur : streamlit run app.py"""
import time

import streamlit as st

import config
from fournisseurs import FOURNISSEURS, enregistrer, fournisseur_enregistre, lire, nettoyer_cle, verifier_cle
from recherche import MoteurBM25
from reformulation import MODES, reformuler

NOMS = {"local": "Modèle local (sur votre PC)", "api": "API par internet", "les_deux": "Les deux"}

st.title("Recherche BM25 + reformulation")


@st.cache_resource
def charger_moteur():
    return MoteurBM25(config.DOCUMENT)


moteur = charger_moteur()
st.caption(f"{len(moteur.paragraphes)} paragraphes indexés")

mode = st.radio(
    "Quel modèle voulez-vous utiliser ?",
    MODES,
    index=MODES.index(config.MODE) if config.MODE in MODES else 0,
    format_func=NOMS.get,
    horizontal=True,
)


def formulaire_cle(f):
    """Montre où créer la clé et où la coller."""
    st.markdown(f"**1.** Créez votre clé {f.nom} ({f.prix}) :")
    st.link_button(f"Ouvrir la page des clés {f.nom}", f.page_cle)
    with st.form(f"cle_{f.id}", clear_on_submit=True):
        saisie = st.text_input("**2.** Collez votre clé ici", type="password")
        if st.form_submit_button("Enregistrer la clé") and (cle := nettoyer_cle(saisie)):
            with st.spinner("Vérification..."):
                erreur = verifier_cle(f, cle)
            if erreur:
                st.error(erreur)
            else:
                enregistrer(f.variable, cle)
                enregistrer("API_FOURNISSEUR", f.id)
                st.rerun()
    st.caption("La clé est enregistrée dans le fichier .env, sur le PC qui lance l'application.")


fournisseur = None
if mode in ("api", "les_deux"):
    liste = list(FOURNISSEURS)
    enregistre = fournisseur_enregistre()
    choix = st.radio(
        "Quelle API voulez-vous utiliser ?",
        liste,
        index=liste.index(enregistre.id) if enregistre else None,
        format_func=lambda i: FOURNISSEURS[i].nom,
        captions=[f.prix for f in FOURNISSEURS.values()],
        horizontal=True,
        key="api",
    )
    if choix is None:
        st.info("Choisissez une API pour voir où obtenir une clé.")
        st.stop()
    fournisseur = FOURNISSEURS[choix]
    if not lire(fournisseur.variable):
        formulaire_cle(fournisseur)
        st.stop()
    if enregistre != fournisseur:
        enregistrer("API_FOURNISSEUR", fournisseur.id)
    with st.expander(f"Clé {fournisseur.nom} enregistrée · la changer"):
        formulaire_cle(fournisseur)

question = st.text_input("Votre question", key="question")

if st.button("Rechercher") and question.strip():
    debut = time.perf_counter()
    paragraphe, score = moteur.chercher(question)
    duree_ms = (time.perf_counter() - debut) * 1000

    if score <= 0:
        st.warning("Aucun paragraphe pertinent trouvé.")
    else:
        with st.spinner("Reformulation... (le premier lancement du modèle local télécharge 1,1 Go)"):
            reponses = reformuler(question, paragraphe, mode, fournisseur)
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
