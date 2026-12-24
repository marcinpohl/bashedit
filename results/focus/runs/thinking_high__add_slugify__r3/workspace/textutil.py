"""Text helpers."""

import re


def normalize_space(text):
    return " ".join(text.split())


def slugify(text):
    """Return a lowercase, hyphen-separated slug for *text*."""
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower())
    return slug.strip("-")
