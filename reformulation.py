"""Étape 4 : reformuler le paragraphe trouvé, avec le modèle local, l'API payante, ou les deux."""
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import config

CONSIGNE = (
    "Tu réponds à une question en français en reformulant un paragraphe. "
    "Utilise uniquement ce qui est écrit dans le paragraphe, jamais tes propres connaissances. "
    "Si le paragraphe ne donne pas la réponse, écris : « Le paragraphe ne répond pas directement à la question. » "
    "puis résume ce qu'il contient. Réponds en une ou deux phrases courtes."
)


class ErreurModele(Exception):
    """Un modèle n'a pas pu répondre. Le message est affiché tel quel à l'utilisateur."""


@dataclass
class Reponse:
    modele: str
    duree: float        # en secondes
    texte: str = ""
    erreur: str = ""


def message_utilisateur(question, paragraphe):
    return f"Paragraphe :\n{paragraphe}\n\nQuestion : {question}"


# ------------------------------------------------------------ modèle local
@lru_cache(maxsize=1)
def charger_local():
    """Charge le modèle une seule fois (téléchargé au premier lancement)."""
    from huggingface_hub import hf_hub_download
    from huggingface_hub.errors import LocalEntryNotFoundError
    from llama_cpp import Llama

    try:
        chemin = hf_hub_download(config.LOCAL_DEPOT, config.LOCAL_FICHIER, local_files_only=True)
    except LocalEntryNotFoundError:
        chemin = hf_hub_download(config.LOCAL_DEPOT, config.LOCAL_FICHIER)
    return Llama(model_path=chemin, n_ctx=2048, seed=0, verbose=False)


def reformuler_local(question, paragraphe):
    sortie = charger_local().create_chat_completion(
        messages=[
            {"role": "system", "content": CONSIGNE},
            {"role": "user", "content": message_utilisateur(question, paragraphe)},
        ],
        temperature=0,
        max_tokens=200,
    )
    return sortie["choices"][0]["message"]["content"].strip()


# ------------------------------------------------------------ API payante
@lru_cache(maxsize=1)
def charger_api():
    """Crée le client. La clé est lue dans .env ou dans la variable ANTHROPIC_API_KEY."""
    import anthropic
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent / ".env")
    return anthropic.Anthropic(timeout=60)


def reformuler_api(question, paragraphe):
    import anthropic

    try:
        reponse = charger_api().messages.create(
            model=config.API_MODELE,
            max_tokens=4000,                       # comprend la réflexion interne du modèle
            output_config={"effort": "low"},       # tâche simple : réponse rapide et moins chère
            system=CONSIGNE,
            messages=[{"role": "user", "content": message_utilisateur(question, paragraphe)}],
        )
    except TypeError as e:
        if "authentication" not in str(e):
            raise
        raise ErreurModele("Aucune clé API trouvée. Mettez ANTHROPIC_API_KEY dans le fichier .env (voir README).")
    except anthropic.AuthenticationError:
        raise ErreurModele("Clé API refusée. Vérifiez ANTHROPIC_API_KEY dans le fichier .env.")
    except anthropic.NotFoundError:
        raise ErreurModele(f"Modèle « {config.API_MODELE} » introuvable. Vérifiez API_MODELE dans config.py.")
    except anthropic.RateLimitError:
        raise ErreurModele("Trop de requêtes envoyées à l'API. Réessayez dans un moment.")
    except anthropic.APIStatusError as e:
        raise ErreurModele(f"Erreur de l'API ({e.status_code}) : {e.message}")
    except anthropic.APIConnectionError:
        raise ErreurModele("Impossible de joindre l'API. Vérifiez votre connexion internet.")

    if reponse.stop_reason == "refusal":
        raise ErreurModele("L'API a refusé de répondre à cette question.")
    texte = "".join(bloc.text for bloc in reponse.content if bloc.type == "text").strip()
    if not texte:
        raise ErreurModele("L'API a renvoyé une réponse vide.")
    return texte


# ------------------------------------------------------------ choix du mode
# mode -> liste de (nom, nom exact du modèle, chargement, reformulation)
MODES = {
    "local": [("Local", lambda: config.LOCAL_FICHIER, charger_local, reformuler_local)],
    "api": [("API", lambda: config.API_MODELE, charger_api, reformuler_api)],
}
MODES["les_deux"] = MODES["local"] + MODES["api"]


def reformuler(question, paragraphe, mode):
    """Renvoie une Reponse par modèle. Si un modèle échoue, l'autre répond quand même."""
    reponses = []
    for nom, modele, charger, fonction in MODES[mode]:
        debut = time.perf_counter()
        texte = erreur = ""
        try:
            charger()
            debut = time.perf_counter()        # le chargement ne compte pas dans le temps de réponse
            texte = fonction(question, paragraphe)
        except Exception as e:
            erreur = str(e) if isinstance(e, ErreurModele) else f"{type(e).__name__} : {e}"
        reponses.append(Reponse(f"{nom} ({modele()})", time.perf_counter() - debut, texte, erreur))
    return reponses
