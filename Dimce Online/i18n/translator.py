import json
import streamlit as st
from pathlib import Path

LOCALES_DIR = Path(__file__).parent / "locales"

# Ordre d'affichage dans le sélecteur
LANGUES = {
    "fr": "🇫🇷 Français",
    "en": "🇬🇧 English",
    "nl": "🇳🇱 Nederlands",
    "de": "🇩🇪 Deutsch",
    "es": "🇪🇸 Español",
}
DEFAUT = "fr"


@st.cache_data
def _charger(langue: str, modif: float) -> dict:
    # `modif` (date du fichier) fait partie de la clé de cache : un JSON modifié est relu
    # sans redémarrer le serveur.
    with open(LOCALES_DIR / f"{langue}.json", "r", encoding="utf-8") as f:
        return json.load(f)


def _traductions(langue: str) -> dict:
    fichier = LOCALES_DIR / f"{langue}.json"
    if not fichier.exists():
        langue, fichier = DEFAUT, LOCALES_DIR / f"{DEFAUT}.json"
    return _charger(langue, fichier.stat().st_mtime)


def langue_courante() -> str:
    return st.session_state.get("langue", DEFAUT)


def t(cle: str, **kwargs) -> str:
    """Traduit une clé. Retourne la clé si absente (visible en dev)."""
    langue = langue_courante()
    texte = _traductions(langue).get(cle)
    if texte is None and langue != DEFAUT:       # clé absente : repli sur le français
        texte = _traductions(DEFAUT).get(cle)
    if texte is None:
        texte = cle
    return texte.format(**kwargs) if kwargs else texte