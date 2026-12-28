"""Extract and preserve native content, adding an invisible OCR text layer."""

from datetime import date
import os
import re
import shutil
from pathlib import Path
import unicodedata

import pymupdf


MONTHS = {
    name: number
    for number, names in enumerate(
        ("january janvier", "february fevrier", "march mars", "april avril", "may mai",
         "june juin", "july juillet", "august aout", "september septembre",
         "october octobre", "november novembre", "december decembre"),
        start=1,
    )
    for name in names.split()
}
MONTH_PATTERN = "|".join(sorted(MONTHS, key=len, reverse=True))
ORDINAL = r"(?:\s?(?:er|st|nd|rd|th))?"
CONTENT_DATE = re.compile(
    rf"\b(?:(?P<iso>\d{{4}}-\d{{2}}-\d{{2}})"
    rf"|(?P<day_first>\d{{1,2}}){ORDINAL}\s+(?P<month_after>{MONTH_PATTERN})\s+(?P<year_after>\d{{4}})"
    rf"|(?P<month_first>{MONTH_PATTERN})\s+(?P<day_after>\d{{1,2}}){ORDINAL},?\s+(?P<year_last>\d{{4}})"
    # 15/03/2026, 15.03.2026 or 15-03-2026, not part of a longer number or reference.
    r"|(?<!\d[./-])(?P<first>\d{1,2})(?P<separator>[./-])(?P<second>\d{1,2})(?P=separator)(?P<year_numeric>\d{4})(?![./-]\d))\b"
)
# Text just before a birth date, without accents or case; "ne(e) le" covers the forms used on French documents.
BIRTH = re.compile(
    r"(?:\bne(?:e|\(e\)|\.e)?\s+le|\b(?:date\s+de\s+)?naissance|\bborn(?:\s+on)?|\b(?:date\s+of\s+birth|birth\s*date|dob))\s*:?\s*$"
)


def numeric_date(first: int, second: int, year: int) -> date:
    """Day first, as in French; month first only when the second number cannot be a month (03/15/2026)."""
    return date(year, first, second) if second > 12 else date(year, second, first)


def document_date(text: str, creation: str, stat: os.stat_result) -> date:
    normalized = "".join(
        character for character in unicodedata.normalize("NFKD", text.casefold())
        if not unicodedata.combining(character)
    )
    for match in CONTENT_DATE.finditer(normalized):
        if BIRTH.search(normalized[max(0, match.start() - 40):match.start()]):
            continue
        try:
            if match["iso"]:
                return date.fromisoformat(match["iso"])
            if match["year_numeric"]:
                return numeric_date(int(match["first"]), int(match["second"]), int(match["year_numeric"]))
            year = int(match["year_after"] or match["year_last"])
            month = MONTHS[match["month_after"] or match["month_first"]]
            day = int(match["day_first"] or match["day_after"])
            return date(year, month, day)
        except ValueError:
            continue
    metadata = re.match(r"^(?:D:)?(\d{4})(\d{2})(\d{2})", creation or "")
    if metadata:
        try:
            return date(*(int(part) for part in metadata.groups()))
        except ValueError:
            pass
    birth = getattr(stat, "st_birthtime", None)
    if birth is None and os.name == "nt":
        birth = stat.st_ctime
    return date.fromtimestamp(stat.st_mtime if birth is None else birth)


def find_tessdata(configured: str | None) -> str | None:
    explicit = configured or os.environ.get("TESSDATA_PREFIX")
    if explicit or os.name != "nt":
        return explicit

    # PyMuPDF's Windows discovery decodes shell output that may use an OEM code page.
    executable = shutil.which("tesseract")
    if executable:
        candidate = Path(executable).parent / "tessdata"
        if candidate.is_dir():
            return str(candidate)
    for variable in ("ProgramFiles", "ProgramFiles(x86)"):
        root = os.environ.get(variable)
        if root:
            candidate = Path(root) / "Tesseract-OCR" / "tessdata"
            if candidate.is_dir():
                return str(candidate)
    raise RuntimeError("Dossier tessdata introuvable. Définissez tessdata_dir ou TESSDATA_PREFIX.")


def add_ocr(page: pymupdf.Page, language: str, tessdata: str | None) -> str:
    tessdata = find_tessdata(tessdata)
    native = {
        (span["text"], *span["bbox"])
        for block in page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]
        for line in block["lines"]
        for span in line["spans"]
        if span["text"].strip()
    }
    textpage = page.get_textpage_ocr(language=language, dpi=300, full=False, tessdata=tessdata)
    if not native and not textpage.extractText().strip():
        textpage = page.get_textpage_ocr(language=language, dpi=300, full=True, tessdata=tessdata)

    writer = pymupdf.TextWriter(page.rect * page.derotation_matrix)
    recognized = []
    for block in textpage.extractDICT()["blocks"]:
        for line in block.get("lines", ()):
            for span in line["spans"]:
                if (span["text"], *span["bbox"]) in native or not span["text"].strip():
                    continue
                writer.append(span["origin"], span["text"], fontsize=span["size"])
                recognized.append(span["text"])
    if recognized:
        writer.write_text(page, render_mode=3)
    return "\n".join(recognized)


def read_pdf(document: pymupdf.Document, language: str, tessdata: str | None) -> tuple[str, list[str]]:
    texts = []
    warnings = []
    for page in document:
        native = page.get_text()
        texts.append(native)
        if not page.get_image_info():
            continue
        try:
            ocr = add_ocr(page, language, tessdata)
            if not ocr.strip() and not native.strip():
                raise ValueError("aucun texte reconnu")
            texts.append(ocr)
        except (pymupdf.mupdf.FzErrorBase, RuntimeError, ValueError, OSError) as error:
            warnings.append(f"OCR incomplet, page {page.number + 1} : {error}")
    return "\n".join(texts), warnings
