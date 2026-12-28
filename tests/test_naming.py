# Les prénoms des jeux de test sont fictifs.
from datetime import date
from pathlib import Path
import tempfile
import unittest

from sensedoc.naming import detect_names, load_keywords, load_names, learn_entries, resolve_entries, semantic_name


NAMES = ["Paul", "John", "Marie", "Alice"]
DAY = date(2026, 3, 15)
KEYWORDS = ["inflation", "taux", "zone euro", "AI", "économie"]


class PeopleTest(unittest.TestCase):
    def test_one_person(self):
        people = detect_names("Note de Paul sur l'inflation.", NAMES)
        self.assertEqual(
            semantic_name(DAY, people, KEYWORDS),
            "2026 03 15 Paul inflation taux zone euro AI économie.pdf",
        )

    def test_most_cited_first(self):
        self.assertEqual(detect_names("Paul, John, John, John.", NAMES), ["John", "Paul"])

    def test_tie_keeps_first_appearance(self):
        self.assertEqual(detect_names("John, Paul, Paul, John.", NAMES), ["John", "Paul"])

    def test_more_than_three_keeps_three_most_cited(self):
        text = "Alice. Marie Marie. John John John. Paul Paul Paul Paul."
        self.assertEqual(detect_names(text, NAMES), ["Paul", "John", "Marie"])

    def test_case_ignored_and_written_as_in_list(self):
        self.assertEqual(detect_names("Merci à paul et JOHN.", NAMES), ["Paul", "John"])

    def test_whole_words_and_listed_names_only(self):
        self.assertEqual(detect_names("Rapport de Johnson.", NAMES), [])
        self.assertEqual(detect_names("Rapport de Pierre.", NAMES), [])
        self.assertEqual(detect_names("Paul", []), [])
        self.assertEqual(semantic_name(DAY, [], KEYWORDS), "2026 03 15 inflation taux zone euro AI économie.pdf")

    def test_load_names_reads_only_name(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "names.toml"
            path.write_text('[[name]]\nname = " Paul "\nvariants = ["P."]\n[[name]]\nname = "John"\n', encoding="utf-8-sig")
            self.assertEqual(load_names(path), ["Paul", "John"])
            path.write_text('[[name]]\nname = ""\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_names(path)
            path.write_text('[[author]]\nname = "Paul"\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "ancien format"):
                load_names(path)


class KeywordTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "keywords.toml"

    def test_new_keyword_appended_and_existing_lines_kept(self):
        before = '# Mes mots-clés\n[[keyword]]\nname = "inflation"\nsynonyms = ["hausse des prix"]  # garder\n'
        self.path.write_text(before, encoding="utf-8")
        keywords = load_keywords(self.path)
        chosen, added = resolve_entries(["taux", "Hausse des prix"], keywords)
        self.assertEqual((chosen, added), (["taux", "inflation"], ["taux"]))
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)
        learn_entries(added, keywords, self.path, "keyword")
        self.assertEqual(self.path.read_text(encoding="utf-8"), before + '\n[[keyword]]\nname = "taux"\n')
        self.assertEqual(load_keywords(self.path), [("inflation", ["hausse des prix"]), ("taux", [])])

    def test_bom_and_del_character(self):
        self.path.write_text('[[keyword]]\nname = "AI"\n', encoding="utf-8-sig")
        keywords = load_keywords(self.path)
        learn_entries(["a\x7fb"], keywords, self.path, "keyword")
        self.assertEqual(load_keywords(self.path), [("AI", []), ("a\x7fb", [])])

    def test_case_insensitive_match_adds_nothing(self):
        before = '[[keyword]]\nname = "AI"\nsynonyms = ["artificial intelligence"]\n'
        self.path.write_text(before, encoding="utf-8")
        self.assertEqual(
            resolve_entries(["ai", "Artificial Intelligence"], load_keywords(self.path)),
            (["AI"], []),
        )
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)

    def test_empty_file_gets_every_keyword(self):
        self.path.write_text("", encoding="utf-8")
        keywords = load_keywords(self.path)
        proposed = ["énergie", "climat", "taux", "zone euro", "AI"]
        self.assertEqual(resolve_entries(proposed, keywords), (proposed, proposed))
        learn_entries(proposed, keywords, self.path, "keyword")
        self.assertEqual(load_keywords(self.path), [(term, []) for term in proposed])
        # A keyword learnt earlier in the batch is reused, not appended twice.
        self.assertEqual(resolve_entries(["Énergie"], keywords), (["énergie"], []))


class NameTest(unittest.TestCase):
    def test_full_name(self):
        self.assertEqual(
            semantic_name(DAY, ["Paul", "John", "Marie"], KEYWORDS),
            "2026 03 15 Paul John Marie inflation taux zone euro AI économie.pdf",
        )

    def test_missing_elements_leave_single_spaces(self):
        self.assertEqual(semantic_name(DAY, [], ["seul"]), "2026 03 15 seul.pdf")
        self.assertEqual(semantic_name(DAY, ["Paul"], []), "2026 03 15 Paul.pdf")

    def test_forbidden_characters_become_spaces(self):
        self.assertEqual(semantic_name(DAY, [], ["a:b/c", " x ", "y"]), "2026 03 15 a b c x y.pdf")


if __name__ == "__main__":
    unittest.main()
