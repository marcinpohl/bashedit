"""Ledger reconciliation helpers."""

from __future__ import annotations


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
    latest = {}
    for entry in entries:
        if entry["status"] != "posted":
            continue
        key = (entry["account"], entry["id"])
        latest[key] = entry

    def sort_key(entry):
        raw_id = entry["id"]
        if raw_id and all("0" <= char <= "9" for char in raw_id):
            id_key = (0, int(raw_id), raw_id)
        else:
            id_key = (1, 0, raw_id)
        return (entry["account"], id_key)

    result = list(latest.values())
    result.sort(key=sort_key)
    return result
