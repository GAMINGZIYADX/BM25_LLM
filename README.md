# Recherche BM25 + reformulation par un LLM

Posez une question en français : le programme trouve le bon paragraphe dans un document, puis un modèle de langage le reformule en une réponse courte.

Vous choisissez le modèle : **local** (sur votre PC), **par internet** (Groq, Gemini, Mistral, Claude ou OpenAI, avec votre propre clé), ou **les deux** pour comparer.

## Pipeline

```mermaid
flowchart TD
    D[Document texte] --> P[1. Découpage en paragraphes]
    P --> I[2. Index BM25]
    Q[Question] --> B[3. Recherche du meilleur paragraphe]
    I --> B
    B -->|score = 0| N[Aucun paragraphe pertinent]
    B -->|score > 0| M{4. MODE}
    M -->|local ou les_deux| L[Qwen2.5 1.5B sur votre PC]
    M -->|api ou les_deux| A[API choisie : Groq, Gemini, Mistral, Claude ou OpenAI]
    L --> R[Réponse + paragraphe d'origine]
    A --> R
```

1. **Découpage** : le document est coupé à chaque ligne vide.
2. **Index** : chaque paragraphe est transformé en liste de mots en minuscules.
3. **Recherche** : BM25 donne un score à chaque paragraphe selon les mots en commun avec la question. Les mots rares comptent plus. Le meilleur score gagne.
4. **Reformulation** : le modèle reçoit uniquement la question et ce paragraphe, avec la consigne de ne rien ajouter.

Si aucun mot ne correspond (score 0), aucun modèle n'est appelé.

## Modèles

**Local :** Qwen2.5 1.5B Instruct (`qwen2.5-1.5b-instruct-q4_k_m.gguf`, depuis [Hugging Face](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)). Gratuit et sans clé. Internet n'est nécessaire qu'au premier lancement (1,1 Go), et vos données restent sur votre PC.

**Par internet :** la question et le paragraphe trouvé sont envoyés au service choisi.

| API | Modèle | Prix | Où créer la clé |
|---|---|---|---|
| Groq | `openai/gpt-oss-120b` | Gratuit, limité | [console.groq.com/keys](https://console.groq.com/keys) |
| Gemini | `gemini-helium` | Gratuit, limité | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) |
| Mistral | `mistral-small-latest` | Gratuit, limité | [console.mistral.ai/api-keys](https://console.mistral.ai/api-keys) |
| Claude | `claude-opus-5-6` | Payant | [platform.claude.com/settings/keys](https://platform.claude.com/settings/keys) |
| OpenAI | `gpt-6-luna` | Payant | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |

Avec l'offre gratuite de Gemini, Google peut utiliser vos textes pour améliorer ses produits.

## Prérequis

- Python 3.10 ou plus récent (testé avec Python 3.12 sous Windows 11)
- Mode local : environ 1,1 Go d'espace disque pour le modèle ; pas besoin de carte graphique
- Mode API : une clé chez l'un des fournisseurs ci-dessus. Le programme vous guide au premier lancement

Les bibliothèques Python sont dans [`requirements.txt`](requirements.txt).

## Installation

Dans un terminal :

```powershell
git clone https://github.com/GAMINGZIYADX/BM25_LLM.git
cd BM25_LLM
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Sous Linux ou macOS, remplacez `.venv\Scripts\activate` par `source .venv/bin/activate`.

Il n'y a rien d'autre à préparer : si vous choisissez une API, le programme vous montre où créer la clé et où la coller.

## Utilisation

Dans le terminal :

```powershell
python main.py
```

```
Quel modèle voulez-vous utiliser ?
  1. Modèle local (sur votre PC)
  2. API par internet (Groq, Gemini, Mistral, Claude, OpenAI)
  3. Les deux
Votre choix (1, 2 ou 3) : 1

Votre question (Entrée pour quitter) : Quels sont les débouchés ?

--- Paragraphe trouvé par BM25 (0.14 ms, score 2.3482) ---
Débouchés professionnels :
- Développeur IA
- Data Analyst
- Développeur Machine Learning

--- Local (qwen2.5-1.5b-instruct-q4_k_m.gguf), 2.25 s ---
Les débouchés sont : Développeur IA, Data Analyst, Développeur Machine Learning.
```

Ou dans le navigateur, avec les mêmes choix :

```powershell
streamlit run app.py
```

### Premier lancement avec une API

Si vous choisissez `2` ou `3`, le programme demande quelle API utiliser, puis donne le lien pour créer la clé :

```
Quelle API voulez-vous utiliser ?
  1. Groq     openai/gpt-oss-120b    gratuit, limité
  2. Gemini   gemini-helium          gratuit, limité
  3. Mistral  mistral-small-latest   gratuit, limité
  4. Claude   claude-opus-5-6        payant
  5. OpenAI   gpt-6-luna             payant
Votre choix (1 à 5) : 1

Groq (gratuit, limité)
  1. Créez votre clé ici : https://console.groq.com/keys
  2. Copiez-la, puis collez-la ci-dessous (Ctrl+V ou clic droit).
```

La clé est vérifiée, puis enregistrée dans le fichier `.env` sur votre PC. Ce fichier est ignoré par git : votre clé ne sera pas publiée. Aux lancements suivants, rien n'est redemandé.

### Changer d'API ou de clé

- Terminal : `python main.py --changer-api` ou `python main.py --changer-cle`
- Navigateur : cliquez sur une autre API, ou ouvrez « la changer » sous la liste
- À la main : modifiez `.env` (modèle dans [`.env.example`](.env.example))

### Choisir le modèle une fois pour toutes

Changez la variable `MODE` dans [`config.py`](config.py) :

| `MODE` | Effet |
|---|---|
| `"demander"` | Pose la question au démarrage (par défaut) |
| `"local"` | Modèle local |
| `"api"` | Une API par internet |
| `"les_deux"` | Les deux réponses ; si l'un des modèles échoue, l'autre répond quand même |

Pour un seul lancement : `python main.py --mode local`. Dans le navigateur, `MODE` règle le choix coché au départ.

### Utiliser votre propre document

Changez `DOCUMENT` dans `config.py`. Il faut un fichier texte en UTF-8, avec une ligne vide entre les paragraphes. Les noms des modèles se changent au même endroit.

## Fichiers

| Fichier | Rôle |
|---|---|
| `config.py` | Tous les réglages : mode, modèles, document |
| `recherche.py` | Étapes 1 à 3 : découpage et recherche BM25 |
| `fournisseurs.py` | Les API disponibles et l'enregistrement des clés |
| `reformulation.py` | Étape 4 : modèle local, API, ou les deux |
| `main.py` | Version terminal |
| `app.py` | Version navigateur (Streamlit) |
| `data/fichiers_representatifs.txt` | Document d'exemple : une filière Intelligence Artificielle |
| `tests/` | Tests, sans modèle ni internet : `python -m unittest discover tests` |

## Limites

- **BM25 compare des mots, pas leur sens.** « Quels métiers après la filière ? » renvoie la présentation de la filière et non les débouchés, car le mot « débouchés » n'est pas dans la question. Le modèle ne peut pas corriger ce mauvais choix.
- **Un seul paragraphe est utilisé.** Une réponse répartie sur plusieurs paragraphes sera incomplète.
- **Le modèle local est petit.** Vérifiez sa réponse avec le paragraphe d'origine, toujours affiché.
- **Les offres gratuites sont limitées** en nombre de questions par minute et par jour. Si la limite est atteinte, le programme l'indique ; le mode local continue de fonctionner.
