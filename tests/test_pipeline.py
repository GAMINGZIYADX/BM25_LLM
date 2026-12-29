"""Tests sans modèle ni internet : python -m unittest discover tests"""
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
import fournisseurs
import main
import reformulation
from recherche import MoteurBM25


GROQ, CLAUDE = fournisseurs.FOURNISSEURS["groq"], fournisseurs.FOURNISSEURS["claude"]


def faux_modeles(local, api):
    """Remplace les deux modèles par des fonctions simples."""
    return patch.multiple(reformulation, charger_local=lambda: None, charger_api=lambda f: None,
                          reformuler_local=local, reformuler_api=api)


def en_panne(question, paragraphe, f):
    raise fournisseurs.ErreurModele("panne")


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
        with faux_modeles(lambda q, p: "L", lambda q, p, f: f.nom):
            for mode, attendu in [("local", ["L"]), ("api", ["Claude"]), ("les_deux", ["L", "Claude"])]:
                reponses = reformulation.reformuler("q", "p", mode, CLAUDE)
                self.assertEqual([r.texte for r in reponses], attendu)

    def test_api_en_panne_le_local_repond_quand_meme(self):
        with faux_modeles(lambda q, p: "L", en_panne):
            local, api = reformulation.reformuler("q", "p", "les_deux", GROQ)
        self.assertEqual((local.texte, local.erreur), ("L", ""))
        self.assertEqual((api.texte, api.erreur), ("", "panne"))

    def test_question_posee_au_demarrage(self):
        with patch("builtins.input", side_effect=["x", "3"]), redirect_stdout(io.StringIO()):
            self.assertEqual(main.demander_mode(), "les_deux")


class TestCles(unittest.TestCase):
    """Chaque test utilise un fichier .env temporaire, jamais le vrai."""

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.env = Path(dossier.name) / ".env"
        for p in (patch.object(fournisseurs, "FICHIER_ENV", self.env), patch.dict(os.environ, clear=True)):
            p.start()
            self.addCleanup(p.stop)

    def choisir(self, *saisies, verifier=lambda f, cle: ""):
        sortie = io.StringIO()
        with patch.object(main.sys, "stdin", io.StringIO()), patch("builtins.input", side_effect=saisies), \
                patch.object(main, "verifier_cle", verifier), redirect_stdout(sortie):
            return main.demander_fournisseur(), sortie.getvalue()

    def test_chaque_fournisseur_a_un_modele(self):
        self.assertEqual(set(fournisseurs.FOURNISSEURS), set(config.MODELES_API))

    def test_premier_lancement_puis_choix_retenu(self):
        self.assertIsNone(fournisseurs.fournisseur_enregistre())
        f, sortie = self.choisir("4", ' "ma-cle"\n')
        self.assertEqual(f, CLAUDE)
        self.assertIn(CLAUDE.page_cle, sortie)
        self.assertEqual(fournisseurs.lire("ANTHROPIC_API_KEY"), "ma-cle")
        self.assertEqual(fournisseurs.fournisseur_enregistre(), CLAUDE)

    def test_cle_refusee_non_enregistree(self):
        f, sortie = self.choisir("1", "fausse", "bonne", verifier=lambda f, cle: "refus" if cle == "fausse" else "")
        self.assertIn("refus", sortie)
        self.assertEqual(fournisseurs.lire("GROQ_API_KEY"), "bonne")

    def test_retour_au_menu_et_cle_deja_presente(self):
        self.env.write_text("GROQ_API_KEY=deja-la\n", encoding="utf-8")
        f, sortie = self.choisir("2", "", "1")            # Gemini, retour, puis Groq sans redemander la clé
        self.assertEqual(f, GROQ)
        self.assertIn("clé déjà enregistrée", sortie)
        self.assertEqual(fournisseurs.lire("GEMINI_API_KEY"), "")


if __name__ == "__main__":
    unittest.main()
