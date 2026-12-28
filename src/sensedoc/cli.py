import argparse
import logging
import math
import os
from pathlib import Path
import time
import tomllib
from types import SimpleNamespace
import uuid

from .gemini import Gemini
from .graph import build_graph, load_prompts
from .naming import load_keywords, load_names


LOGGER = logging.getLogger("sensedoc")


def seconds(config: dict, key: str, default, strict: bool = False) -> float | None:
    """A finite number of seconds, positive or zero (strictly positive if strict); default when the key is absent."""
    value = config.get(key, default)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not (0 < value if strict else 0 <= value) or not value < math.inf:
        raise ValueError(f"{key} doit être un nombre {'strictement positif' if strict else 'positif ou nul'}")
    return float(value)


def load_settings(config_path: Path) -> SimpleNamespace:
    """Read and check the configuration; raise OSError, ValueError, KeyError or TypeError if it is unusable."""
    # utf-8-sig: Windows PowerShell 5.1 writes a BOM.
    config = tomllib.loads(config_path.read_text(encoding="utf-8-sig"))
    # The environment variable wins over the local, git-ignored config file.
    key = os.environ.get("GEMINI_API_KEY", "").strip() or str(config.get("gemini_api_key", "")).strip()
    if not key:
        raise ValueError("clé Gemini absente : définir GEMINI_API_KEY ou gemini_api_key dans la configuration")
    base_url = os.environ.get("GEMINI_BASE_URL", "").strip() or config.get("gemini_base_url", "")
    source = (config_path.parent / config["input_dir"]).resolve()
    output = (config_path.parent / config["output_dir"]).resolve()
    language = config.get("ocr_languages", "eng")
    tessdata = config.get("tessdata_dir")
    if not isinstance(language, str) or not language.strip():
        raise ValueError("ocr_languages doit contenir au moins une langue")
    if tessdata is not None:
        tessdata = str((config_path.parent / tessdata).resolve())
    names = load_names((config_path.parent / config["names_file"]).resolve())
    keywords_path = (config_path.parent / config["keywords_file"]).resolve()
    keywords = load_keywords(keywords_path)
    prompts = load_prompts((config_path.parent / config["prompts_file"]).resolve())
    model = config["gemini_model"]
    max_text = config["gemini_max_text_chars"]
    if not isinstance(model, str) or not model.strip() or not isinstance(base_url, str) or not base_url.strip():
        raise ValueError("gemini_model et gemini_base_url (ou GEMINI_BASE_URL) doivent être des textes non vides")
    interval = seconds(config, "gemini_min_call_interval_seconds", 0)
    delay = seconds(config, "publish_delay_seconds", 0)
    if isinstance(max_text, bool) or not isinstance(max_text, int) or max_text <= 0:
        raise ValueError("gemini_max_text_chars doit être un entier strictement positif")
    # Service keys, checked by the console too so a configuration is valid or not for both.
    arrival = seconds(config, "arrival_delay_seconds", 0)
    scan = seconds(config, "scan_interval_seconds", 5, strict=True)
    retry = seconds(config, "retry_interval_seconds", None, strict=True)
    if not source.is_dir():
        raise ValueError("Le dossier d’entrée doit exister")
    output.mkdir(parents=True, exist_ok=True)
    return SimpleNamespace(
        key=key, base_url=base_url, model=model.strip(), source=source, output=output, language=language,
        tessdata=tessdata, names=names, keywords=keywords, keywords_path=keywords_path, prompts=prompts,
        interval=interval, delay=delay, max_text=max_text, arrival=arrival, scan=scan, retry=retry,
    )


def build(settings: SimpleNamespace, pause=None) -> tuple[Gemini, object]:
    gemini = Gemini(settings.base_url, settings.model, settings.key, settings.interval)
    graph = build_graph(
        settings.output, settings.language, settings.tessdata, gemini, settings.names, settings.keywords,
        settings.keywords_path, settings.prompts, settings.max_text, settings.delay, pause,
    )
    return gemini, graph


def pdfs(folder: Path) -> list[Path]:
    """PDF files at the root of the folder, sorted; links and subfolders are left out."""
    return sorted(path for path in folder.iterdir() if not path.is_symlink() and path.is_file() and path.suffix.casefold() == ".pdf")


def open_log(output: Path) -> logging.FileHandler:
    handler = logging.FileHandler(output / "sensedoc.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    LOGGER.setLevel(logging.INFO)
    LOGGER.addHandler(handler)
    return handler


def process(graph, path: Path) -> dict:
    try:
        return graph.invoke({"source": path, "run": uuid.uuid4().hex[:8]})
    except Exception as error:
        # Node errors are handled in the graph; this keeps the batch going on an orchestration failure.
        LOGGER.error("%s | échec | %s", path.name, error)
        return {"error": str(error)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Nommer et rendre recherchables les PDF d’un dossier.")
    parser.add_argument("--config", type=Path, required=True, help="Fichier de configuration TOML")
    args = parser.parse_args(argv)
    try:
        settings = load_settings(args.config.resolve())
        files = pdfs(settings.source)
        handler = open_log(settings.output)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"sensedoc : {error}\n")

    gemini, graph = build(settings)
    output = settings.output
    errors = 0
    start = time.monotonic()
    try:
        for path in files:
            errors += bool(process(graph, path).get("error"))
        summary = (
            f"Échecs : {errors}. Appels Gemini : {gemini.calls}. Refus de quota : {gemini.quota_refusals}. "
            f"Durée : {time.monotonic() - start:.1f} s."
        )
        LOGGER.info("bilan | %s", summary)
    finally:
        LOGGER.removeHandler(handler)
        handler.close()
    print(f"Traitement terminé. {summary} Journal : {output / 'sensedoc.log'}")
    return int(errors > 0)


if __name__ == "__main__":
    raise SystemExit(main())
