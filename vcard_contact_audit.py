"""Audit basic vCard 3.0/4.0 card boundaries and required properties."""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Card:
    start_line: int
    properties: dict[str, list[tuple[str, int]]] = field(default_factory=dict)


def _unfold(text: str) -> list[tuple[str, int]]:
    logical: list[tuple[str, int]] = []
    for number, line in enumerate(re.split(r"\r\n|\r|\n", text), 1):
        if line.startswith((" ", "\t")) and logical:
            previous, origin = logical[-1]
            logical[-1] = (previous + line[1:], origin)
        else:
            logical.append((line, number))
    return logical


def audit(text: str) -> list[str]:
    issues: list[str] = []
    cards: list[Card] = []
    current: Card | None = None
    for line, number in _unfold(text):
        if not line:
            continue
        if ":" not in line:
            issues.append(f"line {number}: malformed property line (missing colon)")
            continue
        left, value = line.split(":", 1)
        raw_name = left.split(";", 1)[0]
        name = raw_name.rsplit(".", 1)[-1].upper()
        if name == "BEGIN" and value.upper() == "VCARD":
            if current is not None:
                issues.append(f"line {number}: nested BEGIN:VCARD")
            else:
                current = Card(number)
            continue
        if name == "END" and value.upper() == "VCARD":
            if current is None:
                issues.append(f"line {number}: END:VCARD without an open card")
            else:
                cards.append(current)
                current = None
            continue
        if current is None:
            issues.append(f"line {number}: property outside a VCARD block")
            continue
        if not name:
            issues.append(f"line {number}: property name is empty")
            continue
        current.properties.setdefault(name, []).append((value, number))
    if current is not None:
        issues.append(f"line {current.start_line}: VCARD block is not closed")
    if not cards:
        issues.append("file: no complete VCARD found")
    seen_uids: dict[str, int] = {}
    for index, card in enumerate(cards, 1):
        version = card.properties.get("VERSION", [])
        if len(version) != 1 or version[0][0] not in {"3.0", "4.0"}:
            issues.append(f"VCARD {index} (line {card.start_line}): requires one supported VERSION:3.0 or VERSION:4.0")
        elif version[0][0] == "4.0" and version[0][1] != card.start_line + 1:
            issues.append(f"line {version[0][1]}: VERSION:4.0 must immediately follow BEGIN:VCARD")
        fn = card.properties.get("FN", [])
        if not fn or not any(value.strip() for value, _ in fn):
            issues.append(f"VCARD {index} (line {card.start_line}): missing non-empty FN")
        for uid, line_number in card.properties.get("UID", []):
            if uid in seen_uids:
                issues.append(f"line {line_number}: duplicate UID (first seen on line {seen_uids[uid]})")
            else:
                seen_uids[uid] = line_number
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit local vCard contact files")
    parser.add_argument("file", type=Path, help=".vcf or .vcard text file")
    args = parser.parse_args(argv)
    try:
        text = args.file.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    issues = audit(text)
    if issues:
        print("\n".join(issues))
        return 1
    print("vCard audit passed: card blocks, versions, and formatted names are present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
