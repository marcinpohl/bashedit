"""Text helpers."""

import re


def normalize_space(text):
    return " ".join(text.split())


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug
