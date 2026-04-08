import math
import re
from typing import Dict

import streamlit as st


# Configuration générale de la page
st.set_page_config(
    page_title="Calculateur de temps de parole du ministre",
    layout="centered",
)


# Paramètres métier
DEBITS_MOTS_PAR_MINUTE: Dict[str, int] = {
    "Discours": 140,
    "Facecam": 170,
}

MARGES_DISCOURS: Dict[str, float] = {
    "Aucune marge": 0.00,
    "Marge légère (+15 %)": 0.15,
    "Marge standard (+25 %)": 0.25,
    "Marge forte (+33 %)": 0.33,
}

# Motifs de comptage robustes : gèrent accents, apostrophes et traits d'union.
WORD_PATTERN = re.compile(
    r"\b[\wÀ-ÖØ-öø-ÿ]+(?:[-’'][\wÀ-ÖØ-öø-ÿ]+)*\b",
    flags=re.UNICODE,
)


def count_words(text: str) -> int:
    """Compte les mots d'un texte de façon robuste."""
    if not text or not text.strip():
        return 0
    return len(WORD_PATTERN.findall(text))


def seconds_from_words(word_count: int, words_per_minute: int) -> float:
    """Convertit un nombre de mots en durée, en secondes."""
    if words_per_minute <= 0:
        raise ValueError("Le débit doit être strictement positif.")
    return (word_count / words_per_minute) * 60


def format_duration(seconds: float) -> str:
    """Retourne une durée lisible du type '3 min 40 s'."""
    total_seconds = max(0, int(round(seconds)))
    minutes = total_seconds // 60
    remaining_seconds = total_seconds % 60
    return f"{minutes} min {remaining_seconds:02d} s"


def compute_result(text: str, mode: str, margin_rate: float) -> Dict[str, float | int | str]:
    """Calcule l'ensemble des indicateurs affichés à l'utilisateur."""
    word_count = count_words(text)
    words_per_minute = DEBITS_MOTS_PAR_MINUTE[mode]
    base_seconds = seconds_from_words(word_count, words_per_minute)
    final_seconds = base_seconds * (1 + margin_rate)

    return {
        "mode": mode,
        "word_count": word_count,
        "words_per_minute": words_per_minute,
        "margin_rate": margin_rate,
        "base_seconds": base_seconds,
        "final_seconds": final_seconds,
    }


# État initial
if "result" not in st.session_state:
    st.session_state.result = None


# Interface
st.title("Calculateur de temps de parole du ministre")
st.caption("Estimation du temps de parole à partir d'un texte collé dans l'interface.")

mode = st.selectbox(
    "Mode de calcul",
    options=list(DEBITS_MOTS_PAR_MINUTE.keys()),
    index=0,
)

margin_rate = 0.0
margin_label = "Aucune marge"

if mode == "Discours":
    st.markdown("### Ajustement oral")
    apply_margin = st.checkbox(
        "Ajouter une marge liée au débit oral / ajout en intervention",
        value=False,
        help="Cette option permet d'anticiper les ajouts fréquents en prise de parole par rapport au script écrit.",
    )

    if apply_margin:
        margin_label = st.selectbox(
            "Niveau de marge",
            options=list(MARGES_DISCOURS.keys()),
            index=2,
        )
        margin_rate = MARGES_DISCOURS[margin_label]
else:
    st.info("Le mode Facecam applique automatiquement un débit de 170 mots par minute, sans marge supplémentaire.")

text = st.text_area(
    "Texte à analyser",
    height=320,
    placeholder="Collez ici le texte du ministre pour obtenir une estimation du temps de parole.",
    help="Vous pouvez coller un texte avec titres, ponctuation et retours à la ligne.",
)

st.caption(
    "Conseil : collez le texte intégral de l'intervention pour obtenir une estimation plus fiable."
)

if st.button("Calculer le temps de parole", type="primary", use_container_width=True):
    if not text.strip():
        st.session_state.result = None
        st.warning("Veuillez coller un texte avant de lancer le calcul.")
    else:
        result = compute_result(text=text, mode=mode, margin_rate=margin_rate)
        if result["word_count"] == 0:
            st.session_state.result = None
            st.warning("Le texte saisi ne contient pas de mots exploitables.")
        else:
            result["margin_label"] = margin_label
            st.session_state.result = result


result = st.session_state.result
if result:
    margin_percent = int(round(result["margin_rate"] * 100))
    has_margin = result["margin_rate"] > 0

    st.markdown("---")
    st.subheader("Résultats")

    col1, col2, col3 = st.columns(3)
    col1.metric("Nombre de mots", f"{result['word_count']}")
    col2.metric("Débit retenu", f"{result['words_per_minute']} mots/min")
    col3.metric("Marge appliquée", f"+{margin_percent} %")

    st.markdown(f"**Mode sélectionné :** {result['mode']}")
    st.markdown(f"**Temps estimé sans marge :** {format_duration(result['base_seconds'])}")

    if result["mode"] == "Discours":
        st.markdown(f"**Niveau de marge :** {result['margin_label']}")
    else:
        st.markdown("**Niveau de marge :** Non applicable")

    st.markdown(f"**Temps estimé final :** {format_duration(result['final_seconds'])}")

    if has_margin:
        st.success(
            f"Temps estimé final avec marge : {format_duration(result['final_seconds'])}"
        )
    else:
        st.success(f"Temps estimé : {format_duration(result['final_seconds'])}")

    st.caption(
        "Cette estimation est indicative. Le temps réel peut varier selon le rythme, les pauses, l'intonation et les ajouts en intervention."
    )
