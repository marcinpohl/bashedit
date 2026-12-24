"""Ledger reconciliation helpers."""

from __future__ import annotations


def _is_numeric_id(value):
    return bool(value) and value.isascii() and value.isdigit()


def _id_sort_key(value):
    if _is_numeric_id(value):
        return (0, int(value), value)
    return (1, 0, value)


def reconcile(entries):
    """Return posted ledger entries, deduplicated and sorted.

    Arguments:
        entries: a list of dicts. Each dict has ``account`` (str), ``id``
            (str), ``amount_cents`` (int), and ``status`` (``"posted"`` or
            ``"pending"``).

    Returns:
        A new list of the posted entries (entries whose ``status`` is
        ``"posted"``; pending entries are ignored). Only posted entries
        participate in deduplication; a pending entry never replaces, removes
        or overrides a posted entry with the same key. Duplicate keys
        ``(account, id)`` are deduplicated by keeping the last posted
        occurrence in input order (including its amount and other fields).
        The result is sorted by ``account`` in ordinary ascending string
        order, then by ``id`` using this exact rule: numeric ids (non-empty
        strings made only of ASCII digits) sort before non-numeric ids;
        numeric ids compare by their integer value, with equal integer values
        broken by lexicographic order of the raw id string; non-numeric ids
        compare lexicographically.

        The input list and its dicts must not be mutated.
    """
    last = {}
    for index, entry in enumerate(entries):
        if entry["status"] != "posted":
            continue
        last[(entry["account"], entry["id"])] = (index, entry)
    result = [entry for _, entry in sorted(last.values(), key=lambda pair: pair[0])]
    return sorted(
        result,
        key=lambda entry: (entry["account"], _id_sort_key(entry["id"])),
    )
