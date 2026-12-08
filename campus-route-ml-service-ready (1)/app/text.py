"""Text cleaning used by BOTH training and the API.

It is important that training and serving clean the text in the same way,
otherwise the model sees different input in production (training/serving skew).
"""

import re

# Arabic diacritics (tashkeel) + tatweel "ـ"
_TASHKEEL = re.compile(r"[ؗ-ًؚ-ْـ]")
_SPACES = re.compile(r"\s+")

# Arabic-Indic digits -> normal digits (١٨ -> 18)
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def normalize_text(text: str) -> str:
    """Lowercase, remove tashkeel and unify common Arabic letter variants."""
    text = text.lower()
    text = _TASHKEEL.sub("", text)
    text = re.sub("[إأآ]", "ا", text)
    text = text.replace("ى", "ي")
    text = text.replace("ة", "ه")
    text = text.translate(_DIGITS)
    text = _SPACES.sub(" ", text)
    return text.strip()
