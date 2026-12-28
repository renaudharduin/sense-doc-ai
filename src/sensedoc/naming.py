"""Business naming rules: cited people, keyword dictionary, semantic file name."""

from datetime import date
import json
from pathlib import Path
import re
import tomllib


DATE_PREFIX = re.compile(r"^([0-9]{4}) ([0-9]{2}) ([0-9]{2})")
# The name uses spaces only: forbidden characters and other separators become spaces.
FORBIDDEN = re.compile(r'[<>:"/\\|?*\x00-\x1f_\-\s]+')


def dated_name(name: str) -> bool:
    match = DATE_PREFIX.match(name)
    if not match:
        return False
    try:
        date(*map(int, match.groups()))
    except ValueError:
        return False
    return True


def clean(value: str) -> str:
    return FORBIDDEN.sub(" ", value).strip()


def load_entries(path: Path, table: str, field: str) -> list[tuple[str, list[str]]]:
    data = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    entries = []
    for entry in data.get(table, []):
        name, others = entry["name"], entry.get(field, [])
        if (not isinstance(name, str) or not name.strip() or not isinstance(others, list)
                or not all(isinstance(o, str) for o in others)):
            raise ValueError(f"{path.name} : entrée [[{table}]] invalide")
        entries.append((name.strip(), [o.strip() for o in others if o.strip()]))
    return entries


def load_names(path: Path) -> list[str]:
    data = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    if "author" in data:
        raise ValueError(f"{path.name} : ancien format, renommez les tables [[author]] en [[name]]")
    names = []
    # Only the "name" key is read: any other key of a [[name]] table is ignored.
    for entry in data.get("name", []):
        name = entry.get("name") if isinstance(entry, dict) else None
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{path.name} : entrée [[name]] invalide")
        names.append(name.strip())
    return names


def detect_names(text: str, names: list[str]) -> list[str]:
    """Up to three listed first names found in the text, most cited first, ties by first appearance."""
    owners = {}
    for name in names:
        owners.setdefault(name.casefold(), name)
    if not owners:
        return []
    # Longest names first, so "Jean Pierre" is not also counted as "Jean".
    pattern = "|".join(re.escape(n) for n in sorted(owners, key=len, reverse=True))
    counts, first = {}, {}
    for match in re.finditer(rf"(?<!\w)(?:{pattern})(?!\w)", text, re.IGNORECASE):
        name = owners.get(match[0].casefold())
        if name is None:  # rare case-folding mismatch (e.g. ß against SS): not counted
            continue
        counts[name] = counts.get(name, 0) + 1
        first.setdefault(name, match.start())
    return sorted(counts, key=lambda name: (-counts[name], first[name]))[:3]


def load_keywords(path: Path) -> list[tuple[str, list[str]]]:
    return load_entries(path, "keyword", "synonyms")


def resolve_entries(proposed: list[str], entries: list[tuple[str, list[str]]]) -> tuple[list[str], list[str]]:
    """Map proposals to reference terms; return them with the unknown ones, which learn_entries saves once the PDF is published."""
    index = {term.casefold(): name for name, synonyms in entries for term in (name, *synonyms)}
    resolved, added = [], []
    for term in proposed:
        term = term.strip()
        name = index.get(term.casefold())
        if name is None:
            name = index[term.casefold()] = term
            added.append(term)
        # shortcut: two proposals sharing a reference term leave fewer terms in the name, re-ask Gemini if it matters.
        if name not in resolved:
            resolved.append(name)
    return resolved, added


def learn_entries(added: list[str], entries: list[tuple[str, list[str]]], path: Path, table: str) -> None:
    """Append new reference terms to the end of the file as [[table]] entries, then to the entries in memory."""
    for term in added:
        # JSON string escapes are valid TOML basic-string escapes; TOML also forbids a raw DEL.
        with path.open("a", encoding="utf-8") as file:
            file.write(f"\n[[{table}]]\nname = {json.dumps(term, ensure_ascii=False).replace(chr(0x7F), chr(92) + "u007f")}\n")
        entries.append((term, []))


def semantic_name(day: date, people: list[str], keywords: list[str]) -> str:
    parts = [clean(part) for part in (*people, *keywords)]
    return " ".join([f"{day:%Y %m %d}", *filter(None, parts)]) + ".pdf"
