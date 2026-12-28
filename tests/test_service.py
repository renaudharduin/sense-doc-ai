import contextlib
import io
import os
from pathlib import Path
import re
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch
import urllib.error

import pymupdf

from sensedoc.cli import LOGGER, load_settings, main, open_log
from sensedoc.graph import REGISTRY
from sensedoc.service import Service, serve
import test_cli
from test_cli import ATTEMPTS, KEY, KEYWORDS, NAMES, PROMPTS, FakeGemini


class ServiceTest(unittest.TestCase):
    make_pdf = test_cli.BatchTest.make_pdf

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "input"
        self.source.mkdir()
        self.output = self.root / "output"
        self.config = self.root / "config.toml"
        (self.root / "names.toml").write_text(NAMES, encoding="utf-8")
        (self.root / "keywords.toml").write_text(KEYWORDS, encoding="utf-8")
        self.gemini = FakeGemini()
        self.waits = []
        self.on_wait = None
        self.handler = None
        self.addCleanup(self.stop_log)
        for patcher in (
            patch.dict("os.environ", {"GEMINI_API_KEY": KEY, "GEMINI_BASE_URL": ""}),
            patch("sensedoc.gemini.urllib.request.urlopen", self.gemini),
            # Gemini interval is 0: its clock never waits.
            patch("sensedoc.gemini.time", Mock(wraps=time, sleep=lambda seconds: None)),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def write_config(self, output_dir="output", **keys):
        self.output = self.root / output_dir
        lines = [
            'input_dir = "input"', f'output_dir = "{output_dir}"', 'ocr_languages = "eng"', 'names_file = "names.toml"',
            'keywords_file = "keywords.toml"', f'prompts_file = "{PROMPTS}"', 'gemini_model = "test-model"',
            'gemini_base_url = "https://gemini.invalid/v1beta"', "gemini_max_text_chars = 200000",
        ]
        lines += [f"{key} = {value}" for key, value in keys.items()]
        self.config.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def pause(self, seconds):
        """Controlled Temporiser wait: records what exists at that moment, without waiting."""
        self.waits.append({"seconds": seconds, "outputs": self.outputs(), "log": self.log()})
        if self.on_wait:
            self.on_wait()

    def start(self, output_dir="output", **keys):
        """A service as after a (re)start: fresh memory, configuration read again."""
        self.write_config(output_dir, **keys)
        settings = load_settings(self.config)
        self.stop_log()
        self.handler = open_log(settings.output)
        return Service(settings, threading.Event(), self.pause)

    def stop_log(self):
        if self.handler:
            LOGGER.removeHandler(self.handler)
            self.handler.close()
            self.handler = None

    def outputs(self):
        return {file.name for file in self.output.glob("*.pdf")}

    def log(self):
        path = self.output / "sensedoc.log"
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def test_arrival_delay_counts_from_detection(self):
        self.make_pdf("rapport.pdf")
        for delay in (5, 10):
            with self.subTest(delay=delay):
                service = self.start(arrival_delay_seconds=delay)
                service.tick(1000)
                expected = time.strftime("%H:%M:%S", time.localtime(1000 + delay))
                self.assertRegex(self.log(), rf"INFO rapport\.pdf \| détecté \| traitement prévu à {expected}\n")
                service.tick(1000 + delay - 0.5)
                self.assertEqual(self.outputs(), set())
                self.assertNotIn("Vérifier le nom", self.log())
                service.tick(1000 + delay)
                self.assertEqual(self.outputs(), {"2026 03 15 rapport test.pdf"})
                (self.output / "2026 03 15 rapport test.pdf").unlink()
                (self.output / REGISTRY).unlink()
                self.stop_log()
                (self.output / "sensedoc.log").unlink()

    def test_missing_arrival_delay_processes_at_detection(self):
        self.make_pdf("rapport.pdf")
        self.start().tick(1000)
        self.assertEqual(self.outputs(), {"2026 03 15 rapport test.pdf"})

    def test_scan_interval_and_default(self):
        for keys, interval in (({"scan_interval_seconds": 2}, 2), ({}, 5)):
            with self.subTest(interval=interval):
                for file in self.source.iterdir():
                    file.unlink()
                service = self.start(**keys)
                now, scans = [0.0], []

                def wait(seconds):
                    scans.append(seconds)
                    now[0] += seconds
                    if len(scans) == 1:
                        self.make_pdf(f"depot{interval}.pdf")  # dropped right after the first scan
                    else:
                        service.stop.set()

                service.pause = wait
                service.run(clock=lambda: now[0])
                self.assertEqual(scans, [interval, interval])
                self.assertIn(f"2026 03 15 depot{interval} rapport test.pdf", self.outputs())

    def test_invalid_configuration_refuses_to_start(self):
        self.make_pdf("rapport.pdf")
        cases = [
            ({"arrival_delay_seconds": -1}, "arrival_delay_seconds"), ({"arrival_delay_seconds": '"cinq"'}, "arrival_delay_seconds"),
            ({"scan_interval_seconds": 0}, "scan_interval_seconds"), ({"scan_interval_seconds": '"vite"'}, "scan_interval_seconds"),
            ({"retry_interval_seconds": '"x"'}, "retry_interval_seconds"), ({"retry_interval_seconds": "inf"}, "retry_interval_seconds"),
        ]
        for keys, reason in cases:
            with self.subTest(keys=keys):
                self.write_config(**keys)
                with self.assertRaises(ValueError):
                    serve(self.config, threading.Event(), self.pause)
                self.assertRegex(self.log().splitlines()[-1], rf"^\S+ \S+ ERROR service \| refus de démarrer : {reason}")
                # The console refuses the same configuration.
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
                    main(["--config", str(self.config)])
                self.assertEqual(stop.exception.code, 2)
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            self.write_config()
            with self.assertRaises(ValueError):
                serve(self.config, threading.Event(), self.pause)
        self.assertIn("service | refus de démarrer : clé Gemini absente", self.log())
        # Without a known output directory, the refusal is logged next to the configuration file.
        self.config.write_text('input_dir = "input"\n', encoding="utf-8")
        with self.assertRaises(KeyError):
            serve(self.config, threading.Event(), self.pause)
        self.assertIn("service | refus de démarrer", (self.root / "sensedoc.log").read_text(encoding="utf-8"))
        self.assertEqual(self.gemini.prompts, [])
        self.assertEqual(self.outputs(), set())

    def test_present_pdfs_are_processed_and_dated_and_nested_ignored(self):
        self.make_pdf("a.pdf")
        self.make_pdf("b.pdf")
        dated = self.make_pdf("2026 03 15 deja.pdf")
        (self.source / "sub").mkdir()
        self.make_pdf("sub/nested.pdf")
        service = self.start()
        service.tick(1000)
        service.tick(2000)
        self.assertEqual(self.outputs(), {"2026 03 15 a rapport test.pdf", "2026 03 15 b rapport test.pdf"})
        self.assertEqual(len(self.gemini.prompts), 4)
        self.assertNotIn(dated.name, self.log())
        self.assertNotIn("nested", self.log())

    def test_one_pdf_at_a_time(self):
        self.make_pdf("a.pdf")
        self.make_pdf("b.pdf")
        self.start(publish_delay_seconds=5).tick(1000)
        first, second = self.waits
        self.assertEqual(first["outputs"], set())
        self.assertNotRegex(first["log"], r"b\.pdf \| \w+ \| Vérifier le nom")
        self.assertEqual(second["outputs"], {"2026 03 15 a rapport test.pdf"})
        self.assertEqual([wait["seconds"] for wait in self.waits], [5, 5])

    def test_stop_during_wait_publishes_nothing_then_restart_publishes(self):
        source = self.make_pdf("rapport.pdf")
        original = source.read_bytes()
        service = self.start(publish_delay_seconds=5)
        self.on_wait = service.stop.set
        service.tick(1000)
        self.assertEqual(self.outputs(), set())
        self.assertEqual(source.read_bytes(), original)
        self.assertRegex(self.log(), r"ERROR rapport\.pdf \| \w+ \| Temporiser \| fin .*arrêt demandé")
        self.on_wait = None
        self.start(publish_delay_seconds=5).tick(2000)
        self.assertEqual(self.outputs(), {"2026 03 15 rapport test.pdf"})

    def test_same_directory_renames_once(self):
        self.make_pdf("mixed.pdf", scan=True)
        service = self.start(output_dir="input")
        service.tick(1000)
        target = self.source / "2026 03 15 mixed rapport test.pdf"
        self.assertEqual(self.outputs(), {target.name})
        with pymupdf.open(target) as result:
            self.assertTrue(result[0].search_for("VISIBLE SCANNED TEXT"))
        calls = len(self.gemini.prompts)
        service.tick(2000)
        self.start(output_dir="input").tick(3000)
        self.assertEqual(len(self.gemini.prompts), calls)
        self.assertEqual(self.outputs(), {target.name})

    def test_already_processed_original_is_ignored_after_restart(self):
        self.make_pdf("rapport.pdf")
        service = self.start()
        service.tick(1000)
        service.tick(2000)  # unchanged: not taken again while the service runs
        self.assertEqual(len(self.gemini.prompts), 2)
        self.start().tick(3000)
        self.assertEqual(len(self.gemini.prompts), 2)
        self.assertEqual(self.outputs(), {"2026 03 15 rapport test.pdf"})
        self.assertRegex(self.log(), r"INFO rapport\.pdf \| \w+ \| Clore \| fin \| .* \| ignoré : déjà traité\n")

    def test_modified_original_is_processed_again_with_suffix(self):
        source = self.make_pdf("rapport.pdf")
        service = self.start()
        service.tick(1000)
        self.make_pdf("rapport.pdf", text="Date du rapport : 15 mars 2026. Fichier rapport, version deux")
        stat = source.stat()
        os.utime(source, ns=(stat.st_atime_ns, stat.st_mtime_ns + 10**9))
        service.tick(2000)
        self.assertEqual(self.outputs(), {"2026 03 15 rapport test.pdf", "2026 03 15 rapport test 2.pdf"})

    def test_failed_pdf_is_retried_at_interval(self):
        self.make_pdf("a.pdf")
        self.make_pdf("b.pdf")
        self.gemini.replies = [urllib.error.URLError("réseau coupé")] * ATTEMPTS
        service = self.start(retry_interval_seconds=60)
        service.tick(1000)
        self.assertEqual(self.outputs(), {"2026 03 15 b rapport test.pdf"})
        service.tick(1059)
        self.assertNotIn("| tentative", self.log())
        service.tick(1060)
        self.assertRegex(self.log(), r"INFO a\.pdf \| tentative 2\n")
        self.assertEqual(self.outputs(), {"2026 03 15 a rapport test.pdf", "2026 03 15 b rapport test.pdf"})

    def test_retry_interval_counts_from_the_failure(self):
        self.make_pdf("a.pdf")
        self.make_pdf("b.pdf")
        self.gemini.replies = [test_cli.default_reply] * 2 + [urllib.error.URLError("coupé")] * ATTEMPTS
        now = [1000.0]
        self.on_wait = lambda: now.__setitem__(0, now[0] + 100)  # a.pdf's publish delay takes 100 s
        service = self.start(retry_interval_seconds=60, publish_delay_seconds=100)
        service.tick(1000, lambda: now[0])
        self.on_wait = None
        self.assertRegex(self.log(), r"ERROR b\.pdf \| \w+ \| Clore")
        service.tick(1159, lambda: now[0])
        self.assertNotIn("| tentative", self.log())
        service.tick(1160, lambda: now[0])
        self.assertRegex(self.log(), r"INFO b\.pdf \| tentative 2\n")

    def test_without_retry_interval_failed_pdf_waits_for_restart(self):
        self.make_pdf("a.pdf")
        self.gemini.replies = [urllib.error.URLError("réseau coupé")] * ATTEMPTS
        service = self.start()
        service.tick(1000)
        service.tick(10**9)
        self.assertEqual(self.outputs(), set())
        self.assertEqual(len(self.gemini.prompts), ATTEMPTS)
        self.start().tick(10**9 + 1)
        self.assertEqual(self.outputs(), {"2026 03 15 a rapport test.pdf"})

    def test_unreadable_pdf_fails_then_is_published(self):
        (self.source / "copie.pdf").write_bytes(b"%PDF-1.7 copie en cours")
        service = self.start(retry_interval_seconds=60)
        service.tick(1000)
        self.assertRegex(self.log(), r"ERROR copie\.pdf \| \w+ \| Clore \| fin \| .* \| échec")
        self.make_pdf("copie.pdf")
        service.tick(1060)
        self.assertEqual(self.outputs(), {"2026 03 15 copie rapport test.pdf"})

    def test_removed_or_dated_pdf_is_no_longer_retried(self):
        a, b = self.make_pdf("a.pdf"), self.make_pdf("b.pdf")
        self.gemini.replies = [urllib.error.URLError("coupé")] * 2 * ATTEMPTS
        service = self.start(retry_interval_seconds=60)
        service.tick(1000)
        a.unlink()
        b.rename(self.source / "2026 01 01 b.pdf")
        service.tick(1060)
        self.assertEqual(service.pending, {})
        self.assertNotIn("| tentative", self.log())
        self.assertEqual(len(self.gemini.prompts), 2 * ATTEMPTS)

    def test_log_traces_service_cycle(self):
        self.make_pdf("a.pdf")
        self.make_pdf("b.pdf")
        self.gemini.replies = [urllib.error.URLError("coupé")] * ATTEMPTS
        self.write_config(retry_interval_seconds=60, scan_interval_seconds=60)
        stop, now, scans = threading.Event(), [1000.0], []

        def wait(seconds):
            scans.append(seconds)
            now[0] += seconds
            if len(scans) == 2:
                stop.set()

        serve(self.config, stop, wait, clock=lambda: now[0])
        log = self.log()
        stamp = r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d{3}"
        for line in (r"INFO service \| démarrage", r"INFO a\.pdf \| détecté \| traitement prévu à", r"ERROR a\.pdf \| \w+ \| Clore \| fin .* \| échec",
                     r"INFO a\.pdf \| tentative 2", r"INFO b\.pdf \| \w+ \| Clore \| fin .* \| publié", r"INFO service \| arrêt"):
            self.assertRegex(log, rf"(?m)^{stamp} {line}")
        self.assertEqual(self.outputs(), {"2026 03 15 a rapport test.pdf", "2026 03 15 b rapport test.pdf"})

    def test_console_and_service_publish_the_same(self):
        self.make_pdf("native.pdf")
        self.make_pdf("mixed.pdf", scan=True)
        self.write_config(output_dir="console")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--config", str(self.config)]), 0)
        self.start(output_dir="service").tick(1000)

        def published(folder):
            texts = {}
            for file in (self.root / folder).glob("*.pdf"):
                with pymupdf.open(file) as document:
                    texts[file.name] = "".join(page.get_text() for page in document)
            return texts

        self.assertEqual(published("service"), published("console"))
        self.assertEqual(len(published("console")), 2)


if __name__ == "__main__":
    unittest.main()
