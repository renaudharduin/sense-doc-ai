# Les prénoms des jeux de test sont fictifs.
import contextlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
import urllib.error

import pymupdf

from sensedoc.cli import main
import sensedoc.gemini
from sensedoc.graph import REGISTRY, chunks
from sensedoc.pdf import find_tessdata


KEY = "test-key-not-real"
ATTEMPTS = 1 + len(sensedoc.gemini.RETRY_DELAYS)
PROMPTS = (Path(__file__).parents[1] / "prompts.example.toml").as_posix()
KEYWORDS = '# Mots-clés de référence\n[[keyword]]\nname = "inflation"\nsynonyms = ["hausse des prix"]\n'
NAMES = '# Prénoms de référence\n[[name]]\nname = "Paul"\n\n[[name]]\nname = "John"\n'


def default_reply(prompt):
    """Keywords echo the file marker written in the native text, so every PDF gets its own name."""
    proposed = re.search(r'\["[^\]]*\]', prompt)
    if proposed:  # recomposition or normalisation request: keep the (first) proposals unchanged
        return {"keywords": json.loads(proposed[0])}
    marker = re.search(r"Fichier (\w+)", prompt)
    return {"keywords": [marker[1] if marker else "scan", "rapport", "test"]}


class Raw(str):
    """Model text sent as is, without JSON encoding."""


class FakeGemini:
    """Replaces urlopen: records each request and answers with controlled replies, without network."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.prompts = []
        self.starts = []
        self.keys = []
        self.urls = []

    def __call__(self, request, timeout):
        self.starts.append(sensedoc.gemini.time.monotonic())  # the client's clock, controlled in BatchTest
        self.keys.append(request.get_header("X-goog-api-key"))
        self.urls.append(request.full_url)
        self.prompts.append(json.loads(request.data)["contents"][0]["parts"][0]["text"])
        reply = self.replies.pop(0) if self.replies else default_reply
        if isinstance(reply, Exception):
            raise reply
        if callable(reply):
            reply = reply(self.prompts[-1])
        text = reply if isinstance(reply, Raw) else json.dumps(reply)
        body = {"candidates": [{"content": {"parts": [{"text": text}]}}]}
        return io.BytesIO(json.dumps(body).encode())


class TessdataTest(unittest.TestCase):
    def test_windows_default_without_shell(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / "Tesseract-OCR" / "tessdata"
            folder.mkdir(parents=True)
            with patch("sensedoc.pdf.os") as platform, patch(
                "sensedoc.pdf.shutil.which", return_value=None
            ):
                platform.name = "nt"
                platform.environ = {"ProgramFiles": root}
                self.assertEqual(find_tessdata(None), str(folder))
                self.assertEqual(find_tessdata("configured"), "configured")
                platform.environ["TESSDATA_PREFIX"] = "environment"
                self.assertEqual(find_tessdata(None), "environment")


class BatchTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "input"
        self.source.mkdir()
        self.output = self.root / "output"
        self.config = self.root / "config.toml"
        self.names = self.root / "names.toml"
        self.names.write_text(NAMES, encoding="utf-8")
        self.keywords = self.root / "keywords.toml"
        self.keywords.write_text(KEYWORDS, encoding="utf-8")
        environment = patch.dict("os.environ", {"GEMINI_API_KEY": KEY, "GEMINI_BASE_URL": ""})
        environment.start()
        self.addCleanup(environment.stop)
        self.gemini = FakeGemini()
        self.console = ""
        self.waits = []
        self.on_wait = None
        self.now = 0.0

    def advance(self, seconds):
        """Controlled clock of the Gemini client: the interval elapses without waiting."""
        self.now += seconds

    def sleep(self, seconds):
        """Controlled clock of the Temporiser node: records each wait and what exists at that moment, without waiting."""
        if seconds > 0:
            self.waits.append({
                "seconds": seconds, "outputs": self.outputs(), "log": self.log(),
                "sources": {file.name for file in self.source.glob("*.pdf")}, "calls": len(self.gemini.prompts),
            })
            if self.on_wait:
                self.on_wait()

    def run_batch(self, language="eng", interval=0, names_key="names_file", keywords_key="keywords_file", extra="", base_url="https://gemini.invalid/v1beta", prompts=PROMPTS, max_text=200000, output_dir="output", delay=None):
        self.output = self.root / output_dir
        self.config.write_text(
            f'{extra}input_dir = "input"\noutput_dir = "{output_dir}"\nocr_languages = "{language}"\n'
            f'{names_key} = "names.toml"\n{keywords_key} = "keywords.toml"\nprompts_file = "{prompts}"\n'
            f'gemini_model = "test-model"\ngemini_base_url = "{base_url}"\n'
            f"gemini_min_call_interval_seconds = {interval}\n"
            + (f"gemini_max_text_chars = {max_text}\n" if max_text is not None else "")
            + (f"publish_delay_seconds = {delay}\n" if delay is not None else ""),
            encoding="utf-8",
        )
        console = io.StringIO()
        clock = Mock(wraps=time, sleep=self.sleep)
        gemini_clock = Mock(wraps=time, sleep=self.advance, monotonic=lambda: self.now)
        with patch("sensedoc.gemini.urllib.request.urlopen", self.gemini), patch("sensedoc.graph.time", clock), \
                patch("sensedoc.gemini.time", gemini_clock), contextlib.redirect_stdout(console):
            code = main(["--config", str(self.config)])
        self.console = console.getvalue()
        return code

    def make_pdf(self, filename, native=True, scan=False, text=None):
        target = self.source / filename
        with pymupdf.open() as document:
            page = document.new_page()
            if native:
                marker = re.sub(r"[\W_]", "", Path(filename).stem)
                page.insert_text((50, 80), text or f"Date du rapport : 15 mars 2026. TEXTE NATIF Fichier {marker}")
            if scan:
                with pymupdf.open() as image:
                    sheet = image.new_page(width=470, height=160)
                    sheet.insert_text((25, 80), "VISIBLE SCANNED TEXT", fontsize=30)
                    page.insert_image(
                        pymupdf.Rect(50, 130, 520, 290),
                        pixmap=sheet.get_pixmap(dpi=240),
                    )
            document.set_metadata({"creationDate": "D:20260320000000"})
            document.save(target)
        return target

    def outputs(self):
        return {file.name for file in self.output.glob("*.pdf")}

    def log(self):
        return (self.output / "sensedoc.log").read_text(encoding="utf-8")

    def test_native_scan_and_mixed(self):
        samples = [
            self.make_pdf("native.pdf"),
            self.make_pdf("scan.pdf", native=False, scan=True),
            self.make_pdf("mixed.pdf", scan=True),
            self.make_pdf("2026 03 15 ignored.pdf"),
            self.make_pdf("2026-03-14_old.pdf"),
        ]
        (self.source / "nested").mkdir()
        samples.append(self.make_pdf("nested/skipped.pdf"))
        original = {file: file.read_bytes() for file in samples}
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(
            self.outputs(),
            {
                "2026 03 15 native rapport test.pdf",
                "2026 03 20 scan rapport test.pdf",
                "2026 03 15 mixed rapport test.pdf",
                "2026 03 15 20260314old rapport test.pdf",
            },
        )
        self.assertEqual(len(self.gemini.prompts), 8)
        for name in ("2026 03 20 scan rapport test.pdf", "2026 03 15 mixed rapport test.pdf"):
            with pymupdf.open(self.output / name) as result:
                self.assertTrue(result[0].search_for("VISIBLE SCANNED TEXT"))
                self.assertEqual(len(result[0].get_image_info()), 1)
                if "mixed" in name:
                    self.assertEqual(result[0].get_text().count("TEXTE NATIF"), 1)
        self.assertEqual({file: file.read_bytes() for file in samples}, original)
        retained = {file: file.read_bytes() for file in self.output.glob("*.pdf")}
        # A second run ignores the published originals: no Gemini call, no duplicate.
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(len(self.gemini.prompts), 8)
        self.assertEqual({file: file.read_bytes() for file in self.output.glob("*.pdf")}, retained)
        self.assertRegex(self.log(), r"INFO native\.pdf \| \w+ \| Clore \| fin \| .* \| ignoré : déjà traité\n")

    def test_taken_name_gets_first_free_suffix(self):
        self.make_pdf("rapport.pdf")
        self.output.mkdir()
        taken = [self.output / "2026 03 15 rapport test.pdf", self.output / "2026 03 15 rapport test 2.pdf"]
        for file in taken:
            file.write_bytes(b"existant " + file.name.encode())
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual([file.read_bytes() for file in taken], [b"existant " + file.name.encode() for file in taken])
        self.assertRegex(self.log(), r"Clore \| fin \| .* \| publié : 2026 03 15 rapport test 3\.pdf\n")
        with pymupdf.open(self.output / "2026 03 15 rapport test 3.pdf") as result:
            self.assertIn("Fichier rapport", result[0].get_text())

    def test_modified_original_is_processed_again_with_suffix(self):
        source = self.make_pdf("rapport.pdf")
        self.assertEqual(self.run_batch(), 0)
        self.make_pdf("rapport.pdf", text="Date du rapport : 15 mars 2026. Fichier rapport, version deux")
        os.utime(source, ns=(source.stat().st_atime_ns, source.stat().st_mtime_ns + 10**9))
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(self.outputs(), {"2026 03 15 rapport test.pdf", "2026 03 15 rapport test 2.pdf"})
        self.assertEqual(len(self.gemini.prompts), 4)

    def test_damaged_registry_gives_a_clear_error(self):
        self.make_pdf("rapport.pdf")
        self.output.mkdir()
        for content in ("{pas du json", "[]"):
            with self.subTest(content=content):
                (self.output / REGISTRY).write_text(content, encoding="utf-8")
                self.assertEqual(self.run_batch(), 1)
                self.assertRegex(self.log(), rf"ERROR rapport\.pdf \| \w+ \| Vérifier le nom \| fin .*{REGISTRY} illisible")
                self.assertEqual(self.gemini.prompts, [])

    def test_write_failure_leaves_no_partial_output(self):
        source = self.make_pdf("rapport.pdf")
        original = source.read_bytes()
        with patch.object(pymupdf.Document, "save", side_effect=OSError("disque plein")):
            self.assertEqual(self.run_batch(), 1)
        self.assertEqual(source.read_bytes(), original)
        self.assertEqual({file.name for file in self.output.iterdir()}, {"sensedoc.log"})

    def test_scan_falls_back_to_full_page_ocr(self):
        source = self.make_pdf("scan.pdf", native=False, scan=True)
        original = source.read_bytes()
        original_ocr = pymupdf.Page.get_textpage_ocr
        modes = []

        def simulate_empty_image_ocr(page, **options):
            modes.append(options["full"])
            if not options["full"]:
                return page.get_textpage()
            return original_ocr(page, **options)

        with patch.object(pymupdf.Page, "get_textpage_ocr", simulate_empty_image_ocr):
            self.assertEqual(self.run_batch(), 0)
        self.assertEqual(modes, [False, True])
        with pymupdf.open(self.output / "2026 03 20 scan rapport test.pdf") as result:
            self.assertTrue(result[0].search_for("VISIBLE SCANNED TEXT"))
            self.assertEqual(len(result[0].get_image_info()), 1)
        self.assertEqual(source.read_bytes(), original)

    def test_ocr_failures_do_not_stop_batch(self):
        native = self.make_pdf("mixed.pdf", scan=True)
        scan = self.make_pdf("scan.pdf", native=False, scan=True)
        originals = [file.read_bytes() for file in (native, scan)]
        self.make_pdf("z-native.pdf")
        self.assertEqual(self.run_batch("language_that_does_not_exist"), 1)
        self.assertEqual(self.outputs(), {"2026 03 15 mixed rapport test.pdf", "2026 03 15 znative rapport test.pdf"})
        self.assertEqual([file.read_bytes() for file in (native, scan)], originals)
        # The scan without usable text is closed before any Gemini call.
        self.assertEqual(len(self.gemini.prompts), 4)
        log = self.log()
        self.assertRegex(log, r"WARNING mixed\.pdf \| \w+ \| Clore \| fin \| .* \| publié avec OCR incomplet")
        self.assertRegex(log, r"ERROR scan\.pdf \| \w+ \| OCR \| fin .*texte insuffisant")
        self.assertRegex(log, r"ERROR scan\.pdf \| \w+ \| Clore \| fin \| .* \| échec")

    def test_blank_pdf_is_closed_without_gemini_call(self):
        blank = self.make_pdf("blank.pdf", native=False)
        original = blank.read_bytes()
        self.make_pdf("z.pdf")
        self.assertEqual(self.run_batch(), 1)
        self.assertEqual(self.outputs(), {"2026 03 15 z rapport test.pdf"})
        self.assertEqual(len(self.gemini.prompts), 2)
        self.assertEqual(blank.read_bytes(), original)
        self.assertRegex(self.log(), r"ERROR blank\.pdf \| \w+ \| OCR \| fin .*texte insuffisant")

    def test_full_semantic_name_and_request(self):
        self.make_pdf("rapport.pdf", text="Note de Paul du 15 mars 2026 sur l'inflation.")
        self.gemini.replies = [
            {"keywords": ["Hausse des prix", "taux", "zone euro", "AI", "économie"]},
            {"keywords": ["Hausse des prix", "taux", "zone euro", "AI", "économie"]},
        ]
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(self.outputs(), {"2026 03 15 Paul inflation taux zone euro AI économie.pdf"})
        # The synonym maps to its known keyword; unknown keywords are appended without touching existing lines.
        self.assertEqual(
            self.keywords.read_text(encoding="utf-8"),
            KEYWORDS + "".join(f'\n[[keyword]]\nname = "{term}"\n' for term in ("taux", "zone euro", "AI", "économie")),
        )
        self.assertRegex(self.log(), r"Nommer \| fin .* ; nouveaux mots-clés : taux, zone euro, AI, économie\n")
        self.assertEqual(self.names.read_text(encoding="utf-8"), NAMES)
        request, normalisation = self.gemini.prompts
        # The analysis never sees the known list; the normalisation sees the list and the proposals, never the document.
        self.assertNotIn("inflation", request.split("Document :")[0])
        self.assertIn("champs : keywords.", request)
        self.assertIn("- inflation (synonymes : hausse des prix)", normalisation)
        self.assertIn('["Hausse des prix", "taux", "zone euro", "AI", "économie"]', normalisation)
        self.assertNotIn("Note de Paul", normalisation)
        self.assertNotRegex(request.split("Document :")[0], r"(?i)th[eè]me")
        # The listed first names are never sent: only the document text mentions Paul.
        instructions = request.split("Document :")[0]
        self.assertNotIn("Paul", instructions)
        self.assertNotIn("John", request)
        self.assertEqual(self.gemini.keys, [KEY, KEY])
        self.assertIn("Appels Gemini : 2. Refus de quota : 0. Durée :", self.console)

    def test_normalisation_maps_only_to_known_keywords(self):
        self.make_pdf("rapport.pdf", text="Note du 15 mars 2026.")
        self.gemini.replies = [
            {"keywords": ["hausse tarifaire", "taux", "cloud"]},
            {"keywords": ["inflation", "hausse des prix", "GPU"]},
        ]
        self.assertEqual(self.run_batch(), 0)
        # "taux" may become the synonym, which maps to its keyword; "GPU" is unknown, so "cloud" is kept.
        self.assertEqual(self.outputs(), {"2026 03 15 inflation cloud.pdf"})
        self.assertRegex(self.log(), r"Normaliser \| fin .* \| ramenés : hausse tarifaire → inflation, taux → hausse des prix\n")

    def test_invalid_normalisation_keeps_proposals(self):
        self.make_pdf("rapport.pdf", text="Note du 15 mars 2026.")
        self.gemini.replies = [{"keywords": ["un", "deux"]}, {"keywords": ["inflation"]}]
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(self.outputs(), {"2026 03 15 un deux.pdf"})
        self.assertRegex(self.log(), r"WARNING rapport\.pdf \| \w+ \| Normaliser \| fin .* réponse invalide")

    def test_empty_keyword_list_skips_normalisation(self):
        self.keywords.write_text("", encoding="utf-8")
        self.make_pdf("rapport.pdf", text="Note du 15 mars 2026.")
        self.gemini.replies = [{"keywords": ["un"]}]
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(len(self.gemini.prompts), 1)

    def test_people_order_and_case_in_name(self):
        self.make_pdf("a.pdf", text="Paul, john, John, JOHN. 15 mars 2026.")
        self.gemini.replies = [{"keywords": ["un", "deux", "trois"]}]
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(self.outputs(), {"2026 03 15 John Paul un deux trois.pdf"})

    def test_single_keyword(self):
        self.make_pdf("a.pdf", text="Note du 15 mars 2026.")
        self.gemini.replies = [{"keywords": ["seul"]}]
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(self.outputs(), {"2026 03 15 seul.pdf"})
        self.assertEqual(len(self.gemini.prompts), 2)

    def test_edited_name_list_applies_on_next_run(self):
        self.make_pdf("a.pdf", text="Note de Marie du 15 mars 2026.")
        self.gemini.replies = [{"keywords": ["un", "deux", "trois"]}]
        self.run_batch()
        self.assertEqual(self.names.read_text(encoding="utf-8"), NAMES)
        (self.source / "a.pdf").unlink()
        self.names.write_text(NAMES + '\n[[name]]\nname = "Marie"\n', encoding="utf-8")
        self.make_pdf("b.pdf", text="Note de Marie du 16 mars 2026.")
        self.gemini.replies = [{"keywords": ["un", "deux", "trois"]}]
        self.run_batch()
        self.assertEqual(self.outputs(), {"2026 03 15 un deux trois.pdf", "2026 03 16 Marie un deux trois.pdf"})

    def test_edited_keyword_list_applies_on_next_run(self):
        self.make_pdf("a.pdf", text="Note du 15 mars 2026.")
        self.gemini.replies = [{"keywords": ["prix"]}]
        self.run_batch()
        (self.source / "a.pdf").unlink()
        self.keywords.write_text(KEYWORDS.replace('"hausse des prix"', '"hausse des prix", "prix"'), encoding="utf-8")
        self.make_pdf("b.pdf", text="Note du 16 mars 2026.")
        self.gemini.replies = [{"keywords": ["PRIX"]}]
        self.run_batch()
        self.assertEqual(self.outputs(), {"2026 03 15 prix.pdf", "2026 03 16 inflation.pdf"})
        self.assertIn("- inflation (synonymes : hausse des prix, prix)", self.gemini.prompts[-1])

    def test_missing_names_file_key_stops_before_processing(self):
        self.make_pdf("rapport.pdf")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit) as stop:
                self.run_batch(names_key="authors_file")
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("names_file", err.getvalue())
        self.assertFalse(self.output.exists())
        self.assertEqual(self.gemini.prompts, [])

    def test_missing_keywords_file_key_stops_before_processing(self):
        self.make_pdf("rapport.pdf")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit) as stop:
                self.run_batch(keywords_key="tags_file")
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("keywords_file", err.getvalue())
        self.assertFalse(self.output.exists())
        self.assertEqual(self.gemini.prompts, [])

    def test_too_many_keywords_are_asked_again(self):
        self.make_pdf("rapport.pdf")
        self.gemini.replies = [
            {"keywords": ["un", "deux", "trois", "quatre", "cinq", "six"]},
            {"keywords": ["inflation", "taux", "zone euro"]},
        ]
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(self.outputs(), {"2026 03 15 inflation taux zone euro.pdf"})
        self.assertEqual(len(self.gemini.prompts), 3)
        self.assertIn("champs : keywords.", self.gemini.prompts[1])
        log = self.log()
        self.assertRegex(log, r"WARNING rapport\.pdf \| \w+ \| Valider \| fin \| .* \| relance : keywords\n")
        self.assertRegex(log, r"WARNING rapport\.pdf \| \w+ \| Corriger \| fin")

    def test_persistent_failure_and_call_error_continue_batch(self):
        first = self.make_pdf("a.pdf")
        second = self.make_pdf("b.pdf")
        self.make_pdf("c.pdf")
        originals = [first.read_bytes(), second.read_bytes()]
        quota = urllib.error.HTTPError("https://gemini.invalid", 429, "Too Many Requests", {}, None)
        self.gemini.replies = [{"keywords": []}, {"keywords": ["1", "2", "3", "4", "5", "6"]}] + [quota] * ATTEMPTS
        self.assertEqual(self.run_batch(), 1)
        self.assertEqual(self.outputs(), {"2026 03 15 c rapport test.pdf"})
        self.assertEqual([first.read_bytes(), second.read_bytes()], originals)
        log = self.log()
        self.assertRegex(log, r"ERROR a\.pdf \| \w+ \| Valider \| fin .*réponse invalide après correction : keywords")
        self.assertRegex(log, r"ERROR b\.pdf \| \w+ \| Analyser \| fin .*HTTP 429")
        self.assertIn("Échecs : 2. Appels Gemini : 7. Refus de quota : 3.", self.console)

    def test_temporary_error_is_retried_after_a_delay(self):
        for error in (
            urllib.error.HTTPError("https://gemini.invalid", 429, "Too Many Requests", {}, None),
            urllib.error.HTTPError("https://gemini.invalid", 503, "Unavailable", {}, None),
            urllib.error.URLError("réseau coupé"),
            TimeoutError("délai dépassé"),
        ):
            with self.subTest(error=str(error)):
                source = self.make_pdf("a.pdf")
                self.gemini = FakeGemini(error, error)
                self.assertEqual(self.run_batch(), 0)
                self.assertEqual(self.outputs(), {"2026 03 15 a rapport test.pdf"})
                first, second, third = self.gemini.starts[:3]
                self.assertEqual((second - first, third - second), sensedoc.gemini.RETRY_DELAYS)
                self.assertRegex(self.log(), r"WARNING Gemini : .* \| nouvelle tentative dans 30 s\n")
                for file in (source, *self.output.iterdir()):
                    file.unlink()

    def test_permanent_error_is_not_retried(self):
        self.make_pdf("a.pdf")
        self.gemini.replies = [urllib.error.HTTPError("https://gemini.invalid", 400, "Bad Request", {}, None)]
        self.assertEqual(self.run_batch(), 1)
        self.assertEqual(len(self.gemini.prompts), 1)

    def test_failed_publication_teaches_no_keyword(self):
        source = self.make_pdf("a.pdf")
        self.on_wait = source.unlink
        self.assertEqual(self.run_batch(delay=5), 1)
        self.assertEqual(self.keywords.read_text(encoding="utf-8"), KEYWORDS)

    def test_unwritable_keyword_list_does_not_fail_a_published_pdf(self):
        self.make_pdf("a.pdf")
        with patch("sensedoc.graph.learn_entries", side_effect=OSError("lecture seule")):
            self.assertEqual(self.run_batch(), 0)
        self.assertEqual(self.outputs(), {"2026 03 15 a rapport test.pdf"})
        self.assertRegex(self.log(), r"WARNING a\.pdf \| \w+ \| Publier \| fin .*mots-clés non enregistrés : lecture seule")

    def test_too_long_keyword_is_asked_again(self):
        self.make_pdf("a.pdf")
        self.gemini.replies = [{"keywords": ["x" * 51]}, {"keywords": ["y" * 50]}]
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(self.outputs(), {f"2026 03 15 {'y' * 50}.pdf"})
        self.assertNotIn("xxx", self.keywords.read_text(encoding="utf-8"))

    def test_long_keyword_of_the_user_is_still_reused(self):
        name = "programmation pluriannuelle de l'énergie et du climat"
        self.assertGreater(len(name), 50)
        self.keywords.write_text(f'[[keyword]]\nname = "{name}"\nsynonyms = ["PPE"]\n', encoding="utf-8")
        self.make_pdf("a.pdf")
        self.gemini.replies = [{"keywords": ["planification"]}, {"keywords": [name]}]
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(self.outputs(), {f"2026 03 15 {name}.pdf"})

    def test_trace_lists_nodes_in_order_without_key_or_text(self):
        self.make_pdf("a.pdf", text="Contenu confidentiel du 15 mars 2026.")
        self.make_pdf("b.pdf", text="Contenu confidentiel du 15 mars 2026.")
        self.gemini.replies = [
            {"keywords": ["un", "deux", "trois"]},
            {"keywords": ["un", "deux", "trois"]},
            {"keywords": "AI"},
            Raw("pas du json"),
        ]
        self.make_pdf("2026 03 15 daté.pdf")
        self.run_batch()
        log = self.log()
        self.assertNotIn(KEY, log)
        self.assertNotIn("confidentiel", log)

        def trace(pdf):
            steps = re.findall(rf"^\S+ \S+ (\w+) {re.escape(pdf)} \| (\w+) \| ([^|]+?) \| (début|fin)", log, re.M)
            self.assertEqual(len({run for _, run, _, _ in steps}), 1)
            nodes = [node for _, _, node, event in steps if event == "début"]
            self.assertEqual(nodes, [node for _, _, node, event in steps if event == "fin"])
            return nodes, steps[-1][0]

        common = ["Vérifier le nom", "Extraire", "OCR", "Analyser", "Recomposer", "Valider"]
        self.assertEqual(trace("a.pdf"), (common + ["Normaliser", "Nommer", "Temporiser", "Publier", "Clore"], "INFO"))
        self.assertEqual(trace("b.pdf"), (common + ["Corriger", "Valider", "Clore"], "ERROR"))
        self.assertEqual(trace("2026 03 15 daté.pdf"), (["Vérifier le nom", "Clore"], "INFO"))
        self.assertEqual(len(self.gemini.prompts), 4)

    def test_calls_respect_minimum_interval(self):
        for interval in (1, 2):
            with self.subTest(interval=interval):
                for name in ("a.pdf", "b.pdf", "c.pdf"):
                    (self.source / name).unlink(missing_ok=True)
                    self.make_pdf(name)
                self.gemini = FakeGemini({"keywords": [""]})
                self.assertEqual(self.run_batch(interval=interval), 0)
                starts = self.gemini.starts
                self.assertEqual(len(starts), 7)
                self.assertGreaterEqual(min(b - a for a, b in zip(starts, starts[1:])), interval)
                for file in self.output.glob("*.pdf"):
                    file.unlink()

    def test_missing_key_stops_before_processing(self):
        self.make_pdf("rapport.pdf")
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}), contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit) as stop:
                self.run_batch()
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("GEMINI_API_KEY", err.getvalue())
        self.assertFalse(self.output.exists())
        self.assertEqual(self.gemini.prompts, [])

    def test_key_from_config_when_environment_is_empty(self):
        self.make_pdf("rapport.pdf")
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            self.assertEqual(self.run_batch(extra=f'gemini_api_key = "{KEY}"\n'), 0)
        self.assertEqual(len(self.gemini.prompts), 2)
        self.assertNotIn(KEY, (self.output / "sensedoc.log").read_text(encoding="utf-8"))

    def test_base_url_from_environment_wins_over_config(self):
        self.make_pdf("rapport.pdf")
        with patch.dict("os.environ", {"GEMINI_BASE_URL": "https://proxy.invalid/v1"}):
            self.assertEqual(self.run_batch(), 0)
        self.assertEqual(set(self.gemini.urls), {"https://proxy.invalid/v1/models/test-model:generateContent"})

    def test_missing_base_url_stops_before_processing(self):
        self.make_pdf("rapport.pdf")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit) as stop:
                self.run_batch(base_url="")
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("GEMINI_BASE_URL", err.getvalue())
        self.assertEqual(self.gemini.prompts, [])

    def make_long_pdf(self, filename="long.pdf"):
        """About 2 500 characters: the subject SUJETFINAL only appears on the last line."""
        lines = ["Note du 15 mars 2026. DEBUT"] + [" ".join(f"mot{i:02d}{j}" for j in range(9)) for i in range(40)]
        return self.make_pdf(filename, text="\n".join([*lines, "SUJETFINAL"]))

    def pieces(self):
        """Text sent by each analysis request (prompts.example.toml ends the request with the document)."""
        return [request.split("Document :\n", 1)[1] for request in self.gemini.prompts if "Document :\n" in request]

    def recompositions(self):
        return [request for request in self.gemini.prompts if "analysé par morceaux" in request]

    def test_short_text_is_analysed_in_one_call(self):
        self.make_pdf("rapport.pdf")
        self.assertEqual(self.run_batch(max_text=1000), 0)
        self.assertEqual(self.outputs(), {"2026 03 15 rapport test.pdf"})
        self.assertEqual(len(self.gemini.prompts), 2)
        self.assertEqual(len(self.pieces()), 1)
        self.assertEqual(self.recompositions(), [])
        log = self.log()
        self.assertRegex(log, r"Analyser \| morceau 1/1 \| réponse reçue\n")
        self.assertRegex(log, r"Recomposer \| fin \| .* \| un seul morceau\n")

    def test_long_text_is_split_then_recomposed(self):
        source = self.make_long_pdf()
        original = source.read_bytes()
        self.assertEqual(self.run_batch(max_text=3000), 0)
        self.assertEqual(len(self.gemini.prompts), 2)
        [text] = self.pieces()
        self.assertGreater(len(text), 2500)
        (self.output / "2026 03 15 scan rapport test.pdf").unlink()
        (self.output / "sensedoc.log").unlink()
        (self.output / REGISTRY).unlink()
        self.gemini = FakeGemini()
        self.assertEqual(self.run_batch(max_text=1000), 0)
        self.assertEqual(source.read_bytes(), original)
        pieces = self.pieces()
        # Three analyses, one recomposition, then the normalisation.
        self.assertEqual(len(self.gemini.prompts), 5)
        self.assertEqual(len(pieces), 3)
        self.assertEqual(self.recompositions(), [self.gemini.prompts[3]])
        self.assertIn("- inflation", self.gemini.prompts[4])
        self.assertEqual("".join(pieces), text)
        self.assertLessEqual(max(map(len, pieces)), 1000)
        recomposition = self.recompositions()[0]
        self.assertIn(json.dumps([["scan", "rapport", "test"]] * 3), recomposition)
        self.assertNotRegex(recomposition, r"mot\d|DEBUT|15 mars")
        self.assertNotIn("SUJETFINAL", recomposition)
        log = self.log()
        for number in (1, 2, 3):
            self.assertRegex(log, rf"INFO long\.pdf \| \w+ \| Analyser \| morceau {number}/3 \| réponse reçue\n")
        self.assertRegex(log, r"Recomposer \| fin \| .* \| retenus : scan, rapport, test\n")
        self.assertNotRegex(log, "tronqu")

    def test_chunks_cut_between_words(self):
        self.assertEqual(chunks("un deux", 10), ["un deux"])
        self.assertEqual(chunks("aaa bbbbbb cc", 8), ["aaa ", "bbbbbb ", "cc"])
        self.assertEqual(chunks("ab\ncd ef", 6), ["ab\ncd ", "ef"])
        # A word longer than the limit is cut at the limit.
        self.assertEqual(chunks("abcdefghij kl", 4), ["abcd", "efgh", "ij ", "kl"])

    def test_last_piece_keyword_reaches_the_name(self):
        self.make_long_pdf()
        kept = ["SUJETFINAL", "a1", "b1", "c1", "a2"]
        self.gemini.replies = [
            {"keywords": ["a1", "a2", "a3", "a4"]},
            {"keywords": ["b1", "b2", "b3", "b4"]},
            {"keywords": ["SUJETFINAL", "c1", "c2", "c3"]},
            {"keywords": kept},
        ]
        self.assertEqual(self.run_batch(max_text=1000), 0)
        self.assertIn("SUJETFINAL", self.pieces()[2])
        self.assertNotIn("SUJETFINAL", "".join(self.pieces()[:2]))
        self.assertIn(
            '[["a1", "a2", "a3", "a4"], ["b1", "b2", "b3", "b4"], ["SUJETFINAL", "c1", "c2", "c3"]]', self.recompositions()[0]
        )
        self.assertEqual(self.outputs(), {"2026 03 15 SUJETFINAL a1 b1 c1 a2.pdf"})

    def test_configuration_and_prompts_with_bom_are_accepted(self):
        self.make_pdf("rapport.pdf")
        prompts = self.root / "prompts.toml"
        prompts.write_text(Path(PROMPTS).read_text(encoding="utf-8"), encoding="utf-8-sig")
        self.assertEqual(self.run_batch(prompts="prompts.toml", extra="\ufeff"), 0)

    def test_missing_recompose_prompt_stops_before_processing(self):
        self.make_pdf("rapport.pdf")
        base = 'intro = "{fields}"\nkeywords = "Mots"\ndocument = "{text}"\nnormalize = "{proposed} {known}"\n'
        for extra in ("", 'recompose = "Mots-clés par morceau"\n'):
            with self.subTest(extra=extra), contextlib.redirect_stderr(io.StringIO()) as err:
                (self.root / "prompts.toml").write_text(base + extra, encoding="utf-8")
                with self.assertRaises(SystemExit) as stop:
                    self.run_batch(prompts="prompts.toml")
                self.assertEqual(stop.exception.code, 2)
                self.assertIn("recompose doit être un texte non vide", err.getvalue())
        self.assertFalse(self.output.exists())
        self.assertEqual(self.gemini.prompts, [])

    def test_pieces_respect_minimum_interval(self):
        self.make_long_pdf()
        self.assertEqual(self.run_batch(max_text=1000, interval=6), 0)
        starts = self.gemini.starts
        self.assertEqual(len(starts), 5)
        self.assertEqual([b - a for a, b in zip(starts, starts[1:])], [6] * 4)

    def test_invalid_recomposition_is_asked_again_on_first_piece(self):
        self.make_long_pdf()
        self.gemini.replies = [{"keywords": ["un"]}, {"keywords": ["deux"]}, {"keywords": ["trois"]}, {"keywords": []}]
        self.assertEqual(self.run_batch(max_text=1000), 0)
        self.assertEqual(len(self.gemini.prompts), 6)
        correction = self.gemini.prompts[4]
        self.assertEqual(correction.split("Document :\n", 1)[1], self.pieces()[0])
        self.assertIn("champs : keywords.", correction)
        self.assertEqual(self.outputs(), {"2026 03 15 scan rapport test.pdf"})
        self.assertRegex(self.log(), r"WARNING long\.pdf \| \w+ \| Recomposer \| fin \| .* \| réponse invalide\n")
        # Still invalid after the correction: the PDF fails without output.
        (self.output / "2026 03 15 scan rapport test.pdf").unlink()
        (self.output / REGISTRY).unlink()
        self.gemini = FakeGemini({"keywords": ["un"]}, {"keywords": ["deux"]}, {"keywords": ["trois"]}, {"keywords": []}, {})
        self.assertEqual(self.run_batch(max_text=1000), 1)
        self.assertEqual(len(self.gemini.prompts), 5)
        self.assertEqual(self.outputs(), set())

    def test_invalid_piece_is_left_out_of_recomposition(self):
        self.make_long_pdf()
        self.gemini.replies = [{"keywords": ["un"]}, Raw("pas du json"), {"keywords": ["trois"]}]
        self.assertEqual(self.run_batch(max_text=1000), 0)
        self.assertIn('Mots-clés proposés pour chaque morceau, dans l’ordre du document : [["un"], ["trois"]]', self.recompositions()[0])
        self.assertEqual(self.outputs(), {"2026 03 15 un.pdf"})
        self.assertRegex(self.log(), r"WARNING long\.pdf \| \w+ \| Analyser \| morceau 2/3 \| mots-clés invalides : écartés\n")

    def test_no_valid_piece_skips_recomposition_and_corrects_first_piece(self):
        self.make_long_pdf()
        self.gemini.replies = [{"keywords": []}, Raw("pas du json"), {"keywords": list("abcdef")}, {"keywords": ["corrigé"]}]
        self.assertEqual(self.run_batch(max_text=1000), 0)
        self.assertEqual(self.recompositions(), [])
        self.assertEqual(len(self.gemini.prompts), 5)
        self.assertEqual(self.gemini.prompts[3].split("Document :\n", 1)[1], self.pieces()[0])
        self.assertEqual(self.outputs(), {"2026 03 15 corrigé.pdf"})
        self.assertRegex(self.log(), r"WARNING long\.pdf \| \w+ \| Recomposer \| fin \| .* \| aucun morceau valide")

    def test_failed_piece_fails_pdf_without_output(self):
        source = self.make_long_pdf()
        original = source.read_bytes()
        error = urllib.error.HTTPError("https://gemini.invalid", 500, "Server Error", {}, None)
        self.gemini.replies = [{"keywords": ["un"]}] + [error] * ATTEMPTS
        self.assertEqual(self.run_batch(max_text=1000), 1)
        self.assertEqual(len(self.gemini.prompts), 1 + ATTEMPTS)
        self.assertEqual(self.outputs(), set())
        self.assertEqual(source.read_bytes(), original)
        log = self.log()
        self.assertRegex(log, r"ERROR long\.pdf \| \w+ \| Analyser \| morceau 2/3 \| erreur : Gemini : HTTP 500\n")
        self.assertRegex(log, r"ERROR long\.pdf \| \w+ \| Analyser \| fin .*HTTP 500")

    def test_blank_tail_beyond_limit_is_not_sent(self):
        source = self.make_pdf("rapport.pdf", text="Note du 15 mars 2026.")
        with pymupdf.open(source) as document:
            document.new_page()  # pages are joined by a newline: the text becomes "Note du 15 mars 2026.\n\n"
            document.saveIncr()
        self.assertEqual(self.run_batch(max_text=22), 0)
        self.assertEqual(len(self.gemini.prompts), 2)
        [text] = self.pieces()
        self.assertEqual(text, "Note du 15 mars 2026.\n")
        self.assertEqual(self.recompositions(), [])
        self.assertRegex(self.log(), r"Analyser \| morceau 1/1 \| réponse reçue\n")

    def test_invalid_or_missing_max_text_chars_stops_before_processing(self):
        self.make_pdf("rapport.pdf")
        for value in (None, 0, "1000"):
            with self.subTest(value=value), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as stop:
                    self.run_batch(max_text=value if not isinstance(value, str) else f'"{value}"')
                self.assertEqual(stop.exception.code, 2)
        self.assertEqual(self.gemini.prompts, [])

    def test_prompts_come_from_prompts_file(self):
        self.make_pdf("rapport.pdf", text="Note du 15 mars 2026.")
        custom = self.root / "prompts.toml"
        custom.write_text(
            'intro = "JSON {\\"champs\\": [{fields}]}"\n'
            'keywords = "Trois mots."\ndocument = "Texte : {text}"\nnormalize = "Ramène {proposed} à :\\n{known}"\n'
            'recompose = "Recompose {proposed}"\n',
            encoding="utf-8",
        )
        self.assertEqual(self.run_batch(prompts="prompts.toml"), 0)
        self.assertEqual(
            self.gemini.prompts[0],
            'JSON {"champs": [keywords]}\n'
            "Trois mots.\nTexte : Note du 15 mars 2026.\n",
        )
        self.assertEqual(
            self.gemini.prompts[1], 'Ramène ["scan", "rapport", "test"] à :\n- inflation (synonymes : hausse des prix)'
        )

    def test_leftover_themes_are_ignored(self):
        self.make_pdf("rapport.pdf", text="Note du 15 mars 2026.")
        (self.root / "themes.toml").write_text('[[theme]]\nname = "AI"\n', encoding="utf-8")
        (self.root / "prompts.toml").write_text(
            'intro = "{fields}"\nthemes = "Thèmes connus : {known}"\nkeywords = "Mots"\ndocument = "{text}"\nnormalize = "{proposed} {known}"\nrecompose = "{proposed}"\n',
            encoding="utf-8",
        )
        self.gemini.replies = [{"keywords": ["note"]}]
        self.assertEqual(self.run_batch(prompts="prompts.toml", extra='themes_file = "themes.toml"\n'), 0)
        self.assertEqual(self.outputs(), {"2026 03 15 note.pdf"})
        self.assertNotIn("Thèmes", self.gemini.prompts[0])
        self.assertEqual((self.root / "themes.toml").read_text(encoding="utf-8"), '[[theme]]\nname = "AI"\n')

    def test_prompt_without_its_variable_stops_before_processing(self):
        self.make_pdf("rapport.pdf")
        (self.root / "prompts.toml").write_text(
            'intro = "{fields}"\nkeywords = "Mots"\ndocument = "Document sans texte"\nnormalize = "{proposed} {known}"\nrecompose = "{proposed}"\n',
            encoding="utf-8",
        )
        with contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit) as stop:
                self.run_batch(prompts="prompts.toml")
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("document doit être un texte non vide contenant {text}", err.getvalue())
        self.assertEqual(self.gemini.prompts, [])

    def test_normalize_prompt_without_known_stops_before_processing(self):
        self.make_pdf("rapport.pdf")
        (self.root / "prompts.toml").write_text(
            'intro = "{fields}"\nkeywords = "Mots-clés du document"\ndocument = "{text}"\nnormalize = "{proposed}"\nrecompose = "{proposed}"\n',
            encoding="utf-8",
        )
        with contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit) as stop:
                self.run_batch(prompts="prompts.toml")
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("normalize doit être un texte non vide contenant {known}", err.getvalue())
        self.assertFalse(self.output.exists())
        self.assertEqual(self.gemini.prompts, [])

    def test_delay_holds_output_until_it_elapses(self):
        source = self.make_pdf("rapport.pdf")
        original = source.read_bytes()
        target = "2026 03 15 rapport test.pdf"
        for delay in (5, 10):
            with self.subTest(delay=delay):
                self.waits = []
                self.assertEqual(self.run_batch(delay=delay), 0)
                self.assertEqual([wait["seconds"] for wait in self.waits], [delay])
                waiting = self.waits[0]
                # The wait starts once the name is generated, and nothing is published before it ends.
                self.assertRegex(waiting["log"], rf"Nommer \| fin .*{target}")
                self.assertNotIn("Publier", waiting["log"])
                self.assertEqual(waiting["outputs"], set())
                self.assertEqual(self.outputs(), {target})
                self.assertEqual(source.read_bytes(), original)
                log = self.log()
                self.assertRegex(log, rf"INFO rapport\.pdf \| \w+ \| Temporiser \| début \| {delay} s avant {target}\n")
                self.assertRegex(log, rf"INFO rapport\.pdf \| \w+ \| Temporiser \| fin \| .* \| {delay} s écoulées avant {target}\n")
                (self.output / target).unlink()
                (self.output / "sensedoc.log").unlink()
                (self.output / REGISTRY).unlink()

    def test_zero_or_missing_delay_publishes_without_waiting(self):
        self.make_pdf("rapport.pdf")
        for delay in (0, None):
            with self.subTest(delay=delay):
                self.assertEqual(self.run_batch(delay=delay), 0)
                self.assertEqual(self.waits, [])
                self.assertEqual(self.outputs(), {"2026 03 15 rapport test.pdf"})
                (self.output / "2026 03 15 rapport test.pdf").unlink()
                (self.output / REGISTRY).unlink()

    def test_next_pdf_starts_after_previous_is_published(self):
        self.make_pdf("a.pdf")
        self.make_pdf("b.pdf")
        self.assertEqual(self.run_batch(delay=5), 0)
        first, second = self.waits
        # While a.pdf waits, b.pdf has not started and no Gemini call is made for it.
        self.assertEqual(first["calls"], 2)
        self.assertNotIn("b.pdf", first["log"])
        self.assertEqual(second["outputs"], {"2026 03 15 a rapport test.pdf"})
        self.assertEqual(second["calls"], 4)

    def test_original_removed_during_wait_fails_without_output(self):
        source = self.make_pdf("rapport.pdf")
        self.on_wait = source.unlink
        self.assertEqual(self.run_batch(delay=5), 1)
        self.assertEqual(self.outputs(), set())
        self.assertRegex(self.log(), r"ERROR rapport\.pdf \| \w+ \| Temporiser \| fin .*original disparu")

    def test_invalid_delay_stops_before_processing(self):
        self.make_pdf("rapport.pdf")
        for value in ("-1", '"cinq"', "inf", "true"):
            with self.subTest(value=value), contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stop:
                    self.run_batch(delay=value)
                self.assertEqual(stop.exception.code, 2)
                self.assertIn("publish_delay_seconds", err.getvalue())
        self.assertFalse(self.output.exists())
        self.assertEqual(self.gemini.prompts, [])

    def test_same_directory_renames_searchable_original_in_place(self):
        self.make_pdf("mixed.pdf", scan=True)
        target = self.source / "2026 03 15 mixed rapport test.pdf"
        self.assertEqual(self.run_batch(output_dir="input", delay=10), 0)
        # During the wait the original keeps its name.
        self.assertEqual(self.waits[0]["sources"], {"mixed.pdf"})
        self.assertEqual(self.outputs(), {target.name})
        with pymupdf.open(target) as result:
            self.assertTrue(result[0].search_for("VISIBLE SCANNED TEXT"))
            self.assertEqual(result[0].get_text().count("TEXTE NATIF"), 1)
        self.assertEqual([file.name for file in self.source.iterdir() if file.suffix != ".pdf"], ["sensedoc.log"])
        renamed = target.read_bytes()
        calls = len(self.gemini.prompts)
        self.assertEqual(self.run_batch(output_dir="input", delay=10), 0)
        self.assertEqual(len(self.gemini.prompts), calls)
        self.assertEqual(target.read_bytes(), renamed)
        self.assertRegex(self.log(), rf"{re.escape(target.name)} \| \w+ \| Clore \| fin \| .* \| ignoré : préfixe de date")

    def test_same_directory_with_taken_name_renames_with_suffix(self):
        self.make_pdf("mixed.pdf")
        taken = self.make_pdf("2026 03 15 mixed rapport test.pdf", text="Fichier existant")
        existing = taken.read_bytes()
        self.assertEqual(self.run_batch(output_dir="input"), 0)
        self.assertEqual(taken.read_bytes(), existing)
        self.assertEqual(self.outputs(), {taken.name, "2026 03 15 mixed rapport test 2.pdf"})
        with pymupdf.open(self.source / "2026 03 15 mixed rapport test 2.pdf") as result:
            self.assertIn("Fichier mixed", result[0].get_text())
        self.assertFalse((self.source / REGISTRY).exists())

    def test_same_directory_keeps_original_replaced_during_wait(self):
        source = self.make_pdf("mixed.pdf")
        self.on_wait = lambda: self.make_pdf("mixed.pdf", text="Nouvelle version du 16 mars 2026")
        self.assertEqual(self.run_batch(output_dir="input", delay=5), 1)
        self.assertEqual({file.name for file in self.source.iterdir()}, {"mixed.pdf", "sensedoc.log"})
        with pymupdf.open(source) as result:
            self.assertIn("Nouvelle version", result[0].get_text())
        self.assertRegex(self.log(), r"ERROR mixed\.pdf \| \w+ \| Publier \| fin .*original modifié pendant le traitement")

    def test_same_directory_write_failure_keeps_original(self):
        source = self.make_pdf("mixed.pdf")
        original = source.read_bytes()
        with patch.object(pymupdf.Document, "save", side_effect=OSError("disque plein")):
            self.assertEqual(self.run_batch(output_dir="input"), 1)
        self.assertEqual(source.read_bytes(), original)
        self.assertEqual({file.name for file in self.source.iterdir()}, {"mixed.pdf", "sensedoc.log"})
        self.assertRegex(self.log(), r"ERROR mixed\.pdf \| \w+ \| Publier \| fin .*disque plein")


if __name__ == "__main__":
    unittest.main()
