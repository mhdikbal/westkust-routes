"""Perapian bacaan HTR dengan kamus (tools/htr_index/clean.py). Teks asli TIDAK pernah ditimpa; koreksi hanya usulan, nama dilindungi.
Ukuran mutu pada ground truth dijalankan terpisah (tools/htr_index/eval_clean.py); di sini hanya perilaku fungsi.
python3 -B -m unittest tests.test_htr_clean -v"""
import sys, unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from htr_index import clean as C  # noqa: E402

LEX = Counter({"woord": 400, "testament": 300, "gedaan": 250, "minute": 80, "deses": 60, "aengestelt": 120, "bevestigd": 90, "regenten": 200,
               "paerd": 30, "paard": 28, "radja": 500, "huijse": 70})


class TestLexicon(unittest.TestCase):
    def test_build_counts_folded_letter_tokens_only(self):
        lex = C.build_lexicon(["Het TESTAMENT van 1682, het testament; ab de", "Radja-Baros radja"])
        self.assertEqual(lex["testament"], 2)
        self.assertEqual(lex["radja"], 2)
        self.assertNotIn("1682", lex)
        self.assertNotIn("ab", lex)  # token pendek (<3) tidak dihitung

    def test_edits1_has_all_four_operations(self):
        e = C.edits1("woord")
        self.assertIn("word", e)       # hapus
        self.assertIn("wooord", e)     # sisip
        self.assertIn("woerd", e)      # ganti
        self.assertIn("woodr", e)      # tukar dua huruf bersebelahan (transposisi)
        self.assertNotIn("woord", e)


class TestSuggest(unittest.TestCase):
    def test_known_word_is_untouched(self):
        self.assertIsNone(C.suggest("testament", LEX))

    def test_unique_frequent_candidate_is_suggested(self):
        s = C.suggest("testamant", LEX)
        self.assertEqual((s["ke"], s["jarak"]), ("testament", 1))
        self.assertEqual(s["frek_ke"], 300)

    def test_ambiguous_candidates_give_no_suggestion(self):
        self.assertIsNone(C.suggest("paurd", LEX))  # paerd(30) dan paard(28) sama dekat: selisih frekuensi terlalu kecil

    def test_short_and_rare_targets_give_no_suggestion(self):
        self.assertIsNone(C.suggest("wor", LEX))     # <4 huruf
        self.assertIsNone(C.suggest("huijsz", LEX, min_freq=100))

    def test_distance_two_is_not_attempted(self):
        self.assertIsNone(C.suggest("tastamant", LEX))


class TestCleanLine(unittest.TestCase):
    def test_original_is_never_overwritten_and_suggestions_listed(self):
        r = C.clean_line("dit testamant van den woord", LEX)
        self.assertEqual(r["asli"], "dit testamant van den woord")
        self.assertEqual([(v["dari"], v["ke"]) for v in r["usulan"]], [("testamant", "testament")])
        self.assertEqual(r["rapi"], "dit testament van den woord")

    def test_case_of_first_letter_is_kept(self):
        self.assertEqual(C.clean_line("Testamant van", LEX)["rapi"], "Testament van")

    def test_name_after_role_word_is_protected(self):
        r = C.clean_line("den radja Testamant en panglima Gedann", LEX)
        self.assertEqual(r["usulan"], [])
        self.assertEqual(r["rapi"], r["asli"])

    def test_capitalized_mid_line_token_is_treated_as_name(self):
        r = C.clean_line("aldus gedaan door Testamant selve", LEX)
        self.assertEqual(r["usulan"], [])

    def test_punctuation_and_spacing_are_preserved(self):
        r = C.clean_line("Aldus gedann, en „testamant;", LEX)
        self.assertEqual(r["rapi"], "Aldus gedaan, en „testament;")


class TestScore(unittest.TestCase):
    def test_precision_harm_and_net_gain(self):
        # (token HTR, koreksi atau None, token ground truth)
        pairs = [("testamant", "testament", "testament"),   # benar
                 ("gedann", "gedaan", "gedaan"),            # benar
                 ("minuth", "minute", "minuet"),            # salah (tetap salah)
                 ("woord", "word", "woord"),                # MERUGIKAN (asli sudah benar)
                 ("deses", None, "deses"), ("xxxx", None, "yyyy")]
        s = C.score_pairs(pairs)
        self.assertEqual((s["diubah"], s["benar"], s["salah"], s["merugikan"]), (4, 2, 1, 1))
        self.assertAlmostEqual(s["presisi"], 2 / 4)
        self.assertEqual(s["bersih"], 2 - 1)  # benar - merugikan


class TestFlags(unittest.TestCase):
    """Penanda 'ragu' (bukan koreksi): token tak ada di kamus DAN jarang dalam inventaris yang sama.
    Terukur pada ground truth (500 halaman): 3,4% token ditandai, 43% di antaranya salah menurut tangan (4,8% dasar)."""

    def test_flags_unknown_and_locally_rare_tokens_only(self):
        local = Counter({"testamant": 1, "woord": 50, "kitjiel": 6})
        f = C.flag_tokens("dit testamant van woord en kitjiel gisteren", LEX, local)
        self.assertEqual([x["token"] for x in f], ["testamant", "gisteren"])
        self.assertTrue(all(x["alasan"] == "tak_di_kamus_dan_jarang_di_inventaris" for x in f))

    def test_known_word_is_never_flagged_even_if_rare_locally(self):
        self.assertEqual(C.flag_tokens("testament", LEX, Counter()), [])

    def test_short_tokens_are_not_flagged(self):
        self.assertEqual(C.flag_tokens("xyz abc", LEX, Counter()), [])

    def test_names_after_role_words_are_flagged_but_marked_as_possible_names(self):
        f = C.flag_tokens("den radja Gedann", LEX, Counter())
        self.assertEqual([(x["token"], x["mungkin_nama"]) for x in f], [("Gedann", True)])

    def test_flags_do_not_change_text(self):
        line = "dit testamant"
        C.flag_tokens(line, LEX, Counter())
        self.assertEqual(line, "dit testamant")

    def test_lexicon_roundtrip_keeps_frequencies_at_least_two(self):
        import tempfile
        lex = Counter({"woord": 5, "eenmalig": 1, "testament": 2})
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "lex.json"
            C.save_lexicon(lex, p)
            back = C.load_lexicon(p)
        self.assertEqual(dict(back), {"woord": 5, "testament": 2})
        self.assertIsNone(C.load_lexicon(Path("/tidak/ada.json")))


if __name__ == "__main__":
    unittest.main()
