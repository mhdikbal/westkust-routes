# Skema Pohon Adat (adat_tree/1)

Status: kontrak data, belum ada tampilan. Validator: `tools/adat_tree/schema.py` (stdlib). Tes: `python3 -B -m unittest tests.test_adat_tree_contract -v`. Benih: `adat_tree_seed.json` (deterministik, `canonical_dumps`).

## Prinsip
- Garis gelar (TitleLine) BUKAN orang. Orang hanya ada sebagai Holder: pemegang pada satu waktu, tidak digabung lintas tahun.
- Istilah kerabat Belanda (soon, zoon, dochter, broeder) adalah lapisan sumber (L1). Tidak menyimpulkan garis lurus, patrilineal, atau matrilineal; kemenakan/mamak tidak boleh dari satu kata.
- Gelar Belanda/VOC (Konincq, gouverneur) = TitleLine `L1_VOC_EXONYM`, terpisah dari `LOCAL_GELAR`.
- Hipotesis peneliti (mis. Cottatenga = Koto Tangah) hanya glosa; tidak pernah CONFIRMED.

## Entitas
| Entitas | Kunci penting |
|---|---|
| TitleLine | `title_line_id` (TITLE:...), `label`, `source_forms`, `layer`, `holder_model`, `individual_identity_claimed=false` |
| Holder | `holder_id`, `holder_kind` (TITLED_AT_TIME / COLLECTIVE_SPEAKER / UNNAMED_RELATIVE / UNNAMED_SPEAKER), `title_line_id` (null untuk non-gelar), `source_form`, `period` (YYYY atau YYYY-YYYY), `place_hint`, `identity_status` (UNRESOLVED/CANDIDATE; CONFIRMED ditolak), `evidence[]`, opsional `additional_bindings` |
| KinEdge | `from_id`, `to_id`, `relation_type`, `kin_term_source` (persis), `interpretation_caveat`, `quote`, `locator{volume,file,line_start,line_end}`, `confidence`, `attested_by_source=true`; opsional `lineage_direction` (+`_attested`, `_quote`), `corroboration` |
| AliasStatement | `holder_id`, `alias_forms` (>=2), `scope=HOLDER_AT_TIME`, `evidence[]` |
| PlaceNote | `source_form`, `gloss`, `gloss_status` (HYPOTHESIS_RESEARCHER/SOURCE_STATED), `evidence[]` |

Arah sisi: PARENT_CHILD dari orang tua ke anak; SUCCESSION_WITHIN_KIN dari pendahulu ke pengganti (atau Holder -> TitleLine untuk kedudukan yang diduduki).

## Invarian (kode galat)
a. Tanpa quote/locator ditolak (E_KIN_NO_QUOTE, E_KIN_NO_LOCATOR); `attested_by_source` harus true (E_KIN_NOT_ATTESTED).
b. Tidak ada sisi antar TitleLine (E_KIN_TITLELINE_TITLELINE); sisi Holder-TitleLine hanya SUCCESSION_WITHIN_KIN (E_KIN_TITLELINE_ENDPOINT).
c. Holder CONFIRMED ditolak (E_HOLDER_CONFIRMED).
d. soon/zoon/dochter wajib caveat (E_CAVEAT_MISSING); `lineage_direction` hanya bila sumber menyatakan (E_LINEAGE_DIRECTION_UNATTESTED); UNCLE_NEPHEW perlu >=2 kutipan korroborasi (E_UNCLE_NEPHEW_SINGLE_TERM).
e. Siklus PARENT_CHILD termasuk self-loop (E_PC_CYCLE).
f. Satu Holder satu TitleLine per periode (E_HOLDER_MULTI_BINDING); id ganda (E_DUP_ID).
g. Alias harus HOLDER_AT_TIME dan menunjuk Holder (E_ALIAS_SCOPE).
i. Tidak ada simpul orang dari nama gelar saja: kunci `persons`, Holder bergelar tanpa TitleLine/bukti, atau klaim identitas individu pada garis gelar ditolak (E_PERSON_FROM_TITLE).
j. Hipotesis tidak boleh CONFIRMED (E_HYPOTHESIS_CONFIRMED).
h. Benih lolos validator, serialisasi deterministik, dan setiap kutipan ditemukan pada rentang baris `docs/DR` yang dirujuk (spasi/huruf besar diabaikan karena OCR).

## Catatan benih
- Holder berbeda tahun tidak digabung (mis. Radja Panjang 1663 vs 1673 pada tuturan Malafarcha; Sultan Samporna 1663 vs 1681; Radja Carbou/Carbao 1663 vs 1666).
- Pembicara kolektif surat Indrapura dan penulis surat 1666 dimodelkan sebagai Holder non-gelar tanpa nama.
- Locator baris mengikuti nomor baris berkas `.md` (pemisah `\n`).

## Tambahan 2026-12-02 (keputusan G6-DEC-085 opsi 1 dan tinjauan tim)
- `holder_kind: NAMED_UNBOUND`: nama dalam sumber yang tidak (belum) diikat ke garis gelar; wajib bukti kutipan+locator (`E_NAMED_NO_EVIDENCE`).
- `exonym_of` pada TitleLine: hanya untuk lapisan `L1_VOC_EXONYM` dan harus menunjuk garis `LOCAL_GELAR` yang ada (`E_EXONYM_LAYER`, `E_REF_MISSING`). Contoh: `TITLE:RADJA_CARBOU` (nama pemberian Belanda, DR166 L7005-L7009) `exonym_of` `TITLE:SAMPORNA`.
- `holder_links` (`link_type: POSSIBLE_SAME_HOLDER`, `status: CANDIDATE` saja): tautan kemungkinan pemegang yang sama antar klaster atestasi; bukan identitas (`E_HOLDER_LINK`).
- Locator volume `DR166` (Dagh-Register 1661) kini sah.


## Tambahan 2026-12-03 (lintas korpus)
- Locator kini mendukung korpus lain: `CD2`-`CD6` (file `docs/cd/CDn.md`) dan `GMnn` (file `docs/thesis/GM/gm_corpus.csv`, wajib `letter_id`; nomor baris dari kolom `text_asli`, pemisah `\\n`). Tes benih memeriksa kutipan terhadap ketiganya.
- `exonym_candidate_of` (daftar id TitleLine) pada garis eksonim: padanan lokal yang DIDUGA, tidak ditegakkan validator dan berbeda dari `exonym_of` (yang hanya dipakai bila padanan ditetapkan).
- Benih lintas korpus: garis `KEYSER_MINANCABO`, `CONINCK_MINANCABO` (L1), `JANG_DE_PERTUAN` dan `ACHMET_CHIA_MINANGKABAU` (lokal; garis nama berstatus kemungkinan); klaster pemegang Achmet-chia 1667/1667/1669/1680/1681 dengan tautan CANDIDATE berurutan; homonim Bayang tidak ditautkan; pretender Jang de Pertuan 1686 tidak ditautkan ke Keyser; suksesi 1679 (geadopteerden soon, neve).
