# Recherche BM25 + reformulation par un LLM

Posez une question en français : le programme trouve le bon paragraphe dans un document, puis un modèle de langage le reformule en une réponse courte.

Vous choisissez le modèle : **local** (sur votre PC), **API gratuite de Groq**, ou **les deux** pour comparer.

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
    M -->|api ou les_deux| A[GPT-OSS 120B chez Groq, par internet]
    L --> R[Réponse + paragraphe d'origine]
    A --> R
```

1. **Découpage** : le document est coupé à chaque ligne vide.
2. **Index** : chaque paragraphe est transformé en liste de mots en minuscules.
3. **Recherche** : BM25 donne un score à chaque paragraphe selon les mots en commun avec la question. Les mots rares comptent plus. Le meilleur score gagne.
4. **Reformulation** : le modèle reçoit uniquement la question et ce paragraphe, avec la consigne de ne rien ajouter.

Si aucun mot ne correspond (score 0), aucun modèle n'est appelé.

## Modèles

| | Local | API Groq |
|---|---|---|
| Modèle | Qwen2.5 1.5B Instruct | GPT-OSS 120B |
| Nom exact | `qwen2.5-1.5b-instruct-q4_k_m.gguf` | `openai/gpt-oss-120b` |
| Source | [Hugging Face](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) | [Groq](https://console.groq.com/docs/model/openai/gpt-oss-120b) |
| Prix | Gratuit | Gratuit, avec des [limites d'utilisation](https://console.groq.com/settings/limits) |
| Internet | Au premier lancement seulement (1,1 Go) | À chaque question |
| Vos données | Restent sur votre PC | La question et le paragraphe sont envoyés à Groq |

## Prérequis

- Python 3.10 ou plus récent (testé avec Python 3.12 sous Windows 11)
- Mode local : environ 1,1 Go d'espace disque pour le modèle ; pas besoin de carte graphique
- Mode API : un compte Groq gratuit et une clé API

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

**Pour utiliser l'API seulement :** créez une clé gratuite sur [console.groq.com/keys](https://console.groq.com/keys), copiez `.env.example` sous le nom `.env`, puis mettez votre clé dedans :

```
GROQ_API_KEY=votre-cle
```

Le fichier `.env` est ignoré par git : votre clé ne sera pas publiée.

## Utilisation

Dans le terminal :

```powershell
python main.py
```

```
Quel modèle voulez-vous utiliser ?
  1. Modèle local (sur votre PC)
  2. API gratuite (Groq)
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

### Choisir le modèle une fois pour toutes

Changez la variable `MODE` dans [`config.py`](config.py) :

| `MODE` | Effet |
|---|---|
| `"demander"` | Pose la question au démarrage (par défaut) |
| `"local"` | Modèle local |
| `"api"` | API gratuite de Groq |
| `"les_deux"` | Les deux réponses ; si l'un des modèles échoue, l'autre répond quand même |

Pour un seul lancement : `python main.py --mode local`. Dans le navigateur, `MODE` règle le choix coché au départ.

### Utiliser votre propre document

Changez `DOCUMENT` dans `config.py`. Il faut un fichier texte en UTF-8, avec une ligne vide entre les paragraphes. Les noms des modèles se changent au même endroit.

## Fichiers

| Fichier | Rôle |
|---|---|
| `config.py` | Tous les réglages : mode, modèles, document |
| `recherche.py` | Étapes 1 à 3 : découpage et recherche BM25 |
| `reformulation.py` | Étape 4 : modèle local, API, ou les deux |
| `main.py` | Version terminal |
| `app.py` | Version navigateur (Streamlit) |
| `data/fichiers_representatifs.txt` | Document d'exemple : une filière Intelligence Artificielle |
| `tests/` | Tests, sans modèle ni internet : `python -m unittest discover tests` |

## Limites

- **BM25 compare des mots, pas leur sens.** « Quels métiers après la filière ? » renvoie la présentation de la filière et non les débouchés, car le mot « débouchés » n'est pas dans la question. Le modèle ne peut pas corriger ce mauvais choix.
- **Un seul paragraphe est utilisé.** Une réponse répartie sur plusieurs paragraphes sera incomplète.
- **Le modèle local est petit.** Vérifiez sa réponse avec le paragraphe d'origine, toujours affiché.
- **L'offre gratuite de Groq est limitée** en nombre de questions par minute et par jour. Si la limite est atteinte, le programme l'indique ; le mode local continue de fonctionner.
