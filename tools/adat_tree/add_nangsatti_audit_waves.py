"""Gelombang audit Radja Nangsatti / Nan Satti (keputusan peneliti 16 Des 2026).
Mengumpulkan pemegang baru dari korpus cetak (DR1666-1667, GM5, GM6, GM9, GM10, GM11) dan ekstrak HTR (BELUM_DIPERIKSA_PENELITI).
Prinsip:
- Gelar pusako per kaum/lokasi (Westenenk): setiap pemegang ditautkan ke TITLE:RADJA_NANGSATTI, tetapi tidak pernah ditautkan identitasnya
  antar-lokasi maupun antar-tahun.
- Hanya bahan HTR yang membawa penanda HTR_UNCHECKED (BELUM_DIPERIKSA_PENELITI); bahan korpus cetak tidak membawa penanda HTR.
Idempoten: python3 -B tools/adat_tree/add_nangsatti_audit_waves.py"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from add_parampoan_1692_1717 import ev, ROOT, SEED, S, HTRNOTE  # noqa: E402

MARK = "[nangsatti_audit_waves]"
TLN = "TITLE:RADJA_NANGSATTI"
NI = "Tidak ditautkan dengan pemegang lain di tempat berbeda atau tahun berbeda. "
_DOC_CACHE = {}


def ev_doc(vol, relpath, line_start, line_end, quote):
    """Kutipan harfiah dari berkas korpus cetak; verifikasi mengacu persis ke test_adat_tree_contract."""
    lines = _DOC_CACHE.setdefault(relpath, (ROOT / relpath).read_text(encoding="utf-8").split("\n"))
    seg = "".join(lines[line_start - 1:line_end])
    norm = lambda s: re.sub(r"\s+", "", s).lower()
    assert norm(quote) in norm(seg), (vol, relpath, line_start, line_end, quote)
    return {"quote": quote, "locator": {"volume": vol, "file": relpath, "line_start": line_start, "line_end": line_end}}


def H_htr(hid, form, place, period, evid, note, polity=None):
    d = {"holder_id": hid, "holder_kind": "TITLED_AT_TIME", "identity_status": "UNRESOLVED", "period": period, "place_hint": place,
         "source_form": form, "title_line_id": TLN, "evidence": evid, "note": f"{MARK} {HTRNOTE}{note}"}
    if polity:
        d["polity"] = polity
    return d


def H_print(hid, form, place, period, evid, note, polity=None):
    d = {"holder_id": hid, "holder_kind": "TITLED_AT_TIME", "identity_status": "UNRESOLVED", "period": period, "place_hint": place,
         "source_form": form, "title_line_id": TLN, "evidence": evid, "note": f"{MARK} {note}"}
    if polity:
        d["polity"] = polity
    return d


WAVE_2 = [
    H_print(
        "H:NANSATY_SIRUKAM_KUBUANG_1667",
        "Nansaty van de stadt Sieronkam Songey Kapayangh",
        "Sieronkam Songey Kapayangh (Sirukam, Solok / Kubuang Tigo Baleh)",
        "1667",
        [
            ev_doc("DR1666-1667", "docs/DR/DR1666-1667.md", 14724, 14724, "met de nedrigheyt Nansaty"),
            ev_doc("DR1666-1667", "docs/DR/DR1666-1667.md", 14727, 14728, "de stadt Sieronkam Songey Kapayangh ende ses raetsheeren in Sierokam Songey Kapayangh;"),
        ],
        "Atestasi cetak paling awal di korpus VOC (Dagh-Register 18 Juni 1667): surat bersama penguasa Sirukam Sungai Kapayang dan enam raetsheeren kepada Batavia. Wilayah Solok / Kubuang Tigo Baleh. " + NI,
        "MINANGKABAU",
    ),
    H_htr(
        "H:RADJA_NANGSATTI_MORO_TAMBANG_1675_1690",
        "Radja wangsattij / Radja Nangsatti (toesigter en hooft over de negorij Moara tambang)",
        "Moro Tambang (Moara Tambang, Salido/Sillida)",
        "1675",
        [
            ev("8494", "0042", 23, 25),
            ev("8494", "0042", 34, 35),
            ev("8494", "0043", 9, 13),
            ev("8494", "0044", 19, 21),
        ],
        "Laporan VOC 20 April 1690 (lebih awal 34 tahun daripada laporan 1724 di 8514_0100-0107): menyatakan 'Radja wangsattij' / 'radja nangsattij' pertama kali diangkat pada a:o 1675 (bukan 1670/71) dengan persetujuan VOC dan almarhum Panglima Sirre Narre van Sillida, sepengetahuan Indrapura, Majutte, dan Bayang (pensiun 40 rd/th 1676-1682); diangkat ulang Nov 1687 oleh Commissaris Lobs bergaji 4 rd/bulan, berdampingan dengan 'poungoul caul' / 'Cawal' (Penghulu Kawal) yang diangkat sejak Feb 1686 juga bergaji 4 rd/bulan. " + NI,
        "BANDAR_X",
    ),
    H_print(
        "H:RADJA_NANG_SACKTY_TAMBANG_1689",
        "Radja Nang Sackty, opsiender van de negorije ofte markt aldaar",
        "Sillida (Salido / Tambang)",
        "1689",
        [ev_doc("GM05", "docs/GM/GeneraleMissiven_5.md", 15224, 15229, "Radja Nang Sackty, opsiender van de negorije ofte markt aldaar")],
        "GM V (30 Des 1689, hlm. 326): pengawas negeri/pasar di tambang Sillida ditahan di Padang terkait perkara pemerasan dan arak Berghopman Muller serta sempat mencoba 'hamok'. " + NI,
        "BANDAR_X",
    ),
    H_htr(
        "H:RADJA_NANGSATT_PADANG_1702",
        "radja Nangsatt (cammanackan vanden ouden panglima sulthan abdul Cacquir)",
        "Padang",
        "1702",
        [ev("8368", "0436", 20, 22)],
        "Surat Padang 25 September 1702: disebut bersama Sulthan Abdul Cacquir sebagai kemenakan ('cammanackans') panglima lama; dinilai tidak cakap memegang pemerintahan. Istilah 'cammanackans' dicatat apa adanya tanpa menambah sisi kerabat sebelum hubungan ke pemegang panglima lama dipastikan. " + NI,
        "PADANG",
    ),
    H_htr(
        "H:RADJA_NAN_SATIJ_PADANG_1717",
        "radja nan satij (Padang)",
        "Padang",
        "1717",
        [ev("8506", "0046", 23, 28)],
        "Surat Panglima dan 12 Penghulu Padang pertengahan April 1717 kepada Batavia: memohon agar 'radja nan satij' yang dahulu dibawa kapten Melayu dari Padang (pengasingan) diizinkan pulang. " + NI,
        "PADANG",
    ),
    H_htr(
        "H:RADJA_NANGSATTI_KLIJN_SILLIDA_1738",
        "Ponghoulou van Kleijn Silida Radja nangsatti",
        "Klijn Sillida (Salido)",
        "1738",
        [
            ev("8535", "0091", 33, 39),
            ev("8535", "0092", 3, 6),
            ev_doc("GM10", "docs/GM/GLOBALISE/GM_10.txt", 4610, 4610, "aan den ponghoulo van Klijn Sillida, Radja Nangsatti, te samen met en onder borgtogt"),
            ev_doc("GM10", "docs/GM/GLOBALISE/GM_10.txt", 4611, 4611, "van den inlands koopman tot Padang Malim Soetan,"),
        ],
        "Kontrak sewa tambang Sillida 10 Des 1737 / mulai 1 Jan 1738 untuk 5 tahun seharga 160 rd/tahun bersama dan di bawah jaminan pedagang Padang Malim Soetan (juga tercatat di GM X 31 Mar 1738, 10 96:33). " + NI,
        "BANDAR_X",
    ),
    H_htr(
        "H:RADJA_NANGSATTI_SILLIDA_1746",
        "het hooftregentje Radja nangsattij",
        "Sillida (Salido)",
        "1746",
        [
            ev("8547", "0037", 15, 18),
            ev_doc("GM11", "docs/GM/GLOBALISE/GM_11.txt", 25892, 25892, "ministers hebben Radja Nangsattij moeten persuadeeren deselve voor 3 jaren tegen 30"),
            ev_doc("GM11", "docs/GM/GLOBALISE/GM_11.txt", 25893, 25893, "rds. ’s jaars over te nemen,"),
        ],
        "Laporan Padang 17 Mar 1746 (8547_0037) & GM XI 31 Des 1747 (11 539:47): karena lelang tambang Sillida tak ada peminat, VOC membujuk 'hooftregentje Radja nangsattij' menyewanya seharga 30 rd/tahun (1745-1746 lalu diperpanjang 3 tahun). " + NI,
        "BANDAR_X",
    ),
    H_htr(
        "H:RADJA_NANGSATIE_SILLIDA_1751",
        "den vorigen pagter radja Nangsatie",
        "Sillida (Salido)",
        "1751",
        [ev("8552", "0837", 8, 14)],
        "Surat Padang 15 April 1751: pada lelang umum 8 Jan 1751 sewa tambang Sillida kembali diambil oleh penyewa sebelumnya, 'radja Nangsatie', untuk 3 tahun dengan harga 30 rd/tahun. " + NI,
        "BANDAR_X",
    ),
    H_htr(
        "H:RADJA_NANGSATTIJ_SILLIDA_1755",
        "radja nangsattij (tot poughul van zillida genomineert)",
        "Sillida (Salido)",
        "1754-1755",
        [ev("8557", "0293", 16, 22)],
        "Laporan Padang 23 April [1755] (header mesin '176', di antara seri 23 Feb 1755): 'radja nangsattij' dicalonkan sebagai penghulu Sillida menggantikan 'Paducco radja nanglattij' yang diberhentikan karena lanjut usia. " + NI,
        "BANDAR_X",
    ),
]

WAVE_3 = [
    H_htr(
        "H:RADJA_NANGSATTI_SEGOENTOR_1688",
        "radja nangsatij van Regontor",
        "Segoentor / Siguntur (Regontor, di atas Tarusan)",
        "1688",
        [ev("8493", "0214", 67, 70)],
        "Laporan VOC 2 Sep 1688: menyebut 'radja nangsatij van Regontor' telah beberapa tahun memberontak terhadap Raja Tarusan dengan dukungan Panglima Radja Padang. Ejaan 'Regontor' adalah bacaan HTR untuk Segoentor. " + NI,
        "OTHER",
    ),
    H_htr(
        "H:RADJA_NANSATTIJ_SEGOENTOR_1690",
        "Radja nangsattij tot segoenter / Radja nansattij",
        "Segoentor / Siguntur (1690-1691; terkait Tigablas Cottas)",
        "1690-1691",
        [
            ev("8494", "0292", 7, 11),
            ev("8494", "0292", 24, 26),
            ev("8494", "0293", 22, 26),
            ev("8495", "0275", 22, 27),
            ev("8495", "0276", 7, 16),
        ],
        "Surat Radja Nangsattij 13 Jan 1691 (8494_0292-0293, header halaman kedua salah cetak '1791'): menolak klaim tunduk pada Tarusan dan memaparkan silsilah matrilineal negeri ('mattanga Chaja' -> kakek 'radja badara' -> saudaranya 'Radja nansattij' ['desselfs broeder'] -> paman 'maharadja bassaar' -> paman 'Catib bandara' -> dirinya). Pada 21 Agt 1691 (8495_0275-0276) ia dan penghulu Tigablas Kota menjemput kaum kerabat mereka ('vrunden en bloet verwanten') yang dirusak Radja Hitam. " + NI,
        "OTHER",
    ),
    H_print(
        "H:RADJA_NANGSATTI_SEGOENTER_1692",
        "Radja Nangsatti van Segoenter / Radja Nangsaty",
        "Segoentor / Siguntur (boven Troussan)",
        "1691-1692",
        [
            ev_doc("GM05", "docs/GM/GeneraleMissiven_5.md", 19170, 19173, "Dog de differenten, ontstaan tuschen den Radja Itam van Trouasang en Radja Nangsaty"),
            ev_doc("GM05", "docs/GM/GeneraleMissiven_5.md", 21751, 21753, "(Panglima radja ondersteunt Radja Nangsaty in zijn geschil met Radja Hitam van Tarusan"),
            ev_doc("GM05", "docs/GM/GeneraleMissiven_5.md", 24758, 24760, "Radja Nangsatti van Segoenter boven Troussan door het instorten van een gedeelte van een berg met eenige van de sijne daaronder gesmoort ende niet meer in desc werelt soude sijn,"),
        ],
        "GM V (26 Mar 1691 hlm. 413; 31 Jan 1692 hlm. 473-474; 11 Des 1692 hlm. 540): konflik bersenjata melawan Radja Hitam Tarusan dan pembakaran Barong-Barong Balantai; pada Des 1692 dilaporkan tewas tertimbun longsor gunung bersama sejumlah pengikutnya. " + NI,
        "OTHER",
    ),
    H_htr(
        "H:RADJA_NANSATTIJ_SIGOENTAR_1710",
        "radja nansattij van sigoentar",
        "Segoentor / Siguntur (sigoentar)",
        "1710",
        [ev("8501", "0199", 21, 26)],
        "Surat 3 Nov 1710 dari Panglima Raja Laut dkk.: menyebut 'radja nansattij van sigoentar' sebagai sekutu Radja d'Ilheer di Bayang dan Gampon Malangit yang menekan Bayang dan Tarusan. " + NI,
        "OTHER",
    ),
    H_print(
        "H:RADJA_NANGSATTI_SEGOENTHOR_1734",
        "hoofdregent Segoenthor Radja Nangsatti",
        "Segoentor / Siguntur (Segoenthor)",
        "1734",
        [
            ev_doc("GM09", "docs/GM/GLOBALISE/GM_9.txt", 28883, 28883, "den ouden Troussangsen vorst, die met sijne komst op Padang, mits ’t afsterven van den"),
            ev_doc("GM09", "docs/GM/GLOBALISE/GM_9.txt", 28884, 28884, "hoofdregent Sot Segoenthor Radja Nangsatti sijne oude frivole pretensie, om dat regentschap"),
            ev_doc("GM09", "docs/GM/GLOBALISE/GM_9.txt", 28888, 28888, "bestier van Segoenthor voormelt niet meer te willen bemoeyen, waarop uyt twee pretendenten,"),
            ev_doc("GM09", "docs/GM/GLOBALISE/GM_9.txt", 28889, 28889, "beyde neven van den overledene, eenen Radja Bongsoe tot hoofd over die plaats"),
            ev_doc("GM09", "docs/GM/GLOBALISE/GM_9.txt", 28890, 28890, "genomineerd was."),
        ],
        "GM IX (30 Nov 1734, 9 604:3-10): sepeninggal hoofdregent Segoenthor Radja Nangsatti, klaim raja Tarusan ditolak berdasarkan putusan Landraad 23 Nov 1692; dari dua kemenakan almarhum ('beyde neven'), Radja Bongsoe dicalonkan sebagai pengganti. Istilah 'neven' dicatat di catatan saja, tanpa menambah kin_edges. " + NI,
        "OTHER",
    ),
    H_htr(
        "H:RADJA_NANGSATTI_SIGOENTOR_1737",
        "hooft ponglou van deese kleijne negorije Sigoentor radja Nangsatti",
        "Segoentor / Siguntur (Sigoentor)",
        "1736-1737",
        [
            ev("8533", "0080", 9, 14),
            ev("8533", "0080", 27, 30),
        ],
        "Laporan 6 Jan 1737: hoofd penghulu Siguntur 'radja Nangsatti' didenda 20 rd karena memecat dan mengangkat penghulu bawahan secara sepihak, lalu diberhentikan 30 Jul 1736; pada 6 Agt 1736 pamannya ('zijn oom') Goenong Amar diangkat sementara sebagai pengganti yang paling berhak. Hubungan 'oom' dicatat apa adanya tanpa kin_edges. " + NI,
        "OTHER",
    ),
    H_htr(
        "H:RADJA_NANGSATTI_SIGOENTOR_1742_1743",
        "hooft regent Radja Nangsatti (Sigoentor)",
        "Segoentor / Siguntur (Sigoentoe / sigoentoer)",
        "1742-1743",
        [
            ev("8543", "0028", 18, 24),
            ev("8545", "0096", 3, 6),
            ev("8545", "0096", 20, 24),
            ev("8545", "0096", 32, 34),
            ev("8545", "0097", 3, 10),
        ],
        "Laporan 12 Apr 1742 & 27 Feb 1742/1743: penghulu Siguntur menyatakan dipaksa hoofd regent Radja Nangsatti dan Radja Pagger Olijang melawan VOC; ia diusir dan digantikan oleh saudaranya ('broeder') Radja Kietjel/Kitjif atas kesaksian Radja Tarusan. Hubungan saudara dicatat tanpa kin_edges. " + NI,
        "OTHER",
    ),
    H_htr(
        "H:RADJA_NANGSATTI_SIGUNTUR_1746",
        "Radsa Nangsattij hoofd regent van higontor",
        "Segoentor / Siguntur (higontor)",
        "1746",
        [
            ev("8548", "0184", 10, 14),
            ev("8548", "0184", 31, 34),
        ],
        "Rapat 11 Jul 1746: hoofd regent Siguntur 'Radsa Nangsattij' menolak membayar denda dari sidang 23 Mei dan menolak datang ke Padang bersama para penghulu sehingga mereka memohon hoofd regent baru. Ejaan HTR 'higontor' = Siguntur. " + NI,
        "OTHER",
    ),
    H_htr(
        "H:RADJA_NANGSATIE_SIGUNTUR_1751",
        "hoofd Regent dier Negorije Radja Nangsatie",
        "Segoentor / Siguntur (Pegoeintour)",
        "1751",
        [
            ev("8553", "0195", 7, 11),
            ev("8553", "0195", 22, 26),
        ],
        "Laporan 27 Des 1751: hoofd Regent Siguntur 'Radja Nangsatie' hadir di Padang mengajukan dua calon penghulu Siguntur (Dewa Pansour dan Radja Moedo); rapat memilih Dewa Pansour karena Radja Moedo masih terlalu muda. Ejaan HTR 'Pegoeintour' = Segoentour. " + NI,
        "OTHER",
    ),
    H_htr(
        "H:RADJA_NANG_SATTIE_SIGUNTUR_1767",
        "Radja Nang Sattie, Hoofd van eene andere negorie Siguntur genaamt",
        "Segoentor / Siguntur",
        "1767",
        [
            ev("8569", "0077", 2, 5),
            ev("8569", "0079", 14, 17),
        ],
        "Laporan 15 Des 1767 (8569_0077, 0079): 'Radja Nang Sattie', kepala sebuah negeri lain bernama Siguntur, memanggil penduduk yang melarikan diri dan melaporkan Panglima (di hadapan Raja Tarusan, Vaandrig Bugis, dan Penghulu Padang) atas tuduhan menyokong Barong Balantai. " + NI,
        "OTHER",
    ),
]

WAVE_4 = [
    H_print(
        "H:RADJA_NANGSATTY_LUBUK_ALUNG_1700",
        "Den Loubou-Alangsen hooftponglou Radja Nangsatty",
        "Lubuk Alung (Loubou-Alang)",
        "1699-1700",
        [
            ev_doc("GM06", "docs/GM/GeneraleMissiven_6.md", 5073, 5078, "Den Loubou-Alangsen hooftponglou Radja Nangsatty sig op de veelmalo gedane bedreygingen niet willende gerusthouden"),
            ev_doc("GM06", "docs/GM/GeneraleMissiven_6.md", 5077, 5078, "door haar en hare medestanders hol over bol naar het gebergte verjaagt,"),
        ],
        "GM VI (16 Feb 1700, hlm. 107): VOC memicu para regent bawahan Lubuk Alung sehingga mengusir hoofdpenghulu Radja Nangsatty ke pegunungan dan membebaskan Ulakan serta Tobo dari gangguannya. " + NI,
        "OTHER",
    ),
    H_print(
        "H:RADJA_NANGSATTY_LUBUK_ALUNG_1701_1702",
        "Radja Nangsati van Lubukalam / stouten Radja Nangsatty",
        "Lubuk Alung (Lubukalam; bersekutu dengan Pauw & Cottatenga)",
        "1701-1702",
        [
            ev_doc("GM06", "docs/GM/GeneraleMissiven_6.md", 6739, 6741, "Radja Nangsati van Lubukalam) na het gebergte gedreven"),
            ev_doc("GM06", "docs/GM/GeneraleMissiven_6.md", 8259, 8261, "Padang is getreden tegens die van de negorije Pauw, gesterkt met die van Cotta-tenga en onder deselve den bevorens verjaagden stouten Radja Nangsatty en Dilher,"),
        ],
        "GM VI (28 Jan 1701 hlm. 147; 31 Jan 1702 hlm. 182): pascapengusiran dari Lubuk Alung, bersekutu dengan Pauh, Koto Tangah, dan Dilher menyerang wilayah Padang. " + NI,
        "OTHER",
    ),
    H_htr(
        "H:RADJA_NANGSATTIJ_SINTOE_LOUBOUALONG_1702",
        "radja nangsattij tot sintoe Louboualong",
        "Lubuk Alung (Sintoe Louboualong)",
        "1702",
        [ev("8368", "0304", 12, 16)],
        "Surat VOC 22 Jul 1702 (8368_0304): menyebut peristiwa pemberontakan 'radja nangsattij tot sintoe Louboualong' (Sintuk Lubuk Alung) dan penugasan Soutan Amas atas sepengetahuan VOC. " + NI,
        "OTHER",
    ),
]

WAVE_5 = [
    H_htr(
        "H:SOETANG_NANGSATIJ_PALANGAI_1685",
        "soetang nangsatij / soetang nansatij vande palangij",
        "Palangai / Sungai Tunu (palangij, spoeno, Bandar X)",
        "1685",
        [
            ev("8490", "0344", 16, 21),
            ev("8490", "0347", 31, 35),
        ],
        "Laporan VOC 18 [Sep/Okt] 1685 (8490_0344, 0347; header lembar kedua terbaca 'Sen16752'): mencatat bentang Sepuluh Bandar dari Pangasan hingga Batang Kapas di bawah 4 raja dan 30 mantri, 'excepto spoeno' yang dimiliki 'soetang nangsatij' dan 'dato marra', serta janji kesetiaan 'soetang nansatij vande palangij' tertanggal 19 Juli 1685. " + NI,
        "BANDAR_X",
    ),
    H_htr(
        "H:RADJA_NANGSATIJ_SUNGAI_TUNU_1686",
        "radja nangsatij onder radja dima en radja Tamporna / rontan nangsatij binnen zongij toenoe",
        "Sungai Tunu (zongij toenoe, Bandar X)",
        "1686",
        [ev("8491", "0278", 30, 33)],
        "Surat 10 Okt 1686 (8491_0278): perutusan kepada 'radja nangsatij' di bawah Radja Dima dan Radja Tamporna serta 'rontan nangsatij' dan empat suku ('4 foucas') di Sungai Tunu ('zongij toenoe') agar tetap setia pada VOC meski terancam serangan; juga menyebut perempuan dikirim ke Sungai Pagu ('singij pagoe'). " + NI,
        "BANDAR_X",
    ),
    H_htr(
        "H:RADJA_NANSATI_BAYANG_1690",
        "Radja Nansati (een soon van den ouden soetan van bajang)",
        "Bayang (Bajang)",
        "1690",
        [ev("8494", "0160", 5, 10)],
        "Surat Bayang 26 Jul 1690 (8494_0160): tokoh-tokoh Bayang menolak penguasa yang merupakan cucu laki-laki atau cucu perempuan Panglima Radja ('tegens onse costumen en usantie strijdig') dan memilih 'Radja Nansati', anak dari sultan lama Bayang sekaligus putra daerah Bayang ('een bajangnees van geboorte'). Istilah 'soon' dicatat tanpa menambah kin_edges. " + NI,
        "BAYANG",
    ),
    H_htr(
        "H:SOETTA_NANGSATTIJ_BAYANG_1726",
        "soetta nangsattij (baijanger)",
        "Bayang (Baijang)",
        "1726",
        [ev("8515", "0261", 15, 20)],
        "Laporan VOC 4 Jan 1726 (8515_0261): menyebut 'twee baijangers genaamd soetta nangsattij en Sampoeria Eaga' yang ditahan dalam sengketa klaim sembilan budak oleh Raja Tarusan dan bawahannya Nanganjes saat keduanya dikirim ke Bayang membeli padi. " + NI,
        "BAYANG",
    ),
]

WAVE_6 = [
    H_htr(
        "H:DATO_BANDHARA_POUTI_NANG_SATTIJ_SUNGAI_TARAB_1757",
        "dato bandhara Pouti nang moeto, /:alias:/ nang sattij, tot Iongij toap / songy trap",
        "Sungai Tarab (songy trap / Iongij toap)",
        "1757",
        [
            ev("8580", "0010", 18, 25),
        ],
        "Resolusi Politie Padang 11 Apr 1757 (8580_0009-0010): surat balasan Commandeur Thijmon Pieter van Herzeele dan Dewan Padang kepada 'dato bandhara Pouti nang moeto, /:alias:/ nang sattij, tot Iongij toap' (baris 25: 'dato bandharas Pouti songy trap', Sungai Tarab). Menunjukkan gelar 'nang sattij' muncul sebagai alias/julukan Bandaro Putih di Sungai Tarab. " + NI,
        "MINANGKABAU",
    ),
    H_htr(
        "H:DATO_NANSATIE_SUNGAI_PAGU_1779",
        "dato nansatie (empat regent Sungai Pagu)",
        "Sungai Pagu (Iongijpago)",
        "1779",
        [
            ev("8577", "0063", 12, 16),
        ],
        "Kesaksian bersumpah 15 Jul / sidang 3 Agt 1779 (8577_0063): memuat tanda/cap empat regent Sungai Pagu ('wang Caip mahadja Lillo, Bagindo Radjo Boekit, dato Bandhase, dato nansatie') bersama Jang de Pertuang di Sungai Pagu ('Iongijpago'); komposisi empat gelar ini berlanjut sejak 1712 (8503_0266). " + NI,
        "SUNGAI_PAGU",
    ),
]

HOLDERS = WAVE_2 + WAVE_3 + WAVE_4 + WAVE_5 + WAVE_6


def apply_seed(raw):
    seed = json.loads(raw)
    mine = {h["holder_id"] for h in HOLDERS}
    clash = {h["holder_id"] for h in seed["holders"] if h["holder_id"] in mine and MARK not in (h.get("note") or "")}
    assert not clash, clash
    seed["holders"] = [h for h in seed["holders"] if h["holder_id"] not in mine] + [dict(h) for h in HOLDERS]
    seed["holders"].sort(key=lambda h: h["holder_id"])
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply_seed(raw)
    errs = S.validate(json.loads(out))
    assert not errs, errs[:6]
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    d = json.loads(out)
    print("holders:", len(d["holders"]), "| kin:", len(d["kin_edges"]), "| links:", len(d["holder_links"]), "| title_lines:", len(d["title_lines"]))
