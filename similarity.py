# similarity.py
#
# Funções para normalizar texto e calcular similaridade entre snippet e janelas.

import string
import unicodedata
from rapidfuzz import fuzz


def normalize_text(text: str) -> str:
    """
    Deixa o texto em um formato simples para comparação:
    - minúsculas
    - remove acentos
    - remove pontuação básica
    - espreme espaços
    """
    if not text:
        return ""

    text = text.lower()

    # Remove acentos
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")

    # Remove pontuação
    table = str.maketrans("", "", string.punctuation + "“”’‘\"")
    text = text.translate(table)

    # Remove espaços duplos
    text = " ".join(text.split())
    return text


def fuzzy_score(snippet: str, window_text: str) -> float:
    """
    Retorna um score de 0 a 100 dizendo o quão parecido o snippet está
    com o texto da janela. Usa fuzzy matching parcial.
    """
    snippet_norm = normalize_text(snippet)
    window_norm = normalize_text(window_text)
    if not snippet_norm or not window_norm:
        return 0.0

    return float(fuzz.partial_ratio(snippet_norm, window_norm))
