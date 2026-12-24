"""
Unit tests for seed_linimasa_events.py logic + CSV integrity.

Pure function tests (no DB) — mirrors backend/tests/test_atjeh_trade.py pattern.
Source: data/research/linimasa_events.csv (101 peristiwa suksesi/politik Atjeh,
1600-1775 -- distilasi atjeh_trade_records + docs/thesis/dr/korpus_tema_slim.csv
+ docs/CD1.pdf + docs/CD2.pdf + docs/CD3.pdf + docs/CD4.pdf + docs/CD5.pdf +
docs/CD6.pdf/Corpus Diplomaticum). Sejak Fase 1
(docs/prd/prd-linimasa-kronik-pantai-barat.md) tiap baris juga punya era_slug
(babak naratif) -- lihat ALLOWED_ERAS.
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from seed_linimasa_events import parse_row, ALLOWED_EVENT_TYPES, ALLOWED_SOURCE_DOCUMENTS, ALLOWED_ERAS, CSV_FILE


# ═══════════════════════════════════════════════════════════════════════════════
# Tests: parse_row()
# ═══════════════════════════════════════════════════════════════════════════════

class TestParseRow:
    def test_minimal_row(self):
        row = {
            "source_document": "1637", "source_page": "99", "book_page": "86",
            "event_date_raw": "10-12 Maret 1637", "year": "1637", "event_type": "suksesi",
            "ruler_actor": "Coninck van Atchijn", "title": "Raja Atjeh wafat",
            "era_slug": "klaim-awal",
            "text_asli": "de anachoda van de joncgen rapporteert dat den coninck van Atchijn overleden is",
            "notes": "",
        }
        rec = parse_row(row)
        assert rec["source_page"] == 99
        assert rec["year"] == 1637
        assert rec["event_type"] == "suksesi"
        assert rec["title"] == "Raja Atjeh wafat"
        assert rec["era_slug"] == "klaim-awal"

    def test_invalid_event_type_rejected(self):
        row = {
            "source_document": "1637", "source_page": "1", "book_page": "", "event_date_raw": "",
            "year": "", "event_type": "sideways", "ruler_actor": "", "title": "x",
            "era_slug": "klaim-awal", "text_asli": "x", "notes": "",
        }
        with pytest.raises(ValueError):
            parse_row(row)

    def test_invalid_source_document_rejected(self):
        row = {
            "source_document": "9999", "source_page": "1", "book_page": "", "event_date_raw": "",
            "year": "", "event_type": "suksesi", "ruler_actor": "", "title": "x",
            "era_slug": "klaim-awal", "text_asli": "x", "notes": "",
        }
        with pytest.raises(ValueError):
            parse_row(row)

    def test_missing_title_rejected(self):
        row = {
            "source_document": "1637", "source_page": "1", "book_page": "", "event_date_raw": "",
            "year": "", "event_type": "suksesi", "ruler_actor": "", "title": "",
            "era_slug": "klaim-awal", "text_asli": "x", "notes": "",
        }
        with pytest.raises(ValueError):
            parse_row(row)

    def test_missing_text_asli_rejected(self):
        row = {
            "source_document": "1637", "source_page": "1", "book_page": "", "event_date_raw": "",
            "year": "", "event_type": "suksesi", "ruler_actor": "", "title": "x",
            "era_slug": "klaim-awal", "text_asli": "", "notes": "",
        }
        with pytest.raises(ValueError):
            parse_row(row)

    def test_year_optional(self):
        row = {
            "source_document": "1647-1648", "source_page": "94", "book_page": "80-81",
            "event_date_raw": "sebelum Mei 1648", "year": "", "event_type": "administratif",
            "ruler_actor": "panglima van Cillida", "title": "x",
            "era_slug": "ratu-puncak", "text_asli": "x", "notes": "",
        }
        rec = parse_row(row)
        assert rec["year"] is None

    def test_invalid_era_slug_rejected(self):
        row = {
            "source_document": "1637", "source_page": "1", "book_page": "", "event_date_raw": "",
            "year": "", "event_type": "suksesi", "ruler_actor": "", "title": "x",
            "era_slug": "babak-yg-tak-ada", "text_asli": "x", "notes": "",
        }
        with pytest.raises(ValueError):
            parse_row(row)


# ═══════════════════════════════════════════════════════════════════════════════
# Tests: CSV integrity
# ═══════════════════════════════════════════════════════════════════════════════

class TestCsvIntegrity:
    @pytest.fixture(scope="class")
    def rows(self):
        assert CSV_FILE is not None and CSV_FILE.exists(), f"CSV tidak ditemukan: {CSV_FILE}"
        with CSV_FILE.open(newline="", encoding="utf-8") as f:
            return [parse_row(r) for r in csv.DictReader(f)]

    def test_has_minimum_rows(self, rows):
        assert len(rows) >= 8

    def test_all_event_types_allowed(self, rows):
        for r in rows:
            assert r["event_type"] in ALLOWED_EVENT_TYPES

    def test_all_source_documents_allowed(self, rows):
        for r in rows:
            assert r["source_document"] in ALLOWED_SOURCE_DOCUMENTS

    def test_every_row_has_source_excerpt(self, rows):
        """text_asli wajib ada -- jejak verifikasi ke sumber, tak boleh klaim tanpa bukti."""
        for r in rows:
            assert r["text_asli"] and len(r["text_asli"]) > 10

    def test_every_row_unverified_by_default(self, rows):
        for r in rows:
            assert r["confidence_flag"] == "unverified"

    def test_every_row_has_title(self, rows):
        for r in rows:
            assert r["title"], f"baris p{r['source_page']} tanpa title"

    def test_succession_arc_represented(self, rows):
        """Linimasa harus mencakup arc utama: suksesi (wafat/ratu) DAN perjanjian
        (Traktat Painan) -- bukan cuma satu jenis peristiwa."""
        types = {r["event_type"] for r in rows}
        assert "suksesi" in types
        assert "perjanjian" in types

    def test_painan_treaty_present(self, rows):
        """Traktat Painan 1663 adalah anchor event linimasa -- wajib ada, sourced
        dari source_document='1663' (corpus terpisah korpus_tema_slim.csv)."""
        painan = [r for r in rows if r["source_document"] == "1663"]
        assert len(painan) >= 3
        for r in painan:
            assert r["year"] in (1662, 1663)

    def test_korpus_tema_slim_rows_flag_different_pipeline(self, rows):
        """Baris source_document dari korpus_tema_slim.csv (1661/1663/1664/1665/1681)
        sumbernya BEDA pipeline (terjemahan Indonesia) -- notes wajib menyebut ini
        eksplisit, jangan didiamkan seolah sama dgn OCR Belanda baris lain."""
        corpus_sourced = [r for r in rows if r["source_document"] in ("1661", "1663", "1664", "1665", "1681")]
        assert len(corpus_sourced) >= 10
        for r in corpus_sourced:
            assert "SUMBER BEDA PIPELINE" in (r["notes"] or ""), \
                f"baris p{r['source_page']} ({r['source_document']}) tak menandai provenance beda pipeline"

    def test_years_ascending_or_covers_range(self, rows):
        years = [r["year"] for r in rows if r["year"] is not None]
        assert min(years) <= 1625
        assert max(years) >= 1681

    def test_1625_earliest_jurisdiction_claim_present(self, rows):
        """Klaim yurisdiksi Atjeh TERLUAS (VOC sendiri, vol.1624-1629) adalah
        event TERTUA linimasa -- sempat terlewat sesi awal, jangan lewat lagi."""
        y1625 = [r for r in rows if r["year"] == 1625]
        assert len(y1625) >= 2
        assert all(r["source_document"] == "1624-1629" for r in y1625)

    def test_barus_treaty_present(self, rows):
        """Ekstraksi 1661-1681 menemukan bukti Atjeh-Barus PERTAMA di seluruh korpus
        riset (traktat 1681) -- harus tercatat eksplisit di linimasa, bukan diabaikan."""
        barus_rows = [r for r in rows if "Barus" in r["title"] or "Barus" in (r["ruler_actor"] or "")]
        assert len(barus_rows) >= 1
        assert any(r["year"] == 1681 for r in barus_rows)

    def test_sillida_expulsion_arc_present(self, rows):
        """Arc pengusiran Atjeh dari Sillida (1664 kabur -> 1665 tuntas -> 1667
        penyerahan formal) harus lengkap, bukan cuma satu titik."""
        years_present = {r["year"] for r in rows if r["year"] is not None}
        assert 1664 in years_present
        assert 1665 in years_present
        assert 1667 in years_present

    def test_1656_1657_war_present_and_own_pipeline(self, rows):
        """Perang terbuka VOC-Atjeh 1656-57 (didistilasi dari atjeh_trade_records,
        BUKAN korpus_tema_slim.csv) harus ada, dan notes-nya TIDAK boleh salah
        ditandai 'SUMBER BEDA PIPELINE' krn ini dari pipeline OCR docs/ kita sendiri."""
        war_rows = [r for r in rows if r["source_document"] == "1656-1657"]
        assert len(war_rows) >= 5
        for r in war_rows:
            assert "SUMBER BEDA PIPELINE" not in (r["notes"] or ""), \
                f"baris p{r['source_page']} (1656-1657) salah ditandai beda pipeline -- ini dari OCR docs/ kita"

    def test_1659_peace_resolves_the_war(self, rows):
        """Perdamaian 1659 yg mengakhiri perang 1656-57 harus tercatat sbg event
        'perjanjian', bukan diam-diam hilang dari linimasa."""
        peace = [r for r in rows if r["source_document"] == "1659" and r["event_type"] == "perjanjian"]
        assert len(peace) >= 1
        assert peace[0]["year"] == 1659

    def test_all_rows_have_valid_era(self, rows):
        """Fase 1 /linimasa (docs/prd/prd-linimasa-kronik-pantai-barat.md): tiap event
        wajib punya babak (era_slug), tak boleh NULL/di luar 5 babak yg didefinisikan."""
        for r in rows:
            assert r["era_slug"] in ALLOWED_ERAS, \
                f"baris p{r['source_page']} era_slug={r['era_slug']!r} tak valid"

    def test_all_five_eras_represented(self, rows):
        """Kelima babak harus punya minimal 1 event -- babak kosong artinya
        rentang tahunnya salah dipetakan atau perlu digabung dgn babak lain."""
        eras_present = {r["era_slug"] for r in rows}
        assert eras_present == ALLOWED_ERAS

    def test_era_year_ranges_non_overlapping(self, rows):
        """Tiap event hanya boleh masuk SATU babak berbasis tahun -- pastikan tak
        ada tahun yg sama muncul di dua era_slug berbeda (rentang tumpang tindih)."""
        year_to_eras = {}
        for r in rows:
            if r["year"] is None:
                continue
            year_to_eras.setdefault(r["year"], set()).add(r["era_slug"])
        for year, eras in year_to_eras.items():
            assert len(eras) == 1, f"tahun {year} muncul di >1 era: {eras}"

    def test_cd1_treaties_present(self, rows):
        """"tim DBA sisir CD1.pdf" (2026-07-14): Corpus Diplomaticum Neerlando-
        Indicum jilid I -- 6 peristiwa baru, SUMBER KETIGA (beda dari 9 volume
        Dagh-register kami sendiri MAUPUN korpus_tema_slim.csv). Harus ada &
        dari OCR pipeline kami sendiri (bukan tag 'SUMBER BEDA PIPELINE' yg
        reserved utk korpus_tema_slim.csv)."""
        cd1_rows = [r for r in rows if r["source_document"] == "CD1"]
        assert len(cd1_rows) >= 6
        for r in cd1_rows:
            assert "SUMBER BEDA PIPELINE" not in (r["notes"] or ""), \
                f"baris p{r['source_page']} (CD1) salah ditandai beda pipeline -- CD1 tetap OCR kami sendiri"

    def test_1600_is_new_earliest_year(self, rows):
        """Traktat dagang lada pertama VOC-Atjeh (CD1, Des 1600) memundurkan
        titik AWAL linimasa dari klaim yurisdiksi 1625 -- sebelumnya event
        tertua di seluruh korpus (lihat test_1625_earliest_jurisdiction_claim_present)."""
        years = [r["year"] for r in rows if r["year"] is not None]
        assert min(years) == 1600
        y1600 = [r for r in rows if r["year"] == 1600]
        assert all(r["source_document"] == "CD1" for r in y1600)

    def test_iskandar_thani_now_sourced(self, rows):
        """Traktat CD1 Feb-Mar 1641 adalah SUMBER PRIMER PERTAMA di seluruh
        korpus riset utk identitas 'Iskander Tsani' (Iskandar Thani) sbg
        pendahulu/suami Ratu Atjeh -- sebelumnya EKSPLISIT ditolak masuk data
        krn tak tersitasi (docs/prd/prd-linimasa-kronik-pantai-barat.md §2). Baris
        yg sumbernya cuma catatan kaki editor (bukan kutipan traktat periode
        VOC langsung) wajib ditandai eksplisit di notes, bukan didiamkan
        seolah setara kutipan primer lain."""
        thani_rows = [r for r in rows if "Tsani" in r["text_asli"] or "Thani" in r["title"]]
        assert len(thani_rows) >= 1
        for r in thani_rows:
            notes = (r["notes"] or "")
            assert "CATATAN" in notes and "editor" in notes.lower(), \
                f"baris p{r['source_page']} soal Iskandar Thani wajib tandai eksplisit bahwa sumbernya catatan kaki editor"

    def test_cd2_treaties_present(self, rows):
        """"tim MLOPS dan DBA sisir CD2.pdf" (2026-07-15): Corpus Diplomaticum
        jilid II (~1655-1673), lensa tol/pajak & hadiah diplomasi -- 14
        peristiwa baru, harus tetap dari OCR pipeline kami sendiri (bukan tag
        'SUMBER BEDA PIPELINE' yg reserved utk korpus_tema_slim.csv)."""
        cd2_rows = [r for r in rows if r["source_document"] == "CD2"]
        assert len(cd2_rows) >= 14
        for r in cd2_rows:
            assert "SUMBER BEDA PIPELINE" not in (r["notes"] or ""), \
                f"baris p{r['source_page']} (CD2) salah ditandai beda pipeline -- CD2 tetap OCR kami sendiri"

    def test_cd2_complements_not_duplicates_existing_events(self, rows):
        """Baris CD2 yg berkaitan dgn event yg sudah ada dari source_document
        lain (mis. Traktat Painan 1663 dari korpus_tema_slim.csv, Sillida 1667)
        wajib ditandai eksplisit 'MELENGKAPI' di notes -- bukan didiamkan
        seolah event baru yg tak berkaitan/duplikat."""
        painan_cd2 = [r for r in rows if r["source_document"] == "CD2" and r["year"] == 1663]
        assert len(painan_cd2) >= 1
        for r in painan_cd2:
            assert "MELENGKAPI" in (r["notes"] or ""), \
                f"baris p{r['source_page']} (CD2, 1663) wajib tandai eksplisit MELENGKAPI event Traktat Painan yg sudah ada"

    def test_cd2_barus_1668_predates_1681_treaty(self, rows):
        """Traktat Barus 29 April 1668 (CD2) adalah bukti Aceh-Barus PERTAMA yg
        sesungguhnya -- 13 tahun lebih awal dari traktat Barus 1681
        (korpus_tema_slim.csv) yg sebelumnya diklaim 'bukti pertama'. Kedua
        baris harus tetap ada (bukan salah satu dihapus), tapi baris 1668
        wajib menandai eksplisit bahwa ia mendahului 1681."""
        barus_1668 = [r for r in rows if r["source_document"] == "CD2" and r["year"] == 1668
                      and "Barus" in r["title"]]
        barus_1681 = [r for r in rows if r["source_document"] == "1681"]
        assert len(barus_1668) >= 1
        assert len(barus_1681) >= 1, "baris traktat Barus 1681 (korpus_tema_slim.csv) harus tetap ada, bukan dihapus"
        assert any("1681" in (r["notes"] or "") for r in barus_1668), \
            "baris Barus 1668 wajib eksplisit sebut ia mendahului traktat 1681"

    def test_perang_damai_era_extended_to_1655(self, rows):
        """Traktat damai Perak 7 Des 1655 (CD2) masuk babak 'perang-damai' --
        era ini diperluas dari 1656 ke 1655 utk menampungnya, non-overlap dgn
        'ratu-puncak' (berakhir 1650) tetap terjaga."""
        y1655 = [r for r in rows if r["year"] == 1655]
        assert len(y1655) >= 1
        assert all(r["era_slug"] == "perang-damai" for r in y1655)

    def test_cd3_treaties_present(self, rows):
        """"tim MLOPS dan DBA sisir CD3.pdf" (2026-07-15): Corpus Diplomaticum
        jilid III (~1678-1690), volume PALING PADAT -- 18 peristiwa baru,
        harus tetap dari OCR pipeline kami sendiri (bukan tag 'SUMBER BEDA
        PIPELINE' yg reserved utk korpus_tema_slim.csv)."""
        cd3_rows = [r for r in rows if r["source_document"] == "CD3"]
        assert len(cd3_rows) >= 18
        for r in cd3_rows:
            assert "SUMBER BEDA PIPELINE" not in (r["notes"] or ""), \
                f"baris p{r['source_page']} (CD3) salah ditandai beda pipeline -- CD3 tetap OCR kami sendiri"

    def test_1690_superseded_as_latest_year_by_cd4(self, rows):
        """Suksesi radja d'Ilhier Barus (CD3, 18 Okt 1690) SEMPAT jadi titik
        AKHIR linimasa, tapi CD4 (1693-1716) memajukannya lagi -- 1690 harus
        tetap ada sbg event CD3, tapi bukan lagi tahun terbaru di korpus."""
        y1690 = [r for r in rows if r["year"] == 1690]
        assert len(y1690) >= 1
        assert all(r["source_document"] == "CD3" for r in y1690)
        years = [r["year"] for r in rows if r["year"] is not None]
        assert max(years) > 1690

    def test_pengusiran_penataan_era_extended_to_1690(self, rows):
        """Era 'pengusiran-penataan' diperluas dari 1664-1681 ke 1664-1690 utk
        menampung 18 event CD3 (1678-1690), non-overlap dgn era lain tetap
        terjaga (retak-painan berakhir 1663)."""
        y1682_1690 = [r for r in rows if r["year"] is not None and 1682 <= r["year"] <= 1690]
        assert len(y1682_1690) >= 1
        assert all(r["era_slug"] == "pengusiran-penataan" for r in y1682_1690)

    def test_cd3_grand_alliance_1680_present(self, rows):
        """Traktat aliansi umum 29 Agustus 1680 (CD3) -- temuan terbesar sesi
        CD3, menyatukan Indrapoura/Padang/Kottatenga/Sillida dalam satu
        traktat pertama kalinya -- harus tercatat eksplisit."""
        y1680 = [r for r in rows if r["source_document"] == "CD3" and r["year"] == 1680]
        assert any("Seblat" in r["title"] or "seluruh pantai barat" in r["title"] for r in y1680)

    def test_cd4_treaties_present(self, rows):
        """"tim MLOPS dan DBA sisir CD4.pdf" (2026-07-15): Corpus Diplomaticum
        jilid IV (~1693-1716), rentang & jumlah event TERBESAR sejauh ini --
        20 peristiwa baru, harus tetap dari OCR pipeline kami sendiri (bukan
        tag 'SUMBER BEDA PIPELINE' yg reserved utk korpus_tema_slim.csv)."""
        cd4_rows = [r for r in rows if r["source_document"] == "CD4"]
        assert len(cd4_rows) >= 20
        for r in cd4_rows:
            assert "SUMBER BEDA PIPELINE" not in (r["notes"] or ""), \
                f"baris p{r['source_page']} (CD4) salah ditandai beda pipeline -- CD4 tetap OCR kami sendiri"

    def test_1716_superseded_as_latest_year_by_cd5(self, rows):
        """Pembaruan traktat Indrapoera (CD4, Maret 1716) SEMPAT jadi titik
        AKHIR linimasa, tapi CD5 (1727-1741) memajukannya lagi -- 1716 harus
        tetap ada sbg event CD4, tapi bukan lagi tahun terbaru di korpus."""
        y1716 = [r for r in rows if r["year"] == 1716]
        assert len(y1716) >= 1
        assert all(r["source_document"] == "CD4" for r in y1716)
        years = [r["year"] for r in rows if r["year"] is not None]
        assert max(years) > 1716

    def test_1741_superseded_as_latest_year_by_cd6(self, rows):
        """Pembaruan aliansi Tigablas & Doeapoeloeh-Kotta (CD5, 21 Okt 1741)
        SEMPAT jadi titik AKHIR linimasa, tapi CD6 (1755-1775) memajukannya
        lagi -- 1741 harus tetap ada sbg event CD5, tapi bukan lagi tahun
        terbaru di korpus."""
        y1741 = [r for r in rows if r["year"] == 1741]
        assert len(y1741) >= 1
        assert all(r["source_document"] == "CD5" for r in y1741)
        years = [r["year"] for r in rows if r["year"] is not None]
        assert max(years) > 1741

    def test_pengusiran_penataan_era_extended_to_1716(self, rows):
        """Era 'pengusiran-penataan' diperluas lagi dari 1664-1690 ke 1664-1716
        utk menampung 20 event CD4 (1693-1716), non-overlap dgn era lain tetap
        terjaga."""
        y1691_1716 = [r for r in rows if r["year"] is not None and 1691 <= r["year"] <= 1716]
        assert len(y1691_1716) >= 1
        assert all(r["era_slug"] == "pengusiran-penataan" for r in y1691_1716)

    def test_cd4_nias_expedition_present(self, rows):
        """Ekspedisi vaandrig Johannes Sas (1693) MELUAS ke pulau Nias -- 7
        traktat aliansi terpisah, jangkauan geografis terjauh utara di
        seluruh korpus kami -- harus tercatat eksplisit."""
        nias_rows = [r for r in rows if r["source_document"] == "CD4" and "Nias" in r["title"] + (r["ruler_actor"] or "")]
        assert len(nias_rows) >= 5

    def test_cd4_priaman_longest_relapse_present(self, rows):
        """Priaman dkk relaps ke Aceh ~20 tahun sebelum ditundukkan ulang 1712
        (CD4) -- jeda relaps terlama tercatat dlm seluruh siklus westkust,
        harus tercatat eksplisit di notes."""
        priaman_1712 = [r for r in rows if r["source_document"] == "CD4" and r["year"] == 1712]
        assert len(priaman_1712) >= 1
        assert any("Atchin" in r["text_asli"] or "Aetchin" in r["text_asli"] for r in priaman_1712)

    def test_cd5_treaties_present(self, rows):
        """"tim MLOPS dan DBA sisir CD5.pdf" (2026-07-15): Corpus Diplomaticum
        jilid V (~1727-1741), volume PALING SEDIKIT konten westkust/Aceh
        sejauh ini -- 4 peristiwa baru, harus tetap dari OCR pipeline kami
        sendiri (bukan tag 'SUMBER BEDA PIPELINE' yg reserved utk
        korpus_tema_slim.csv)."""
        cd5_rows = [r for r in rows if r["source_document"] == "CD5"]
        assert len(cd5_rows) >= 4
        for r in cd5_rows:
            assert "SUMBER BEDA PIPELINE" not in (r["notes"] or ""), \
                f"baris p{r['source_page']} (CD5) salah ditandai beda pipeline -- CD5 tetap OCR kami sendiri"

    def test_pengusiran_penataan_era_extended_to_1741(self, rows):
        """Era 'pengusiran-penataan' diperluas lagi dari 1664-1716 ke 1664-1741
        utk menampung 4 event CD5 (1727-1741), non-overlap dgn era lain tetap
        terjaga."""
        y1717_1741 = [r for r in rows if r["year"] is not None and 1717 <= r["year"] <= 1741]
        assert len(y1717_1741) >= 1
        assert all(r["era_slug"] == "pengusiran-penataan" for r in y1717_1741)

    def test_cd5_1740_rebellion_context_present(self, rows):
        """Pemberontakan besar 1740 (Paoeh/Kotta-Tengah/Priaman di bawah Abdul
        Jalil, VOC lepas benteng Priaman) adalah konteks traktat CD5 21 Okt
        1741 -- harus tercatat eksplisit di notes."""
        y1741 = [r for r in rows if r["source_document"] == "CD5" and r["year"] == 1741]
        assert len(y1741) >= 1
        assert any("Abdul Jalil" in (r["notes"] or "") for r in y1741)

    def test_cd6_treaties_present(self, rows):
        """"tim MLOPS dan DBA sisir CD6.pdf" (2026-07-15): Corpus Diplomaticum
        jilid VI (~1755-1775) -- 8 peristiwa baru, harus tetap dari OCR
        pipeline kami sendiri (bukan tag 'SUMBER BEDA PIPELINE' yg reserved
        utk korpus_tema_slim.csv)."""
        cd6_rows = [r for r in rows if r["source_document"] == "CD6"]
        assert len(cd6_rows) >= 8
        for r in cd6_rows:
            assert "SUMBER BEDA PIPELINE" not in (r["notes"] or ""), \
                f"baris p{r['source_page']} (CD6) salah ditandai beda pipeline -- CD6 tetap OCR kami sendiri"

    def test_1775_was_latest_year_before_eic_1784(self, rows):
        """Penutupan loge Baros (CD6, 23 Jan 1775) memajukan titik AKHIR
        linimasa dari 1741 ke 1775 -- peristiwa TERBARU di korpus SEBELUM
        rangkaian EIC 1781-84 (kathirithamby-1965) ditemukan sesi 2026-07-25."""
        y1775 = [r for r in rows if r["year"] == 1775]
        assert y1775
        assert all(r["source_document"] == "CD6" for r in y1775)

    def test_1793_is_new_latest_year_superseding_1784(self, rows):
        """Klaster akhir VOC 1791-1793 (3985, 3962, netscher-1881) memperbarui
        titik TERBARU dari 1784 menjadi 1793, sementara restorasi 1784 tetap ada."""
        years = [r["year"] for r in rows if r["year"] is not None]
        assert max(years) == 1793
        y1784 = [r for r in rows if r["year"] == 1784]
        assert y1784 and all(r["source_document"] == "kathirithamby-1965" for r in y1784)
        y1793 = [r for r in rows if r["year"] == 1793]
        assert {r["source_document"] for r in y1793} == {"3985", "netscher-1881"}

    def test_pengusiran_penataan_era_extended_to_1775(self, rows):
        """Era 'pengusiran-penataan' diperluas lagi dari 1664-1741 ke 1664-1775
        utk menampung 8 event CD6 (1755-1775), non-overlap dgn era lain tetap
        terjaga."""
        y1742_1775 = [r for r in rows if r["year"] is not None and 1742 <= r["year"] <= 1775]
        assert len(y1742_1775) >= 1
        assert all(r["era_slug"] == "pengusiran-penataan" for r in y1742_1775)

    def test_cd6_1755_renewal_campaign_present(self, rows):
        """Rangkaian renovasi besar Feb 1755-Jan 1756 (~30 negeri westkust,
        dipicu kekhawatiran aktivitas Inggris) adalah temuan pembuka CD6 --
        harus tercatat eksplisit di notes."""
        y1755 = [r for r in rows if r["source_document"] == "CD6" and r["year"] == 1755]
        assert len(y1755) >= 3
        assert any("RENOVASI BESAR" in (r["notes"] or "") for r in y1755)

    # ═══════════════════════════════════════════════════════════════════════
    # Fase 2 roster (docs/prd/prd-atlas-power-model-fase2-roster.md): Koto
    # Tangah & Pauh masuk roster fort SEBAGAI 2 FORT TERPISAH (bukan digabung
    # "Paoeh/Kotta-tengah"), lihat memory project_padang_hinterland_gaps.
    # ═══════════════════════════════════════════════════════════════════════

    def test_fase2_kotatengah_1680_liberated_from_aceh(self, rows):
        """CD3 traktat CDXXXVIII (1680): ekspedisi Laurens Pit bebaskan Paoeh
        & Kotta-tengah dari 'kekerasan Atjeh' -- fort_name=Koto Tangah (bukan
        Pauh, krn Koto Tangah = titik pesisir/portal yg jadi representasi
        gabungan event ini per buku Padang Abad XVII-XVIII hlm 237)."""
        r = next(r for r in rows if r["source_document"] == "CD3" and r["year"] == 1680
                  and "Kotta-tengah" in r["title"])
        assert r["fort_name"] == "Koto Tangah"
        assert r["dominion_status"] == "voc_alliance"

    def test_fase2_kotatengah_1682_pardoned(self, rows):
        """CD3 traktat CDLXIII (1682): Kotta-tengah minta ampun & diterima
        kembali -- siklus pemberontakan-pengampunan, status kembali
        voc_alliance."""
        r = next(r for r in rows if r["source_document"] == "CD3" and r["year"] == 1682
                  and "Kotta-tengah" in r["title"])
        assert r["fort_name"] == "Koto Tangah"
        assert r["dominion_status"] == "voc_alliance"

    def test_fase2_pauh_1716_non_aceh_conflict(self, rows):
        """CD4 traktat DCCXV (1716): Paoeh ditundukkan krn dukung Sultan
        Minangkabau (radja Gagar Alam) -- BUKAN konflik Aceh, jadi
        dominion_status='internal_conflict' bukan 'relapse_aceh'. fort_name
        Pauh (bukan Koto Tangah -- nagari berbeda per buku hlm 237)."""
        r = next(r for r in rows if r["source_document"] == "CD4" and r["year"] == 1716)
        assert r["fort_name"] == "Pauh"
        assert r["dominion_status"] == "internal_conflict"

    def test_fase2_kotatengah_book_timeline_present(self, rows):
        """Buku 'Padang Abad XVII-XVIII' (Yusri/Deddy Arsya, 2024) hlm 237-238
        beri 7 event Koto Tangah tambahan (1660-1755) di luar 2 event CD3 yg
        sudah ada -- sumber sekunder-akademik, bukan korpus arsip primer CD/
        Daghregister, jadi source_document terpisah agar tak dikira OCR CD
        kami sendiri. Difilter exclude tag 'monopoli-garam' -- baris itu
        JUGA source_document='buku-padang-1718' tapi thread narasi beda
        (perang garam 1727-1760), ditambahkan sesi terpisah."""
        book_rows = [r for r in rows if r["source_document"] == "buku-padang-1718"
                     and "monopoli-garam" not in (r["tags"] or [])]
        assert len(book_rows) == 7
        assert all(r["fort_name"] == "Koto Tangah" for r in book_rows)
        years = sorted(r["year"] for r in book_rows)
        assert years == [1660, 1665, 1670, 1671, 1705, 1712, 1755]

    def test_fase2_kotatengah_1670_rebellion_not_aceh(self, rows):
        """Maret 1670: Koto Tangah 'melepaskan beban ketaatan' -- pemberontakan
        umum thd VOC, TIDAK disebut terkait Aceh di sumber (beda dari relaps
        1665 yg eksplisit dihasut Aceh) -- dominion_status='internal_conflict',
        bukan 'relapse_aceh', konsisten pola id CD4/1716 Pauh."""
        r = next(r for r in rows if r["source_document"] == "buku-padang-1718" and r["year"] == 1670)
        assert r["dominion_status"] == "internal_conflict"
        assert r["event_type"] == "konflik"

    def test_fase2_kotatengah_1660_in_retak_painan_era(self, rows):
        """1660 sudah dipakai 4 baris existing dgn era_slug='retak-painan' --
        baris baru thn sama WAJIB era sama, jangan sampai satu tahun
        terpecah ke 2 era (lihat test_era_year_ranges_non_overlapping)."""
        r = next(r for r in rows if r["source_document"] == "buku-padang-1718" and r["year"] == 1660)
        assert r["era_slug"] == "retak-painan"

    # ═══════════════════════════════════════════════════════════════════════
    # Fase 2 roster, sisa 4 entitas: Nias (1 titik agregat per rekomendasi PRD
    # -- 7 negeri beda tapi 1 fort_id), Natal, Singkil, Sorkam.
    # ═══════════════════════════════════════════════════════════════════════

    def test_fase2_nias_seven_negeri_one_aggregate_fort(self, rows):
        """PRD Fase 2 §3 Opsi A: Nias 1 titik agregat (bukan 7 titik per
        negeri) -- ke-7 baris CD4 ekspedisi Sas 1693 semua fort_name='Nias',
        tapi title tiap baris TETAP granular per negeri (Sillibo, Nay &
        Lambara, dst) -- resolusi geografis tak hilang, cuma dominion pin
        digabung 1 titik."""
        nias_rows = [r for r in rows if r["source_document"] == "CD4" and r["year"] == 1693
                     and r["event_type"] in ("konflik", "perjanjian")
                     and any(k in r["title"] for k in
                             ("Sillibo", "Nay & Lambara", "Malakerre", "Hinako-Maros",
                              "Lahomi & Laoesa", "Gunung Jarroe", "Gomboe"))]
        assert len(nias_rows) == 7
        assert all(r["fort_name"] == "Nias" for r in nias_rows)
        assert all(r["dominion_status"] == "voc_alliance" for r in nias_rows)
        # granularitas negeri tetap ada di title, bukan diseragamkan
        titles = {r["title"] for r in nias_rows}
        assert len(titles) == 7

    def test_fase2_singkil_1672_and_1681(self, rows):
        """CD2/CD3: Singkil lepas dari Aceh (1672), lalu relaps & diusir lagi
        (1681) -- pola pelepasan-berantai, dominion_status voc_alliance di
        keduanya (event MENCATAT hasil pelepasan, bukan momen relapsnya)."""
        r1672 = next(r for r in rows if r["source_document"] == "CD2" and r["year"] == 1672)
        assert r1672["fort_name"] == "Singkil"
        assert r1672["dominion_status"] == "voc_alliance"

        r1681 = next(r for r in rows if r["source_document"] == "CD3" and r["year"] == 1681
                      and "Singkil" in r["title"])
        assert r1681["fort_name"] == "Singkil"
        assert r1681["dominion_status"] == "voc_alliance"

    def test_fase2_sorkam_1693_non_aceh_mediation(self, rows):
        """CD4 (1693): VOC+Barus menengahi sengketa internal Kolang-Sorkam
        (radja Goenong/Mainiatai vs Gadon/Mantoga) -- notes eksplisit 'BUKAN
        konflik Aceh' -- dominion_status='internal_conflict', konsisten pola
        Pauh 1716."""
        r = next(r for r in rows if r["source_document"] == "CD4" and r["year"] == 1693
                  and "Sorkam" in r["title"])
        assert r["fort_name"] == "Sorkam"
        assert r["dominion_status"] == "internal_conflict"

    def test_fase2_natal_1760_two_stage_transition(self, rows):
        """CD6 1760: 2 event berurutan sama tahun -- id97 (Prancis rebut dari
        Inggris, transisi ke penguasa lokal) MASIH 'foreign_orbit' (belum
        resmi VOC), id98 (resmi kembali ke VOC) baru 'voc_alliance'. Jangan
        samakan keduanya jadi voc_alliance -- kehilangan nuansa 2-tahap."""
        r97 = next(r for r in rows if r["source_document"] == "CD6" and r["year"] == 1760
                    and "Prancis rebut" in r["title"])
        assert r97["fort_name"] == "Natal"
        assert r97["dominion_status"] == "foreign_orbit"

        r98 = next(r for r in rows if r["source_document"] == "CD6" and r["year"] == 1760
                    and "resmi kembali ke VOC" in r["title"])
        assert r98["fort_name"] == "Natal"
        assert r98["dominion_status"] == "voc_alliance"

    def test_fase2_all_15_events_now_have_fort_id_ready(self, rows):
        """Sanity check keseluruhan Fase 2 (docs/prd/prd-atlas-power-model-
        fase2-roster.md §2): 15 event asli PRD (Nias 7 + Natal 2 + Singkil 2
        + Paoeh/Kotta-tengah 3 + Sorkam 1) semua HARUS py fort_name terisi
        sekarang -- tak ada satu pun tersisa fort_name=None dari daftar itu."""
        fase2_fort_names = {"Nias", "Natal", "Singkil", "Sorkam", "Koto Tangah", "Pauh"}
        matched = [r for r in rows if r["fort_name"] in fase2_fort_names]
        assert len(matched) >= 17  # 15 PRD asli + 7 tambahan buku - 5 double count aman (>=)

    # ═══════════════════════════════════════════════════════════════════════
    # Perang monopoli garam VOC (1727-1760): buku "Padang Abad XVII-XVIII"
    # hlm 91-95 (narasi lengkap, tanggal presisi) + GM-New (AutoRecovered).docx
    # (cross-validasi "Deel 9/10, GS 205/250"). Kandidat Loop 3 (kejut-
    # eksternal) Model 5 System Dynamics -- lihat memory
    # project_padang_hinterland_gaps.
    # ═══════════════════════════════════════════════════════════════════════

    def test_garam_1738_ulakan_kotatengah_refineries_destroyed(self, rows):
        """~1737/38: pabrik garam Ulakan & Koto Tangah dihancurkan 26 tentara
        Eropa + 27 Bugis -- cocok GM-New 'Deel 10, 1737-1743, GS 250'. Bukan
        konflik Aceh (ekonomi VOC vs rakyat) -- internal_conflict, konsisten
        pola Koto Tangah 1670."""
        r = next(r for r in rows if r["source_document"] == "buku-padang-1718"
                  and "Ulakan" in r["title"] and "garam" in r["title"].lower())
        assert r["fort_name"] == "Koto Tangah"
        assert r["dominion_status"] == "internal_conflict"
        assert r["year"] == 1738

    def test_garam_1740_raja_ibrahim_tiku_killed(self, rows):
        """Akhir 1740: Raja Ibrahim (penghulu kepala Tiku, dalang penyulingan
        garam ilegal Antokan/Labuan/Masang) dibunuh di Nagari Durian Gadang
        oleh suruhan Raja Kinali -- akhiri gelombang pertama perang garam."""
        r = next(r for r in rows if r["source_document"] == "buku-padang-1718"
                  and "Raja Ibrahim" in r["title"] and "Tiku" not in r["title"])
        assert r["fort_name"] == "Tiku"
        assert r["dominion_status"] == "internal_conflict"
        assert r["year"] == 1740
        assert "Durian Gadang" in r["text_asli"]

    def test_garam_voc_policy_events_no_single_fort(self, rows):
        """3 keputusan kebijakan VOC lintas-westkust (longgarkan monopoli
        1751, tutup pelayaran bebas 4 Des 1759, tegaskan monopoli 25 Mar
        1760) -- BUKAN peristiwa 1 fort, fort_name=None konsisten pola
        'klaim Aceh umum' (PRD §5 Non-Goals), tapi confidence_flag tetap
        unverified & text_asli tetap wajib ada."""
        garam_policy = [r for r in rows if r["source_document"] == "buku-padang-1718"
                        and r["year"] in (1751, 1759, 1760)]
        assert len(garam_policy) == 3
        assert all(r["fort_name"] is None for r in garam_policy)
        assert all(r["text_asli"] for r in garam_policy)

    def test_garam_1760_monopoly_confirmed_date_precise(self, rows):
        """25 Maret 1760: Batavia tegaskan monopoli garam penuh -- tanggal
        presisi (bukan cuma tahun), harus tercermin di event_date_raw."""
        r = next(r for r in rows if r["source_document"] == "buku-padang-1718" and r["year"] == 1760)
        assert "25 Maret 1760" in r["event_date_raw"] or "25 maart 1760" in r["event_date_raw"].lower()

    # ═══════════════════════════════════════════════════════════════════════
    # Memoar Vogel (~1690, docs/bsb10468472.txt): Sultan Mametchia Inderapoura
    # membelot VOC ke Inggris 1686 -- isi celah 1664-1716 Inderapura.
    # ═══════════════════════════════════════════════════════════════════════

    def test_vogel_inderapura_1686_defection_present(self, rows):
        """1686: Sultan Mametchia Inderapoura membelot VOC ke perlindungan
        Inggris (Komandan Joan van Leene otoriter/tak bantu) -- fort_name
        Inderapura (sudah di roster), dominion_status='foreign_orbit' (BUKAN
        relapse_aceh -- ini soal Inggris, bukan Aceh)."""
        r = next(r for r in rows if r["source_document"] == "buku-vogel-1690" and r["year"] == 1686)
        assert r["fort_name"] == "Inderapura"
        assert r["dominion_status"] == "foreign_orbit"
        assert "Mametchia" in r["title"] or "Mametchia" in r["text_asli"]

    def test_vogel_inderapura_1686_fills_gap_before_1716(self, rows):
        """1686 mengisi celah 1664-1716 Inderapura -- bukan duplikat event
        1716 (CD4) yg sudah ada, yg soal KEMBALI ke VOC, bukan momen
        membelotnya. Kedua event harus co-exist, BUKAN saling menggantikan."""
        inderapura = sorted([r for r in rows if r["fort_name"] == "Inderapura"], key=lambda r: r["year"])
        years = [r["year"] for r in inderapura]
        assert 1686 in years
        assert 1716 in years
        r1716 = next(r for r in inderapura if r["year"] == 1716)
        assert r1716["source_document"] == "CD4"
        assert r1716["dominion_status"] == "voc_alliance"

    def test_painan_1687_dominion_status_now_filled(self, rows):
        """Baris Painan 1687 (CD3, SUDAH ADA sblm sesi ini) py dominion_status
        kosong -- diisi voc_alliance (Pangeran Minangkabau batalkan konsesi
        tanah Inggris di Painan, cross-referenced tanggal dekat dgn 'April
        1687' versi Vogel soal Tello-Pongassan, TAPI sumber utama tetap CD3
        yg sudah ada, bukan diganti jadi buku-vogel-1690).

        Filter source_document eksplisit krn Painan/1687 SEKARANG py >1 baris
        (CD3 23 Jan + buku-vogel-1690 26-27 Jan Radja doa Selas) -- next() tanpa
        filter ini akan matching baris yg salah (pola bug yg sudah berulang,
        lihat feedback_sisir_semua_titik_pemakaian)."""
        r = next(r for r in rows if r["fort_name"] == "Painan" and r["year"] == 1687
                 and r["source_document"] == "CD3")
        assert r["dominion_status"] == "voc_alliance"

    # ═══════════════════════════════════════════════════════════════════════
    # Sisir penuh buku Vogel (2026-07-24): rangkaian reconquest 1686-87 pasca
    # defeksi Mametchia, siklus hancur-ampun Koto Tangah, preseden monopoli
    # garam Bayang 1687 -- lihat memory project_vogel_full_survey_sillida_mine.
    # ═══════════════════════════════════════════════════════════════════════

    def test_koto_tangah_1678_destroyed_new_datapoint(self, rows):
        """Vogel (Anhang, baris ~23486) sebut Cotatenga (=Koto Tangah, cocok
        nama dgn CD3/1682 'Kotta-tengah') diratakan VOC pada 1670,1678,1682,
        1686 krn 'vielfältigen Meineydes' (ingkar traktat berulang). Data
        existing cuma py 1670 & 1682 -- 1678 titik data BARU, isi celah."""
        r = next(r for r in rows if r["fort_name"] == "Koto Tangah"
                 and r["source_document"] == "buku-vogel-1690" and r["year"] == 1678)
        assert r["dominion_status"] == "internal_conflict"
        assert r["text_asli"]

    def test_koto_tangah_1686_destroyed_new_datapoint(self, rows):
        """Titik ke-2 dari daftar siklus Vogel yg sama (1670,1678,1682,1686)
        -- 1686 mengisi celah dokumenter besar Koto Tangah 1682->1705."""
        r = next(r for r in rows if r["fort_name"] == "Koto Tangah"
                 and r["source_document"] == "buku-vogel-1690" and r["year"] == 1686)
        assert r["dominion_status"] == "internal_conflict"

    def test_koto_tangah_siklus_has_four_destruction_years(self, rows):
        """Sanity check gabungan: setelah tambahan Vogel, siklus hancur Koto
        Tangah harus mencakup ke-4 tahun yg Vogel sebut eksplisit."""
        kt_years = {r["year"] for r in rows if r["fort_name"] == "Koto Tangah"}
        assert {1670, 1678, 1682, 1686}.issubset(kt_years)

    def test_koto_tangah_1682_note_references_pouti_execution(self, rows):
        """Vogel tambahkan detail dramatis ke tahun 1682 yg SUDAH ada di CD3
        (10 utusan minta ampun): Gubernur Pouti ditangkap-tipu & dipenggal di
        Padang th 1682 krn pengkhianatan. Dicatat sbg CATATAN TAMBAHAN di baris
        CD3 existing (bukan baris terpisah, bukan mengganti framing existing)."""
        r = next(r for r in rows if r["fort_name"] == "Koto Tangah"
                 and r["source_document"] == "CD3" and r["year"] == 1682)
        assert "Pouti" in r["notes"]

    def test_painan_1686_batang_capas_retaken_from_english(self, rows):
        """1 September 1686: VOC serbu & rebut kembali benteng Inggris di
        Batang Capas (sudah teratribusi ke fort Painan di roster existing,
        cross-ref sesi Fase 2). Peristiwa TERPISAH dari defeksi Inderapura
        1686 -- fort_name beda (Painan, bukan Inderapura)."""
        r = next(r for r in rows if r["fort_name"] == "Painan"
                 and r["source_document"] == "buku-vogel-1690" and r["year"] == 1686)
        assert r["dominion_status"] == "voc_alliance"
        assert "Capas" in r["title"] or "Capas" in r["text_asli"]

    def test_painan_1687_radja_doa_selas_captured(self, rows):
        """26-27 Januari 1687: Radja doa Selas (pemimpin Sapoelo Boabandaers
        yg 'aufs neue abtrünnig') ditangkap di sekitar Painan/Sillida.
        Peristiwa TERPISAH dari CD3/23-Jan-1687 (pembatalan konsesi Inggris
        oleh Pangeran Minangkabau) -- 2 baris Painan/1687 co-exist."""
        r = next(r for r in rows if r["fort_name"] == "Painan"
                 and r["source_document"] == "buku-vogel-1690" and r["year"] == 1687)
        assert r["dominion_status"] == "voc_alliance"
        assert "Selas" in r["title"] or "Selas" in r["text_asli"]

    def test_bayang_1687_salt_monopoly_precedent(self, rows):
        """~Juli 1687: VOC hancurkan SEMUA penyulingan garam pesisir Provinsi
        Bayangh, paksa beli garam dari Comptoir Padang -- PRESEDEN 51 tahun
        sblm event monopoli-garam 1738 yg sudah ada (Koto Tangah/Ulakan).
        Mengisi celah dokumenter Bayang 1679->1755."""
        r = next(r for r in rows if r["fort_name"] == "Bayang"
                 and r["source_document"] == "buku-vogel-1690" and r["year"] == 1687)
        assert r["dominion_status"] == "voc_alliance"
        assert "monopoli-garam" in (r["tags"] or [])
        assert "Sals" in r["text_asli"] or "garam" in r["title"].lower()

    # ═══════════════════════════════════════════════════════════════════════
    # Arsip EIC (2026-07-24): BL_IOR_G_35_198, surat York Fort 18/22 Sept
    # 1686 -- cross-validasi independen thd Painan/1686/buku-vogel-1690.
    # ═══════════════════════════════════════════════════════════════════════

    def test_eic_letter_batang_capas_english_perspective(self, rows):
        """Surat York Fort (EIC/Inggris) 18-22 Sept 1686 -- sisi Inggris dari
        peristiwa yg sama yg direkam Vogel (VOC serbu Batang Capas 1 Sept
        1686). Ditulis PERSIS beberapa minggu sesudahnya, dari sisi kalah."""
        r = next(r for r in rows if r["fort_name"] == "Painan"
                 and r["source_document"] == "eic-bl-ior-g35" and r["year"] == 1686)
        assert r["dominion_status"] == "voc_alliance"
        assert "Capas" in r["title"] or "Capas" in r["text_asli"]
        assert "Manacabo" in r["text_asli"] or "Manacabo" in r["title"]

    def test_eic_letter_coexists_with_vogel_batang_capas_row(self, rows):
        """2 baris Painan/1686 soal Batang Capas HARUS co-exist -- Vogel
        (Jerman, sisi VOC) vs EIC (Inggris, sisi Inggris), bukan saling
        menggantikan. Beda dari row Painan/1687/CD3 (23 Jan, event lain)."""
        painan_1686 = [r for r in rows if r["fort_name"] == "Painan" and r["year"] == 1686]
        sources = {r["source_document"] for r in painan_1686}
        assert {"buku-vogel-1690", "eic-bl-ior-g35"}.issubset(sources)

    # ═══════════════════════════════════════════════════════════════════════
    # GM volume 04/05 (2026-07-24): sisir gm_corpus_filtered_1660_1789.csv,
    # cross-corroborasi Vogel + temuan baru Koto Tangah 1676, Bayang 1687,
    # Inderapura ~1688 (rumor simpang siur, dicatat sbg ketidakpastian).
    # ═══════════════════════════════════════════════════════════════════════

    def test_koto_tangah_1676_attack_on_padang(self, rows):
        """Juni 1676: Koto Tangah + Pauh serang Padang; Sire Narra (Gubernur
        Sillida) dituduh korespondensi rahasia dukung 'Nachoda Poety' --
        kemungkinan besar = Gouverneur Pouti yg dieksekusi 1682 (CD3)."""
        r = next(r for r in rows if r["fort_name"] == "Koto Tangah"
                 and r["source_document"] == "gm-vol04-05" and r["year"] == 1676)
        assert r["dominion_status"] == "internal_conflict"
        assert "Poety" in r["text_asli"] or "Poety" in r["notes"]

    def test_koto_tangah_1676_fills_gap_before_1678(self, rows):
        """1676 mengisi celah baru di siklus Koto Tangah (1671->1678),
        beda dari 4 tahun perusakan yg sudah dikonfirmasi Vogel (1670,1678,
        1682,1686) -- 1676 muncul dari sumber GM independen, bukan Vogel."""
        kt_years = {r["year"] for r in rows if r["fort_name"] == "Koto Tangah"}
        assert 1676 in kt_years

    def test_bayang_1687_radja_itam_contract(self, rows):
        """22 Desember 1687: traktat Radja Itam/Hitam + 12 penghulu Bayang
        dgn komisaris Lobs -- co-exist dgn row Bayang/1687/buku-vogel-1690
        (monopoli garam, ~10 Juli) krn source & substansi beda."""
        r = next(r for r in rows if r["fort_name"] == "Bayang"
                 and r["source_document"] == "gm-vol04-05" and r["year"] == 1687)
        assert r["dominion_status"] == "voc_alliance"
        assert "Itam" in r["title"] or "Itam" in r["text_asli"] or "Hitam" in r["text_asli"]

    def test_inderapura_1688_uncertain_mametchia_fate(self, rows):
        """~1688: rumor simpang siur soal nasib Mametchia (lari ke gunung
        diganti Radja Boedjang, ATAU berdamai dgn Majutte) -- HARUS dicatat
        sbg ketidakpastian eksplisit, bukan salah satu versi dipilih jadi
        fakta tunggal."""
        r = next(r for r in rows if r["fort_name"] == "Inderapura"
                 and r["source_document"] == "gm-vol04-05" and r["year"] == 1688)
        assert r["dominion_status"] == "internal_conflict"
        assert "Boedjang" in r["text_asli"] or "Boedjang" in r["notes"]
        assert "rumor" in r["notes"].lower() or "gerugten" in r["text_asli"].lower()

    def test_inderapura_1688_fills_gap_between_1686_and_1716(self, rows):
        """Mengisi celah antara defeksi 1686 (buku-vogel-1690) & kembali ke
        VOC 1716 (CD4) -- selama ini dianggap 1 lompatan lurus."""
        inderapura_years = sorted(r["year"] for r in rows if r["fort_name"] == "Inderapura")
        assert 1686 in inderapura_years
        assert 1688 in inderapura_years
        assert 1716 in inderapura_years

    def test_pauh_1683_nankajo_boekit_unrest(self, rows):
        """1683: Radja Nankajo wafat & Radja Boekit dibunuh (keduanya
        'gevlughte onrustige instrumenten en stokebranders') -- Pauwers
        (penduduk Pauh) terpecah dari boschloopers (pemberontak hutan).
        Titik ke-2 sejarah Pauh, 33 tahun sblm satu2nya event existing (1716)."""
        r = next(r for r in rows if r["fort_name"] == "Pauh"
                 and r["source_document"] == "gm-vol04-05" and r["year"] == 1683)
        assert r["dominion_status"] == "internal_conflict"
        assert "Nankajo" in r["text_asli"] or "Boekit" in r["text_asli"]

    def test_pauh_1683_predates_1716_event(self, rows):
        pauh_years = sorted(r["year"] for r in rows if r["fort_name"] == "Pauh")
        assert 1683 in pauh_years
        assert 1716 in pauh_years

    def test_tiku_joannes_sas_murdered(self, rows):
        """Vaandrig Joannes Sas -- tokoh ekspedisi Nias Jan-Mei 1693 (sudah
        py 7 traktat di data proyek, project_nias_1693_gap_evidence) --
        jadi resident Priaman lalu dibunuh di Tiku, tak lama kemudian
        (catatan editorial RGP, tahun tak presisi)."""
        r = next(r for r in rows if r["fort_name"] == "Tiku"
                 and r["source_document"] == "gm-vol04-05")
        assert r["dominion_status"] == "internal_conflict"
        assert "Sas" in r["text_asli"] or "Sas" in r["title"]

    # ═══════════════════════════════════════════════════════════════════════
    # Kampanye reconquest 1687 (Vogel) yg SEMPAT ditunda krn tak py fort match
    # -- lihat project_vogel_full_survey_sillida_mine. Batoe Bannaw pakai
    # pola fort_name=None (sama spt event kebijakan garam VOC-wide existing);
    # Tello-Pongassan/Moero Lagan diarahkan ke Painan (anchor Sapoelo
    # Boabandaars, sama pola dgn row Painan/1685/CD3 existing).
    # ═══════════════════════════════════════════════════════════════════════

    def test_batoe_bannaw_no_single_fort(self, rows):
        """26-27 Feb 1687: VOC usir 'sarang perompak' Batoe Bannaw yg
        ganggu jalur emas Songy Abou->Padang -- bukan soal status 1 fort,
        fort_name=None (pola sama garam_voc_policy_events)."""
        r = next(r for r in rows if r["source_document"] == "buku-vogel-1690"
                 and r["year"] == 1687 and "Bannaw" in r["title"])
        assert r["fort_name"] is None
        assert r["dominion_status"] is None

    # ═══════════════════════════════════════════════════════════════════════
    # Lancaster (1602, docs/The voyages of Sir James Lancaster.docx, ed.
    # William Foster/Hakluyt Society 1940): akun Inggris paling awal soal
    # Priaman, 55 th sblm event Pariaman tertua yg sudah ada (1657).
    # ═══════════════════════════════════════════════════════════════════════

    def test_pariaman_1602_lancaster_earliest_account(self, rows):
        """Nov 1602: armada Lancaster (pelayaran EIC pertama) singgah di
        Priaman, temukan kapal Susan sudah lebih dulu muat lada+cengkeh --
        akun tertua Pariaman di seluruh korpus (55 th sblm 1657 existing)."""
        r = next(r for r in rows if r["fort_name"] == "Pariaman"
                 and r["source_document"] == "lancaster-1601-1603")
        assert r["year"] == 1602
        assert "Manangcabo" in r["text_asli"] or "Susan" in r["text_asli"]

    def test_pariaman_1602_predates_1657_existing(self, rows):
        pariaman_years = sorted(r["year"] for r in rows if r["fort_name"] == "Pariaman")
        assert pariaman_years[0] == 1602
        assert 1657 in pariaman_years

    # ═══════════════════════════════════════════════════════════════════════
    # EIC rebut Padang 1781-85 (Kathirithamby 1965 + surat Botham 1781) --
    # celah besar: Padang selama ini dianggap "selalu voc_alliance" sepanjang
    # korpus, ternyata ada ~4 tahun kekuasaan EIC penuh.
    # ═══════════════════════════════════════════════════════════════════════

    def test_pulau_cingkuak_1781_eic_captured(self, rows):
        """10 Agustus 1781: EIC (Henry Botham) rebut Pulau Cingkuak dari VOC."""
        r = next(r for r in rows if r["fort_name"] == "Pulau Cingkuak"
                 and r["source_document"] == "kathirithamby-1965" and r["year"] == 1781)
        assert r["dominion_status"] == "foreign_orbit"
        assert "Botham" in r["text_asli"] or "Chinko" in r["text_asli"]

    def test_padang_1781_eic_captured_no_resistance(self, rows):
        """19 Agustus 1781: Padang jatuh ke EIC, Residen VOC Heerskerch
        menyerah tanpa perlawanan -- sumber PRIMER surat Botham sendiri."""
        r = next(r for r in rows if r["fort_name"] == "Padang"
                 and r["source_document"] == "botham-letter-1781" and r["year"] == 1781)
        assert r["dominion_status"] == "foreign_orbit"
        assert "Botham" in r["ruler_actor"] or "Botham" in r["text_asli"]

    def test_pariaman_1781_taken_as_padang_subordinate(self, rows):
        """Okt 1781 (surat Botham): Priamang (Pariaman) diambil alih sbg
        subordinat Padang -- co-exist dgn row Pariaman/1712 existing."""
        r = next(r for r in rows if r["fort_name"] == "Pariaman"
                 and r["source_document"] == "botham-letter-1781" and r["year"] == 1781)
        assert r["dominion_status"] == "foreign_orbit"

    def test_air_haji_1781_taken_ayer_adjee(self, rows):
        """Okt 1781 (surat Botham): 'Ayer Adjee' diambil alih sbg subordinat
        Padang -- diduga Air Haji (fort BELUM py event sama sekali sblm ini),
        identitas ditandai BELUM PASTI di notes."""
        r = next(r for r in rows if r["fort_name"] == "Air Haji"
                 and r["source_document"] == "botham-letter-1781" and r["year"] == 1781)
        assert r["dominion_status"] == "foreign_orbit"
        assert "belum pasti" in r["notes"].lower() or "diduga" in r["notes"].lower()

    def test_padang_1782_panglima_jelel_deposed(self, rows):
        """Maret 1782: Panglima Jelel digulingkan penduduk Pauh & Koto Tangah
        stlh Inggris pergi -- cross-corroborasi pola Siklus Pauh/Koto Tangah
        yg sudah dikenal (row Padang/1741 existing jg sebut mrk 'di ujung
        tombak')."""
        r = next(r for r in rows if r["fort_name"] == "Padang"
                 and r["source_document"] == "kathirithamby-1965" and r["year"] == 1782)
        assert r["dominion_status"] == "internal_conflict"
        assert "Pauh" in r["text_asli"] or "Koto Tangah" in r["text_asli"] or "Kotatengah" in r["text_asli"]

    def test_inderapura_1783_eic_extends_control(self, rows):
        """Juni 1783: EIC kuasai seluruh pesisir Air Bangis-Inderapura, John
        Crisp jadi Residen Padang."""
        r = next(r for r in rows if r["fort_name"] == "Inderapura"
                 and r["source_document"] == "kathirithamby-1965" and r["year"] == 1783)
        assert r["dominion_status"] == "foreign_orbit"
        assert "Crisp" in r["text_asli"] or "Crisp" in r["ruler_actor"]

    def test_padang_1784_voc_retakes(self, rows):
        """1784-85: traktat damai Inggris-Belanda, Van Erath datang dari
        Batavia Juli 1784, serah terima 1785 -- SELURUH pesisir kembali VOC."""
        r = next(r for r in rows if r["fort_name"] == "Padang"
                 and r["source_document"] == "kathirithamby-1965" and r["year"] == 1784)
        assert r["dominion_status"] == "voc_alliance"

    def test_pulau_cingkuak_1781_date_corrected_by_harries_letter(self, rows):
        """Surat L. Harries (perwira yg ditinggal jaga Pulau Cingkuak, org yg
        SAMA disebut Kathirithamby 1965) tgl 21 Agst 1781 koreksi tanggal
        presisi: 16 Agustus (BUKAN 10 Agustus versi thesis akademik)."""
        r = next(r for r in rows if r["fort_name"] == "Pulau Cingkuak"
                 and r["year"] == 1781)
        assert "16" in r["event_date_raw"]
        assert "Harries" in r["notes"]

    def test_padang_1781_date_corrected_by_harries_letter(self, rows):
        """Surat Botham (dikutip Harries) tgl Padang 18 Agst 1781 sebut
        Padang menyerah tgl 17 (BUKAN 19 Agustus versi thesis akademik)."""
        r = next(r for r in rows if r["fort_name"] == "Padang"
                 and r["source_document"] == "botham-letter-1781" and r["year"] == 1781)
        assert "17" in r["event_date_raw"]
        assert "Harries" in r["notes"]

    def test_pulau_cingkuak_1781_triple_corroborated_by_kempen(self, rows):
        """Laporan Thomas van Kempen Jansz (Residen VOC yg DITANGKAP) ke
        Direksi VOC Amsterdam, 13 Juni 1782 -- sumber PRIMER KETIGA (sisi
        Belanda), konfirmasi 16 Agustus 1781 cocok persis surat Harries."""
        r = next(r for r in rows if r["fort_name"] == "Pulau Cingkuak"
                 and r["year"] == 1781)
        assert "Kempen" in r["notes"]
        assert "16 Agustus" in r["event_date_raw"]

    def test_padang_1781_1784_sandwiches_eic_period(self, rows):
        """Sanity check: Padang skrg py celah EIC 1781-84 di antara rentetan
        voc_alliance -- BUKAN 'selalu voc_alliance' spt asumsi lama."""
        padang_rows = sorted(
            [r for r in rows if r["fort_name"] == "Padang" and r["dominion_status"]],
            key=lambda r: r["year"]
        )
        statuses_1780s = [r["dominion_status"] for r in padang_rows if 1780 <= r["year"] <= 1785]
        assert "foreign_orbit" in statuses_1780s
        assert "voc_alliance" in statuses_1780s

    # ═══════════════════════════════════════════════════════════════════════
    # Overtures Sultan Minangkabau ke EIC (1750-1773) & flag York/Marlborough --
    # jawab pertanyaan "kenapa Padang dianggap selalu voc_alliance sblm 1780an
    # padahal penguasa lokal sudah lama mendekati Inggris" + "kenapa 2 fort
    # Bengkulu tak py flag di power-status layer" (2026-07-25).
    # ═══════════════════════════════════════════════════════════════════════

    def test_sultan_minangkabau_1750_first_overture_to_eic(self, rows):
        """1750: Sultan Minangkabau kirim utusan ke Inggris minta menetap di
        Pariaman -- overture PALING AWAL ke EIC, 3 dekade sblm perang 1781."""
        r = next(r for r in rows if r["fort_name"] == "Padang"
                 and r["source_document"] == "kathirithamby-1965" and r["year"] == 1750)
        assert r["event_type"] == "diplomasi"
        assert "Pariaman" in r["text_asli"] or "Pariaman" in r["title"]
        # Overture ditolak/tak terwujud -- BUKAN perubahan kekuasaan riil,
        # dominion_status sengaja kosong (bukan wajib diisi tiap baris).
        assert r["dominion_status"] in (None, "")

    def test_sultan_minangkabau_1767_offers_pariaman_natal(self, rows):
        """1767: Sultan Minangkabau tawarkan wilayah Pariaman-Natal ke EIC
        sbg imbalan bantuan usir VOC dari Padang, syarat Inggris menetap di
        Ujong Krang & Mura Jambak."""
        r = next(r for r in rows if r["fort_name"] == "Padang"
                 and r["source_document"] == "kathirithamby-1965" and r["year"] == 1767)
        assert "Natal" in r["text_asli"]
        assert "Ujong Krang" in r["text_asli"] or "Mura Jambak" in r["text_asli"]

    def test_sultan_minangkabau_1772_petition_repeated(self, rows):
        """1772: petisi diulang, akhirnya DITOLAK Marlborough Council krn tak
        mau ganggu wilayah yg sudah diduduki VOC."""
        r = next(r for r in rows if r["fort_name"] == "Padang"
                 and r["source_document"] == "kathirithamby-1965" and r["year"] == 1772)
        assert "reject" in r["text_asli"].lower() or "occupation" in r["text_asli"].lower()

    def test_benkulen_1773_ordered_to_sever_ties(self, rows):
        """1773: Direksi EIC London perintahkan Benkulen putus SEMUA hubungan
        dgn Sultan Minangkabau -- penutup rangkaian overture yg gagal."""
        r = next(r for r in rows if r["fort_name"] == "Padang"
                 and r["source_document"] == "kathirithamby-1965" and r["year"] == 1773)
        assert "sever" in r["text_asli"].lower() or "Minang" in r["text_asli"]

    def test_fort_york_flagged_foreign_orbit(self, rows):
        """York Fort (1685-) -- fort EIC sendiri, BUKAN pos VOC yg direbut,
        jadi tak pernah py event dominion_status. Tambah 1 baris shg fort ini
        muncul di layer power-status (bukan blank spot di peta 2 fort
        Bengkulu)."""
        r = next(r for r in rows if r["fort_name"] == "Fort York")
        assert r["dominion_status"] == "foreign_orbit"
        assert r["year"] == 1685

    def test_fort_marlborough_flagged_foreign_orbit(self, rows):
        """Fort Marlborough (1714-) -- pengganti York Fort, jadi basis
        ekspedisi Botham 1781. Sama alasan spt York Fort di atas."""
        r = next(r for r in rows if r["fort_name"] == "Fort Marlborough")
        assert r["dominion_status"] == "foreign_orbit"
        assert r["year"] == 1714

    def test_painan_1687_tello_pongassan_moero_lagan(self, rows):
        """April-Mei 1687: kampanye penindasan Sapoelo Boabandaars (Tello
        s.d. Pongassan) & rebut kembali Moero Lagan dari Inggris -- fort_name
        Painan (anchor Sapoelo Boabandaars, konsisten row 1685/CD3 existing).
        Baris ke-3 Painan/1687 (co-exist dgn CD3/23-Jan & buku-vogel-1690/
        26-27-Jan Radja doa Selas)."""
        r = next(r for r in rows if r["fort_name"] == "Painan"
                 and r["source_document"] == "buku-vogel-1690"
                 and "Pongassan" in r["title"])
        assert r["dominion_status"] == "voc_alliance"
        assert r["year"] == 1687


# ═══════════════════════════════════════════════════════════════════════════════
# Tests: lapisan EIC dari tesis Kathirithamby 1965 (disisipkan 2026-11-26 setelah
# uji kritik sumber + kausalitas; paket outputs/eic-layer-apply-v1/)
# ═══════════════════════════════════════════════════════════════════════════════

import re as _re

_EIC_MARK = "Lapisan EIC BWS-"
_HELD_OR_MERGED = {"BWS-024", "BWS-087", "BWS-216", "BWS-218", "BWS-243"}
_THESIS_MD = __import__("pathlib").Path(__file__).resolve().parents[2] / "docs" / "BRITISHWESTSUMATRADURINGTHEPRESIDENCYPERIOD.md"


class TestEicKathirithamby1965Layer:
    @pytest.fixture(scope="class")
    def raw_rows(self):
        with CSV_FILE.open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    @pytest.fixture(scope="class")
    def eic(self, raw_rows):
        return [r for r in raw_rows if _EIC_MARK in (r.get("notes") or "")]

    @staticmethod
    def _ids(eic):
        return {_re.search(r"BWS-\d{3}", r["notes"]).group(0) for r in eic}

    def test_39_rows_inserted(self, eic):
        assert len(eic) == 39

    def test_total_rows_200(self, raw_rows):
        # 198 + 2 borgtocht Nationaal Archief 8488 (Juni dan Juli 1682), diterapkan atas persetujuan peneliti 2026-12-10
        # (kontrak Indrapura 15 Februari 1755 sudah ada; hanya diperkaya dengan pasal 13, bukan baris baru)
        assert len(raw_rows) == 200

    def test_previous_kathirithamby_rows_untouched(self, raw_rows, eic):
        kath = [r for r in raw_rows if r["source_document"] == "kathirithamby-1965"]
        assert len(kath) == 10 + 39 + 2  # 10 lama + 39 EIC + R2, R3 (Botham/Padang v2)

    def test_held_and_merged_rows_not_inserted(self, eic):
        assert not (self._ids(eic) & _HELD_OR_MERGED)

    def test_rows_pass_seed_validation(self, eic):
        for r in eic:
            p = parse_row(r)
            assert p["source_document"] == "kathirithamby-1965"
            assert p["era_slug"] == "pengusiran-penataan"
            assert p["confidence_flag"] == "unverified"
            assert p["dominion_status"] is None

    def test_years_within_thesis_scope(self, eic):
        years = [int(r["year"]) for r in eic]
        assert min(years) == 1685 and max(years) == 1779

    def test_tags_mark_secondary_eic_source_and_grade(self, eic):
        for r in eic:
            tags = r["tags"].split("|")
            assert "eic" in tags and "sumber-sekunder" in tags
            assert any(t.startswith("peringkat-") for t in tags)

    def test_notes_carry_source_criticism_and_gate(self, eic):
        for r in eic:
            n = r["notes"]
            assert "peringkat" in n and "gerbang" in n and "Kritik sumber" in n

    def test_notes_do_not_hide_secondary_nature(self, eic):
        for r in eic:
            assert "sumber sekunder" in r["notes"].lower()

    def test_quotes_exist_in_thesis_text(self, eic):
        if not _THESIS_MD.exists():
            pytest.skip("docs md tesis tidak ada")
        norm = lambda s: _re.sub(r"[\s\-­]+", "", s.lower())
        body = norm(_THESIS_MD.read_text(encoding="utf-8"))
        for r in eic:
            assert norm(r["text_asli"]) in body, f"kutipan {r['notes'][:40]} tidak ditemukan"

    def test_page_numbers_present_and_plausible(self, eic):
        for r in eic:
            assert 1 <= int(r["source_page"]) <= 378 + 20
            assert r["book_page"].strip().isdigit()

    def test_title_softened_where_claim_is_allegation(self, eic):
        by = {_re.search(r"BWS-\d{3}", r["notes"]).group(0): r for r in eic}
        assert "tuduh" in by["BWS-124"]["title"].lower()
        assert "tuduh" in by["BWS-157"]["title"].lower()
        assert "bombay" not in by["BWS-094"]["title"].lower() or "tidak konsisten" in by["BWS-094"]["title"].lower()

    def test_corrected_dates(self, eic):
        by = {_re.search(r"BWS-\d{3}", r["notes"]).group(0): r for r in eic}
        assert "1716" in by["BWS-041"]["event_date_raw"] and "1720" not in by["BWS-041"]["event_date_raw"]
        assert "15 Agustus" in by["BWS-025"]["event_date_raw"]

    def test_natal_1760_discrepancy_with_voc_row_is_kept_visible(self, eic):
        by = {_re.search(r"BWS-\d{3}", r["notes"]).group(0): r for r in eic}
        assert "Maret 1760" in by["BWS-076"]["notes"]

    def test_no_duplicate_titles_in_whole_csv(self, raw_rows):
        titles = [r["title"].strip().lower() for r in raw_rows]
        assert len(titles) == len(set(titles))

    def test_event_types_valid_and_mixed(self, eic):
        types = {r["event_type"] for r in eic}
        assert types <= ALLOWED_EVENT_TYPES and {"perjanjian", "konflik", "administratif", "suksesi"} <= types


class TestBothamPadangRows:
    """Tiga baris Botham/Padang (paket linimasa-botham-padang-rows-v2), diterapkan atas persetujuan peneliti."""

    @pytest.fixture(scope="class")
    def raw_rows(self):
        with CSV_FILE.open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    @pytest.fixture(scope="class")
    def rows(self, raw_rows):
        return [r for r in raw_rows if "Botham/Padang v2" in (r.get("notes") or "")]

    def test_three_rows(self, rows):
        assert len(rows) == 3

    def test_botham_letter_rows_count_four(self, raw_rows):
        assert sum(1 for r in raw_rows if r["source_document"] == "botham-letter-1781") == 4

    def test_rows_pass_seed_validation(self, rows):
        for r in rows:
            parse_row(r)

    def test_r1_is_in_progress_statement_not_completed_destruction(self, rows):
        r1 = [r for r in rows if r["source_document"] == "botham-letter-1781"]
        assert len(r1) == 1
        assert "now destroying" in r1[0]["text_asli"]
        assert "sedang dihancurkan" in r1[0]["title"]
        assert "sudah dihancurkan" not in r1[0]["title"].lower()
        assert "BUKAN bukti bahwa ketiganya sudah dihancurkan" in r1[0]["notes"]

    def test_inconsistent_dates_recorded_not_resolved(self, rows):
        r1 = [r for r in rows if r["source_document"] == "botham-letter-1781"][0]
        assert "12 Okt" in r1["event_date_raw"] and "2 Okt" in r1["event_date_raw"]
        assert "TANGGAL TIDAK KONSISTEN" in r1["notes"]

    def test_padang_rows_have_fort(self, rows):
        others = [r for r in rows if r["source_document"] != "botham-letter-1781"]
        assert len(others) == 2
        assert all(r["fort_name"] for r in others)


class TestDaghregister1666AndPlakaatRows:
    """9 baris Daghregister 1666 + 6 baris Plakaatboek 1781, diterapkan atas persetujuan peneliti."""

    @pytest.fixture(scope="class")
    def raw_rows(self):
        with CSV_FILE.open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def test_counts(self, raw_rows):
        assert sum(1 for r in raw_rows if r["source_document"] == "1666-1667") == 9
        assert sum(1 for r in raw_rows if r["source_document"] == "plakaatboek-10") == 6

    def test_sources_allowed_and_rows_valid(self, raw_rows):
        assert {"1666-1667", "plakaatboek-10"} <= ALLOWED_SOURCE_DOCUMENTS
        for r in raw_rows:
            if r["source_document"] in ("1666-1667", "plakaatboek-10"):
                parse_row(r)

    def test_dr1666_pau_defeat_precedes_punitive_expedition(self, raw_rows):
        dr = [r for r in raw_rows if r["source_document"] == "1666-1667"]
        assert "151" in dr[0]["text_asli"] and dr[0]["event_date_raw"].startswith("1 Agustus")
        assert dr[3]["event_date_raw"].startswith("16 Agustus")

    def test_dr1666_no_unsupported_claims_in_titles(self, raw_rows):
        for r in raw_rows:
            if r["source_document"] == "1666-1667":
                t = r["title"]
                assert "Lord of Pariaman" not in t and "30 Agustus" not in t and "enam kompi" not in t.lower()

    def test_joncker_identity_marked_inference(self, raw_rows):
        r = [r for r in raw_rows if r["source_document"] == "1666-1667" and "Olakan" in r["title"]][0]
        assert "INFERENSI" in r["notes"] and "BUKAN penobatan rakyat" in r["notes"]

    def test_plakaat_rows_do_not_claim_padang(self, raw_rows):
        for r in raw_rows:
            if r["source_document"] == "plakaatboek-10":
                assert "Padang" not in r["text_asli"] and "BUKAN bukti tentang jatuhnya Padang" in r["notes"]

    def test_plakaat_dates_in_order(self, raw_rows):
        d = [r["event_date_raw"] for r in raw_rows if r["source_document"] == "plakaatboek-10"]
        assert d[0] == "12 Juni 1781" and d[-1] == "11 September 1781"


class TestNationaalArchief8488Rows:
    """Dua borgtocht 1682 (Nationaal Archief 1.04.02 inv. 8488 hlm. 396-397; transkripsi Transkribus diperiksa peneliti terhadap scan):
    26 Juni (Radja Cambang, dilewatkan di redoubt Sillida) dan 7 Juli (Sultan Indrapura menjamin Radja Adil, dilewatkan di Padang).
    Pernyataan sumber terperinci ada di data/research/adat_tree/kambang_1682_borgtogt_statements.csv; pemegang pada ranji."""

    @pytest.fixture(scope="class")
    def rows(self):
        with CSV_FILE.open(newline="", encoding="utf-8") as f:
            return [r for r in csv.DictReader(f) if r["source_document"] == "na-8488"]

    def test_source_is_allowed_and_two_rows(self, rows):
        assert "na-8488" in ALLOWED_SOURCE_DOCUMENTS
        assert len(rows) == 2

    def test_rows_pass_seed_validation(self, rows):
        for r in rows:
            parse_row(r)

    def test_dates_forts_and_neutral_dominion_status(self, rows):
        a, b = rows
        assert a["event_date_raw"].startswith("26 Juni 1682") and b["event_date_raw"].startswith("7 Juli 1682")
        assert {a["year"], b["year"]} == {"1682"}
        assert (a["fort_name"], b["fort_name"]) == ("Salido", "Padang")
        assert a["dominion_status"] == "" and b["dominion_status"] == ""  # tidak mengubah model kekuasaan; peneliti yang menetapkan
        assert a["era_slug"] == b["era_slug"] == "pengusiran-penataan"
        assert a["event_type"] == b["event_type"] == "perjanjian"

    def test_original_dutch_text_is_kept(self, rows):
        a, b = rows
        assert "Radja van Cambang" in a["text_asli"] and "Baginda Sattij" in a["text_asli"] and "Redouwt tot Sillida" in a["text_asli"]
        assert "nergens anders als tot Sillida off tot Cambangh" in a["text_asli"]
        assert "Sulthan van Indrapoura" in b["text_asli"] and "tot borgh voor Radja Adil" in b["text_asli"] and "tot Padang gepasseert" in b["text_asli"]

    def test_provenance_and_caveats_in_notes(self, rows):
        for r in rows:
            n = r["notes"]
            assert "Paket NA8488 v1" in n and "1.04.02" in n and "8488" in n and "NL-HaNA_1.04.02_8488_0412" in n
            assert "diperiksa peneliti terhadap scan" in n
            assert "kambang_1682_borgtogt_statements.csv" in n
        a, b = rows
        assert "hipotesis peneliti" in a["notes"] and "bukan temuan sumber" in a["notes"]  # Kambang bagian Bandar X
        assert "tidak ditautkan" in b["notes"].lower() and "1716" in b["notes"]  # Radja Adil 1682 bukan Radja Adil Majulte 1716

    def test_titles_do_not_overclaim(self, rows):
        for r in rows:
            t = r["title"].lower()
            for bad in ("terbukti", "dikonfirmasi", "membuktikan"):
                assert bad not in t
        assert "Sillida" in rows[0]["title"] and "Radja Adil" in rows[1]["title"]



class TestCD6Indrapura1755Contract:
    """Kontrak Indrapura 15 Februari 1755 (CD6 CMLXX, cetakan hlm. 49-50; pindaian PDF hlm. 63-64 diperiksa).
    Baris sudah ada sejak awal (pasal 3 dan 8); diperkaya dengan pasal 13: pengganti pejabat lokal diajukan ke commandeur dan raad di Padang
    'ter nadere approbatie van Haar HoogEdelhedens'. Tidak menambah baris."""

    @pytest.fixture(scope="class")
    def row(self):
        with CSV_FILE.open(newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["source_document"] == "CD6" and r["event_date_raw"].startswith("15 Februari 1755")]
        assert len(rows) == 1
        return rows[0]

    def test_row_passes_seed_validation_and_keeps_existing_fields(self, row):
        parse_row(row)
        assert row["year"] == "1755" and row["event_type"] == "perjanjian" and row["fort_name"] == "Inderapura"
        assert row["era_slug"] == "pengusiran-penataan" and row["dominion_status"] == "voc_alliance"  # tidak diubah
        assert row["book_page"] == "49-50"
        assert "Atjeh" in row["title"]  # judul lama dipertahankan

    def test_original_dutch_text_includes_article_13_and_witnesses(self, row):
        t = row["text_asli"]
        assert "Waarentegen de Comp[agnie] aanneemt haar van alle overlast" in t  # teks lama tetap
        assert "ter nadere approbatie van Haar HoogEdelhedens" in t
        assert "door ouderdom sig van de regeering sal willen ontdoen" in t
        assert "commandeur en raad tot Padang voordraagen" in t
        assert "panglima-moedo van Padang" in t and "Radja Lingang" in t

    def test_notes_record_approbatie_and_manca_boemie_reading(self, row):
        n = row["notes"]
        assert "Satu-satunya traktat rangkaian ini" in n  # catatan lama tetap
        assert "pasal 13" in n.lower() and "approbatie" in n
        assert "bukan salah OCR" in n and "bacaan juru tulis" in n and "naamen" in n and "belum tentu jabatan" in n
        assert "mangkubumi" in n and "tidak diberi glosa" in n
        assert "Manca-boemie" in row["ruler_actor"]  # ejaan sumber apa adanya


class TestLateVocPayrollAnd1793Cluster:
    """Klaster akhir VOC 1791-1793 (VOC 3985, VOC 3962, Netscher 1881) pada era pengusiran-penataan."""

    @pytest.fixture(scope="class")
    def late_rows(self):
        with CSV_FILE.open(newline="", encoding="utf-8") as f:
            return [
                r for r in csv.DictReader(f)
                if r["source_document"] in {"3962", "3985", "netscher-1881"}
            ]

    def test_five_rows_present_and_pass_seeder(self, late_rows):
        assert len(late_rows) == 5
        for r in late_rows:
            parse_row(r)
            assert r["era_slug"] == "pengusiran-penataan"
            assert 1791 <= int(r["year"]) <= 1793
            for bad in ("terbukti", "dikonfirmasi", "mengonfirmasi", "membuktikan", "mutlak", "tuntas"):
                assert bad not in (r["title"] + " " + r["notes"]).lower()

    def test_htr_and_printed_markers_separated(self, late_rows):
        htr = [r for r in late_rows if r["source_document"] in {"3962", "3985"}]
        net = [r for r in late_rows if r["source_document"] == "netscher-1881"]
        assert len(htr) == 4 and len(net) == 1
        for r in htr:
            assert r["notes"].startswith("[HTR_UNCHECKED]")
            assert "BELUM_DIPERIKSA_PENELITI" in r["notes"]
            assert "htr" in r["tags"].split("|")
        assert net[0]["notes"].startswith("[KORPUS_CETAK]")
        assert net[0]["dominion_status"] == "foreign_orbit"
