"""Tous les réglages du projet sont ici."""
from pathlib import Path

# Quel modèle reformule la réponse ?
#   "demander" : le programme pose la question au démarrage
#   "local"    : modèle local, sur votre PC
#   "api"      : une API par internet (Groq, Gemini, Mistral, Claude ou OpenAI)
#   "les_deux" : les deux réponses, l'une après l'autre, pour les comparer
MODE = "demander"

# Le document dans lequel on cherche (paragraphes séparés par une ligne vide)
DOCUMENT = Path(__file__).resolve().parent / "data" / "fichiers_representatifs.txt"

# Modèle local, téléchargé depuis Hugging Face au premier lancement (environ 1,1 Go)
LOCAL_DEPOT = "Qwen/Qwen2.5-1.5B-Instruct-GGUF"
LOCAL_FICHIER = "qwen2.5-1.5b-instruct-q4_k_m.gguf"

# Modèle utilisé chez chaque fournisseur d'API
MODELES_API = {
    "groq": "openai/gpt-oss-120b",
    "gemini": "gemini-helium",
    "mistral": "mistral-small-latest",
    "claude": "claude-opus-5-6",        # moins cher : "claude-haiku-5-5"
    "openai": "gpt-6-luna",
}
