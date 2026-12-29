"""Version terminal : python main.py   (ou : python main.py --mode local)"""
import argparse
import getpass
import sys
import time

import config
from fournisseurs import (FOURNISSEURS, enregistrer, fournisseur_enregistre, lire, nettoyer_cle,
                          verifier_cle)
from recherche import MoteurBM25
from reformulation import MODES, reformuler

CHOIX = {"1": "local", "2": "api", "3": "les_deux"}


def demander_mode():
    print("Quel modèle voulez-vous utiliser ?")
    print("  1. Modèle local (sur votre PC)")
    print("  2. API par internet (Groq, Gemini, Mistral, Claude, OpenAI)")
    print("  3. Les deux")
    while True:
        choix = input("Votre choix (1, 2 ou 3) : ").strip()
        if choix in CHOIX:
            return CHOIX[choix]
        print("Tapez 1, 2 ou 3.")


def demander_cle(f):
    """Montre où créer la clé, puis l'enregistre dans .env. Renvoie False pour revenir au menu."""
    print(f"\n{f.nom} ({f.prix})")
    print(f"  1. Créez votre clé ici : {f.page_cle}")
    print("  2. Copiez-la, puis collez-la ci-dessous (Ctrl+V ou clic droit).")
    print("Rien ne s'affiche pendant que vous collez : c'est normal. Entrée seule : retour au menu.")
    while True:
        saisie = getpass.getpass("Votre clé : ") if sys.stdin.isatty() else input("Votre clé : ")
        if not (cle := nettoyer_cle(saisie)):
            return False
        print("Vérification...", flush=True)
        if erreur := verifier_cle(f, cle):
            print(erreur)
            continue
        enregistrer(f.variable, cle)
        print("Clé enregistrée dans le fichier .env, sur votre PC.")
        return True


def demander_fournisseur():
    liste = list(FOURNISSEURS.values())
    while True:
        print("\nQuelle API voulez-vous utiliser ?")
        for i, f in enumerate(liste, 1):
            etat = " · clé déjà enregistrée" if lire(f.variable) else ""
            print(f"  {i}. {f.nom:8} {f.modele:22} {f.prix}{etat}")
        choix = input(f"Votre choix (1 à {len(liste)}) : ").strip()
        if choix not in [str(i) for i in range(1, len(liste) + 1)]:
            print(f"Tapez un nombre de 1 à {len(liste)}.")
            continue
        f = liste[int(choix) - 1]
        if lire(f.variable) or demander_cle(f):
            enregistrer("API_FOURNISSEUR", f.id)
            return f


def repondre(moteur, question, mode, fournisseur=None):
    debut = time.perf_counter()
    paragraphe, score = moteur.chercher(question)
    duree_ms = (time.perf_counter() - debut) * 1000

    if score <= 0:
        print("\nAucun paragraphe pertinent trouvé.")
        return
    print(f"\n--- Paragraphe trouvé par BM25 ({duree_ms:.2f} ms, score {score:.4f}) ---\n{paragraphe}")
    for r in reformuler(question, paragraphe, mode, fournisseur):
        print(f"\n--- {r.modele}, {r.duree:.2f} s ---")
        print(f"ERREUR : {r.erreur}" if r.erreur else r.texte)


def main():
    for flux in (sys.stdin, sys.stdout):
        flux.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Recherche BM25 + reformulation par un LLM")
    parser.add_argument("--mode", choices=["demander", *MODES], default=config.MODE)
    parser.add_argument("--changer-api", action="store_true", help="choisir une autre API")
    parser.add_argument("--changer-cle", action="store_true", help="remplacer la clé de l'API choisie")
    args = parser.parse_args()
    mode = args.mode
    if mode not in ("demander", *MODES):       # argparse ne vérifie pas la valeur venant de config.py
        parser.error(f"MODE invalide dans config.py : {mode!r}")

    try:
        if mode == "demander":
            mode = demander_mode()
        fournisseur = None
        if mode in ("api", "les_deux"):
            fournisseur = None if args.changer_api else fournisseur_enregistre()
            if fournisseur:
                print(f"API : {fournisseur.nom} (pour en changer : python main.py --changer-api)")
                if args.changer_cle:
                    demander_cle(fournisseur)
            else:
                fournisseur = demander_fournisseur()
        moteur = MoteurBM25(config.DOCUMENT)
        print(f"{len(moteur.paragraphes)} paragraphes indexés · mode : {mode}")
        if mode in ("local", "les_deux"):
            print("Le modèle local se charge à la première question (téléchargement de 1,1 Go la première fois).")
        while question := input("\nVotre question (Entrée pour quitter) : ").strip():
            repondre(moteur, question, mode, fournisseur)
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()
