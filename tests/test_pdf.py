from datetime import date
import os
import unittest

from sensedoc.pdf import document_date


METADATA = date(2026, 12, 20)


class DocumentDateTest(unittest.TestCase):
    def check(self, text, expected):
        with self.subTest(text=text):
            self.assertEqual(document_date(text, "D:20261220", os.stat(__file__)), expected)

    def test_written_forms(self):
        for text in (
            "Le 15 mars 2026", "15 MARS 2026", "2026-03-15", "15/03/2026", "Paris, 15.03.2026.", "15-03-2026", "15/3/2026",
            "March 15, 2026", "March 15th, 2026", "15th March 2026", "03/15/2026",
        ):
            self.check(text, date(2026, 3, 15))
        for text in ("Le 1er mars 2026", "Le 1ᵉʳ mars 2026", "01/03/2026"):
            self.check(text, date(2026, 3, 1))

    def test_birth_dates_are_skipped(self):
        for text in (
            "Né le 4 mai 1980. Rapport du 15 mars 2026", "Née le 04/05/1980, le 15/03/2026", "Né(e) le : 04/05/1980\n15/03/2026",
            "Date de naissance : 04.05.1980\nFait le 15 mars 2026", "Born on May 4, 1980. March 15, 2026", "DOB: 1980-05-04, 2026-03-15",
        ):
            self.check(text, date(2026, 3, 15))
        self.check("Né le 4 mai 1980", METADATA)

    def test_numbers_that_are_not_dates(self):
        for text in ("31/02/2026", "15/03-2026", "192.15.03.2026", "15.03.2026.4", "115/03/2026", "15/03/20261", "15/03/26"):
            self.check(text, METADATA)


if __name__ == "__main__":
    unittest.main()
