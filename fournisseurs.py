"""Les API disponibles : où obtenir une clé, comment la vérifier et où l'enregistrer (.env)."""
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import config

FICHIER_ENV = Path(__file__).resolve().parent / ".env"


class ErreurModele(Exception):
    """Un modèle n'a pas pu répondre. Le message est affiché tel quel à l'utilisateur."""


@dataclass(frozen=True)
class Fournisseur:
    id: str
    nom: str
    prix: str
    page_cle: str                                # où créer la clé
    variable: str                                # nom de la clé dans .env
    adresse: str = ""                            # vide : adresse par défaut de la bibliothèque
    options: dict = field(default_factory=dict, hash=False)

    @property
    def modele(self):
        return config.MODELES_API[self.id]


# Claude a sa propre bibliothèque ; les autres acceptent toutes la bibliothèque "openai".
# La limite de tokens comprend la réflexion interne du modèle.
FOURNISSEURS = {f.id: f for f in [
    Fournisseur("groq", "Groq", "gratuit, limité", "https://console.groq.com/keys", "GROQ_API_KEY",
                "https://api.groq.com/openai/v1",
                {"temperature": 0, "reasoning_effort": "low", "max_completion_tokens": 1000,
                 "extra_body": {"include_reasoning": False}}),
    Fournisseur("gemini", "Gemini", "gratuit, limité", "https://aistudio.google.com/apikey", "GEMINI_API_KEY",
                "https://generativelanguage.googleapis.com/v1beta/openai/",
                {"reasoning_effort": "low"}),
    Fournisseur("mistral", "Mistral", "gratuit, limité", "https://console.mistral.ai/api-keys", "MISTRAL_API_KEY",
                "https://api.mistral.ai/v1",
                {"temperature": 0, "reasoning_effort": "none", "max_tokens": 1000}),
    Fournisseur("claude", "Claude", "payant", "https://platform.claude.com/settings/keys", "ANTHROPIC_API_KEY",
                options={"output_config": {"effort": "low"}, "max_tokens": 4000}),
    Fournisseur("openai", "OpenAI", "payant", "https://platform.openai.com/api-keys", "OPENAI_API_KEY",
                options={"reasoning_effort": "none", "max_completion_tokens": 1000}),
]}


# ------------------------------------------------------------ lecture et écriture de .env
def lire(variable):
    """Cherche dans .env, puis dans les variables d'environnement."""
    from dotenv import dotenv_values

    return (dotenv_values(FICHIER_ENV).get(variable) or os.environ.get(variable) or "").strip()


def enregistrer(variable, valeur):
    from dotenv import set_key

    set_key(FICHIER_ENV, variable, valeur)


def fournisseur_enregistre():
    """L'API choisie la dernière fois, ou None au premier lancement."""
    f = FOURNISSEURS.get(lire("API_FOURNISSEUR"))
    return f if f and lire(f.variable) else None


def nettoyer_cle(texte):
    """Enlève les espaces, guillemets et caractères invisibles ajoutés par un copier-coller."""
    return "".join(c for c in texte if c.isprintable()).strip().strip("\"'").strip()


# ------------------------------------------------------------ connexion
def bibliotheque(f):
    if f.id == "claude":
        import anthropic
        return anthropic
    import openai
    return openai


@lru_cache(maxsize=8)
def client(f, cle):
    lib = bibliotheque(f)
    if f.id == "claude":
        return lib.Anthropic(api_key=cle, timeout=60)
    return lib.OpenAI(api_key=cle, base_url=f.adresse or None, timeout=60)


def cle_refusee(erreur):
    """Gemini répond 400 et non 401 quand la clé est fausse."""
    code = getattr(erreur, "status_code", None)
    return code == 401 or (code == 400 and "api key" in str(erreur).lower())


def verifier_cle(f, cle):
    """Teste la clé gratuitement (liste des modèles). Renvoie un message d'erreur, ou "" si tout va bien."""
    if not cle.isascii() or " " in cle:
        return "Ceci ne ressemble pas à une clé API."
    lib = bibliotheque(f)
    try:
        client(f, cle).with_options(timeout=15, max_retries=0).models.list()
    except lib.APIError as e:
        if cle_refusee(e):
            return f"{f.nom} a refusé cette clé. Vérifiez que vous l'avez copiée en entier."
        # Autre problème (pas d'internet, limite atteinte) : la clé est peut-être bonne, on la garde.
    return ""
