"""Text helpers."""

import re
import unicodedata


def normalize_space(text):
    return " ".join(text.split())


def slugify(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower())
    return text.strip("-")
