"""Service core, independent of Windows: scan the input root, wait for each PDF's arrival delay, process one PDF at a time, retry failures."""

from datetime import datetime
import math
from pathlib import Path
import threading
import time
import tomllib

from .cli import LOGGER, build, load_settings, open_log, pdfs, process
from .graph import signature
from .naming import dated_name


class Stopped(Exception):
    """Raised in Temporiser when a stop is requested, so the PDF is closed without output."""


class Service:
    def __init__(self, settings, stop: threading.Event | None = None, pause=None):
        self.settings = settings
        self.stop = stop or threading.Event()
        self.pause = pause or self.stop.wait

        def interruptible(seconds):
            if seconds:
                self.pause(seconds)
            if self.stop.is_set():
                raise Stopped("arrêt demandé")

        # One Gemini client for every PDF and retry, so the minimum interval between calls holds across them.
        self.gemini, self.graph = build(settings, interruptible)
        self.pending = {}  # name -> [due time, attempt number]
        self.done = {}  # name -> signature of the version processed, so it is not taken again while unchanged

    def tick(self, now: float, clock=None) -> None:
        """Note newly detected PDFs, then process those due, one at a time, in name order; clock dates failures."""
        present = {path.name: path for path in pdfs(self.settings.source) if not dated_name(path.name)}
        # A PDF removed or renamed with a date prefix is dropped, with any retry.
        self.pending = {name: entry for name, entry in self.pending.items() if name in present}
        self.done = {name: seen for name, seen in self.done.items() if name in present}
        for name, path in present.items():
            if name not in self.pending and self.done.get(name) != signature(path):
                due = now + self.settings.arrival
                self.pending[name] = [due, 1]
                LOGGER.info("%s | détecté | traitement prévu à %s", name, datetime.fromtimestamp(due).strftime("%H:%M:%S"))
        for name in sorted(self.pending):
            due, attempt = self.pending[name]
            if self.stop.is_set():
                return
            if due > now:
                continue
            path = present[name]
            seen = signature(path)
            if attempt > 1:
                LOGGER.info("%s | tentative %d", name, attempt)
            if process(self.graph, path).get("error"):
                # Without retry_interval_seconds, a failed PDF waits for the next start of the service.
                retry = self.settings.retry
                # The interval counts from the failure, not from the start of this scan.
                self.pending[name] = [(clock() if clock else now) + retry if retry else math.inf, attempt + 1]
            else:
                del self.pending[name]
                self.done[name] = seen

    def run(self, clock=time.time) -> None:
        LOGGER.info("service | démarrage | entrée %s | sortie %s", self.settings.source, self.settings.output)
        while not self.stop.is_set():
            try:
                self.tick(clock(), clock)
            except OSError as error:
                # An input directory briefly unreachable, or a PDF removed while listed: the next scan tries again.
                LOGGER.error("service | scrutation impossible : %s", error)
            self.pause(self.settings.scan)
        LOGGER.info("service | arrêt")


def refuse(config_path: Path, error: Exception) -> None:
    """Log a refusal to start in sensedoc.log of the output directory if known, else next to the configuration file."""
    folder = config_path.parent
    try:
        output = (config_path.parent / tomllib.loads(config_path.read_text(encoding="utf-8-sig"))["output_dir"]).resolve()
        output.mkdir(parents=True, exist_ok=True)
        folder = output
    except (OSError, ValueError, KeyError, TypeError):
        pass
    try:
        handler = open_log(folder)
    except OSError:
        return  # an unwritable folder must not hide the configuration error, which serve re-raises
    try:
        LOGGER.error("service | refus de démarrer : %s", error)
    finally:
        LOGGER.removeHandler(handler)
        handler.close()


def serve(config_path: Path, stop: threading.Event, pause=None, clock=time.time) -> None:
    """Run the service until stop is set; log and re-raise a configuration error, before any PDF is processed."""
    try:
        settings = load_settings(config_path)
    except (OSError, ValueError, KeyError, TypeError) as error:
        refuse(config_path, error)
        raise
    handler = open_log(settings.output)
    try:
        Service(settings, stop, pause).run(clock)
    except Exception as error:
        LOGGER.exception("service | arrêt sur erreur : %s", error)
        raise
    finally:
        LOGGER.removeHandler(handler)
        handler.close()
