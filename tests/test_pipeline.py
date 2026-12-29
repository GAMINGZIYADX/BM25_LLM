"""Tests sans modèle ni internet : python -m unittest discover tests"""
import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
import main
import reformulation
from recherche import MoteurBM25


def faux_modes(local, api):
    a = ("Local", lambda: "modele-local", lambda: None, local)
    b = ("API", lambda: "modele-api", lambda: None, api)
    return patch.dict(reformulation.MODES, {"local": [a], "api": [b], "les_deux": [a, b]})


def en_panne(question, paragraphe):
    raise reformulation.ErreurModele("panne")


class TestRecherche(unittest.TestCase):
    def setUp(self):
        self.moteur = MoteurBM25(config.DOCUMENT)

    def test_trouve_le_bon_paragraphe(self):
        for question, debut in [("Quels sont les débouchés ?", "Débouchés professionnels"),
                                ("module NLP", "Module : NLP")]:
            paragraphe, score = self.moteur.chercher(question)
            self.assertTrue(paragraphe.startswith(debut), paragraphe)
            self.assertGreater(score, 0)

    def test_mot_absent_du_document(self):
        self.assertEqual(self.moteur.chercher("salaire")[1], 0)

    def test_aucun_modele_appele_si_score_nul(self):
        with patch.object(main, "reformuler") as appel, redirect_stdout(io.StringIO()) as sortie:
            main.repondre(self.moteur, "salaire", "les_deux")
        appel.assert_not_called()
        self.assertIn("Aucun paragraphe", sortie.getvalue())


class TestModes(unittest.TestCase):
    def test_chaque_mode_appelle_les_bons_modeles(self):
        with faux_modes(lambda q, p: "L", lambda q, p: "A"):
            for mode, attendu in [("local", ["L"]), ("api", ["A"]), ("les_deux", ["L", "A"])]:
                self.assertEqual([r.texte for r in reformulation.reformuler("q", "p", mode)], attendu)

    def test_api_en_panne_le_local_repond_quand_meme(self):
        with faux_modes(lambda q, p: "L", en_panne):
            local, api = reformulation.reformuler("q", "p", "les_deux")
        self.assertEqual((local.texte, local.erreur), ("L", ""))
        self.assertEqual((api.texte, api.erreur), ("", "panne"))

    def test_question_posee_au_demarrage(self):
        with patch("builtins.input", side_effect=["x", "3"]), redirect_stdout(io.StringIO()):
            self.assertEqual(main.demander_mode(), "les_deux")


if __name__ == "__main__":
    unittest.main()
