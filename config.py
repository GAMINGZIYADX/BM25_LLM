"""Tous les réglages du projet sont ici."""
from pathlib import Path

# Quel modèle reformule la réponse ?
#   "demander" : le programme pose la question au démarrage
#   "local"    : modèle local, gratuit, sur votre PC
#   "api"      : API payante (Claude)
#   "les_deux" : les deux réponses, l'une après l'autre, pour les comparer
MODE = "demander"

# Le document dans lequel on cherche (paragraphes séparés par une ligne vide)
DOCUMENT = Path(__file__).resolve().parent / "data" / "fichiers_representatifs.txt"

# Modèle local, téléchargé depuis Hugging Face au premier lancement (environ 1,1 Go)
LOCAL_DEPOT = "Qwen/Qwen2.5-1.5B-Instruct-GGUF"
LOCAL_FICHIER = "qwen2.5-1.5b-instruct-q4_k_m.gguf"

# Modèle de l'API payante (moins chers : "claude-sonnet-5-6", "claude-haiku-5-5")
API_MODELE = "claude-opus-5-6"
