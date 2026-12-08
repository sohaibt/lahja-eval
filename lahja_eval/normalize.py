"""Arabic text normalization so equivalent spellings compare equal."""

import re

_TASHKEEL = re.compile("[ؐ-ًؚ-ٰٟۖ-ۭـ]")  # incl. tatweel
_FOLD = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",  # أ إ آ ٱ -> ا
    "ة": "ه",  # ة -> ه
    "ى": "ي",  # ى -> ي
    "ؤ": "و",  # ؤ -> و
    "ئ": "ي",  # ئ -> ي
    **{chr(0x0660 + i): str(i) for i in range(10)},  # Arabic-Indic digits
    **{chr(0x06F0 + i): str(i) for i in range(10)},  # Persian digits
})


def normalize(text):
    """Fold alef/hamza/taa marbuta, drop tashkeel and tatweel, fold digits, case and spaces."""
    text = _TASHKEEL.sub("", str(text)).translate(_FOLD)
    return " ".join(text.lower().split())
