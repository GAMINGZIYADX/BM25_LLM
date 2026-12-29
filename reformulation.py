"""Étape 4 : reformuler le paragraphe trouvé, avec le modèle local, une API, ou les deux."""
import time
from dataclasses import dataclass
from functools import lru_cache

import config
from fournisseurs import ErreurModele, bibliotheque, cle_refusee, client, lire

CONSIGNE = (
    "Tu réponds à une question en français en reformulant un paragraphe. "
    "Utilise uniquement ce qui est écrit dans le paragraphe, jamais tes propres connaissances. "
    "Si le paragraphe ne donne pas la réponse, écris : « Le paragraphe ne répond pas directement à la question. » "
    "puis résume ce qu'il contient. Réponds en une ou deux phrases courtes."
)


MODES = ("local", "api", "les_deux")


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


# ------------------------------------------------------------ API
def charger_api(f):
    cle = lire(f.variable)
    if not cle:
        raise ErreurModele(f"Aucune clé pour {f.nom}. Créez-en une sur {f.page_cle}")
    return client(f, cle)


def reformuler_api(question, paragraphe, f):
    lib = bibliotheque(f)
    message = {"role": "user", "content": message_utilisateur(question, paragraphe)}
    try:
        if f.id == "claude":
            reponse = charger_api(f).messages.create(
                model=f.modele, system=CONSIGNE, messages=[message], **f.options)
            texte = "".join(bloc.text for bloc in reponse.content if bloc.type == "text")
        else:
            reponse = charger_api(f).chat.completions.create(
                model=f.modele, messages=[{"role": "system", "content": CONSIGNE}, message], **f.options)
            texte = reponse.choices[0].message.content or ""
    except lib.NotFoundError:
        raise ErreurModele(f"Modèle « {f.modele} » introuvable. Vérifiez MODELES_API dans config.py.")
    except lib.RateLimitError:
        raise ErreurModele(f"Limite d'utilisation de {f.nom} atteinte, ou compte sans crédit.")
    except lib.APIStatusError as e:
        if cle_refusee(e):
            raise ErreurModele(f"{f.nom} a refusé votre clé. Pour la remplacer, voir « Changer d'API ou de clé » dans le README.")
        raise ErreurModele(f"Erreur de {f.nom} ({e.status_code}) : {e.message}")
    except lib.APIConnectionError:
        raise ErreurModele(f"Impossible de joindre {f.nom}. Vérifiez votre connexion internet.")

    if not texte.strip():
        raise ErreurModele(f"{f.nom} n'a pas donné de réponse.")
    return texte.strip()


# ------------------------------------------------------------ choix du mode
def reformuler(question, paragraphe, mode, fournisseur=None):
    """Renvoie une Reponse par modèle. Si un modèle échoue, l'autre répond quand même."""
    etapes = []                     # (nom affiché, chargement, reformulation)
    if mode in ("local", "les_deux"):
        etapes.append((f"Local ({config.LOCAL_FICHIER})", charger_local,
                       lambda: reformuler_local(question, paragraphe)))
    if mode in ("api", "les_deux"):
        etapes.append((f"{fournisseur.nom} ({fournisseur.modele})", lambda: charger_api(fournisseur),
                       lambda: reformuler_api(question, paragraphe, fournisseur)))

    reponses = []
    for nom, charger, repondre in etapes:
        debut = time.perf_counter()
        texte = erreur = ""
        try:
            charger()
            debut = time.perf_counter()        # le chargement ne compte pas dans le temps de réponse
            texte = repondre()
        except Exception as e:
            erreur = str(e) if isinstance(e, ErreurModele) else f"{type(e).__name__} : {e}"
        reponses.append(Reponse(nom, time.perf_counter() - debut, texte, erreur))
    return reponses
