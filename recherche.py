"""Étapes 1 à 3 : découper le document en paragraphes et trouver le meilleur avec BM25."""
import re

from rank_bm25 import BM25Okapi


def tokeniser(texte):
    """Découpe un texte en mots, en minuscules."""
    return re.findall(r"\b\w+\b", texte.lower())


class MoteurBM25:
    def __init__(self, chemin):
        texte = chemin.read_text(encoding="utf-8")
        self.paragraphes = [p.strip() for p in re.split(r"\n\s*\n", texte) if p.strip()]
        self.bm25 = BM25Okapi([tokeniser(p) for p in self.paragraphes])

    def chercher(self, question):
        """Renvoie (paragraphe, score). Un score de 0 veut dire : aucun mot en commun."""
        scores = self.bm25.get_scores(tokeniser(question))
        meilleur = max(range(len(scores)), key=lambda i: scores[i])
        return self.paragraphes[meilleur], float(scores[meilleur])
