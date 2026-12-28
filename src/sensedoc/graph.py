"""LangGraph orchestration of one PDF: check name, extract, OCR, analyse, recompose, validate, correct, normalise, name, wait, publish, close."""

import json
import logging
import math
import os
from pathlib import Path
import tempfile
import time
import tomllib
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
import pymupdf

from .gemini import Gemini
from .naming import clean, dated_name, detect_names, learn_entries, resolve_entries, semantic_name
from .pdf import document_date, read_pdf


LOGGER = logging.getLogger("sensedoc")
# Originals published from a distinct input directory, by name, with their size and modification time.
# shortcut: never pruned and rewritten whole, unsafe if the console and the service publish to the same output at once; prune or lock it if it grows large or both run together.
REGISTRY = "sensedoc-traites.json"
FIELDS = ("keywords",)
# Longest keyword accepted from the analysis, so five of them do not normally exceed the 255 characters of a file name.
MAX_KEYWORD = 50
# Each prompt block and the variable it must contain, so a typo cannot silently drop the document or the fields.
PROMPT_VARIABLES = {"intro": ("{fields}",), "keywords": (), "document": ("{text}",), "normalize": ("{known}", "{proposed}"), "recompose": ("{proposed}",)}


class State(TypedDict, total=False):
    source: Path
    run: str
    skipped: str
    seen: list[int]
    error: str
    document: Any
    text: str
    warnings: list[str]
    analysis: dict
    proposals: list
    invalid: list[str]
    corrected: bool
    target: Path
    learnt: list[str]


def move(path: Path, target: Path) -> None:
    """Rename without ever overwriting: FileExistsError if target exists."""
    if os.name == "nt":
        os.rename(path, target)
    else:
        os.link(path, target)
        path.unlink()


def claim(path: Path, target: Path) -> Path:
    """Move path to target, else to the first free "name 2", "name 3"…; return the name taken, never overwriting a file."""
    number = 1
    while True:
        candidate = target if number == 1 else target.with_stem(f"{target.stem} {number}")
        try:
            move(path, candidate)
            return candidate
        except FileExistsError:
            number += 1


def publish(document: pymupdf.Document, target: Path) -> Path:
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".tmp", delete=False) as file:
        temporary = Path(file.name)
    try:
        document.save(temporary)
        return claim(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def publish_in_place(document: pymupdf.Document, source: Path, target: Path, seen: list[int]) -> Path:
    """Update the original with the searchable version, then rename it; the original is replaced only once fully written, and only if unchanged since it was read."""
    with tempfile.NamedTemporaryFile(dir=source.parent, suffix=".tmp", delete=False) as file:
        temporary = Path(file.name)
    try:
        document.save(temporary)
        document.close()  # Windows refuses to replace an open file.
        if signature(source) != seen:
            raise ValueError("original modifié pendant le traitement")
        os.replace(temporary, source)
    finally:
        temporary.unlink(missing_ok=True)
    return claim(source, target)


def signature(path: Path) -> list[int]:
    stat = path.stat()
    return [stat.st_size, stat.st_mtime_ns]


def read_registry(output: Path) -> dict[str, list[int]]:
    path = output / REGISTRY
    if not path.exists():
        return {}
    try:
        registry = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"{REGISTRY} illisible : {error}") from None
    if not isinstance(registry, dict):
        raise ValueError(f"{REGISTRY} illisible : objet JSON attendu")
    return registry


def record(output: Path, name: str, seen: list[int]) -> None:
    registry = {**read_registry(output), name: seen}
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=output, suffix=".tmp", delete=False) as file:
        json.dump(registry, file, ensure_ascii=False, indent=1)
    os.replace(file.name, output / REGISTRY)


def load_prompts(path: Path) -> dict[str, str]:
    prompts = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    for block, variables in PROMPT_VARIABLES.items():
        value = prompts.get(block)
        missing = [variable for variable in variables if not isinstance(value, str) or variable not in value]
        if not isinstance(value, str) or not value.strip() or missing:
            raise ValueError(f"{path.name} : {block} doit être un texte non vide" + (f" contenant {', '.join(missing)}" if missing else ""))
    return prompts


def chunks(text: str, limit: int) -> list[str]:
    """Consecutive pieces of at most limit characters, cut after a space or newline unless a word is longer than limit."""
    pieces = []
    while len(text) > limit:
        cut = max(text.rfind(" ", 0, limit), text.rfind("\n", 0, limit)) + 1 or limit
        pieces.append(text[:cut])
        text = text[cut:]
    return pieces + [text]


def listing(entries: list[tuple[str, list[str]]]) -> str:
    known = "\n".join(
        f"- {name}" + (f" (synonymes : {', '.join(synonyms)})" if synonyms else "") for name, synonyms in entries
    )
    return known or "(aucun)"


def prompt(text: str, fields: list[str], prompts: dict[str, str]) -> str:
    # str.replace rather than str.format: a prompt may contain JSON braces.
    # The known keywords are never sent with the document: seeing them, Gemini copies them instead of reading the text.
    lines = [prompts["intro"].replace("{fields}", ", ".join(fields))]
    lines += [prompts[field] for field in FIELDS if field in fields]
    lines.append(prompts["document"].replace("{text}", text))
    return "\n".join(lines)


def parse(reply: str) -> dict:
    try:
        value = json.loads(reply)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def valid(field: str, value: Any, longest: float = MAX_KEYWORD) -> bool:
    return (isinstance(value, list) and 1 <= len(value) <= 5
            and all(isinstance(item, str) and 0 < len(clean(item)) <= longest for item in value))


def build_graph(
    output: Path,
    language: str,
    tessdata: str | None,
    gemini: Gemini,
    names: list[str],
    keywords: list[tuple[str, list[str]]],
    keywords_path: Path,
    prompts: dict[str, str],
    max_text: int,
    delay: float,
    pause=None,
):
    def check_name(state):
        source = state["source"]
        if dated_name(source.name):
            return {"skipped": "ignoré : préfixe de date"}, "ignoré : préfixe de date", logging.INFO
        # Taken before reading: an original still being copied differs once complete, so it is not mistaken for processed.
        seen = signature(source)
        if source.parent != output and read_registry(output).get(source.name) == seen:
            return {"skipped": "ignoré : déjà traité"}, "ignoré : déjà traité", logging.INFO
        return {"seen": seen}, "à traiter", logging.INFO

    def extract(state):
        document = pymupdf.open(state["source"])
        if not document.is_pdf or document.needs_pass:
            document.close()
            raise ValueError("PDF illisible ou protégé")
        try:
            native = sum(len(page.get_text()) for page in document)
        except Exception:
            document.close()
            raise
        return {"document": document}, f"{len(document)} page(s), {native} caractères natifs", logging.INFO

    def ocr(state):
        text, warnings = read_pdf(state["document"], language, tessdata)
        if not any(character.isalnum() for character in text):
            raise ValueError("; ".join([*warnings, "texte insuffisant"]))
        if warnings:
            return {"text": text, "warnings": warnings}, "; ".join(warnings), logging.WARNING
        return {"text": text, "warnings": []}, f"{len(text)} caractères", logging.INFO

    def analyse(state):
        # A blank chunk (pages end with newlines) has nothing to analyse: no call for it.
        pieces = [piece for piece in chunks(state["text"], max_text) if piece.strip()]
        proposals = []
        for number, piece in enumerate(pieces, 1):
            # One line per call: the node itself has a single start/end pair.
            label = f"{state['source'].name} | {state['run']} | Analyser | morceau {number}/{len(pieces)}"
            try:
                reply = parse(gemini.generate(prompt(piece, list(FIELDS), prompts)))
            except Exception as error:
                LOGGER.error("%s | erreur : %s", label, error)
                raise
            proposed = reply.get("keywords")
            if len(pieces) == 1 or valid("keywords", proposed):
                proposals.append(proposed)
                LOGGER.info("%s | réponse reçue", label)
            else:
                LOGGER.warning("%s | mots-clés invalides : écartés", label)
        if len(pieces) == 1:
            return {"analysis": reply}, "réponse reçue", logging.INFO
        # The analysis stays empty until Recomposer: with no valid piece, Valider asks again on the first piece.
        return {"analysis": {}, "proposals": proposals}, f"{len(pieces)} morceaux, {len(proposals)} valides", logging.INFO

    def recompose(state):
        proposals = state.get("proposals")
        if proposals is None:
            return {}, "un seul morceau", logging.INFO
        if not proposals:
            return {}, "aucun morceau valide : rien à recomposer", logging.WARNING
        # Call without the document: Gemini only picks among the keywords proposed for each piece.
        # shortcut: only the prompt restricts the answer to proposed keywords, so Gemini may return a term no chunk proposed; filter on membership, as in normalise, if that happens.
        request = prompts["recompose"].replace("{proposed}", json.dumps(proposals, ensure_ascii=False))
        analysis = parse(gemini.generate(request))
        kept = analysis.get("keywords")
        if not valid("keywords", kept):
            return {"analysis": analysis}, "réponse invalide", logging.WARNING
        return {"analysis": analysis}, "retenus : " + ", ".join(kept), logging.INFO

    def validate(state):
        invalid = [field for field in FIELDS if not valid(field, state["analysis"].get(field))]
        if not invalid:
            return {"invalid": []}, "valide", logging.INFO
        if state.get("corrected"):
            raise ValueError(f"réponse invalide après correction : {', '.join(invalid)}")
        return {"invalid": invalid}, f"relance : {', '.join(invalid)}", logging.WARNING

    def correct(state):
        invalid = state["invalid"]
        reply = parse(gemini.generate(prompt(chunks(state["text"], max_text)[0], invalid, prompts)))
        # Only the faulty fields are replaced: valid fields of the first answer are kept.
        analysis = {**state["analysis"], **{field: reply.get(field) for field in invalid}}
        return {"analysis": analysis, "corrected": True}, f"redemandé : {', '.join(invalid)}", logging.WARNING

    def normalise(state):
        proposed = state["analysis"]["keywords"]
        if not keywords:
            return {}, "liste vide : rien à ramener", logging.INFO
        # Second call without the document: Gemini only maps the proposals onto the known list.
        # shortcut: every known keyword is sent, so the prompt grows with the list; trim it if quota or cost suffers.
        request = prompts["normalize"].replace("{known}", listing(keywords))
        mapped = parse(gemini.generate(request.replace("{proposed}", json.dumps(proposed, ensure_ascii=False)))).get("keywords")
        # No length limit here: the user may keep longer keywords in the list.
        if not valid("keywords", mapped, math.inf) or len(mapped) != len(proposed):
            return {}, "réponse invalide : mots-clés proposés gardés", logging.WARNING
        known = {term.casefold() for name, synonyms in keywords for term in (name, *synonyms)}
        # Only a known keyword may replace a proposal, so this call cannot bring in a term of its own.
        chosen = [new if new.strip().casefold() in known else old for old, new in zip(proposed, mapped)]
        changes = [f"{old} → {new}" for old, new in zip(proposed, chosen) if old != new]
        return {"analysis": {**state["analysis"], "keywords": chosen}}, "ramenés : " + (", ".join(changes) or "aucun"), logging.INFO

    def name(state):
        document, text, analysis = state["document"], state["text"], state["analysis"]
        people = detect_names(text, names)
        terms, learnt = resolve_entries(analysis["keywords"], keywords)
        day = document_date(text, document.metadata.get("creationDate", ""), state["source"].stat())
        target = output / semantic_name(day, people, terms)
        result = target.name + (f" ; nouveaux mots-clés : {', '.join(learnt)}" if learnt else "")
        return {"target": target, "learnt": learnt}, result, logging.INFO

    def wait(state):
        (pause or time.sleep)(delay)
        if not state["source"].exists():
            raise ValueError("original disparu")
        return {}, f"{delay:g} s écoulées avant {state['target'].name}", logging.INFO

    def publish_node(state):
        source, target = state["source"], state["target"]
        if source.parent == output:
            # The date prefix keeps the renamed original from being processed again: no registry needed.
            published = publish_in_place(state["document"], source, target, state["seen"])
            result = "original mis à jour puis renommé"
        else:
            published = publish(state["document"], target)
            result = "publié"
        # The output exists: failing from here on would only bring a retry and a suffixed duplicate.
        level = logging.INFO
        if source.parent != output:
            try:
                record(output, source.name, state["seen"])
            except (OSError, ValueError) as error:
                result, level = f"{result} ; registre non mis à jour : {error}", logging.WARNING
        try:
            learn_entries(state["learnt"], keywords, keywords_path, "keyword")
        except OSError as error:
            result, level = f"{result} ; mots-clés non enregistrés : {error}", logging.WARNING
        return {"target": published}, result, level

    def close(state):
        if state.get("document") is not None and not state["document"].is_closed:
            state["document"].close()
        if state.get("skipped"):
            return {}, state["skipped"], logging.INFO
        if state.get("error"):
            return {}, f"échec : {state['error']}", logging.ERROR
        if state.get("warnings"):
            return {}, f"publié avec OCR incomplet : {state['target'].name}", logging.WARNING
        return {}, f"publié : {state['target'].name}", logging.INFO

    def step(node, action):
        def run(state):
            pdf, run_id = state["source"].name, state["run"]
            detail = f" | {delay:g} s avant {state['target'].name}" if node == "Temporiser" else ""
            LOGGER.info("%s | %s | %s | début%s", pdf, run_id, node, detail)
            start = time.monotonic()
            try:
                update, result, level = action(state)
            except Exception as error:
                update, result, level = {"error": str(error) or type(error).__name__}, f"erreur : {error}", logging.ERROR
            LOGGER.log(level, "%s | %s | %s | fin | %.3f s | %s", pdf, run_id, node, time.monotonic() - start, result)
            return update
        return run

    def then(following):
        return lambda state: "Clore" if state.get("error") or state.get("skipped") else following

    def after_validation(state):
        if state.get("error"):
            return "Clore"
        return "Corriger" if state["invalid"] else "Normaliser"

    nodes = [
        ("Vérifier le nom", check_name), ("Extraire", extract), ("OCR", ocr), ("Analyser", analyse),
        ("Recomposer", recompose), ("Valider", validate), ("Corriger", correct), ("Normaliser", normalise), ("Nommer", name), ("Temporiser", wait),
        ("Publier", publish_node), ("Clore", close),
    ]
    graph = StateGraph(State)
    for node, action in nodes:
        graph.add_node(node, step(node, action))
    graph.add_edge(START, "Vérifier le nom")
    for node, following in [
        ("Vérifier le nom", "Extraire"), ("Extraire", "OCR"), ("OCR", "Analyser"), ("Analyser", "Recomposer"),
        ("Recomposer", "Valider"),
        ("Corriger", "Valider"), ("Normaliser", "Nommer"), ("Nommer", "Temporiser"), ("Temporiser", "Publier"),
        ("Publier", "Clore"),
    ]:
        graph.add_conditional_edges(node, then(following), [following, "Clore"])
    graph.add_conditional_edges("Valider", after_validation, ["Corriger", "Normaliser", "Clore"])
    graph.add_edge("Clore", END)
    return graph.compile()
