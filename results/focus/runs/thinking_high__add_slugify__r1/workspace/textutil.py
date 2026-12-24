"""Text helpers."""

import re


def normalize_space(text):
    return " ".join(text.split())


def slugify(text):
    return re.sub(r"[\W_]+", "-", text.lower()).strip("-")
