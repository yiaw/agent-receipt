#!/usr/bin/env python3
"""Build a public anchor record for the head of a receipt chain.

Why anchor at all: an HMAC signature only convinces people who hold
the secret key, and a chain file on its own can be rewritten later
with fresh hashes. Publishing the head hash somewhere timestamped
(a release note, an issue, a public post) proves that this exact
chain already existed at publication time, so receipts cannot be
quietly replaced afterwards without the head hash changing.

This example is deliberately standalone: it imports nothing from
agent_receipt, only the standard library, and re-checks the chain
from the written schema in docs/SCHEMA.md before anchoring. It
refuses to anchor a chain whose receipt hashes do not recompute,
whose sequence or previous_hash links are broken, or whose
freshness markers repeat. It cannot check HMAC signatures, because
that needs the owner's secret key; run the library audit with the
key as well when signature validity matters.

Usage:
    python3 examples/anchor_head.py examples/rantai-nyata-2026-12-12.json
    python3 examples/anchor_head.py .agent-receipt --format markdown

The argument is a chain JSON file, or a store directory containing
chain.json. Exit code 0 means the anchor was printed, 1 means the
chain failed validation, 2 means the input could not be read.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

GENESIS_HASH = "0" * 64
HEX = set("0123456789abcdef")


def _is_hash(value) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(c in HEX for c in value))


def _canonical(obj) -> str:
    # Canonical JSON as specified in docs/SCHEMA.md: sorted keys,
    # no spaces, UTF-8.
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


def _receipt_hash(receipt: dict) -> str:
    payload = {k: v for k, v in receipt.items()
               if k not in ("receipt_hash", "signature")}
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


def validate_chain(receipts) -> list:
    """Return a list of problems; an empty list means safe to anchor."""
    problems = []
    if not isinstance(receipts, list) or not receipts:
        return ["chain must be a non-empty JSON array of receipts"]
    seen_markers = {}
    seen_ids = {}
    previous = None
    for index, receipt in enumerate(receipts):
        label = f"receipt {index + 1}"
        if not isinstance(receipt, dict):
            problems.append(f"{label}: not a JSON object")
            previous = None
            continue
        missing = [field for field in
                   ("receipt_id", "sequence", "marker", "created_at",
                    "previous_hash", "receipt_hash")
                   if field not in receipt]
        for field in missing:
            problems.append(f"{label}: missing field {field}")
        if missing:
            previous = receipt
            continue
        if not isinstance(receipt["created_at"], str) \
                or not receipt["created_at"].strip():
            problems.append(f"{label}: created_at is empty")
        if not _is_hash(receipt["receipt_hash"]):
            problems.append(f"{label}: receipt_hash is not a SHA-256 hash")
        elif _receipt_hash(receipt) != receipt["receipt_hash"]:
            problems.append(
                f"{label}: receipt_hash does not recompute, "
                "the receipt content was changed after creation")
        if not _is_hash(receipt["previous_hash"]):
            problems.append(f"{label}: previous_hash is not a SHA-256 hash")
        sequence = receipt["sequence"]
        if not isinstance(sequence, int) or isinstance(sequence, bool):
            problems.append(f"{label}: sequence is not an integer")
        elif sequence != index + 1:
            problems.append(
                f"{label}: sequence is {sequence}, expected {index + 1}")
        expected_previous = (GENESIS_HASH if index == 0
                             else (previous or {}).get("receipt_hash"))
        if receipt["previous_hash"] != expected_previous:
            problems.append(
                f"{label}: previous_hash does not point at the "
                "previous receipt, a receipt is missing or reordered")
        marker = receipt["marker"]
        if not isinstance(marker, str) or not marker.strip():
            problems.append(f"{label}: marker is empty")
        elif marker in seen_markers:
            problems.append(
                f"{label}: duplicate marker {marker!r}, already used "
                f"by receipt {seen_markers[marker] + 1}")
        else:
            seen_markers[marker] = index
        receipt_id = receipt["receipt_id"]
        if not isinstance(receipt_id, str) or not receipt_id.strip():
            problems.append(f"{label}: receipt_id is empty")
        elif receipt_id in seen_ids:
            problems.append(
                f"{label}: duplicate receipt_id {receipt_id!r}, "
                f"already used by receipt {seen_ids[receipt_id] + 1}")
        else:
            seen_ids[receipt_id] = index
        previous = receipt
    return problems


def build_anchor(receipts: list, label: str | None = None) -> dict:
    """Anchor record for a chain that validate_chain accepted."""
    anchor = {
        "anchor_version": 1,
        "head_hash": receipts[-1]["receipt_hash"],
        "receipt_count": len(receipts),
        "last_sequence": receipts[-1]["sequence"],
        "first_created_at": receipts[0]["created_at"],
        "last_created_at": receipts[-1]["created_at"],
        # Digest of the whole chain as canonical JSON, so the anchor
        # also binds the exact receipt contents, not only the head.
        "chain_sha256": hashlib.sha256(
            _canonical(receipts).encode("utf-8")).hexdigest(),
    }
    if label:
        anchor["label"] = label
    return anchor


def render_markdown(anchor: dict) -> str:
    title = anchor.get("label") or "agent-receipt chain anchor"
    return "\n".join([
        f"## {title}",
        "",
        f"- Head hash: `{anchor['head_hash']}`",
        f"- Receipts: {anchor['receipt_count']} "
        f"(last sequence {anchor['last_sequence']})",
        f"- Chain digest (SHA-256, canonical JSON): "
        f"`{anchor['chain_sha256']}`",
        f"- Receipt times: {anchor['first_created_at']} to "
        f"{anchor['last_created_at']}",
        "",
        "Publishing this head hash in a timestamped public place "
        "proves this exact chain existed at publication time. "
        "It does not by itself prove the HMAC signatures, which "
        "need the owner's key to check.",
        "",
    ])


def load_chain(path: Path):
    if path.is_dir():
        path = path / "chain.json"
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Print a public anchor record for a receipt chain head.")
    parser.add_argument("chain",
                        help="chain JSON file, or store directory "
                             "containing chain.json")
    parser.add_argument("--format", choices=("json", "markdown"),
                        default="json")
    parser.add_argument("--label", default=None,
                        help="short label recorded in the anchor")
    args = parser.parse_args(argv)
    try:
        receipts = load_chain(Path(args.chain))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"cannot read chain: {exc}", file=sys.stderr)
        return 2
    problems = validate_chain(receipts)
    if problems:
        print("refusing to anchor an invalid chain:", file=sys.stderr)
        for problem in problems:
            print(f"- {problem}", file=sys.stderr)
        return 1
    anchor = build_anchor(receipts, label=args.label)
    if args.format == "markdown":
        print(render_markdown(anchor))
    else:
        print(json.dumps(anchor, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
