"""Version terminal : python main.py   (ou : python main.py --mode local)"""
import argparse
import sys
import time

import config
from recherche import MoteurBM25
from reformulation import MODES, reformuler

CHOIX = {"1": "local", "2": "api", "3": "les_deux"}


def demander_mode():
    print("Quel modèle voulez-vous utiliser ?")
    print("  1. Modèle local (sur votre PC)")
    print("  2. API gratuite (Groq)")
    print("  3. Les deux")
    while True:
        choix = input("Votre choix (1, 2 ou 3) : ").strip()
        if choix in CHOIX:
            return CHOIX[choix]
        print("Tapez 1, 2 ou 3.")


def repondre(moteur, question, mode):
    debut = time.perf_counter()
    paragraphe, score = moteur.chercher(question)
    duree_ms = (time.perf_counter() - debut) * 1000

    if score <= 0:
        print("\nAucun paragraphe pertinent trouvé.")
        return
    print(f"\n--- Paragraphe trouvé par BM25 ({duree_ms:.2f} ms, score {score:.4f}) ---\n{paragraphe}")
    for r in reformuler(question, paragraphe, mode):
        print(f"\n--- {r.modele}, {r.duree:.2f} s ---")
        print(f"ERREUR : {r.erreur}" if r.erreur else r.texte)


def main():
    for flux in (sys.stdin, sys.stdout):
        flux.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Recherche BM25 + reformulation par un LLM")
    parser.add_argument("--mode", choices=["demander", *MODES], default=config.MODE)
    mode = parser.parse_args().mode
    if mode not in ("demander", *MODES):       # argparse ne vérifie pas la valeur venant de config.py
        parser.error(f"MODE invalide dans config.py : {mode!r}")

    try:
        if mode == "demander":
            mode = demander_mode()
        moteur = MoteurBM25(config.DOCUMENT)
        print(f"{len(moteur.paragraphes)} paragraphes indexés · mode : {mode}")
        if mode in ("local", "les_deux"):
            print("Le modèle local se charge à la première question (téléchargement de 1,1 Go la première fois).")
        while question := input("\nVotre question (Entrée pour quitter) : ").strip():
            repondre(moteur, question, mode)
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()
