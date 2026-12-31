(() => {
  const DATA_URL = './data/graph_v2_data.json?v=20261230a';
  const CLUTTER_LIMIT = 60;

  const ZONE_LABELS = {
    PASISIA_UTARA: 'Pasisia Utara (Aceh–Baros–Tiku–Pariaman)',
    PASISIA_TENGAH: 'Pasisia Tengah (Padang–Koto Tangah–Pauh–Westkust)',
    PASISIA_SELATAN_7PAKSI: '7 Paksi Pesisir Selatan (Tarusan–Indrapura–Tapan)',
    DAREK: 'Darek & Pedalaman Minangkabau',
    RANTAU_TIMUR: 'Rantau Timur (Inderagiri–Jambi–Siak–Kuantan)',
    KOLONIAL_LUAR: 'Simpul Eksternal & Diaspora (Batavia–Silebar–Nias–Madagaskar–Ambon)',
  };

  const state = {
    data: null,
    domain: 'ALL',
    place: '',
    comparePlace: '',
    view: 'network',
    search: '',
    actorQuery: '',
    dhLens: 'ALL',
    yearMin: 1600,
    yearMax: 1799,
    activeTiers: new Set(),
    selectedKey: '',
    selectedEdgeId: '',
    selectedMapPair: null,
    showAll: false,
    zoomBehavior: null,
    simulation: null,
    svgEl: null,
    showEvidenceNodes: false,
    applyHighlight: null,
    fitGraphToViewport: null,
    timeStackMode: 'domain',
    timeLineMode: 'n1',
    timeScaleMode: 'place',
    visualExplainerTab: 'sankey',
    dhModels: null,
    activeDhModel: 'm1',
    colonialVizTab: 'timeline',
    activeBifurcationId: '',
    showAllBifs: false,
    mapTheme: 'light',
    mapPreset: 'westkust',
    mapShowBridges: true,
    mapShowPaksi: true,
    mapShowBanda: true,
    cartoKey: '',
    basemapSource: 'carto',
    basemapNote: '',
    paksiGeo: null,
    bandaGeo: null,
    leafletMap: null,
    leafletTileLayer: null,
    leafletLayers: {},
  };

  const BIFURCATION_CHAINS = [
    {
      id: 'BIF-1636',
      category: 'Geopolitik Aceh',
      tier: 'KORPUS_CETAK',
      placeIds: ['PL-ACEH', 'PL-TIKU', 'PL-PARIAMAN', 'PL-PADANG', 'PL-SALIDO', 'PL-PAINAN', 'PL-BATANG_KAPAS', 'PL-BAYANG'],
      lorenzVerdict: 'MACRO_OR_INSTITUTIONAL_CASCADE',
      lorenzLabel: 'Kaskade Makro-Geopolitik',
      lorenzCheck: 'L1:FAIL · L2:PASS · L3:PASS · L5:PASS',
      decade: '1640-an',
      yearStart: 1636,
      yearEnd: 1663,
      spanLabel: '1636–1663',
      title: 'Wafat Iskandar Muda (1636) & Iskandar Thani (1641) → Oligarki Orang Kaya → Traktat 1659 → Ledakan 1660–1663',
      summary: 'Wafatnya Iskandar Muda (27 Des 1636) & Iskandar Thani (Feb 1641) memicu oligarki orang kaya era Sultanah Safiatuddin (Djajadiningrat; Lombard), disusul perang Perak (1651), blokade pantai barat (1656–1657), dan Traktat 1659 (beban 49.518 3/4 Real). Uji Lorenz: kaskade makro-struktural (gagal L1 sebagai kepakan mikro).',
      locators: 'Djajadiningrat L4928, L5486–5506; Lombard L5331–5360, L6800–6828; CD II L7353–7485; De Leeuw L476–635',
    },
    {
      id: 'BIF-1663',
      category: 'Fiksi Hukum',
      tier: 'KORPUS_CETAK',
      placeIds: ['PL-PAINAN', 'PL-SALIDO', 'PL-PADANG', 'PL-BATANG_KAPAS', 'PL-SILEBAR', 'PL-NIAS', 'PL-PAGARUYUNG'],
      lorenzVerdict: 'MACRO_OR_INSTITUTIONAL_CASCADE',
      lorenzLabel: 'Umpan Balik Institusional',
      lorenzCheck: 'L1:FAIL · L2:PASS · L3:PASS · L5:PASS',
      decade: '1660-an',
      yearStart: 1663,
      yearEnd: 1693,
      spanLabel: '1663–1713',
      title: 'Koalisi 1663 (Tanpa Stadhouder) → Stadhouder Pits (1667) → Retroaktif 1687 & Banting-Balik 1680–1713',
      summary: 'Tahap 1: Traktat Painan 1663 (Groenewegen) adalah koalisi anti-Aceh tanpa gelar Stadhouder. Tahap 2: payung hukum Stadhouder Baros–Silebar baru dirakit pada Feb–Jul 1667 (Jacob Pits), lalu pada 1687 (CD III CDXCVII) diproyeksikan mundur oleh VOC ke 1663. Tahap 3: dibajak balik pasca-1674 lewat Nader Verbond (1680), pemindahan gelar ke EIC (1686), doktrin een gelijck gesag (1702), & gugatan Batipuh–Pagaruyung (1713).',
      locators: 'CD II hlm. 251 & CCCXVI; GM III L34021; DR1680 L41434; NA 8491_0323; CD III CDXCVII; NA 8368_0420; NA 8504_0146',
    },
    {
      id: 'BIF-1674',
      category: 'Elit & Suksesi',
      tier: 'KORPUS_CETAK',
      placeIds: ['PL-SURUASO', 'PL-SUNGAI_TARAB', 'PL-BATIPUAH', 'PL-JAMBI', 'PL-PADANG', 'PL-BATANG_KAPAS', 'PL-LIMO_KAUM', 'PL-PAGARUYUNG'],
      lorenzVerdict: 'COMPOUND_OR_ELITE_BIFURCATION',
      lorenzLabel: 'Bifurkasi Elit / Kompound',
      lorenzCheck: 'L1:PARTIAL · L2:PASS · L3:PASS · L5:PARTIAL',
      decade: '1680-an',
      yearStart: 1674,
      yearEnd: 1687,
      spanLabel: '1674–1686',
      title: 'Wafat Agmetchia (17 Nov 1674) → Efek Berantai 1679–1686',
      summary: 'Kematian satu tokoh pada 17 Nov 1674 memecah pedalaman (de buytenkant vs de binnenkant) → penolakan duta Zulthan Califatoela (1679) → audit materai Nader Verbond (1680) → Radja Piaman Para menjemput Limo Kaum & Samuel Potts (EIC) di Batang Kapas (1686). Uji Lorenz: bifurkasi elit yang berinteraksi dengan faktor makro EIC pasca-Banten 1682.',
      locators: 'GM III: 943–944; DR1679 L14732; DR1680 L41434; BL IOR G/35/198; NA 8492_0068',
    },
    {
      id: 'BIF-1681-EKO',
      category: 'Ekologi & Tambang',
      tier: 'HTR_DIVERIFIKASI_PENELITI',
      placeIds: ['PL-TAMBANG_SALIDO', 'PL-SALIDO', 'PL-PULAU_CINGKUK', 'PL-BATAVIA'],
      lorenzVerdict: 'COMPOUND_OR_ELITE_BIFURCATION',
      lorenzLabel: 'Bifurkasi Kompound (GM V + Citra NA Verif)',
      lorenzCheck: 'L1:PARTIAL · L2:PASS · L3:PASS · L5:PASS',
      decade: '1680-an',
      yearStart: 1681,
      yearEnd: 1695,
      spanLabel: '1681–1695',
      title: 'Gempa 7 Menit & Banjir Bendung Tambang (1681) → Krisis Biaya & Tutup Fase I (1695)',
      summary: 'Gempa 15 Des 1681 & banjir bandang 16 Des 1681 menjebol bendung Muaro Tambang, disusul hujan deras Nov–Des 1690 (GM V: 414; 150 budak sakit). Uji Lorenz (Proposisi 1): amplifikasi kumulatif multi-guncangan ekologis + korupsi hingga 92 budak dikapalkan ke Batavia (1695, citra NA 8366_0014 diverifikasi).',
      locators: 'GM V hlm. 414; NA 8366_0014 (HTR-P2-08, verif); pendamping NA 7964_0028',
    },
    {
      id: 'BIF-1686-BANTEN',
      category: 'Pelarian Elit',
      tier: 'KORPUS_CETAK',
      placeIds: ['PL-SILEBAR'],
      lorenzVerdict: 'PREVENTIVE_BUTTERFLY',
      lorenzLabel: 'Lulus Kuat · Kupu-Kupu Preventif (Prop. 2)',
      lorenzCheck: 'L1:PASS · L2:PASS · L3:PASS · L4:PREVENTIVE · L5:PASS',
      decade: '1680-an',
      yearStart: 1685,
      yearEnd: 1686,
      spanLabel: '1685–1686',
      title: 'Pelarian Malam 2 Pangeran Bengkulu (Jan 1686) → Runtuhnya Ekspedisi 3.000 Serdadu Banten–VOC',
      summary: 'Saat dipaksa jenang Banten Karia Sutra Gistra ikut ke Jawa, pelarian malam Pangeran Sungai Lemau & Sungai Itam (“their escape broake ye neck of their designe”) melumpuhkan ekspedisi 3.000 serdadu Banten–VOC di Silebar dan mencegah jatuhnya York Fort Bengkulu (Proposisi 2 Lorenz).',
      locators: 'Veevers (2020) L8286–8298; BL IOR G/35/1–2',
    },
    {
      id: 'BIF-1692-ADAT',
      category: 'Adat & Kehormatan',
      tier: 'KORPUS_CETAK',
      placeIds: ['PL-AIR_HAJI', 'PL-INDRAPURA', 'PL-PADANG', 'PL-SALIDO'],
      lorenzVerdict: 'DAMPED_OR_POST_HOC_CONTROL',
      lorenzLabel: 'Kontrol Teredam (Saksi Cetak GM V)',
      lorenzCheck: 'L1:PASS · L2:PASS · L3:PARTIAL · L5:FAIL',
      decade: '1690-an',
      yearStart: 1690,
      yearEnd: 1695,
      spanLabel: '1690–1695',
      title: 'Penggeledahan Rumah Radja Parampoan (25 Apr 1692) & Pembelotan 300 Rumah Tangga',
      summary: 'Saksi cetak GM V (11 Des 1692, hlm. 539) & surat NA 8496 mencatat tindakan Resident Boxel di Air Haji terhadap Radja Mangsor & Radja Parampoan memicu pembelotan Pardana Mentry (300 rumah tangga) ke Inggris, sementara amarah Panglima Radja diredam (“diverteren”) Padang.',
      locators: 'GM V hlm. 539 (L24712–24720); pendamping NA 8496_0078 & _0081',
    },
    {
      id: 'BIF-1705-KERBAU',
      category: 'Adat Mikro (Nobody)',
      tier: 'HTR_UNCHECKED',
      placeIds: ['PL-SALIDO', 'PL-SUNGAI_PAGU', 'PL-XIII_KOTO', 'PL-BATANG_KAPAS', 'PL-PAINAN'],
      lorenzVerdict: 'GENERATIVE_BUTTERFLY',
      lorenzLabel: 'Lulus (Provisional HTR) · Kupu-Kupu Generatif',
      lorenzCheck: 'L1:PASS · L2:PASS · L3:PASS · L4:GENERATIVE · L5:PASS',
      decade: '1700-an',
      yearStart: 1705,
      yearEnd: 1705,
      spanLabel: '1705',
      title: 'Denda 1 Kepala Kerbau & 1 Budak → Hancurnya Negeri Salido (30 Mar 1705)',
      summary: 'Panglima Zilida mendenda kerabat Radja Carbo soal 1 kepala kerbau & Nachoda Maharadja soal 1 budak; saksi primer mencatat rantai langsung (“verbittert zijn geworden en gem: negorije Zilida verdistrueert hebben”) oleh rakyat Sungai Pagu & XIII Koto. Lulus L1–L5 (provisional HTR_UNCHECKED).',
      locators: 'NA 8498_0357 L8–26 (HTR_UNCHECKED)',
    },
    {
      id: 'BIF-1738',
      category: 'Agensi Bawah (Kontrol Post Hoc)',
      tier: 'GT_PAGEXML_NA',
      placeIds: ['PL-TAMBANG_SALIDO', 'PL-KROONENBURG', 'PL-SALIDO', 'PL-PADANG', 'PL-BATANG_KAPAS', 'PL-AIR_HAJI'],
      lorenzVerdict: 'DAMPED_OR_POST_HOC_CONTROL',
      lorenzLabel: 'Kontrol Negatif / Risiko Post Hoc',
      lorenzCheck: 'L1:PASS · L2:PASS · L3:FAIL · L5:FAIL',
      decade: '1730-an',
      yearStart: 1738,
      yearEnd: 1742,
      spanLabel: '1738–1741',
      title: 'Pelarian 4 Budak Madagaskar (1738) vs Perang 1740–1741 (Krisis Paralel)',
      summary: '8536_0218_GT sahih mencatat 4 budak Madagaskar lari ke tambang mencari istri mereka (Jan 1738). Namun bacaan dekat 8539_0116 & GM X (L32161–32164) menunjukkan 0 tautan kausal ke perang 1740–1741 (yang dipicu rumor Perang Jawa & lemahnya garnisun). Diposisikan jujur sebagai krisis paralel pasca-likuidasi.',
      locators: 'NA 8536_0218_GT; NA 8539_0116; GM X: 655–656 (L32161–32164)',
    },
    {
      id: 'BIF-1793-BERGMAN',
      category: 'Aktor Tunggal (Epilog)',
      tier: 'KORPUS_CETAK',
      placeIds: ['PL-PADANG'],
      lorenzVerdict: 'GENERATIVE_BUTTERFLY',
      lorenzLabel: 'Lulus (Aktor Tunggal) · Kupu-Kupu Generatif',
      lorenzCheck: 'L1:PASS · L2:PASS · L3:PASS · L4:GENERATIVE · L5:PARTIAL',
      decade: '1780-an',
      yearStart: 1760,
      yearEnd: 1785,
      spanLabel: 'Des 1793 (Epilog)',
      title: 'Pembelotan 1 Pegawai VOC Nicolaas Bergman (Des 1793) → Pendudukan Padang oleh Le Même',
      summary: 'Dipisahkan 55 tahun dari likuidasi Salido 1738: pembelotan 1 pegawai VOC (Nicolaas Bergman) memandu korsar Prancis Le Même menduduki Padang ±2 minggu pada Des 1793 (klik untuk meninjau lanskap Padang akhir abad ke-18).',
      locators: 'Netscher (1881): 71; Padang in het laatst der XVIIIe.md L2566–2947',
    },
    {
      id: 'BIF-1718-TIMUR',
      category: 'Rantau Timur & Malaka',
      tier: 'KORPUS_CETAK',
      placeIds: ['PL-PAGARUYUNG', 'PL-SIAK_KUANTAN', 'PL-MALAKA'],
      lorenzVerdict: 'COMPOUND_OR_ELITE_BIFURCATION',
      lorenzLabel: 'Bifurkasi Dinasti Regional (Prop. 1)',
      lorenzCheck: 'L1:PARTIAL · L2:PASS · L3:PASS · L5:PARTIAL',
      decade: '1710-an',
      yearStart: 1677,
      yearEnd: 1785,
      spanLabel: '1677–1785',
      title: 'Rantai Pembanding Rantau Timur: Blanco Rembau (1684) → Putri Djamilan & Radja Ketjil (1717–1718) → Rembau 1779/1785',
      summary: 'Ekspedisi Thomas Dias membawa 2 gesegelde blanco’s Pagaruyung untuk Rembau (1684); surat Putri Djamilan (1717) & penaklukan Johor oleh Radja Ketjil / Sultan Abduldjalim Alam (1718, terpisah dari 4 Radja Kitchil Pantai Barat 1666–1693); serta kontrak Rembau 1779 (penolakan raja) & 1785 (Sulthan Achmat Ibeni Radja Baijang; 0 kemunculan nama Melewar di korpus VOC).',
      locators: 'CD3 L9076; GM IV L33960; GM VI L34360; GM VII L13565, L16241, L21199; CD5 L18023; CD6 L8075, L17761, L23397',
    },
    {
      id: 'BIF-1680-MATERAI',
      category: 'Audit Adat & Materai',
      tier: 'KORPUS_CETAK',
      placeIds: ['PL-PADANG', 'PL-SURUASO', 'PL-PAUH', 'PL-PAGARUYUNG'],
      lorenzVerdict: 'PREVENTIVE_BUTTERFLY',
      lorenzLabel: 'Lulus Kuat · Audit Adat Preventif (Prop. 2)',
      lorenzCheck: 'L1:PASS · L2:PASS · L3:PASS · L4:PREVENTIVE · L5:PASS',
      decade: '1680-an',
      yearStart: 1680,
      yearEnd: 1680,
      spanLabel: '1680',
      title: 'Audit Materai Surat Suruaso & Nader Verbond Padang (1680) → Tolak Surat Palsu',
      summary: 'Pemeriksaan satu materai surat utusan Suruaso oleh penghulu Padang membongkar valsche bevelbrieven dan mengunci batas somba tahunan dalam Nader Verbond.',
      locators: 'DR1680 L41434–41830',
    },
    {
      id: 'BIF-1690-ROTE',
      category: 'Agensi Bawah (Emansipasi)',
      tier: 'HTR_DIVERIFIKASI_PENELITI',
      placeIds: ['PL-SALIDO', 'PL-PULAU_CINGKUK', 'PL-PADANG'],
      lorenzVerdict: 'PREVENTIVE_BUTTERFLY',
      lorenzLabel: 'Agensi Bawah · Emansipasi Preventif',
      lorenzCheck: 'L1:PASS · L2:PASS · L3:PASS · L4:PREVENTIVE · L5:PARTIAL',
      decade: '1690-an',
      yearStart: 1690,
      yearEnd: 1695,
      spanLabel: '1690–1695',
      title: 'Penebusan Diri Tunai 17 Budak Rote (1690) vs Deportasi 92 Budak (1695)',
      summary: '11 dewasa + 6 anak budak Rote menghimpun 50 & 40 rx tunai agar bertahan di Pasisia, memutus jalur deportasi paksa yang menimpa 92 budak lain ke Batavia pada 1695.',
      locators: 'NA 8494_0183–0184 (Citra NA Diverifikasi); NA 8366_0014',
    },
    {
      id: 'BIF-1702-PAUH',
      category: 'Konstitusi Adat',
      tier: 'HTR_UNCHECKED',
      placeIds: ['PL-PAUH', 'PL-PADANG', 'PL-PADANG_GANTING', 'PL-KOTO_TANGAH', 'PL-PAGARUYUNG'],
      lorenzVerdict: 'COMPOUND_OR_ELITE_BIFURCATION',
      lorenzLabel: 'Koreksi Konstitusional Adat (Provisional)',
      lorenzCheck: 'L1:PASS · L2:PASS · L3:PASS · L5:PARTIAL',
      decade: '1700-an',
      yearStart: 1702,
      yearEnd: 1702,
      spanLabel: '1702',
      title: 'Rekayasa Surat Palsu Pauh (1702) → Doktrin Kesetaraan Een Gelijck Gesag',
      summary: 'Klaim surat palsu 3 tokoh lokal menuntut pembunuhan Sutan Emas dibongkar Tuan Kadi Padang Ganting & Kaisar Indramacha, melahirkan rumusan kesetaraan kuasa darat–pesisir.',
      locators: 'NA 8368_0243–0265, 0420–0421, 0445–0450 (HTR_UNCHECKED)',
    },
    {
      id: 'BIF-1705-INDRAPURA',
      category: 'Diplomasi & Peredaman',
      tier: 'HTR_UNCHECKED',
      placeIds: ['PL-INDRAPURA', 'PL-AIR_HAJI', 'PL-PAGARUYUNG'],
      lorenzVerdict: 'DAMPED_OR_POST_HOC_CONTROL',
      lorenzLabel: 'Kontrol Peredaman Diplomatik',
      lorenzCheck: 'L1:PASS · L2:PASS · L3:PASS · L4:PREVENTIVE · L5:FAIL',
      decade: '1700-an',
      yearStart: 1705,
      yearEnd: 1705,
      spanLabel: 'Nov 1705',
      title: 'Seruan Perang Atas Nama Pagaruyung Diserahkan Sultan Indrapura ke Sersan VOC',
      summary: 'Surat mobilisasi senjata Sikilang Air Bangis–Manjuto kepada Sultan Muhammad Syah Indrapura langsung diserahkan sang Sultan ke Sersan VOC Barend Hasselman di Air Haji, memadamkan front selatan.',
      locators: 'NA 8498_0114 (HTR_UNCHECKED)',
    },
    {
      id: 'BIF-1713-NISAN',
      category: 'Simbolik & Blokade Darek',
      tier: 'KORPUS_CETAK',
      placeIds: ['PL-PARIAMAN', 'PL-PAUH', 'PL-BATIPUAH', 'PL-PAGARUYUNG', 'PL-SURUASO', 'PL-SUNGAI_TARAB', 'PL-ULAKAN', 'PL-PADANG'],
      lorenzVerdict: 'COMPOUND_OR_ELITE_BIFURCATION',
      lorenzLabel: 'Bifurkasi Simbolik (Saksi Cetak GM VII)',
      lorenzCheck: 'L1:PASS · L2:PASS · L3:PASS · L4:GENERATIVE · L5:PASS',
      decade: '1710-an',
      yearStart: 1712,
      yearEnd: 1713,
      spanLabel: '1712–1713',
      title: 'Sitaan 2 Batu Nisan Priaman (1712–1713) → Blokade Darek & Jalur Damai Putri Jamilan',
      summary: 'Saksi cetak GM VII (20 Nov 1713, hlm. 15) mencatat tuntutan pengembalian 2 graffsteenen Priaman, mediasi Sultan Indrapura, & serbuan Radja Soeroewassa ke Pauh; pendamping NA 8504 memuat surat damai Putri Jamilan & intelijen dagang Tuan Kadi Solok.',
      locators: 'GM VII hlm. 15 (L825–849); pendamping NA 8504_0033–0368',
    },
    {
      id: 'BIF-1732-BINNEWIJSEND',
      category: 'Akuntansi & Demografi Bawah',
      tier: 'HTR_DIVERIFIKASI_PENELITI',
      placeIds: ['PL-MADAGASKAR', 'PL-PADANG', 'PL-PULAU_CINGKUK', 'PL-TAMBANG_SALIDO'],
      lorenzVerdict: 'MACRO_OR_INSTITUTIONAL_CASCADE',
      lorenzLabel: 'Kaskade Demografis–Akuntansi (Citra NA Verif)',
      lorenzCheck: 'L1:FAIL · L2:PASS · L3:PASS · L4:GENERATIVE · L5:PASS',
      decade: '1730-an',
      yearStart: 1732,
      yearEnd: 1738,
      spanLabel: '1732–1738',
      title: 'Mortalitas Binnewijsend (1732) & 20 Visum (1737) → Likuidasi Tambang Salido (1738)',
      summary: 'Pelayaran Binnewijsend (190→151 penyintas), 20 akta visum (36 kematian), perkara kolusi (8536_0320_GT), serta defisit f 171.441 / lastpost f 40.635 memaksa pembubaran resmi tambang 1738.',
      locators: 'NA 11257; NA 8526_0638; NA 8536_0230 & _0320_GT',
    },
  ];

  const LORENZ_MODEL_BRIDGE_ROWS = [
    {
      code: 'L1',
      label: 'Skala Pemicu Mikro',
      markov: 'Membedakan perpindahan status akibat guncangan makro (BIF-1636) dari gejolak lokal.',
      hawkes: 'Mencegah pencampuran guncangan eksogen makro dengan eksitasi endogen antar-kejadian.',
    },
    {
      code: 'L2',
      label: 'Kondisi Awal Tak-Stabil',
      markov: 'Menguji apakah sel transisi diam (S_t → S_t) berada di ambang ketegangan laten atau stabilitas nyata.',
      hawkes: 'Menjelaskan mengapa intensitas latar μ(t) tidak stasioner di era transisi politik.',
    },
    {
      code: 'L3',
      label: 'Mekanisme Amplifikasi Terlacak',
      markov: 'Pagar anti-post hoc: mencegah pembacaan P(S_{t+1} | S_t) (mis. internal_conflict → voc_alliance = 32/54; voc_alliance → internal_conflict = 28/142) sebagai hukum kausal otomatis.',
      hawkes: 'Operasionalisasi arsip syarat E_confounding & E_identification pada G_causal = 0 (kasus BIF-1738 vs kabar Perang Jawa di GM_10 L32161–32164).',
    },
    {
      code: 'L4',
      label: 'Disproporsi & Arah (Generatif vs Preventif)',
      markov: 'Membaca arah hasil tanpa menyamakan kegagalan eskalasi dengan ketiadaan agensi lokal.',
      hawkes: 'Kritik kernel eksitasi positif (α ≥ 0): kasus BIF-1686-BANTEN memperlihatkan efek preventif / inhibisi yang memadamkan eskalasi.',
    },
    {
      code: 'L5',
      label: 'Kontrol Peredaman & Kontrafaktual',
      markov: 'Membuka kotak hitam transisi bertahan voc_alliance → voc_alliance (100/142) yang memuat gangguan teredam BIF-1692-ADAT.',
      hawkes: 'Menyediakan kasus kontrol negatif agar uji residual terbebas dari bias seleksi.',
    },
    {
      code: 'L6',
      label: 'Bobot Epistemik Arsip',
      markov: 'Menjaga pemisahan set penuh (corpus_345_all_including_htr_unchecked) vs set sumber terverifikasi.',
      hawkes: 'Mengunci syarat sumber G_sourcecrit & gerbang kesiapan R-O1..R-O10 (0/10 PASS).',
    },
  ];

  const PLACE_NARRATIVE_BLURBS = {
    'PL-ACEH': 'Pusat kesultanan maritim yang mengikat monopoli lada Pantai Barat di bawah Iskandar Muda (wafat 27 Des 1636); wafatnya Iskandar Thani (Feb 1641) memicu kebangkitan oligarki Orang Kaya era Sultanah Safiatuddin (1641–1675), Perang Perak (1651), blokade 1657, dan Traktat 1659 (beban 49.518 3/4 Real) yang menyulut ledakan 1660–1663.',
    'PL-AIR_HAJI': 'Simpul selatan Banda Sapuluah (Paksi V) yang menyambungkan Indrapura, Silaut, dan Tapan; mencerminkan keterlibatan Radja Aier Hadje dalam konflik Nangsattij (1687), penggeledahan rumah Radja Parampoan (1692), pelarian Datou Panda ke Tapan Kitsjil (1704), serta Suku Yang Ampek & Penghulu Tiga Ibu (1710–1713).',
    'PL-MALAKA': 'Pelabuhan kunci Selat Malaka dalam jejaring Rantau Timur: menjadi tujuan ekspedisi Thomas Dias membawa 2 blanco Pagaruyung untuk Rembau (1684), surat Putri Djamilan (1717), gejolak Siak–Bugis (1756–1761), serta kontrak Rembau 1759–1785.',
    'PL-SIAK_KUANTAN': 'Koridor Rantau Timur (Siak, Bengkalis, Patapahan, Kuantan): pangkalan Radja Ketjil (1718) & penerusnya Radja Alam / Radja Mahomet (1756–1761) serta batas sengketa jangkauan ekspedisi Thomas Dias (1685).',
    'PL-TIGA_LURAH_TAPAN': 'Wilayah selatan Tapan–Lunang–Silaut: penyaringan 2.012 ZIP HTR VOC mencatat 0 kemunculan istilah Basa Ampek Balai/Makhdum dan menampakkan nomenklatur sezaman Tiga Loeras / Tappang serta pelarian Datou Panda–Radia Passissir (1704–1706).',
    'PL-PAINAN': 'Paksi IV dalam Pasisia Selatan. Pada CD III CDXLVII (10 Mar 1681), Radja Carbou berdiri sebagai tuan tanah merdeka (vryheer) di luar trah Indrapura; dalam pemetaan ESTA (HCUBNK), Painan sempat digabung dengan Sillida di ESTA_390 sehingga di Graf v2 tetap dipisahkan.',
    'PL-PADANG': 'Kantor utama VOC Westkust sekaligus kota dewan kolektif: akta CD IV DXCVII (19 Jun 1698) memisahkan Panglima-radja, Dato Bandhara Padang, Radja d\'Ilier, Radja de Padang, dan Radja Darat; juga pusat korespondensi ibu–putri Radja Parampoan (1705, HTR_UNCHECKED).',
    'PL-INDRAPURA': 'Kesultanan pesisir otonom (Paksi VII) yang berinteraksi dengan VOC, Banten, dan EIC; memelihara mekanisme perwalian matrilineal Radja Parampoan (1688–1707) dan dalam salinan Tambo Inderapura menolak posisi sebagai sapiah balahan dari Pagaruyung.',
    'PL-BATANG_KAPAS': 'Titik balik krisis 1686: Radja Piaman Para menjemput utusan Limo Kaum dan Samuel Potts (EIC), lalu surat 12 Apr 1686 (NA 8491_0323, HTR_UNCHECKED) memindahkan gelar Panglijma Tsjaia Radja (Baros–Silebar) ke komandan Inggris.',
    'PL-SALIDO': 'Paksi III sekaligus simpul Tambang Emas Salido; Dewan Salido beranggotakan 4 penghulu Sungai Pagu + 4 XIII Koto (Vogel L23660), selaras dengan 4 Soucos (Maleyo, Tigalares, Panny, Campey) pada CD III CDXCVIII (1687).',
    'PL-SILEBAR': 'Ujung selatan formula VOC Baros–Silebar. Seperti dicatat Veevers (2020, BL IOR G/35/1–2), pada Des 1685–Jan 1686 VOC justru memakai jenang dan surat Raja Banten untuk menekan EIC di Bengkulu–Silebar ("Twin Cloaks of Suzerainty").',
    'PL-NIAS': 'Pulau pemasok budak utama ke Pantai Barat. Pada 1693 (CD IV DIL–DLVI L2024–2031), 7 kontrak Vaandrig Joannes Sas memaksa penundukan pada stadhouder Minangkabau meski mengakui Nias belum pernah menjadi vasal raja mana pun.',
    'PL-PAGARUYUNG': 'Toponim ini muncul lebih dulu dalam korpus VOC melalui Rantau Timur (Inderagiri 1641, Sitiung 1645, Jambi 1663, Siak–Kuantan 1683–1685) sebelum hadir episodik 7 kali di Pantai Barat saat krisis EIC 1686–1687 dan bersaksi kontrak Al-Qur’an di Padang 1779–1789.',
    'PL-SIGUNTUR_DHARMASRAYA': 'Kerajaan Siguntur Dharmasraya di Hulu Batang Hari (terpisah ketat dari homonim Siguntur Pesisir PL-SIGUNTUR): pusat Triad Hulu Batang Hari di bawah Baginda Ratoe (NA 8372/8450/8485/8459; GM VIII:47, 1708–1732) dan formula batas kaki Gunung Berapi (Gallop 2015 Fig. 5).',
    'PL-SITIUNG': 'Simpul kunci Hulu Batang Hari: 1645 (dorp sitijongh) mencegat surat Jambi ke Pagger Oedjongh & mengalihkan lada ke Indragiri (GLOBALISE v2 inv. 1155); 1708–1732 basis Radja Itam dalam Triad Batang Hari.',
    'PL-SIJUNJUNG': 'Koridor Darek Timur penghubung Tanah Datar ke Batang Hari & Kuantan: tercatat dalam memorandum kelarasan 1716 (padang Siboessoe, Soemanik, NA 8505_0025) serta dinamika Radja Sijoenjang 1714.',
    'PL-BUO_SUMPUR_KUDUS': 'Dua takhta timur Rajo Tigo Selo (paggerCoejong, sompoe, boeo) yang direkam saksi Jambi Dato Melokang pada 2 Feb 1740 (NA 8466_0177, 44 tahun sebelum Marsden) serta 2 matriks cap Raja Adat Buo (Gallop 2015).',
    'PL-LIMUN_TAMBESI': 'Distrik tambang emas pedalaman Minangkabau di hulu Jambi–Palembang: sasaran surat palsu Poetri Smelan 1726 (GM VIII:47), pergerakan Triad 1732, & surat Palembang ke 4 Kepala Tanah Datar 1751 (GM XII:107–108).',
    'PL-LIMO_KAUM': 'Kelarasan Bodi Caniago di Darek yang secara adat menolak kekuasaan raja tunggal, namun dua utusannya (Radjas Duachelas) dijemput ke Batang Kapas oleh koalisi Banda Sapuluah–EIC pada 1686 (NA 8492_0068, HTR_DIVERIFIKASI_PENELITI).',
    'PL-BAROS': 'Ujung utara formula Baros–Silebar dan bekas pos Aceh; memiliki dualisme kepemimpinan lokal Radia d\'Ilhier (Mage Radia) dan Radia d\'Houlou (CD III DXXXII, 1690) serta catatan perpindahan Suku Magek (NA 8504_0223, HTR_UNCHECKED).',
  };

  const NARRATIVE_CHAPTERS = [
    {
      id: 'CH-1',
      era: '1600–1685',
      title: 'Babak 1 · Mengapa Pasisia Bukan Rantau Nan Tigo Djoerai',
      literature: 'L. C. Westenenk (1918), De Minangkabausche Nagari (westenenk_nagari.md L3043–3063, L1619, L3114–3136).',
      quote: '“...de rantau nan tigo djoerai, nl. den bovenloop van de Batang Hari, dien van de Koeantan en de boven-Kampar kiri... De \'wilde Westkust\' werd niet speciaal tot de rantau gerekend.” — Westenenk (1918: 60–61, L3043–3063)',
      gap: 'Westenenk (L3116–3136) mengaku tidak sanggup mengurai “labirin” (doolhof) gelar radjo di pesisir barat karena ketiadaan korpus surat abad ke-17 serta melewatkan jabatan politik perempuan (Radja Parampoan).',
      answer: 'Graf v2 memetakan 5 lapis kemunculan nama Pagaruyung: sebutan perdana muncul lewat Rantau Timur (1641 Inderagiri DR1640–1641 L15100; 1663 Jambi NA 7612_0404 HTR_UNCHECKED; 1683–1685 Siak–Kuantan NA 8589/8064 HTR_UNCHECKED), baru muncul episodik 7× di Pantai Barat saat krisis EIC 1686–1687, sementara Pasisia terpetakan sebagai 4 zona polisentris otonom.',
      preset: { domain: 'PAGARUYUNG_RANTAU', place: 'PL-PAGARUYUNG', comparePlace: '', yearMin: 1640, yearMax: 1687, dhLens: 'ALL', showEvidenceNodes: true },
    },
    {
      id: 'CH-2',
      era: '1663–1693',
      title: 'Babak 2 · Twin Cloaks of Suzerainty & Efek Banting-Balik (Legal Boomerang)',
      literature: 'W. J. A. de Leeuw (1926, HetPainanschContract.md L675–825); J. Kathirithamby-Wells (1977, L788–833); David Veevers (2020, The Origins of the British Empire in Asia, L8185–8298).',
      quote: '“the Dutch were utilising ‘that threadbare Cloake the King of Bantam’ for the legitimacy to pursue ‘their wicked designes and Practices against you’.” — Veevers (2020: 191, BL IOR G/35/2, L8193–8195)',
      gap: 'De Leeuw berhenti di 1663–1667 tanpa mengaudit proyeksi retroaktif 1687; sedangkan Veevers hanya menyorot jubah Raja Banten di Bengkulu–Silebar (1685–1686) dan tidak melihat pembajakan balik jubah Minangkabau di Batang Kapas.',
      answer: 'Uji arsip menunjukkan 3 tahap: (1) 1663 Groenewegen adalah koalisi anti-Aceh dengan 0 Stadhouder; (2) 1667 Jacob Pits merakit fiksi Stadhouder Coning der Westerstranden (GM III L34021; CD II CCCXVI); (3) 12 Apr 1686 koalisi Batang Kapas–Limo Kaum–EIC membajak balik klaim Baros–Silebar dan memindahkan gelar Panglijma Tsjaia Radja ke komandan Inggris (NA 8491_0323 HTR_UNCHECKED; BL IOR G/35/198), yang dibalas VOC lewat proyeksi mundur CD III CDXCVII (1687) dan ekstensi fiksi ke Nias 1693 (CD IV L2024–2031: “schoon nog noyt vassalen”).',
      preset: { domain: 'ALL', place: 'PL-BATANG_KAPAS', comparePlace: 'PL-SILEBAR', yearMin: 1663, yearMax: 1693, dhLens: 'ALL', showEvidenceNodes: true },
    },
    {
      id: 'CH-3',
      era: '1673–1713',
      title: 'Babak 3 · Politisasi Ampek Suku, Sungai Pagu, & Kemandirian Nagari',
      literature: 'Darwis Thaib (1965, hlm. 117–121, L273–303 & L444–453); Zainal Arifin (2017, Nagari Ba Ampek Suku, L496–592).',
      quote: '“...kato-kato ‘Berdiri Radjo, sekato Alam’ tidak masuk Tjupak-Usali... oleh karena Kelarasan Adat Budi-Tjaniago dan Kelarasan Koto-Piliang tidak mendapat kata-sepakat membentuk Kerajaan Minangkabau.” — Darwis Thaib (1965: 121, L446–451)',
      gap: 'Darwis Thaib berstatus gejala adat 1965 tanpa arsip abad ke-17; sementara studi Zainal Arifin (2017) di Nagari Tumenggung bersifat sinkronis abad ke-21 dan hanya menduga kapan politisasi nama Pagaruyung terjadi.',
      answer: 'Arsip VOC menyambungkan struktur 4 Basa Andiko Sungai Pagu langsung dengan 4 Soucos Salido (CD III CDXCVIII Pasal 4, 1687, KORPUS_CETAK) dan Sri Nara (DR1673 L8420); merekam politisasi Pagaruyung/Limo Kaum secara sezaman pada 1686 (NA 8492_0068 HTR_DIVERIFIKASI_PENELITI); doktrin kesetaraan een gelijck gesag Padang Ganting (NA 8368_0420–0450, 1702, HTR_UNCHECKED); serta aktor ampatsoekoe, Sicoembang Jangampat, dan magat soekoe (NA 8501–8504, HTR_UNCHECKED).',
      preset: { domain: 'ALL', place: 'PL-SALIDO', comparePlace: 'PL-LIMO_KAUM', yearMin: 1673, yearMax: 1715, dhLens: 'ADAT_LOCAL_TITLE', showEvidenceNodes: false },
    },
    {
      id: 'CH-4',
      era: '1673–1721',
      title: 'Babak 4 · Sistem Politik Adat Raja Perempuan (Radja Parampoan)',
      literature: 'Luthra, Todorov, Jeurgens, & Colavizza (2022), Unsilencing Colonial Archives via Automated Entity Recognition (docs/DH/luthra2022).',
      quote: '“Translaat gesz: door de oude, en Jangeradja Parampoangs vrouw van den overleden, enden tegenwoordigen Panglima radia... moeder en dogter” — NA 1.04.02 inv. 8498_0118 (22 Nov 1705, HTR_UNCHECKED)',
      gap: 'Indeks resmi kolonial dan risalah nagari standar nyaris membungkam peran politik perempuan adat pesisir, atau menyatukannya ke figur mitis tunggal.',
      answer: 'Subgraf Raja Perempuan di Graf v2 (18 simpul otoritas perempuan adat lintas 8 tempat kanonik: 8 KORPUS_CETAK + 10 HTR_UNCHECKED) memperlihatkan jabatan kolektif serentak (ibu–putri Padang 1705; ibu–adik ibu Indrapura 1707), perwalian matrilineal Indrapura (1688/1697 GM V), penjamin hukum adat (“onse ponglou radja parampouan als borge”, NA 8504_0139), mediasi Dewan 12 Penghulu, hingga surat resmi VOC kepada “radja parampouan van minangcabou” (NA 8504_0328).',
      preset: { domain: 'ALL', place: '', comparePlace: '', yearMin: 1655, yearMax: 1725, dhLens: 'FEMALE_ADAT_SOVEREIGN_OR_REGENT', showEvidenceNodes: false },
    },
    {
      id: 'CH-5',
      era: 'Batas Arsip',
      title: 'Babak 5 · Empat Pertanyaan Terbuka & Disiplin Zero-Overclaim',
      literature: 'Borrini dkk. (2026); Frossard dkk. (2026); Petram dkk. (2024); Carroll dkk. (2020) [CARE & FAIR].',
      quote: '“Seluruh kutipan dari 2.012 bundel ZIP HTR lokal (inv. 7527–9540) yang belum dicocokkan dengan citra pindaian asli diberi label HTR_UNCHECKED.”',
      gap: 'Empat celah yang masih terbuka: (1) naskah Melayu/Jawi pra-1681 (inv. < 7527) di balik DR1679 & GM III–IV; (2) 98 simpul & 213 sisi HTR_UNCHECKED menunggu cek citra visual NA; (3) penanggalan kapan Indrapura menolak status sapiah balahan (Tambo Inderapura); dan (4) 79 bundel SWK Zenodo yang belum ditambang.',
      answer: 'Graf v2 menutup spekulasi dengan memisahkan identity_status dari relation_status, menghitung absence_risk_by_place per wilayah, menautkan 15/48 tempat ke ESTA (doi:10.34894/HCUBNK), dan menjaga 6 pagar anti-konflasi aktif.',
      preset: null,
    },
  ];

  const DOMAIN_COLORS = {
    PANGLIMA_REGEN: '#8f2326',
    PAINAN_PASISIA: '#1d6f5f',
    ENCLOSURE_SALIDO: '#b07d1c',
    PAGARUYUNG_RANTAU: '#6d4c8a',
    G6_BASELINE: '#1c7ed6',
  };

  const DOMAIN_SHORT = {
    PANGLIMA_REGEN: 'Panglima → Regen',
    PAINAN_PASISIA: 'Painan & Pasisia',
    ENCLOSURE_SALIDO: 'Enclosure Salido',
    PAGARUYUNG_RANTAU: 'Pagaruyung & Rantau',
    G6_BASELINE: 'Baseline G6',
  };

  const MAP_PRESETS = {
    westkust: { center: [-1.1, 100.3], zoom: 7, label: 'Pantai Barat' },
    paksi: { center: [-1.62, 100.72], zoom: 9, label: 'Salido–Painan–Paksi' },
    sumatra: { center: [-0.2, 101.3], zoom: 6, label: 'Sumatra–Darek–Rantau' },
    diaspora: { center: [-6.5, 88.0], zoom: 4, label: 'Diaspora Samudra Hindia' },
  };

  const esc = (v) => String(v ?? '')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');

  const tierColor = (tid) => {
    const t = (state.data?.metadata?.epistemic_tiers || []).find((x) => x.id === tid);
    return t ? t.color : '#5a6470';
  };

  const resolvePlaceParam = (raw) => {
    if (!raw || !state.data) return '';
    const map = state.data.metadata.legacy_key_to_place_id || {};
    return map[raw] || map[raw.toUpperCase()] || '';
  };

  const hasDomain = (item, domainOverride = null) => {
    const dom = domainOverride || state.domain;
    if (dom === 'ALL') return true;
    return (item.domains || [item.domain]).includes(dom);
  };

  const isEvidenceNode = (n) => Boolean(n && (n.kind === 'EVENT_EVIDENCE' || n.is_evidence_node));

  const cleanDisplayLabel = (n) => {
    if (!n) return '';
    if (n.display_label) return n.display_label;
    let s = String(n.label || '');
    if (n.kind === 'ACTOR' && s.includes(' [')) s = s.split(' [', 1)[0].trim();
    s = s.replace(/^\[(?:CARE|RVJ|VOC-MC|SM|HTR|GT)[^\]]*\]\s*/i, '').trim();
    return s || String(n.label || '');
  };

  const nodeMatchesActorQuery = (n) => {
    const q = state.actorQuery.trim().toLowerCase();
    if (!q) return true;
    const hay = [n.label, n.key, n.source_locator, n.quote, n.anti_conflation_note].join(' ').toLowerCase();
    return hay.includes(q);
  };

  const configureNav = () => {
    const isDjango = window.location.pathname.includes('/riset/');
    const signout = document.getElementById('link-signout');
    if (signout && isDjango) {
      signout.hidden = false;
    }
    const etnLink = document.getElementById('link-etnografi');
    if (etnLink && isDjango) {
      etnLink.href = '../etnografi/';
    }
  };

  const readUrlParams = () => {
    const p = new URLSearchParams(window.location.search);
    state.place = resolvePlaceParam(p.get('place') || '');
    state.comparePlace = resolvePlaceParam(p.get('compare') || '');
    const dom = p.get('domain');
    if (dom && (state.data.metadata.domains || []).some((d) => d.id === dom)) state.domain = dom;
    const vw = p.get('view');
    if (['network', 'flow', 'time', 'matrix', 'map', 'dhlab', 'colonial', 'adjudication'].includes(vw)) state.view = vw;
    const md = p.get('model');
    if (['m1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm8'].includes(md)) state.activeDhModel = md;
    if (p.get('q')) {
      state.actorQuery = p.get('q');
      const aq = document.getElementById('actor-search');
      if (aq) aq.value = state.actorQuery;
    }
    if (p.get('y0')) state.yearMin = Math.max(1600, Number(p.get('y0')) || 1600);
    if (p.get('y1')) state.yearMax = Math.min(1799, Number(p.get('y1')) || 1799);
    if (state.place) state.selectedKey = state.place;
  };

  const syncUrl = () => {
    const p = new URLSearchParams();
    if (state.place) p.set('place', state.place);
    if (state.comparePlace) p.set('compare', state.comparePlace);
    if (state.domain !== 'ALL') p.set('domain', state.domain);
    if (state.view !== 'network') p.set('view', state.view);
    if (state.view === 'dhlab' && state.activeDhModel) p.set('model', state.activeDhModel);
    if (state.actorQuery.trim()) p.set('q', state.actorQuery.trim());
    if (state.yearMin > 1600) p.set('y0', String(state.yearMin));
    if (state.yearMax < 1799) p.set('y1', String(state.yearMax));
    const q = p.toString();
    history.replaceState(null, '', q ? `?${q}` : window.location.pathname);
  };

  const dhLensMatchesNode = (n) => {
    if (!n || state.dhLens === 'ALL') return true;
    if (state.dhLens === 'WOMAN') return n.gender === 'WOMAN';
    if (state.dhLens === 'FEMALE_ADAT_SOVEREIGN_OR_REGENT') return n.role_category === 'FEMALE_ADAT_SOVEREIGN_OR_REGENT';
    if (state.dhLens === 'ENSLAVED_OR_SUBALTERN_ACTOR') return n.role_category === 'ENSLAVED_OR_SUBALTERN_ACTOR';
    if (['COLONIAL_OFFICIAL_MALFEASANCE', 'EIC_RESIDENT_PRIVATE_TRADE', 'FOREIGN_INTERMEDIARY'].includes(state.dhLens)) {
      return n.role_category === state.dhLens;
    }
    if (state.dhLens === 'ADAT_LOCAL_TITLE' || state.dhLens === 'VOC_COLONIAL_TERM' || state.dhLens === 'MIXED') {
      return n.term_origin === state.dhLens;
    }
    return true;
  };

  const edgeMatchesFilter = (e, nodeByKey, { domainOverride = null, applyPlace = true } = {}) => {
    if (!hasDomain(e, domainOverride)) return false;
    if (!state.activeTiers.has(e.epistemic_tier)) return false;
    if (e.year_end < state.yearMin || e.year_start > state.yearMax) return false;
    if (applyPlace && (state.place || state.comparePlace)) {
      const targets = new Set([state.place, state.comparePlace].filter(Boolean));
      const ep = e.place_ids || [];
      if (!ep.some((id) => targets.has(id)) && !targets.has(e.source) && !targets.has(e.target)) return false;
    }
    if (state.dhLens !== 'ALL') {
      const sn = nodeByKey.get(e.source);
      const tn = nodeByKey.get(e.target);
      if (!dhLensMatchesNode(sn) && !dhLensMatchesNode(tn)) return false;
    }
    if (state.actorQuery.trim()) {
      const sn = nodeByKey.get(e.source);
      const tn = nodeByKey.get(e.target);
      const hay = `${e.edge_id} ${e.label} ${e.source_locator || ''} ${e.quote || ''}`.toLowerCase();
      const q = state.actorQuery.trim().toLowerCase();
      if (!hay.includes(q) && !(sn && nodeMatchesActorQuery(sn)) && !(tn && nodeMatchesActorQuery(tn))) return false;
    }
    return true;
  };

  const computeBridges = (sub) => {
    if (!state.place || !state.comparePlace || state.place === state.comparePlace) {
      return { directEdges: [], sharedNodes: [], sharedNodeKeys: new Set(), directEdgeIds: new Set(), nodesA: new Set(), nodesB: new Set() };
    }
    const pA = state.place;
    const pB = state.comparePlace;
    const incA = new Set();
    const incB = new Set();
    const nodesA = new Set();
    const nodesB = new Set();

    sub.activeEdges.forEach((e) => {
      if (e.source === pA && e.target !== pA) incA.add(e.target);
      if (e.target === pA && e.source !== pA) incA.add(e.source);
      if (e.source === pB && e.target !== pB) incB.add(e.target);
      if (e.target === pB && e.source !== pB) incB.add(e.source);
    });
    sub.visibleNodes.forEach((n) => {
      if (n.kind === 'PLACE') return;
      const ps = n.place_ids || [];
      if (ps.includes(pA) || incA.has(n.key)) nodesA.add(n.key);
      if (ps.includes(pB) || incB.has(n.key)) nodesB.add(n.key);
    });

    const directEdges = sub.activeEdges.filter((e) =>
      (nodesA.has(e.source) && nodesB.has(e.target)) ||
      (nodesB.has(e.source) && nodesA.has(e.target)) ||
      (e.source === pA && e.target === pB) ||
      (e.source === pB && e.target === pA)
    );
    const sharedNodeKeys = new Set([...nodesA].filter((k) => nodesB.has(k)));
    const sharedNodes = [...sharedNodeKeys].map((k) => sub.nodeByKey.get(k)).filter(Boolean);
    const directEdgeIds = new Set(directEdges.map((e) => e.edge_id));

    // Also mark edges attaching sharedNodes to pA or pB as bridge edges for highlighting
    sub.activeEdges.forEach((e) => {
      if (sharedNodeKeys.has(e.source) && (e.target === pA || e.target === pB)) directEdgeIds.add(e.edge_id);
      if (sharedNodeKeys.has(e.target) && (e.source === pA || e.source === pB)) directEdgeIds.add(e.edge_id);
    });

    return { directEdges, sharedNodes, sharedNodeKeys, directEdgeIds, nodesA, nodesB };
  };

  const getFilteredSubgraph = () => {
    const nodeByKey = new Map(state.data.nodes.map((n) => [n.key, n]));
    const allActiveEdges = state.data.edges.filter((e) => edgeMatchesFilter(e, nodeByKey));
    const isMalLens = ['COLONIAL_OFFICIAL_MALFEASANCE', 'EIC_RESIDENT_PRIVATE_TRADE', 'FOREIGN_INTERMEDIARY'].includes(state.dhLens);
    const activeEdges = (state.showEvidenceNodes || isMalLens)
      ? allActiveEdges
      : allActiveEdges.filter((e) => !isEvidenceNode(nodeByKey.get(e.source)) && !isEvidenceNode(nodeByKey.get(e.target)));
    const auditEdges = state.activeTiers.has('AUDIT_DITOLAK')
      ? (state.data.audit_edges || []).filter((e) => hasDomain(e))
      : [];

    const focusTargets = [state.place, state.comparePlace].filter(Boolean);
    const activeEdgeIds = new Set(activeEdges.map((e) => e.edge_id));
    if (focusTargets.length && !state.actorQuery.trim()) {
      const targetSet = new Set(focusTargets);
      const isEdgeAllowed = (e) => {
        if (!state.activeTiers.has(e.epistemic_tier)) return false;
        if (e.year_end < state.yearMin || e.year_start > state.yearMax) return false;
        const sn = nodeByKey.get(e.source);
        const tn = nodeByKey.get(e.target);
        if (!state.showEvidenceNodes && (isEvidenceNode(sn) || isEvidenceNode(tn))) return false;
        return true;
      };
      const computeReachable = () => {
        const adj = new Map();
        activeEdges.forEach((e) => {
          if (!adj.has(e.source)) adj.set(e.source, []);
          if (!adj.has(e.target)) adj.set(e.target, []);
          adj.get(e.source).push(e.target);
          adj.get(e.target).push(e.source);
        });
        const seen = new Set(focusTargets);
        const q = [...focusTargets];
        while (q.length) {
          const cur = q.shift();
          for (const nxt of (adj.get(cur) || [])) {
            if (!seen.has(nxt)) { seen.add(nxt); q.push(nxt); }
          }
        }
        return seen;
      };
      let seenBfs = computeReachable();
      const candKeys = new Set();
      activeEdges.forEach((e) => { candKeys.add(e.source); candKeys.add(e.target); });
      let added = false;
      state.data.edges.forEach((e) => {
        if (activeEdgeIds.has(e.edge_id) || !isEdgeAllowed(e)) return;
        const other = targetSet.has(e.source) ? e.target : (targetSet.has(e.target) ? e.source : null);
        if (other && candKeys.has(other) && !seenBfs.has(other)) {
          activeEdges.push(e);
          activeEdgeIds.add(e.edge_id);
          added = true;
        }
      });
      if (added) seenBfs = computeReachable();
      // Pull direct spoke if any place-matched actor node is visible yet disconnected
      state.data.nodes.forEach((n) => {
        if (n.kind === 'PLACE' || seenBfs.has(n.key)) return;
        if (!state.showEvidenceNodes && isEvidenceNode(n)) return;
        if (!((n.place_ids || []).some((p) => targetSet.has(p)))) return;
        if (!state.activeTiers.has(n.epistemic_tier) || !hasDomain(n)) return;
        if (n.year_end < state.yearMin || n.year_start > state.yearMax) return;
        const spoke = state.data.edges.find((e) =>
          !activeEdgeIds.has(e.edge_id) && isEdgeAllowed(e) &&
          ((e.source === n.key && targetSet.has(e.target)) || (e.target === n.key && targetSet.has(e.source)))
        );
        if (spoke) {
          activeEdges.push(spoke);
          activeEdgeIds.add(spoke.edge_id);
          seenBfs.add(n.key);
        }
      });
    }

    const connectedKeys = new Set();
    activeEdges.forEach((e) => { connectedKeys.add(e.source); connectedKeys.add(e.target); });
    auditEdges.forEach((e) => { connectedKeys.add(e.source); connectedKeys.add(e.target); });
    if (state.place) connectedKeys.add(state.place);
    if (state.comparePlace) connectedKeys.add(state.comparePlace);

    const visibleNodes = state.data.nodes.filter((n) => {
      if (!state.showEvidenceNodes && isEvidenceNode(n)) return false;
      if (connectedKeys.has(n.key)) return true;
      if (n.kind !== 'PLACE' && state.place) {
        return (n.place_ids || []).includes(state.place) && state.activeTiers.has(n.epistemic_tier)
          && hasDomain(n) && nodeMatchesActorQuery(n)
          && n.year_end >= state.yearMin && n.year_start <= state.yearMax;
      }
      return false;
    });

    let domainAlternativeCount = 0;
    if (state.place && state.domain !== 'ALL') {
      const altActors = new Set();
      state.data.edges.forEach((e) => {
        if (!edgeMatchesFilter(e, nodeByKey, { domainOverride: 'ALL', applyPlace: true })) return;
        const sn = nodeByKey.get(e.source);
        const tn = nodeByKey.get(e.target);
        if (sn && sn.kind !== 'PLACE' && (state.showEvidenceNodes || !isEvidenceNode(sn))) altActors.add(sn.key);
        if (tn && tn.kind !== 'PLACE' && (state.showEvidenceNodes || !isEvidenceNode(tn))) altActors.add(tn.key);
      });
      domainAlternativeCount = altActors.size;
    }

    const sub = { nodeByKey, allActiveEdges, activeEdges, auditEdges, visibleNodes, domainAlternativeCount };
    sub.bridges = computeBridges(sub);
    return sub;
  };

  const renderKpis = (sub) => {
    const adj = state.data.adjudication_summary;
    const revCount = sub.activeEdges.filter((e) => e.relation_status === 'RELATION_SUPPORTED' || e.relation_status === 'RELATION_PARTIALLY_SUPPORTED').length;
    const cards = [
      { val: `${state.data.summary.total_places} wilayah`, lbl: 'Registri Kanonik (v2)' },
      { val: `${sub.visibleNodes.length} / ${sub.activeEdges.length}`, lbl: 'Simpul · Sisi Aktif' },
      { val: `${revCount} / ${adj.g6_relation_decisions_applied} G6`, lbl: `Relasi Terverifikasi · ${adj.tier1_na_verified_count}/20 Tier 1` },
      { val: `${adj.voc_misconduct_count + (adj.colonial_foreign_malfeasance_count || 0)} perkara`, lbl: `Kolonial/Asing · ${adj.raad_justitie_count} Vonis RvJ` },
    ];
    document.getElementById('kpi-strip').innerHTML = cards.map((c) =>
      `<div class="kpi-card"><span class="kpi-val">${esc(c.val)}</span><span class="kpi-lbl">${esc(c.lbl)}</span></div>`
    ).join('');
  };

  const renderControls = () => {
    const domSel = document.getElementById('select-domain');
    domSel.innerHTML = state.data.metadata.domains.map((d) =>
      `<option value="${esc(d.id)}" ${d.id === state.domain ? 'selected' : ''}>${esc(d.label)}</option>`
    ).join('');
    const activeDom = state.data.metadata.domains.find((d) => d.id === state.domain);
    document.getElementById('domain-desc').textContent = activeDom ? activeDom.description : '';

    document.getElementById('era-presets').innerHTML = state.data.metadata.era_presets.map((pr) => {
      const act = state.yearMin === pr.start && state.yearMax === pr.end;
      return `<button type="button" class="era-btn ${act ? 'is-active' : ''}" data-start="${pr.start}" data-end="${pr.end}">${esc(pr.label)}</button>`;
    }).join('');

    document.querySelectorAll('.era-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.yearMin = Number(btn.dataset.start);
        state.yearMax = Number(btn.dataset.end);
        document.getElementById('year-min').value = state.yearMin;
        document.getElementById('year-max').value = state.yearMax;
        state.showAll = false;
        syncUrl();
        renderAll();
      });
    });

    const tierHtml = state.data.metadata.epistemic_tiers.map((t) => {
      const checked = state.activeTiers.has(t.id) ? 'checked' : '';
      return `<label class="tier-item"><input type="checkbox" data-tier="${esc(t.id)}" ${checked}><span class="tier-dot" style="background:${esc(t.color)}"></span><span>${esc(t.label)}</span></label>`;
    }).join('');
    document.getElementById('tier-filters').innerHTML = tierHtml;
    document.querySelectorAll('[data-tier]').forEach((cb) => {
      cb.addEventListener('change', () => {
        if (cb.checked) state.activeTiers.add(cb.dataset.tier);
        else state.activeTiers.delete(cb.dataset.tier);
        renderAll();
      });
    });

    const cmpSel = document.getElementById('compare-place');
    cmpSel.innerHTML = '<option value="">— Tanpa pembanding —</option>' + state.data.places.map((p) =>
      `<option value="${esc(p.place_id)}" ${p.place_id === state.comparePlace ? 'selected' : ''}>${esc(p.canonical_label)}</option>`
    ).join('');
  };

  const renderPlaceList = (sub) => {
    const nodeByKey = sub?.nodeByKey || new Map(state.data.nodes.map((n) => [n.key, n]));
    const actorSetsActive = new Map();
    const actorSetsGlobal = new Map();
    state.data.edges.forEach((e) => {
      const sn = nodeByKey.get(e.source);
      const tn = nodeByKey.get(e.target);
      if (!state.showEvidenceNodes && (isEvidenceNode(sn) || isEvidenceNode(tn))) return;
      const matchesActive = edgeMatchesFilter(e, nodeByKey, { applyPlace: false });
      (e.place_ids || []).forEach((pid) => {
        if (!actorSetsGlobal.has(pid)) actorSetsGlobal.set(pid, new Set());
        const sGlob = actorSetsGlobal.get(pid);
        if (sn && sn.kind !== 'PLACE') sGlob.add(sn.key);
        if (tn && tn.kind !== 'PLACE') sGlob.add(tn.key);
        if (matchesActive) {
          if (!actorSetsActive.has(pid)) actorSetsActive.set(pid, new Set());
          const sAct = actorSetsActive.get(pid);
          if (sn && sn.kind !== 'PLACE') sAct.add(sn.key);
          if (tn && tn.kind !== 'PLACE') sAct.add(tn.key);
        }
      });
    });

    const isFiltered = state.domain !== 'ALL' || state.yearMin > 1600 || state.yearMax < 1799 || state.dhLens !== 'ALL' || Boolean(state.actorQuery.trim());
    const q = state.search.trim().toLowerCase();
    const filtered = state.data.places.filter((p) => {
      if (!q) return true;
      const hay = [p.canonical_label, p.place_id, ...(p.source_variants || []), ...(p.legacy_toponym_keys || [])].join(' ').toLowerCase();
      return hay.includes(q);
    });
    document.getElementById('place-count-badge').textContent = String(filtered.length);

    const grouped = {};
    filtered.forEach((p) => {
      (grouped[p.zone] = grouped[p.zone] || []).push(p);
    });

    const filterBanner = isFiltered
      ? `<div class="place-filter-banner">
          <span>Saring aktif (${state.yearMin}–${state.yearMax}${state.domain !== 'ALL' ? ` · ${esc(state.domain)}` : ''}): angka kiri = tersaring / kanan = total korpus.</span>
          <button type="button" id="btn-clear-place-filters" class="btn-mini">Buka Semua (1600–1799)</button>
        </div>`
      : '';

    const html = filterBanner + Object.entries(grouped).map(([zone, items]) => {
      const rows = items.map((p) => {
        const cnt = actorSetsActive.get(p.place_id)?.size || 0;
        const cntGlobal = actorSetsGlobal.get(p.place_id)?.size || 0;
        const cls = [
          p.place_id === state.place ? 'is-selected' : (p.place_id === state.comparePlace ? 'is-compare' : ''),
          cnt === 0 ? 'is-empty-in-domain' : '',
        ].filter(Boolean).join(' ');
        const metaTxt = isFiltered
          ? `${cnt}/${cntGlobal} aktor`
          : `${cntGlobal} aktor`;
        const metaTitle = isFiltered && cnt === 0 && cntGlobal > 0
          ? ` title="0 pada saringan aktif (${state.yearMin}–${state.yearMax}) — klik untuk buka rentang penuh (${cntGlobal} aktor)"`
          : '';
        return `<button type="button" class="place-item ${cls}" data-place-id="${esc(p.place_id)}" data-cnt-active="${cnt}" data-cnt-global="${cntGlobal}"${metaTitle}>
          <span>${esc(p.canonical_label)}</span>
          <span class="place-meta">${esc(metaTxt)}</span>
        </button>`;
      }).join('');
      return `<div class="zone-heading">${esc(ZONE_LABELS[zone] || zone)}</div>${rows}`;
    }).join('');
    document.getElementById('place-list').innerHTML = html || '<p class="muted-note" style="padding:8px">Tidak ada wilayah cocok.</p>';

    const clearFiltersToFullRange = () => {
      state.domain = 'ALL';
      state.yearMin = 1600;
      state.yearMax = 1799;
      state.dhLens = 'ALL';
      state.actorQuery = '';
      state.activeBifurcationId = '';
      const domEl = document.getElementById('select-domain');
      if (domEl) domEl.value = 'ALL';
      const y0El = document.getElementById('year-min');
      if (y0El) y0El.value = '1600';
      const y1El = document.getElementById('year-max');
      if (y1El) y1El.value = '1799';
      const dhEl = document.getElementById('select-dh-lens');
      if (dhEl) dhEl.value = 'ALL';
      const aqEl = document.getElementById('actor-search');
      if (aqEl) aqEl.value = '';
    };

    const clearBtn = document.getElementById('btn-clear-place-filters');
    if (clearBtn) {
      clearBtn.addEventListener('click', () => {
        clearFiltersToFullRange();
        syncUrl();
        renderAll();
      });
    }

    document.querySelectorAll('[data-place-id]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const cntAct = Number(btn.dataset.cntActive || 0);
        const cntGlob = Number(btn.dataset.cntGlobal || 0);
        if (cntGlob > 0 && (cntAct === 0 || (isFiltered && cntAct <= 2 && cntGlob > cntAct * 3))) {
          clearFiltersToFullRange();
        }
        state.place = btn.dataset.placeId;
        state.selectedKey = state.place;
        state.selectedEdgeId = '';
        state.selectedMapPair = null;
        state.showAll = false;
        syncUrl();
        renderAll();
      });
    });
  };

  const renderHeaderAndCompareBanner = (sub) => {
    const pObj = state.data.places.find((p) => p.place_id === state.place);
    const cObj = state.data.places.find((p) => p.place_id === state.comparePlace);
    const title = pObj
      ? (cObj ? `${pObj.canonical_label} ↔ ${cObj.canonical_label}` : pObj.canonical_label)
      : 'Semua Wilayah Westkust & Pedalaman';
    document.getElementById('focus-title').textContent = title;
    document.getElementById('focus-subtitle').textContent =
      `Rentang ${state.yearMin}–${state.yearMax} · ${sub.visibleNodes.length} simpul · ${sub.activeEdges.length} sisi aktif` +
      (pObj && pObj.legacy_toponym_keys.length ? ` · Kode warisan: ${pObj.legacy_toponym_keys.slice(0, 3).join(', ')}` : '');

    const heroChip = document.getElementById('hero-context-chip');
    if (heroChip) heroChip.textContent = `${title} · ${state.yearMin}–${state.yearMax}`;

    document.querySelectorAll('#view-tabs [data-view]').forEach((tab) => {
      tab.setAttribute('aria-selected', tab.dataset.view === state.view ? 'true' : 'false');
    });

    const banner = document.getElementById('compare-banner');
    if (pObj && cObj && pObj.place_id !== cObj.place_id) {
      const b = sub.bridges;
      const directBetweenPlaces = b.directEdges.filter((e) => !b.sharedNodeKeys.has(e.source) && !b.sharedNodeKeys.has(e.target));
      const chips = [
        ...b.sharedNodes.map((n) => `<button type="button" class="bridge-chip" data-bridge-node="${esc(n.key)}">Tokoh/Simpul Bersama: ${esc(n.label.slice(0, 48))}</button>`),
        ...directBetweenPlaces.slice(0, 8).map((e) => `<button type="button" class="bridge-chip" data-bridge-edge="${esc(e.edge_id)}">Jembatan 1-Langkah: ${esc(e.label.slice(0, 48))}</button>`),
      ].join('');
      banner.hidden = false;
      banner.innerHTML = `
        <div class="compare-banner-head">
          <strong>Mode Banding: ${esc(pObj.canonical_label)} (${b.nodesA.size} simpul) ↔ ${esc(cObj.canonical_label)} (${b.nodesB.size} simpul)</strong>
          <div>
            <button type="button" id="btn-swap-compare" class="btn-mini">Tukar A↔B</button>
            <button type="button" id="btn-close-compare" class="btn-mini">Tutup Banding</button>
          </div>
        </div>
        <div>
          <strong>Jembatan langsung:</strong> ${directBetweenPlaces.length} sisi ·
          <strong>Tokoh/simpul terhubung ke kedua wilayah sekaligus:</strong> ${b.sharedNodes.length} simpul.
          ${!b.sharedNodes.length && !directBetweenPlaces.length
            ? '<span class="muted-note">Belum ditemukan individu biologis tunggal yang mengaitkan kedua wilayah ini pada filter aktif (pagar anti-konflasi tetap menolak penyatuan gelar tanpa bukti).</span>'
            : '<span class="muted-note">Klik chip di bawah untuk menyorot tokoh/sisi penghubung; garis jembatan disorot jingga di kanvas.</span>'}
        </div>
        ${chips ? `<div class="bridge-chips">${chips}</div>` : ''}`;

      document.getElementById('btn-swap-compare').addEventListener('click', () => {
        const tmp = state.place;
        state.place = state.comparePlace;
        state.comparePlace = tmp;
        state.selectedKey = state.place;
        syncUrl();
        renderAll();
      });
      document.getElementById('btn-close-compare').addEventListener('click', () => {
        state.comparePlace = '';
        syncUrl();
        renderAll();
      });
      banner.querySelectorAll('[data-bridge-node]').forEach((btn) => {
        btn.addEventListener('click', () => {
          state.selectedKey = btn.dataset.bridgeNode;
          state.selectedEdgeId = '';
          renderAll();
        });
      });
      banner.querySelectorAll('[data-bridge-edge]').forEach((btn) => {
        btn.addEventListener('click', () => {
          state.selectedEdgeId = btn.dataset.bridgeEdge;
          state.selectedKey = '';
          renderDetail(sub);
        });
      });
    } else {
      banner.hidden = true;
      banner.innerHTML = '';
    }
  };

  const renderNetworkView = (stage, sub) => {
    if (state.simulation) {
      state.simulation.stop();
      state.simulation = null;
    }
    state.applyHighlight = null;
    state.fitGraphToViewport = null;

    const edges = [...sub.activeEdges, ...sub.auditEdges];
    const isFocusedDhLens = state.dhLens === 'WOMAN' || state.dhLens === 'FEMALE_ADAT_SOVEREIGN_OR_REGENT' || state.dhLens === 'ENSLAVED_OR_SUBALTERN_ACTOR' || state.dhLens === 'MIXED' || ['COLONIAL_OFFICIAL_MALFEASANCE', 'EIC_RESIDENT_PRIVATE_TRADE', 'FOREIGN_INTERMEDIARY'].includes(state.dhLens);
    const hasFocus = Boolean(state.place || state.comparePlace || state.actorQuery.trim() || state.showAll || isFocusedDhLens);
    if (!hasFocus && edges.length > CLUTTER_LIMIT) {
      const topPlaces = [...state.data.places].sort((a, b) => (b.connected_edge_count || 0) - (a.connected_edge_count || 0));
      const opts = topPlaces.map((p) => `<option value="${esc(p.place_id)}">${esc(p.canonical_label)} (${p.connected_edge_count} sisi)</option>`).join('');
    stage.innerHTML = `<div class="clutter-gate">
        <h3>Gerbang Kepadatan Graf (${edges.length} sisi melampaui ambang ${CLUTTER_LIMIT})</h3>
        <p>Untuk menjaga keterbacaan historiografis dan mencegah tumpang tindih silang korpus, pilih satu wilayah fokus atau tampilkan graf lengkap secara eksplisit.</p>
        <div class="clutter-controls">
          <select id="gate-place-pick"><option value="">Pilih wilayah fokus…</option>${opts}</select>
          <button type="button" id="gate-show-all" class="btn-primary">Tampilkan semua (${edges.length} sisi)</button>
        </div>
      </div>`;
      document.getElementById('gate-place-pick').addEventListener('change', (ev) => {
        if (!ev.target.value) return;
        state.place = ev.target.value;
        state.selectedKey = state.place;
        state.selectedEdgeId = '';
        state.selectedMapPair = null;
        syncUrl();
        renderAll();
      });
      document.getElementById('gate-show-all').addEventListener('click', () => {
        state.showAll = true;
        renderAll();
      });
      return;
    }

    if (!sub.visibleNodes.length) {
      stage.innerHTML = '<div class="clutter-gate"><p>Tidak ada simpul pada kombinasi domain, rentang tahun, dan lapisan bukti ini.</p></div>';
      return;
    }

    const visNonPlaceCount = sub.visibleNodes.filter((n) => n.kind !== 'PLACE').length;
    const focusPlaceObj = state.data.places.find((p) => p.place_id === state.place);
    const domainHintHtml = (state.place && state.domain !== 'ALL' && (visNonPlaceCount < 3 || sub.domainAlternativeCount > visNonPlaceCount * 2) && sub.domainAlternativeCount > visNonPlaceCount)
      ? `<div class="domain-hint-banner">
          <span>Lensa domain aktif (<code>${esc(state.domain)}</code>) hanya menampilkan <strong>${visNonPlaceCount}</strong> aktor/simpul untuk <strong>${esc(focusPlaceObj?.canonical_label || state.place)}</strong> — tersedia <strong>${sub.domainAlternativeCount} aktor</strong> di lintas korpus.</span>
          <button type="button" id="btn-switch-all-domain" class="btn-primary">Tampilkan Semua Korpus untuk ${esc(focusPlaceObj?.canonical_label || state.place)}</button>
        </div>`
      : '';

    stage.innerHTML = `${domainHintHtml}<div class="network-wrap">
      <div class="network-legend">
        <span class="legend-chip"><span class="legend-swatch" style="background:#1d6f5f"></span> Tempat Kanonik</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#2b6cb0"></span> Terverifikasi / Tier 1 / GT</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#b07d1c"></span> Kandidat / Cross-Corpus</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#d9480f"></span> Tokoh/Sisi Jembatan Banding</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#a61e4d"></span> Perempuan / Raja Perempuan</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#6d4c8a"></span> Jabatan Dewan / Split</span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#b3261e"></span> Audit Ditolak</span>
        <span class="legend-chip" style="margin-left:auto;color:#5a6470">Panah = sisi berarah · Klik simpul/sisi untuk rincian</span>
      </div>
      <svg id="graph-svg" width="100%" height="560" viewBox="0 0 900 560"></svg>
    </div>`;

    if (document.getElementById('btn-switch-all-domain')) {
      document.getElementById('btn-switch-all-domain').addEventListener('click', () => {
        state.domain = 'ALL';
        const sel = document.getElementById('select-domain');
        if (sel) sel.value = 'ALL';
        syncUrl();
        renderAll();
      });
    }

    const svgEl = document.getElementById('graph-svg');
    state.svgEl = svgEl;
    const svg = d3.select(svgEl);
    const width = 900;
    const height = 560;
    svg.append('defs').append('marker')
      .attr('id', 'arrow-directed')
      .attr('viewBox', '0 -4 8 8')
      .attr('refX', 16)
      .attr('refY', 0)
      .attr('markerWidth', 6)
      .attr('markerHeight', 6)
      .attr('orient', 'auto')
      .append('path')
      .attr('d', 'M0,-3.5L8,0L0,3.5')
      .attr('fill', '#5a6470');
    const container = svg.append('g');

    let userInteracted = false;
    state.zoomBehavior = d3.zoom().scaleExtent([0.2, 4]).on('zoom', (event) => {
      if (event.sourceEvent) userInteracted = true;
      container.attr('transform', event.transform);
    });
    svg.call(state.zoomBehavior);

    const simNodes = sub.visibleNodes.map((n) => ({ ...n }));
    const nodeMap = new Map(simNodes.map((n) => [n.key, n]));
    const simEdges = edges.filter((e) => nodeMap.has(e.source) && nodeMap.has(e.target)).map((e) => ({ ...e }));

    const isBridgeNode = (n) => sub.bridges.sharedNodeKeys.has(n.key);
    const isBridgeEdge = (e) => sub.bridges.directEdgeIds.has(e.edge_id);

    const nodeFill = (n) => {
      if (isBridgeNode(n)) return '#d9480f';
      if (n.gender === 'WOMAN') return '#a61e4d';
      if (n.kind === 'PLACE') return n.registry_status === 'REQUIRES_SEPARATE_ADJUDICATION' ? '#ffffff' : '#1d6f5f';
      if (n.kind === 'COUNCIL_OFFICE') return '#6d4c8a';
      if (n.epistemic_tier === 'HTR_DIVERIFIKASI_PENELITI' || n.epistemic_tier === 'TRANSKRIPSI_PENELITI_DOCX' || n.epistemic_tier === 'GT_PAGEXML_NA') return '#2b6cb0';
      if (n.epistemic_tier === 'TAMBO_ADAT_SEBAGAI_GEJALA') return '#7b4f9d';
      if (n.identity_status === 'REJECTED_NO_EDGE') return '#b3261e';
      if (n.identity_status === 'STRONG_CANDIDATE' || n.source_corpus === 'G6') return '#b07d1c';
      return '#4a5568';
    };

    const edgeDash = (e) => {
      if (e.edge_active === false) return '6 3';
      if (e.relation_status === 'RELATION_SUPPORTED' || e.relation_status === 'ARCHIVAL_ATTESTATION') return null;
      if (e.relation_status === 'RELATION_PARTIALLY_SUPPORTED') return '8 3 2 3';
      return '3 4';
    };

    let link;
    let node;

    const applyHighlight = () => {
      if (node) {
        node.select('circle')
          .attr('stroke', (n) => n.key === state.selectedKey ? '#17232c' : (isBridgeNode(n) ? '#ffd43b' : (n.kind === 'PLACE' ? '#134e43' : '#fff')))
          .attr('stroke-width', (n) => (n.key === state.selectedKey ? 3.5 : (isBridgeNode(n) ? 3 : 1.5)));
      }
      const focusSelf = !state.selectedKey || (state.place && state.selectedKey === state.place && !state.selectedEdgeId);
      if (focusSelf) {
        if (node) node.style('opacity', 1);
        if (link) {
          link
            .attr('stroke-width', (e) => (e.edge_id === state.selectedEdgeId || isBridgeEdge(e)) ? 2.8 : 1.5)
            .style('opacity', (e) => isBridgeEdge(e) ? 0.95 : 0.78);
        }
        return;
      }
      const nbr = new Set(state.selectedKey ? [state.selectedKey] : []);
      simEdges.forEach((e) => {
        const s = typeof e.source === 'object' ? e.source.key : e.source;
        const t = typeof e.target === 'object' ? e.target.key : e.target;
        if (state.selectedEdgeId && e.edge_id === state.selectedEdgeId) {
          nbr.add(s); nbr.add(t);
        } else if (state.selectedKey && (s === state.selectedKey || t === state.selectedKey)) {
          nbr.add(s); nbr.add(t);
        }
      });
      if (node) node.style('opacity', (n) => nbr.has(n.key) ? 1 : 0.22);
      if (link) {
        link
          .attr('stroke-width', (e) => (e.edge_id === state.selectedEdgeId || isBridgeEdge(e)) ? 3 : 1.5)
          .style('opacity', (e) => {
            const s = typeof e.source === 'object' ? e.source.key : e.source;
            const t = typeof e.target === 'object' ? e.target.key : e.target;
            if (state.selectedEdgeId) return e.edge_id === state.selectedEdgeId ? 1 : 0.14;
            return (s === state.selectedKey || t === state.selectedKey) ? 1 : 0.14;
          });
      }
    };
    state.applyHighlight = applyHighlight;

    const selectNode = (n) => {
      if (!n) return;
      state.selectedMapPair = null;
      state.selectedKey = n.key;
      state.selectedEdgeId = '';
      renderDetail(sub);
      applyHighlight();
      if (window.innerWidth <= 1180) {
        document.getElementById('detail-pane')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
    };

    const selectEdge = (e) => {
      if (!e) return;
      state.selectedMapPair = null;
      state.selectedEdgeId = e.edge_id;
      state.selectedKey = '';
      renderDetail(sub);
      applyHighlight();
      if (window.innerWidth <= 1180) {
        document.getElementById('detail-pane')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
    };

    link = container.append('g').selectAll('line').data(simEdges).join('line')
      .attr('stroke', (e) => e.edge_active === false ? '#b3261e' : (isBridgeEdge(e) ? '#d9480f' : (e.relation_status === 'RELATION_SUPPORTED' ? '#1d6f5f' : '#7b8591')))
      .attr('stroke-width', (e) => (e.edge_id === state.selectedEdgeId || isBridgeEdge(e)) ? 2.8 : 1.5)
      .attr('stroke-dasharray', edgeDash)
      .attr('marker-end', (e) => (e.directed ? 'url(#arrow-directed)' : null))
      .attr('stroke-opacity', (e) => isBridgeEdge(e) ? 0.95 : 0.78)
      .style('cursor', 'pointer')
      .on('click', (event, e) => {
        event.stopPropagation();
        selectEdge(e);
      });

    link.append('title').text((e) => `${e.edge_id}: ${e.label} (${e.year_start}–${e.year_end}) [${e.epistemic_tier}]`);

    const sim = d3.forceSimulation(simNodes)
      .force('link', d3.forceLink(simEdges).id((d) => d.key).distance(88))
      .force('charge', d3.forceManyBody().strength(-195))
      .force('center', d3.forceCenter(width / 2, height / 2))
      .force('x', d3.forceX(width / 2).strength(0.06))
      .force('y', d3.forceY(height / 2).strength(0.06))
      .force('collision', d3.forceCollide().radius(22));
    state.simulation = sim;

    // Pre-settle lightly so viewport fits cleanly on first paint while keeping nodes alive
    sim.tick(24);

    const fitGraphToViewport = (animate = false) => {
      if (!simNodes.length || !state.zoomBehavior) return;
      const xs = simNodes.map((n) => Number.isFinite(n.x) ? n.x : width / 2);
      const ys = simNodes.map((n) => Number.isFinite(n.y) ? n.y : height / 2);
      const minX = Math.min(...xs);
      const maxX = Math.max(...xs);
      const minY = Math.min(...ys);
      const maxY = Math.max(...ys);
      const spanX = Math.max(120, maxX - minX + 180);
      const spanY = Math.max(100, maxY - minY + 90);
      const scale = Math.min(1.25, Math.max(0.26, Math.min((width - 40) / spanX, (height - 30) / spanY)));
      const cx = (minX + maxX) / 2;
      const cy = (minY + maxY) / 2;
      const t = d3.zoomIdentity.translate(width / 2 - scale * cx, height / 2 - scale * cy).scale(scale);
      if (animate) svg.transition().duration(250).call(state.zoomBehavior.transform, t);
      else svg.call(state.zoomBehavior.transform, t);
    };
    state.fitGraphToViewport = fitGraphToViewport;

    let dragMoved = false;
    let dragStartX = 0;
    let dragStartY = 0;

    node = container.append('g').selectAll('g').data(simNodes).join('g')
      .style('cursor', 'pointer')
      .call(d3.drag()
        .clickDistance(6)
        .on('start', (event, d) => {
          dragMoved = false;
          dragStartX = event.x;
          dragStartY = event.y;
          userInteracted = true;
        })
        .on('drag', (event, d) => {
          if (!dragMoved && Math.hypot(event.x - dragStartX, event.y - dragStartY) > 4) {
            dragMoved = true;
            if (!event.active) sim.alphaTarget(0.25).restart();
          }
          if (dragMoved) {
            d.fx = event.x;
            d.fy = event.y;
          }
        })
        .on('end', (event, d) => {
          if (dragMoved) {
            if (!event.active) sim.alphaTarget(0);
            d.fx = null;
            d.fy = null;
          } else {
            selectNode(d);
          }
        }))
      .on('click', (event, n) => {
        event.stopPropagation();
        selectNode(n);
      })
      .on('dblclick', (event, n) => {
        event.stopPropagation();
        if (n.kind === 'PLACE') {
          state.selectedMapPair = null;
          state.place = n.key;
          state.selectedKey = n.key;
          state.selectedEdgeId = '';
          syncUrl();
          renderAll();
        }
      });

    node.append('circle')
      .attr('r', (n) => n.kind === 'PLACE' ? 12 : (isBridgeNode(n) ? 10 : (n.kind === 'COUNCIL_OFFICE' ? 9 : 7)))
      .attr('fill', nodeFill)
      .attr('stroke', (n) => n.key === state.selectedKey ? '#17232c' : (isBridgeNode(n) ? '#ffd43b' : (n.kind === 'PLACE' ? '#134e43' : '#fff')))
      .attr('stroke-width', (n) => (n.key === state.selectedKey ? 3.5 : (isBridgeNode(n) ? 3 : 1.5)));

    node.append('text')
      .attr('dx', 12)
      .attr('dy', 4)
      .attr('font-size', (n) => (n.kind === 'PLACE' || isBridgeNode(n)) ? '11px' : '9.5px')
      .attr('font-weight', (n) => (n.kind === 'PLACE' || isBridgeNode(n)) ? '700' : '400')
      .attr('fill', '#1e242b')
      .text((n) => {
        const lbl = cleanDisplayLabel(n);
        return lbl.length > 38 ? `${lbl.slice(0, 37)}…` : lbl;
      });

    node.append('title').text((n) => `${n.label} [${n.epistemic_tier} · ${n.identity_status || n.kind}]`);

    svg.on('click', (event) => {
      if (event.target !== svgEl) return;
      state.selectedMapPair = null;
      state.selectedKey = state.place || '';
      state.selectedEdgeId = '';
      renderDetail(sub);
      applyHighlight();
    });

    const updatePositions = () => {
      link
        .attr('x1', (d) => d.source.x).attr('y1', (d) => d.source.y)
        .attr('x2', (d) => d.target.x).attr('y2', (d) => d.target.y);
      node.attr('transform', (d) => `translate(${d.x},${d.y})`);
    };

    sim.on('tick', updatePositions);
    sim.on('end', () => {
      if (!userInteracted) fitGraphToViewport(false);
    });

    updatePositions();
    fitGraphToViewport(false);
    applyHighlight();
    sim.alpha(0.45).alphaDecay(0.022).restart();

    const physBtn = document.getElementById('btn-toggle-physics');
    if (physBtn) {
      physBtn.textContent = 'Jeda Fisika';
      physBtn.dataset.paused = '0';
      physBtn.onclick = () => {
        if (!state.simulation) return;
        const paused = physBtn.dataset.paused === '1';
        if (paused) {
          state.simulation.alpha(0.45).restart();
          physBtn.dataset.paused = '0';
          physBtn.textContent = 'Jeda Fisika';
        } else {
          state.simulation.stop();
          physBtn.dataset.paused = '1';
          physBtn.textContent = 'Gerakkan Node';
        }
      };
    }
  };

  const renderFlowView = (stage, sub) => {
    const groups = {};
    (sub.allActiveEdges || sub.activeEdges).forEach((e) => {
      const k = `${e.epistemic_tier}::${e.source_corpus}`;
      (groups[k] = groups[k] || []).push(e);
    });
    const html = Object.entries(groups).map(([k, list]) => {
      const [tier, corpus] = k.split('::');
      const sample = list.slice(0, 14).map((e) => {
        const sn = sub.nodeByKey.get(e.source)?.label || e.source;
        const tn = sub.nodeByKey.get(e.target)?.label || e.target;
        return `<li data-edge-click="${esc(e.edge_id)}"><strong>${esc(sn)}</strong> → <em>${esc(e.label)}</em> → <strong>${esc(tn)}</strong><br><span class="muted-note">${esc(e.source_locator || '—')} (${e.year_start}–${e.year_end}) · Relasi: ${esc(e.relation_status)}</span></li>`;
      }).join('');
      return `<div class="data-card">
        <h3><span class="badge badge-tier" style="background:${esc(tierColor(tier))}">${esc(tier)}</span> ${esc(corpus)} (${list.length} sisi)</h3>
        <ul class="detail-list">${sample}</ul>
      </div>`;
    }).join('');
    stage.innerHTML = `<div class="card-grid">${html || '<p class="muted-note">Tidak ada alur bukti pada filter saat ini.</p>'}</div>`;
    stage.querySelectorAll('[data-edge-click]').forEach((li) => {
      li.addEventListener('click', () => {
        state.selectedMapPair = null;
        state.selectedEdgeId = li.dataset.edgeClick;
        state.selectedKey = '';
        renderDetail(sub);
      });
    });
  };

  const computeDynamicTemporal = (sub) => {
    const placeById = new Map(state.data.places.map((p) => [p.place_id, p]));
    const fullEdges = sub.allActiveEdges || sub.activeEdges;
    const datedEdges = fullEdges.filter(
      (e) => typeof e.year_start === 'number' && e.year_start >= 1600 && e.year_start <= 1789,
    );

    const decMap = new Map();
    datedEdges.forEach((e) => {
      const dec = Math.floor(e.year_start / 10) * 10;
      if (!decMap.has(dec)) {
        decMap.set(dec, {
          decade: `${dec}-an`,
          startYear: dec,
          nEdges: 0,
          placeCounts: new Map(),
          locators: new Set(),
          byDomain: {},
          byTier: {},
        });
      }
      const b = decMap.get(dec);
      b.nEdges += 1;
      const dom = e.domain || 'PAINAN_PASISIA';
      b.byDomain[dom] = (b.byDomain[dom] || 0) + 1;
      const tier = e.epistemic_tier || 'KORPUS_CETAK';
      b.byTier[tier] = (b.byTier[tier] || 0) + 1;
      const loc = (e.source_locator || '').trim();
      if (loc) b.locators.add(loc);
      let pids = Array.isArray(e.place_ids) ? e.place_ids : [];
      if (!pids.length) {
        const eps = [];
        if (placeById.has(e.source)) eps.push(e.source);
        if (placeById.has(e.target)) eps.push(e.target);
        pids = eps;
      }
      if (state.timeScaleMode === 'zone') {
        pids.forEach((pid) => {
          const z = placeById.get(pid)?.zone || 'LAINNYA';
          b.placeCounts.set(z, (b.placeCounts.get(z) || 0) + 1);
        });
      } else {
        pids.forEach((pid) => b.placeCounts.set(pid, (b.placeCounts.get(pid) || 0) + 1));
      }
    });

    const jsdOf = (c1, c2) => {
      let t1 = 0;
      let t2 = 0;
      c1.forEach((v) => { t1 += v; });
      c2.forEach((v) => { t2 += v; });
      if (!t1 || !t2) return null;
      const keys = new Set([...c1.keys(), ...c2.keys()]);
      let div = 0;
      keys.forEach((k) => {
        const p = (c1.get(k) || 0) / t1;
        const q = (c2.get(k) || 0) / t2;
        const m = 0.5 * (p + q);
        if (p > 0) div += 0.5 * p * Math.log2(p / m);
        if (q > 0) div += 0.5 * q * Math.log2(q / m);
      });
      return Math.min(1, Math.max(0, div));
    };

    const sortedDecs = [...decMap.keys()].sort((a, b) => a - b);
    const rows = [];
    let prevCounts = null;
    sortedDecs.forEach((dec) => {
      const b = decMap.get(dec);
      let tot = 0;
      let k = 0;
      b.placeCounts.forEach((v) => { if (v > 0) { tot += v; k += 1; } });
      let hRaw = 0;
      if (tot > 0) {
        b.placeCounts.forEach((v) => {
          if (v > 0) {
            const p = v / tot;
            hRaw -= p * Math.log2(p);
          }
        });
      }
      if (Math.abs(hRaw) < 1e-12) hRaw = 0;
      const hMM = tot > 0 ? hRaw + ((k - 1) / (2 * tot * Math.LN2)) : 0;
      const n1 = tot > 0 ? Math.pow(2, hRaw) : 0;
      const j = k > 1 ? hRaw / Math.log2(k) : 0;
      const jsdPrev = prevCounts ? jsdOf(prevCounts, b.placeCounts) : null;
      rows.push({
        decade: b.decade,
        startYear: b.startYear,
        nEdges: b.nEdges,
        activePlaces: k,
        uniqueLocators: b.locators.size,
        H: hRaw,
        hMM,
        N1: n1,
        J: j,
        jsdPrev,
        byDomain: b.byDomain,
        byTier: b.byTier,
      });
      if (tot > 0) prevCounts = b.placeCounts;
    });

    const wStart = Math.max(1600, Math.floor(state.yearMin / 5) * 5);
    const wEnd = Math.max(wStart + 5, Math.min(1799, Math.ceil((state.yearMax + 1) / 5) * 5));
    const nBins = Math.max(1, Math.floor((wEnd - wStart) / 5));
    const bins = new Array(nBins).fill(0);
    datedEdges.forEach((e) => {
      if (e.year_start >= wStart && e.year_start < wEnd) {
        const idx = Math.min(nBins - 1, Math.floor((e.year_start - wStart) / 5));
        bins[idx] += 1;
      }
    });
    const meanBin = bins.reduce((a, b) => a + b, 0) / nBins;
    const varBin = bins.reduce((a, b) => a + (b - meanBin) ** 2, 0) / nBins;
    const fano5y = meanBin > 0 ? varBin / meanBin : 0;

    const corr = (xs, ys) => {
      if (xs.length < 2) return null;
      const mx = xs.reduce((a, b) => a + b, 0) / xs.length;
      const my = ys.reduce((a, b) => a + b, 0) / ys.length;
      let num = 0; let dx = 0; let dy = 0;
      for (let i = 0; i < xs.length; i += 1) {
        num += (xs[i] - mx) * (ys[i] - my);
        dx += (xs[i] - mx) ** 2;
        dy += (ys[i] - my) ** 2;
      }
      return (dx > 0 && dy > 0) ? (num / Math.sqrt(dx * dy)) : null;
    };
    const ranksOf = (vals) => {
      const idx = vals.map((v, i) => [v, i]).sort((a, b) => a[0] - b[0]);
      const out = new Array(vals.length).fill(0);
      for (let i = 0; i < idx.length;) {
        let j = i;
        while (j + 1 < idx.length && idx[j + 1][0] === idx[i][0]) j += 1;
        const avg = (i + j) / 2 + 1;
        for (let k = i; k <= j; k += 1) out[idx[k][1]] = avg;
        i = j + 1;
      }
      return out;
    };
    const xs = rows.map((r) => r.nEdges);
    const ys = rows.map((r) => r.uniqueLocators);
    const spearmanRho = rows.length >= 2 ? corr(ranksOf(xs), ranksOf(ys)) : null;

    const actorPlaces = new Map();
    const pairKeys = new Set();
    fullEdges.forEach((e) => {
      const pids = (e.place_ids || []).filter((p) => placeById.has(p));
      for (let i = 0; i < pids.length; i += 1) {
        for (let j = i + 1; j < pids.length; j += 1) {
          const [a, b] = pids[i] < pids[j] ? [pids[i], pids[j]] : [pids[j], pids[i]];
          if (a !== b) pairKeys.add(`${a}__${b}`);
        }
      }
      const sn = sub.nodeByKey.get(e.source);
      const tn = sub.nodeByKey.get(e.target);
      if (sn && tn) {
        if (sn.kind !== 'PLACE' && tn.kind === 'PLACE') {
          if (!actorPlaces.has(sn.key)) actorPlaces.set(sn.key, new Set());
          actorPlaces.get(sn.key).add(tn.key);
        } else if (tn.kind !== 'PLACE' && sn.kind === 'PLACE') {
          if (!actorPlaces.has(tn.key)) actorPlaces.set(tn.key, new Set());
          actorPlaces.get(tn.key).add(sn.key);
        }
      }
    });
    actorPlaces.forEach((pset) => {
      const arr = [...pset].sort();
      for (let i = 0; i < arr.length; i += 1) {
        for (let j = i + 1; j < arr.length; j += 1) pairKeys.add(`${arr[i]}__${arr[j]}`);
      }
    });
    let ext = 0;
    let intl = 0;
    pairKeys.forEach((pk) => {
      const [a, b] = pk.split('__');
      if (placeById.get(a)?.zone === placeById.get(b)?.zone) intl += 1;
      else ext += 1;
    });
    const totEi = ext + intl;
    const eiActive = totEi ? (ext - intl) / totEi : 0;

    const peak = rows.length
      ? rows.reduce((best, r) => ((r.H > best.H || (r.H === best.H && r.nEdges > best.nEdges)) ? r : best), rows[0])
      : null;
    const multiPlaceRows = rows.filter((r) => r.activePlaces > 1);
    const avgEvenness = multiPlaceRows.length
      ? multiPlaceRows.reduce((s, r) => s + r.J, 0) / multiPlaceRows.length
      : (rows[0]?.J || 0);

    return {
      rows,
      datedCount: datedEdges.length,
      peak,
      avgEvenness,
      fano5y,
      nBins,
      spearmanRho,
      eiActive: { ext, intl, total: totEi, ei: eiActive },
    };
  };

  const renderEiDivergingSvg = (eiRows) => {
    if (!eiRows.length) return '<p class="muted-note">Belum ada data indeks E–I pada saringan ini.</p>';
    const W = 420;
    const rowH = 26;
    const padL = 132;
    const padR = 46;
    const topY = 8;
    const H = topY + eiRows.length * rowH + 22;
    const midX = padL + (W - padL - padR) / 2;
    const halfW = (W - padL - padR) / 2;
    const bars = eiRows.map((r, i) => {
      const y = topY + i * rowH;
      const val = r.ei || 0;
      const barW = Math.abs(val) * halfW;
      const x = val >= 0 ? midX : midX - barW;
      const col = r.highlight ? '#b07d1c' : (val >= 0.4 ? '#1d6f5f' : '#4a5568');
      return `<g>
        <title>${esc(r.label)}: E–I = ${val >= 0 ? '+' : ''}${val.toFixed(3)} (${esc(r.detail || '')})</title>
        <text x="${padL - 6}" y="${y + 14}" text-anchor="end" font-size="10" fill="#1e242b">${esc(r.label)}</text>
        <rect x="${x.toFixed(1)}" y="${y + 3}" width="${Math.max(2, barW).toFixed(1)}" height="14" rx="2" fill="${col}" fill-opacity="0.86"/>
        <text x="${W - 4}" y="${y + 14}" text-anchor="end" font-size="10" font-weight="${r.highlight ? '700' : '400'}" fill="#1e242b">${val >= 0 ? '+' : ''}${val.toFixed(2)}</text>
      </g>`;
    }).join('');
    return `<svg width="100%" viewBox="0 0 ${W} ${H}" role="img" aria-label="Grafik Indeks E-I Krackhardt">
      <line x1="${midX}" y1="4" x2="${midX}" y2="${topY + eiRows.length * rowH}" stroke="#6c757d" stroke-dasharray="3 2"/>
      ${bars}
      <text x="${padL}" y="${H - 4}" font-size="8.5" fill="#5e6873">−1 (dalam blok)</text>
      <text x="${midX}" y="${H - 4}" text-anchor="middle" font-size="8.5" fill="#5e6873">0</text>
      <text x="${W - padR}" y="${H - 4}" text-anchor="end" font-size="8.5" fill="#5e6873">+1 (lintas blok)</text>
    </svg>`;
  };

  const renderJsdLineSvg = (rows) => {
    const jsdRows = rows.filter((r) => r.jsdPrev !== null);
    if (!jsdRows.length) return '<p class="muted-note">Dibutuhkan minimal 2 dekade aktif untuk menghitung pergeseran spasial JSD.</p>';
    const W = 420;
    const H = 136;
    const padL = 34;
    const padR = 14;
    const padT = 14;
    const padB = 28;
    const uw = W - padL - padR;
    const uh = H - padT - padB;
    const xAt = (i) => padL + (jsdRows.length === 1 ? uw / 2 : (i / (jsdRows.length - 1)) * uw);
    const yAt = (v) => padT + (1 - Math.min(1, Math.max(0, v))) * uh;
    const yThresh = yAt(0.4).toFixed(1);
    const pts = jsdRows.map((r, i) => `${xAt(i).toFixed(1)},${yAt(r.jsdPrev).toFixed(1)}`).join(' ');
    const dots = jsdRows.map((r, i) => {
      const cx = xAt(i).toFixed(1);
      const cy = yAt(r.jsdPrev).toFixed(1);
      const shift = r.jsdPrev >= 0.4;
      const lbl = `'${String(r.startYear).slice(2)}`;
      return `<g>
        <title>Pergeseran menuju ${esc(r.decade)}: JSD = ${r.jsdPrev.toFixed(3)} bit (${shift ? 'pergeseran pusat geografi besar' : 'kontinuitas spasial tinggi'})</title>
        <circle cx="${cx}" cy="${cy}" r="${shift ? 4.2 : 3}" fill="${shift ? '#b3261e' : '#1d6f5f'}" stroke="#fff" stroke-width="1"/>
        ${jsdRows.length <= 16 || i % 2 === 0 ? `<text x="${cx}" y="${H - 9}" text-anchor="middle" font-size="8.5" fill="#5e6873">${lbl}</text>` : ''}
      </g>`;
    }).join('');
    return `<svg width="100%" viewBox="0 0 ${W} ${H}" role="img" aria-label="Grafik Pergeseran Spasial Jensen-Shannon Antar-Dekade">
      <line x1="${padL}" y1="${yThresh}" x2="${W - padR}" y2="${yThresh}" stroke="#b3261e" stroke-opacity="0.45" stroke-dasharray="3 2"/>
      <text x="${padL + 4}" y="${Number(yThresh) - 3}" font-size="8.5" fill="#b3261e">Ambang pergeseran 0,40 bit</text>
      <line x1="${padL}" y1="${H - padB}" x2="${W - padR}" y2="${H - padB}" stroke="#8c96a0"/>
      <text x="${padL - 4}" y="${padT + 4}" text-anchor="end" font-size="8.5" fill="#5e6873">1,0</text>
      <text x="${padL - 4}" y="${H - padB}" text-anchor="end" font-size="8.5" fill="#5e6873">0</text>
      <polyline fill="none" stroke="#1d6f5f" stroke-width="1.8" points="${pts}"/>
      ${dots}
    </svg>`;
  };

  const renderTimeView = (stage, sub) => {
    const dyn = computeDynamicTemporal(sub);
    const metrics = state.data.network_metrics || {};
    const eiIndex = metrics.ei_index || {};
    const shannonMeta = metrics.shannon_entropy || {};
    const keyser = shannonMeta.multiclaim_keyser_1680_1692 || {};
    const eiPolOverall = eiIndex.political_overall?.ei_index ?? 0.634;
    const eiKinOverall = eiIndex.kin_by_place?.ei_index ?? 0.0;

    const rows = dyn.rows;
    const W = 880;
    const H = 235;
    const padL = 44;
    const padR = 54;
    const padT = 22;
    const padB = 42;
    const uw = W - padL - padR;
    const uh = H - padT - padB;
    const bw = rows.length ? uw / rows.length : uw;
    const maxEdges = Math.max(5, ...rows.map((r) => r.nEdges));
    const maxOverlay = Math.max(
      state.timeLineMode === 'entropy' ? 1 : 2,
      ...rows.map((r) => (state.timeLineMode === 'n1' ? r.N1 : state.timeLineMode === 'entropy' ? r.H : r.uniqueLocators)),
    );
    const yLeft = (v) => padT + (1 - v / maxEdges) * uh;
    const yRight = (v) => padT + (1 - v / maxOverlay) * uh;

    const tierList = (state.data.metadata?.epistemic_tiers || []).map((t) => [t.id, t.label, t.color]);
    const domainList = Object.keys(DOMAIN_COLORS).map((k) => [k, DOMAIN_SHORT[k] || k, DOMAIN_COLORS[k]]);
    const stackSpecs = state.timeStackMode === 'tier' ? tierList : domainList;
    const stackField = state.timeStackMode === 'tier' ? 'byTier' : 'byDomain';

    const gridHtml = [0.25, 0.5, 0.75, 1].map((f) => {
      const val = Math.round(maxEdges * f);
      const y = yLeft(val).toFixed(1);
      return `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#e4ddd0" stroke-dasharray="3 2"/>
        <text x="${padL - 5}" y="${Number(y) + 3}" text-anchor="end" font-size="9.5" fill="#5e6873">${val}</text>`;
    }).join('');

    const barsHtml = rows.map((r, i) => {
      const x = padL + i * bw + Math.max(2, bw * 0.16);
      const w = Math.max(8, bw * 0.68);
      let acc = 0;
      const segs = stackSpecs.map(([k, , col]) => {
        const cnt = r[stackField][k] || 0;
        if (!cnt) return '';
        const y0 = yLeft(acc + cnt);
        const y1 = yLeft(acc);
        acc += cnt;
        return `<rect x="${x.toFixed(1)}" y="${y0.toFixed(1)}" width="${w.toFixed(1)}" height="${Math.max(1, y1 - y0).toFixed(1)}" fill="${col}" fill-opacity="0.86" rx="1"/>`;
      }).join('');
      const cx = (x + w / 2).toFixed(1);
      const jsdStr = r.jsdPrev !== null ? ` · JSD = ${r.jsdPrev.toFixed(3)}` : '';
      const turnMark = r.jsdPrev !== null && r.jsdPrev >= 0.4
        ? `<polygon points="${cx},${padT - 11} ${Number(cx) + 4},${padT - 6} ${cx},${padT - 1} ${Number(cx) - 4},${padT - 6}" fill="#b3261e"><title>Pergeseran spasial antar-dekade (JSD = ${r.jsdPrev.toFixed(3)} bit)</title></polygon>`
        : '';
      const bifs = BIFURCATION_CHAINS.filter((c) => c.decade === r.decade);
      const bifMark = bifs.length
        ? `<circle cx="${cx}" cy="${H - 33}" r="${bifs.length > 1 ? 4.1 : 3.2}" fill="#b07d1c" stroke="#fff" stroke-width="0.9"><title>${bifs.length} rantai bifurkasi (${esc(r.decade)}): ${esc(bifs.map((b) => b.title).join(' | '))}</title></circle>`
        : '';
      const unitLbl = state.timeScaleMode === 'zone' ? 'zona' : 'wilayah';
      const smallSampleNote = r.nEdges < 15 ? ' [Sampel kecil n<15 — jangan direduksi sebagai noise karena dapat menyimpan titik bifurkasi]' : '';
      return `<g class="time-bar-grp" data-decade-year="${r.startYear}" style="cursor:pointer">
        <title>${esc(r.decade)}: ${r.nEdges} sisi · ${r.activePlaces} ${unitLbl} aktif · N₁ = ${r.N1.toFixed(1)} ${unitLbl} setara · H = ${r.H.toFixed(3)} bit (Miller–Madow ≈ ${r.hMM.toFixed(3)}) · J = ${(r.J * 100).toFixed(0)}% · ${r.uniqueLocators} lokator unik${jsdStr}${smallSampleNote}. Klik untuk saring dekade ini.</title>
        ${turnMark}${segs}${bifMark}
        <text x="${cx}" y="${H - 22}" text-anchor="middle" font-size="9.5" fill="#495057">'${String(r.startYear).slice(2)}</text>
      </g>`;
    }).join('');

    const lineVal = (r) => (state.timeLineMode === 'n1' ? r.N1 : state.timeLineMode === 'entropy' ? r.H : r.uniqueLocators);
    const linePts = rows.map((r, i) => {
      const cx = padL + (i + 0.5) * bw;
      const cy = yRight(lineVal(r));
      return `${cx.toFixed(1)},${cy.toFixed(1)}`;
    }).join(' ');
    const lineDots = rows.map((r, i) => {
      const cx = (padL + (i + 0.5) * bw).toFixed(1);
      const val = lineVal(r);
      const cy = yRight(val).toFixed(1);
      const vTxt = state.timeLineMode === 'n1' ? `${val.toFixed(1)} wilayah` : state.timeLineMode === 'entropy' ? `${val.toFixed(2)} bit` : `${val} lokator`;
      return `<circle cx="${cx}" cy="${cy}" r="3.4" fill="#b3261e" stroke="#fff" stroke-width="1.2">
        <title>${esc(r.decade)}: ${esc(vTxt)}</title>
      </circle>`;
    }).join('');

    const rightUnit = state.timeLineMode === 'n1'
      ? `${maxOverlay.toFixed(0)} ${state.timeScaleMode === 'zone' ? 'zona' : 'wil.'}`
      : state.timeLineMode === 'entropy' ? `${maxOverlay.toFixed(1)} bit` : `${maxOverlay.toFixed(0)} lok.`;
    const comboLegend = stackSpecs.filter(([k]) => rows.some((r) => (r[stackField][k] || 0) > 0))
      .map(([, lbl, col]) => `<span class="legend-chip"><span class="legend-swatch" style="background:${col}"></span> ${esc(lbl)}</span>`)
      .join('') + `<span class="legend-chip"><span class="legend-swatch" style="background:#b3261e;border-radius:50%"></span> ${state.timeLineMode === 'n1' ? `Garis N₁(t) ${state.timeScaleMode === 'zone' ? 'Zona' : 'Wilayah'} Setara` : state.timeLineMode === 'entropy' ? 'Garis Shannon H(t) bit' : 'Garis Lokator Unik'}</span><span class="legend-chip"><span class="legend-swatch" style="background:#b07d1c;border-radius:50%"></span> Rantai Bifurkasi</span>`;

    const eiChartRows = [
      { label: 'Subgraf Aktif (Zona)', ei: dyn.eiActive.ei, detail: `E=${dyn.eiActive.ext} lintas zona, I=${dyn.eiActive.intl} dalam zona`, highlight: true },
      { label: 'Ranji 3D Politik', ei: eiPolOverall, detail: `E=${eiIndex.political_overall?.external_ties ?? 156}, I=${eiIndex.political_overall?.internal_ties ?? 35}` },
      ...(eiIndex.political_by_period || []).map((p) => ({ label: `Ranji ${p.period}`, ei: p.ei_index, detail: `E=${p.external_ties}, I=${p.internal_ties}` })),
      { label: 'Ranji Kekerabatan', ei: eiKinOverall, detail: `E=${eiIndex.kin_by_place?.external_ties ?? 23}, I=${eiIndex.kin_by_place?.internal_ties ?? 23}` },
    ];

    const evs = state.data.timeline.filter((t) => {
      if (state.domain !== 'ALL' && t.domain !== state.domain) return false;
      if (t.year < state.yearMin || t.year > state.yearMax) return false;
      if (state.place && !(t.place_ids || []).includes(state.place)) return false;
      return true;
    }).sort((a, b) => (a.year - b.year) || String(a.id).localeCompare(String(b.id)));

    const scaleWord = state.timeScaleMode === 'zone' ? 'zona' : 'wil.';
    const peakTxt = dyn.peak ? `${dyn.peak.N1.toFixed(1)} ${scaleWord} setara (${dyn.peak.decade})` : '—';
    const peakSub = dyn.peak ? `H = ${dyn.peak.H.toFixed(3)} bit (MM ≈ ${dyn.peak.hMM.toFixed(3)}) · ${dyn.peak.activePlaces} ${state.timeScaleMode === 'zone' ? 'zona' : 'wilayah'} (${dyn.peak.nEdges} sisi)` : 'Tidak ada data bertahun';
    const evenPct = Math.round((dyn.avgEvenness || 0) * 100);
    const rhoStr = dyn.spearmanRho !== null ? dyn.spearmanRho.toFixed(2) : '—';
    const rhoWarn = dyn.spearmanRho !== null && dyn.spearmanRho >= 0.7 ? 'sejalan kuat ketebalan arsip' : 'variasi relatif sebaran bukti';
    const isNarrowed = state.yearMin > 1600 || state.yearMax < 1799;
    const placeObj = state.place ? state.data.places.find((p) => p.place_id === state.place) : null;
    const placeLabel = placeObj ? placeObj.canonical_label : 'Semua Wilayah (Korpus Penuh)';
    const matchingBifs = state.place
      ? BIFURCATION_CHAINS.filter((c) => (c.placeIds || []).includes(state.place))
      : BIFURCATION_CHAINS;
    const shownBifs = (state.place && !state.showAllBifs) ? matchingBifs : BIFURCATION_CHAINS;
    const bifCardsHtml = shownBifs.map((c) => {
      const isOn = state.activeBifurcationId === c.id;
      const isLocalHit = state.place && (c.placeIds || []).includes(state.place);
      const vCls = `badge-lorenz-${(c.lorenzVerdict || '').toLowerCase()}`;
      return `<button type="button" class="bif-card ${isOn ? 'active' : ''}" data-bif-id="${esc(c.id)}">
        <div class="bif-head"><span class="badge">${esc(c.category)}</span><span class="badge">${esc(c.spanLabel)}</span><span class="badge badge-tier" style="background:${esc(tierColor(c.tier))}">${esc(c.tier)}</span><span class="badge ${esc(vCls)}">${esc(c.lorenzLabel || '')}</span>${isLocalHit ? '<span class="badge">Menyentuh Wilayah Ini</span>' : ''}</div>
        <strong class="bif-title">${esc(c.title)}</strong>
        <p>${esc(c.summary)}</p>
        <span class="bif-loc">Uji Lorenz (${esc(c.lorenzCheck || '')}) · Lokator: ${esc(c.locators)}</span>
      </button>`;
    }).join('');

    const mba = state.data.network_metrics?.model_bridge_audit || {};
    const tierShortLabel = (k) => ({
      E1_SOURCE_VERIFIED: 'E1 · Sumber Primer',
      E2_PROVENANCE_AUDITED_NOT_SOURCE_REVERIFIED: 'E2 · Provenans Diaudit',
      E3_METADATA_ONLY_OR_INSUFFICIENT: 'E3 · Metadata Saja',
      E0_CONFIRMED_DEFECT: 'E0 · Defek Tercatat',
      exact_day: 'Hari Tepat',
      range: 'Rentang Tahun',
      year: 'Tahun Saja',
      month: 'Bulan',
      month_or_range: 'Bulan / Rentang',
      UNRESOLVED_BLANK: 'Tanggal Belum Diisi',
      unknown: 'Belum Diketahui',
    }[k] || k);
    const fmtKV = (obj) => {
      const entries = Object.entries(obj || {});
      return entries.length
        ? `<div class="bridge-badge-row">${entries.map(([k, v]) => `<span class="badge" title="${esc(k)}">${esc(tierShortLabel(k))}: ${esc(v)}</span>`).join('')}</div>`
        : '<span class="muted-note">—</span>';
    };
    let bridgeDataHtml = '';
    if (state.place && mba.by_place && mba.by_place[state.place]) {
      const bp = mba.by_place[state.place];
      const mk = bp.markov || {};
      const hk = bp.hawkes || {};
      const gt = bp.graph_temporal || {};
      const mkTransRows = (mk.transitions || []).slice(0, 6).map((t) =>
        `<tr><td><code>${esc(t.from)}</code> → <code>${esc(t.to)}</code></td><td><strong>${esc(t.count)}</strong></td></tr>`
      ).join('');
      const mkSeqHtml = (mk.sample_sequence || []).map((s) =>
        `<li><code>${esc(s.year ?? '?')}</code> · <strong>${esc(s.status)}</strong> <span class="muted-note">(${esc(s.source)})</span></li>`
      ).join('');
      const hkSampleHtml = (hk.sample_events || []).map((ev) =>
        `<li><strong>${esc(ev.event_date_raw || ev.event_id)}</strong> · ${esc(ev.title || ev.action_source_term || '—')} <div class="bridge-badge-row"><span class="badge" title="${esc(ev.evidence_tier)}">${esc(tierShortLabel(ev.evidence_tier))}</span><span class="badge" title="${esc(ev.precision_status)}">${esc(tierShortLabel(ev.precision_status))}</span></div></li>`
      ).join('');
      const localBifHtml = matchingBifs.length
        ? matchingBifs.map((c) => `<li><strong>${esc(c.id)}</strong> (${esc(c.spanLabel)}): <span class="badge badge-lorenz-${esc((c.lorenzVerdict || '').toLowerCase())}">${esc(c.lorenzLabel)}</span></li>`).join('')
        : '<li class="muted-note">Belum ada rantai bifurkasi L1–L6 yang tertaut langsung ke wilayah ini.</li>';

      bridgeDataHtml = `
        <div class="bridge-data-grid">
          <div class="bridge-stat-box">
            <h4>Model 2 Rantai Markov · ${esc(placeLabel)}</h4>
            <p class="muted-note">Sumber: <code>linimasa_events.csv</code> · <strong>${esc(mk.n_events_total ?? 0)}</strong> peristiwa, <strong>${esc(mk.n_coded_status ?? 0)}</strong> berstatus dominasi, <strong>${esc(mk.n_transitions ?? 0)}</strong> transisi berurutan.</p>
            ${mk.n_coded_status ? `
              <div style="margin:6px 0">${fmtKV(mk.status_counts)}</div>
              ${mkTransRows ? `<table class="bridge-mini-table"><thead><tr><th>Transisi S_t → S_{t+1}</th><th>n</th></tr></thead><tbody>${mkTransRows}</tbody></table>` : '<p class="muted-note">Hanya 1 titik status terenkode (0 pasangan transisi).</p>'}
              ${mkSeqHtml ? `<ul class="bridge-seq-list">${mkSeqHtml}</ul>` : ''}
            ` : `<p class="muted-note">0 baris status dominasi tercatat untuk <strong>${esc(placeLabel)}</strong> pada sampel Model 2 (<code>linimasa_events.csv</code>).</p>`}
          </div>
          <div class="bridge-stat-box">
            <h4>Model 3 Hawkes Pilot (141 Baris) · ${esc(placeLabel)}</h4>
            <p class="muted-note">Cakupan wilayah ini: <strong>${esc(hk.n_rows ?? 0)} / ${esc(mba.global?.hawkes?.total_rows ?? 141)}</strong> baris kandidat (<code>G_causal = 0 · 0/10 PASS</code>).</p>
            ${hk.n_rows ? `
              <div style="margin:6px 0"><strong>Tier:</strong> ${fmtKV(hk.by_evidence_tier)}</div>
              <div style="margin:6px 0"><strong>Presisi tanggal:</strong> ${fmtKV(hk.by_precision)}</div>
              <ul class="bridge-seq-list">${hkSampleHtml}</ul>
            ` : `<p class="muted-note">0/141 baris pada pilot Hawkes V2 berada di <strong>${esc(placeLabel)}</strong>.</p>`}
          </div>
          <div class="bridge-stat-box">
            <h4>Profil Temporal Graf v2 &amp; Uji Lorenz · ${esc(placeLabel)}</h4>
            <p class="muted-note"><strong>${esc(gt.n_dated_edges ?? 0)}</strong> sisi bertahun (${gt.year_span ? `${gt.year_span[0]}–${gt.year_span[1]}` : '—'}) · Fano 5 thn lokal = <strong>${esc(gt.fano_5y ?? 0)}</strong> · <strong>${esc(gt.unique_locators ?? 0)}</strong> lokator unik.</p>
            <div style="margin:6px 0">${fmtKV(gt.by_tier)}</div>
            <h5 style="margin:8px 0 4px;font-size:0.78rem">Rantai Uji Lorenz di ${esc(placeLabel)} (${matchingBifs.length})</h5>
            <ul class="bridge-seq-list">${localBifHtml}</ul>
          </div>
        </div>`;
    } else {
      const gm = mba.global?.markov || {};
      const gh = mba.global?.hawkes || {};
      const gmRows = (gm.all_345_top_transitions || []).slice(0, 6).map((t) =>
        `<tr><td><code>${esc(t.from)}</code> → <code>${esc(t.to)}</code></td><td><strong>${esc(t.count)}</strong></td></tr>`
      ).join('');
      const verdictCounts = {};
      BIFURCATION_CHAINS.forEach((c) => { verdictCounts[c.lorenzLabel] = (verdictCounts[c.lorenzLabel] || 0) + 1; });
      bridgeDataHtml = `
        <div class="bridge-data-grid">
          <div class="bridge-stat-box">
            <h4>Model 2 Markov Agregat (<code>model2_markov_audit.json</code>)</h4>
            <p class="muted-note">Set penuh: <strong>${esc(gm.all_345_total_transitions ?? 0)}</strong> transisi · Terverifikasi saja: <strong>${esc(gm.verified_only_total_transitions ?? 0)}</strong> transisi · <code>relapse_aceh = ${esc(gm.relapse_aceh_count ?? 0)}</code>.</p>
            ${gmRows ? `<table class="bridge-mini-table"><thead><tr><th>Top Transisi Pooled</th><th>n</th></tr></thead><tbody>${gmRows}</tbody></table>` : ''}
          </div>
          <div class="bridge-stat-box">
            <h4>Model 3 Hawkes Pilot Agregat (${esc(gh.total_rows ?? 141)} Baris)</h4>
            <p class="muted-note">Status gerbang: <strong>${esc(gh.gate_status || '0/10 PASS · G_causal = 0')}</strong></p>
            <div style="margin:6px 0"><strong>Evidence Tier:</strong> ${fmtKV(gh.by_evidence_tier)}</div>
            <div style="margin:6px 0"><strong>Presisi Tanggal:</strong> ${fmtKV(gh.by_precision)}</div>
          </div>
          <div class="bridge-stat-box">
            <h4>Sebaran 10 Vonis Uji Lorenz (Graf v2)</h4>
            <p class="muted-note">Klik sebuah wilayah di sidebar kiri untuk melihat data spesifik Model 2, Model 3, dan Graf v2 per lokasi.</p>
            <div style="margin:6px 0">${fmtKV(verdictCounts)}</div>
          </div>
        </div>`;
    }

    const VISUAL_EXPLAINER_TABS = [
      {
        id: 'sankey',
        label: 'Alur Markov (Sankey)',
        src: './assets/visuals/markov_sankey_interactive.html?v=20261225z',
        svgSrc: '',
        frameClass: '',
        caption: 'Pita aliran interaktif ini memperlihatkan ke arah mana status sebuah pelabuhan bergeser setelah konflik atau aliansi. Gunakan tombol di kanan atas bagan untuk membandingkan Set Penuh (223 transisi) dengan Sumber Terverifikasi (110 transisi).',
      },
      {
        id: 'dumbbell',
        label: 'Rentang Markov',
        src: './assets/visuals/markov_dumbbell_interactive.html?v=20261225z',
        svgSrc: './assets/visuals/fig1_markov_dumbbell.svg?v=20261225z',
        frameClass: '',
        caption: 'Catatan Historiografis: Rentang garis lebar menandakan frekuensi kemunculan kecil (bukan berarti peristiwanya kurang bermakna atau boleh diabaikan). Garis ini hanya membatasi generalisasi persentase statistik agar kasus langka tetap dibaca lewat close reading arsip.',
      },
      {
        id: 'hawkes',
        label: 'Rem Efek Domino (Hawkes)',
        src: './assets/visuals/hawkes_readiness_interactive.html?v=20261225z',
        svgSrc: './assets/visuals/fig2_hawkes_readiness.svg?v=20261225z',
        frameClass: 'tall',
        caption: 'Arahkan kursor ke batang mana pun untuk memeriksa tanggal, lokasi, kategori, dan judul peristiwa sejarahnya. Uji penularan antar-kejadian menuntut tanggal hari tepat serta verifikasi sumber primer; karena baru 1 baris berstatus E1, rem kausal masih ditahan (0/10 gerbang).',
      },
      {
        id: 'lorenz',
        label: 'Kartu Skor Lorenz',
        src: './assets/visuals/lorenz_scorecard_interactive.html?v=20261225z',
        svgSrc: './assets/visuals/fig3_lorenz_scorecard.svg?v=20261225z',
        frameClass: 'xtall',
        caption: `Arahkan kursor ke setiap sel untuk membaca rincian ${BIFURCATION_CHAINS.length} rantai sejarah, wilayah terkait, dan kutipan arsipnya. Bagan ini memisahkan pemicu kecil yang meledak atau memadamkan krisis dari guncangan makro dan kasus kebetulan waktu.`,
      },
      {
        id: 'ports',
        label: 'Gelombang 12 Pelabuhan',
        src: './assets/visuals/ports_small_multiples_interactive.html?v=20261225z',
        svgSrc: './assets/visuals/fig4_ports_small_multiples.svg?v=20261225z',
        frameClass: 'tall',
        caption: 'Arahkan kursor ke tiap titik dekade untuk melihat jumlah sisi aktif per wilayah (1600–1799). Kurva ini menggantikan pembacaan angka entropi mentah untuk melihat kapan arsip menumpuk di sedikit pelabuhan dan kapan menyebar.',
      },
    ];
    const renderVisualStageInner = (tabId) => {
      const t = VISUAL_EXPLAINER_TABS.find((x) => x.id === tabId) || VISUAL_EXPLAINER_TABS[0];
      const cls = ['visual-sankey-frame', t.frameClass].filter(Boolean).join(' ');
      const svgBtn = t.svgSrc ? `<a class="btn-mini" href="${esc(t.svgSrc)}" target="_blank" rel="noopener">Unduh Cetak SVG ↗</a>` : '';
      return `
        <div class="visual-stage-box is-entering">
          <iframe class="${esc(cls)}" src="${esc(t.src)}" title="${esc(t.label)}" loading="lazy" sandbox="allow-scripts allow-same-origin"></iframe>
          <div class="visual-caption-bar">
            <p class="muted-note" style="margin:0;flex:1 1 320px">${esc(t.caption)}</p>
            <div class="visual-caption-actions">
              <a class="btn-mini" href="${esc(t.src)}" target="_blank" rel="noopener">Buka Interaktif Penuh ↗</a>
              ${svgBtn}
            </div>
          </div>
        </div>`;
    };
    const visualGalleryHtml = `
      <div class="visual-explainer-shell">
        <div class="visual-tab-bar" role="tablist" aria-label="Galeri Penjelas Visual Markov, Hawkes, dan Lorenz">
          ${VISUAL_EXPLAINER_TABS.map((t) => `<button type="button" class="visual-tab-btn" role="tab" aria-selected="${t.id === state.visualExplainerTab ? 'true' : 'false'}" data-visual-tab="${esc(t.id)}">${esc(t.label)}</button>`).join('')}
        </div>
        <div id="visual-explainer-stage">${renderVisualStageInner(state.visualExplainerTab)}</div>
      </div>`;

    stage.innerHTML = `
      <div class="paradox-banner" role="note">
        <strong>Uji Falsifikasi Edward N. Lorenz (1963, 1972) &times; Paradoks Pengamat:</strong>
        Lorenz (<em>The Essence of Chaos</em>, 1972/1993) menegaskan tiga pagar: (1) penolakan monokausalitas (akumulasi gangguan), (2) simetri pencegahan (kepakan kecil dapat <em>mencegah</em> krisis, seperti <code>BIF-1686-BANTEN</code>), dan (3) gangguan mikro hanya mengubah <em>urutan</em> bila sistem tak-stabil—atau diredam (<code>BIF-1692-ADAT</code>) / gagal uji kausal <em>post hoc</em> (<code>BIF-1738</code> vs perang 1740).
      </div>

      <div class="time-kpi-grid">
        <div class="time-kpi-card">
          <span class="k-label">Sebaran Efektif Puncak (N₁ = 2ᴴ)</span>
          <strong class="k-val">${esc(peakTxt)}</strong>
          <span class="k-sub">${esc(peakSub)}</span>
        </div>
        <div class="time-kpi-card">
          <span class="k-label">Kemerataan Spasial Pielou (J)</span>
          <strong class="k-val">${evenPct}% ${evenPct >= 75 ? 'Tersebar' : evenPct >= 50 ? 'Berimbang' : 'Terpusat'}</strong>
          <div class="mini-meter"><div class="mini-meter-fill" style="width:${evenPct}%"></div></div>
          <span class="k-sub">Skala aktif: ${state.timeScaleMode === 'zone' ? '6 Zona Makro' : `${state.data.summary.total_places} Simpul Toponimi`}</span>
        </div>
        <div class="time-kpi-card">
          <span class="k-label">Keterbukaan Lintas-Zona (Krackhardt E–I)</span>
          <strong class="k-val">${dyn.eiActive.ei >= 0 ? '+' : ''}${dyn.eiActive.ei.toFixed(2)}</strong>
          <span class="k-sub">Subgraf: ${dyn.eiActive.ext} lintas zona vs ${dyn.eiActive.intl} internal · Ranji Politik: +${eiPolOverall.toFixed(3)}</span>
        </div>
        <div class="time-kpi-card">
          <span class="k-label">Pengelompokan (Fano 5 Thn) &amp; Bias Arsip</span>
          <strong class="k-val">F = ${dyn.fano5y.toFixed(1)} · ρ = ${esc(rhoStr)}</strong>
          <span class="k-sub">Spearman ρ (sisi vs lokator unik): ${esc(rhoWarn)}</span>
        </div>
      </div>

      <div class="data-card" style="margin-bottom:12px">
        <div class="chart-toolbar">
          <div>
            <h3 style="margin:0">Entropi Jejak Arsip &amp; Sebaran Wilayah Efektif N₁(t)</h3>
            <span class="muted-note">Klik batang dekade untuk menyaring linimasa &amp; tahun aktif (${dyn.datedCount} sisi bertahun).</span>
          </div>
          <div class="seg-group">
            ${isNarrowed ? '<button type="button" id="btn-time-reset-years" class="seg-btn">Reset 1600–1799</button>' : ''}
            <span class="seg-label">Skala:</span>
            <button type="button" class="seg-btn ${state.timeScaleMode === 'place' ? 'active' : ''}" data-time-scale="place">${state.data.summary.total_places} Wilayah</button>
            <button type="button" class="seg-btn ${state.timeScaleMode === 'zone' ? 'active' : ''}" data-time-scale="zone">6 Zona Makro</button>
            <span class="seg-label" style="margin-left:6px">Batang:</span>
            <button type="button" class="seg-btn ${state.timeStackMode === 'domain' ? 'active' : ''}" data-time-stack="domain">Domain</button>
            <button type="button" class="seg-btn ${state.timeStackMode === 'tier' ? 'active' : ''}" data-time-stack="tier">Lapisan</button>
            <span class="seg-label" style="margin-left:6px">Garis:</span>
            <button type="button" class="seg-btn ${state.timeLineMode === 'n1' ? 'active' : ''}" data-time-line="n1">Wilayah N₁</button>
            <button type="button" class="seg-btn ${state.timeLineMode === 'entropy' ? 'active' : ''}" data-time-line="entropy">Shannon H</button>
            <button type="button" class="seg-btn ${state.timeLineMode === 'sources' ? 'active' : ''}" data-time-line="sources">Lokator Unik</button>
          </div>
        </div>
        <div class="network-legend" style="margin-bottom:6px">${comboLegend}</div>
        ${rows.length ? `<svg width="100%" viewBox="0 0 ${W} ${H}" role="img" aria-label="Grafik kombinasi sisi per dekade dan sebaran wilayah efektif">
          ${gridHtml}
          <line x1="${padL}" y1="${H - padB}" x2="${W - padR}" y2="${H - padB}" stroke="#6c757d"/>
          <text x="${W - padR + 5}" y="${padT + 4}" font-size="9.5" fill="#b3261e">${esc(rightUnit)}</text>
          <text x="${W - padR + 5}" y="${H - padB}" font-size="9.5" fill="#b3261e">0</text>
          ${barsHtml}
          <polyline fill="none" stroke="#b3261e" stroke-width="2" points="${linePts}"/>
          ${lineDots}
          <text x="${padL}" y="${H - 5}" font-size="9" fill="#5e6873">◆ Pergeseran JSD ≥ 0,40 bit · ● Rantai bifurkasi empiris · Tanpa jitter sub-tahun</text>
        </svg>` : '<p class="muted-note">Tidak ada sisi bertahun dalam kombinasi filter saat ini.</p>'}
      </div>

      <section class="bifurcation-strip" aria-label="Rantai bifurkasi historis">
        <div class="row-between" style="flex-wrap:wrap;gap:6px">
          <div>
            <h3 style="margin:0">Titik Bifurkasi &amp; Rantai Efek Kupu-Kupu (${state.place ? `${matchingBifs.length} dari ${BIFURCATION_CHAINS.length} rantai di ${esc(placeLabel)}` : `${BIFURCATION_CHAINS.length} Rantai Teraudit`})</h3>
            <span class="muted-note">Klik kartu untuk memfokuskan rentang tahun.</span>
          </div>
          ${state.place ? `<button type="button" id="btn-toggle-all-bifs" class="btn-mini">${state.showAllBifs ? `Hanya ${esc(placeLabel)} (${matchingBifs.length})` : `Tampilkan Semua ${BIFURCATION_CHAINS.length} Rantai`}</button>` : ''}
        </div>
        <div class="bifurcation-grid">${bifCardsHtml || `<p class="muted-note">Belum ada rantai bifurkasi Lorenz yang tertaut langsung ke ${esc(placeLabel)}; klik "Tampilkan Semua ${BIFURCATION_CHAINS.length} Rantai" untuk melihat seluruh korpus.</p>`}</div>
      </section>

      <details class="data-card lorenz-bridge-card" open style="margin-bottom:12px">
        <summary><strong>Bagian 5 · Audit Data Nyata Markov × Hawkes × Lorenz — ${esc(placeLabel)}</strong></summary>
        <div class="lorenz-bridge-badges">
          <span class="badge">Fokus: ${esc(placeLabel)}</span>
          <span class="badge" title="Model 2 Markov: Audit Denominator (memoryless)">Alur Dominasi: Model 2</span>
          <span class="badge badge-lorenz-damped_or_post_hoc_control" title="Model 3 Hawkes: G_causal = 0 · 0/10 PASS">Rem Efek Domino: 0/10 Gerbang</span>
          <span class="badge" title="Uji 6 Kriteria Edward N. Lorenz (L1–L6)">Uji Kupu-Kupu: ${BIFURCATION_CHAINS.length} Rantai</span>
          <a class="btn-mini" href="../pemodelan/">Buka Dasbor Pemodelan ↗</a>
        </div>
        ${visualGalleryHtml}
        ${bridgeDataHtml}
        <details class="method-accordion" style="margin-top:10px">
          <summary>Lihat Rubrik Metodologis 6 Kriteria (L1–L6) Lintas-Model</summary>
          <div class="lorenz-bridge-table-wrap" style="margin-top:8px">
            <table class="lorenz-bridge-table">
              <thead>
                <tr>
                  <th>Kriteria L1–L6</th>
                  <th>Pagar Model 2 Rantai Markov</th>
                  <th>Pagar Model 3 Hawkes Process</th>
                </tr>
              </thead>
              <tbody>
                ${LORENZ_MODEL_BRIDGE_ROWS.map((r) => `<tr>
                  <td><strong>${esc(r.code)}</strong><br><span class="muted-note">${esc(r.label)}</span></td>
                  <td>${esc(r.markov)}</td>
                  <td>${esc(r.hawkes)}</td>
                </tr>`).join('')}
              </tbody>
            </table>
          </div>
        </details>
      </details>

      <div class="time-two-col">
        <div class="data-card">
          <h3>Indeks Krackhardt E–I (Lintas Blok vs Internal)</h3>
          <p class="muted-note">Membandingkan keterbukaan subgraf aktif dengan baseline Ranji 3D Politik (+${eiPolOverall.toFixed(3)}) dan Kekerabatan (${eiKinOverall.toFixed(3)}).</p>
          ${renderEiDivergingSvg(eiChartRows)}
        </div>
        <div class="data-card">
          <h3>Pergeseran Spasial Antar-Dekade (JSD) &amp; Multi-Klaim Keyser</h3>
          <p class="muted-note">JSD ≈ 0 berarti arsip bertahan di pusat wilayah serupa; JSD ≥ 0,40 menandai pergeseran pusat arena.</p>
          ${renderJsdLineSvg(rows)}
          <div style="margin-top:6px;padding-top:6px;border-top:1px solid #ece6d8;font-size:0.77rem">
            <strong>Klaim Keyser van Minangkabau (1680–1692):</strong>
            H = <strong>${esc(keyser.shannon_entropy_bits ?? '2.380')} bit</strong> ⇒ <strong>${(2 ** (keyser.shannon_entropy_bits ?? 2.38)).toFixed(2)} arena setara</strong> dari ${esc(keyser.n_arenas ?? 6)} arena (kemerataan ${Math.round((keyser.evenness_j ?? 0.921) * 100)}%, tanpa penyatuan figur).
          </div>
        </div>
      </div>

      <details class="method-accordion">
        <summary>Cara Membaca Paradoks Matematis &amp; Pagar Epistemik (Bebas-Hawkes)</summary>
        <ul>
          <li><strong>Paradoks Splitting vs Zona (${state.data.summary.total_places} Wilayah ↔ 6 Zona Makro):</strong> memecah enklave menjadi beberapa simpul menaikkan <em>H(t)</em> secara mekanis; gunakan tombol <strong>Skala</strong> di atas untuk menguji ketahanan pola makro.</li>
          <li><strong>Bilangan Efektif Hill N₁(t) = 2ᴴ⁽ᵗ⁾ &amp; Koreksi Miller–Madow:</strong> mengubah satuan bit menjadi jumlah unit aktif setara, sambil menampilkan koreksi bias sampel kecil di tooltip tanpa membuang dekade n&lt;15 seperti 1740-an.</li>
          <li><strong>Divergensi Jensen–Shannon JSD(t−1, t):</strong> mengukur perpindahan lokasi pencatatan antar-dekade berurutan tanpa pembagian nol.</li>
          <li><strong>Fano Factor &amp; Spearman ρ:</strong> Fano &gt; 1 menandakan pengelompokan temporal (1680–1687, 1733–1738), sedangkan ρ mengukur keterikatan terhadap ketebalan bundel VOC. Jalur Hawkes lama berstatus arsip eksploratif; lihat Model 2 &amp; Model 3 di <a href="../pemodelan/">Dasbor Pemodelan ↗</a>.</li>
        </ul>
      </details>

      <div class="data-card" style="margin-top:12px">
        <h3 style="margin:0 0 6px">Linimasa Peristiwa &amp; Klaim Kronologis — ${esc(placeLabel)} (${evs.length} entri${evs.length ? `, ${evs[0].year}–${evs[evs.length - 1].year}` : ''})</h3>
        ${state.place === 'PL-PAGARUYUNG' ? '<p class="muted-note" style="margin:0 0 8px">Lima lapisan kemunculan toponim <em>Pagaruyung</em> dalam arsip: <strong>1600–1632</strong> <em>Monancabo/Manincabo</em> (0 Pagaruyung) → <strong>1641–1685</strong> Rantau Timur (Inderagiri, Jambi, Siak–Malaka) → <strong>1686–1687</strong> kemunculan episodik perdana di Pantai Barat → <strong>1702–1730-an</strong> konsolidasi keraton.</p>' : ''}
        ${evs.map((t) => `<div class="timeline-item">
          <span class="badge">${esc(t.date_label)}</span>
          <span class="badge badge-tier" style="background:${esc(tierColor(t.epistemic_tier))}">${esc(t.epistemic_tier)}</span>
          <span class="badge">${esc(t.domain)}</span>
          <strong>${esc(t.title)}</strong>
          <div class="muted-note">Sumber: ${esc(t.locator)}</div>
        </div>`).join('') || '<p class="muted-note">Tidak ada peristiwa linimasa dalam saringan ini.</p>'}
      </div>`;

    stage.querySelectorAll('[data-visual-tab]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.visualExplainerTab = btn.dataset.visualTab;
        stage.querySelectorAll('[data-visual-tab]').forEach((b) => {
          b.setAttribute('aria-selected', b.dataset.visualTab === state.visualExplainerTab ? 'true' : 'false');
        });
        const vStage = document.getElementById('visual-explainer-stage');
        if (vStage) vStage.innerHTML = renderVisualStageInner(state.visualExplainerTab);
      });
    });
    stage.querySelectorAll('[data-time-scale]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.timeScaleMode = btn.dataset.timeScale;
        renderTimeView(stage, sub);
      });
    });
    stage.querySelectorAll('[data-time-stack]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.timeStackMode = btn.dataset.timeStack;
        renderTimeView(stage, sub);
      });
    });
    stage.querySelectorAll('[data-time-line]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.timeLineMode = btn.dataset.timeLine;
        renderTimeView(stage, sub);
      });
    });
    const toggleBifsBtn = document.getElementById('btn-toggle-all-bifs');
    if (toggleBifsBtn) {
      toggleBifsBtn.addEventListener('click', () => {
        state.showAllBifs = !state.showAllBifs;
        renderTimeView(stage, sub);
      });
    }
    stage.querySelectorAll('[data-bif-id]').forEach((card) => {
      card.addEventListener('click', () => {
        const c = BIFURCATION_CHAINS.find((x) => x.id === card.dataset.bifId);
        if (!c) return;
        if (state.activeBifurcationId === c.id) {
          state.activeBifurcationId = '';
          state.yearMin = 1600;
          state.yearMax = 1799;
        } else {
          state.activeBifurcationId = c.id;
          state.yearMin = c.yearStart;
          state.yearMax = c.yearEnd;
        }
        document.getElementById('year-min').value = String(state.yearMin);
        document.getElementById('year-max').value = String(state.yearMax);
        syncUrl();
        renderAll();
      });
    });
    const resetYearBtn = document.getElementById('btn-time-reset-years');
    if (resetYearBtn) {
      resetYearBtn.addEventListener('click', () => {
        state.activeBifurcationId = '';
        state.yearMin = 1600;
        state.yearMax = 1799;
        document.getElementById('year-min').value = '1600';
        document.getElementById('year-max').value = '1799';
        syncUrl();
        renderAll();
      });
    }
    stage.querySelectorAll('[data-decade-year]').forEach((g) => {
      g.addEventListener('click', () => {
        const y0 = Number(g.dataset.decadeYear);
        state.activeBifurcationId = '';
        state.yearMin = Math.max(1600, y0);
        state.yearMax = Math.min(1799, y0 + 9);
        document.getElementById('year-min').value = String(state.yearMin);
        document.getElementById('year-max').value = String(state.yearMax);
        syncUrl();
        renderAll();
      });
    });
  };

  const renderMatrixView = (stage, sub) => {
    const decades = ['1620s', '1640s', '1660s', '1670s', '1680s', '1690s', '1700s', '1720s', '1730s', '1760s+'];
    const decOf = (y) => {
      if (y < 1640) return '1620s';
      if (y < 1660) return '1640s';
      if (y < 1670) return '1660s';
      if (y < 1680) return '1670s';
      if (y < 1690) return '1680s';
      if (y < 1700) return '1690s';
      if (y < 1720) return '1700s';
      if (y < 1730) return '1720s';
      if (y < 1760) return '1730s';
      return '1760s+';
    };
    const counts = {};
    (sub.allActiveEdges || sub.activeEdges).forEach((e) => {
      const d = decOf(e.year_start || 1660);
      (e.place_ids || []).forEach((pid) => {
        counts[pid] = counts[pid] || {};
        counts[pid][d] = (counts[pid][d] || 0) + 1;
      });
    });
    const rows = state.data.places.filter((p) => counts[p.place_id]).map((p) => {
      const tds = decades.map((d) => {
        const c = counts[p.place_id][d] || 0;
        const bg = c ? `rgba(29,111,95,${Math.min(0.85, 0.14 + c * 0.08)})` : 'transparent';
        const clr = c > 5 ? '#fff' : '#1e242b';
        return `<td style="background:${bg};color:${clr}">${c || '·'}</td>`;
      }).join('');
      return `<tr class="matrix-row-pick" data-place-pick="${esc(p.place_id)}"><td><strong>${esc(p.canonical_label)}</strong></td>${tds}</tr>`;
    }).join('');
    stage.innerHTML = `<table class="matrix-table"><thead><tr><th>Wilayah</th>${decades.map((d) => `<th>${d}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table>`;
    stage.querySelectorAll('[data-place-pick]').forEach((tr) => {
      tr.addEventListener('click', () => {
        state.selectedMapPair = null;
        state.place = tr.dataset.placePick;
        state.selectedKey = state.place;
        state.selectedEdgeId = '';
        syncUrl();
        renderAll();
      });
    });
  };

  const destroyLeafletMap = () => {
    if (state.leafletMap) {
      state.leafletMap.remove();
      state.leafletMap = null;
      state.leafletTileLayer = null;
      state.leafletLayers = {};
    }
  };

  const updateBasemapStatusChip = () => {
    const chip = document.getElementById('basemap-status-chip');
    if (!chip) return;
    chip.textContent = state.basemapNote || 'Basemap: CARTO';
    chip.classList.toggle('is-osm', state.basemapSource === 'osm_fallback');
    const tilePane = state.leafletMap?.getPane('tilePane');
    if (tilePane) {
      tilePane.classList.toggle('osm-dark-filter', state.basemapSource === 'osm_fallback' && state.mapTheme === 'dark');
    }
  };

  const applyCartoBasemap = (forceOsmFallback = false) => {
    if (!state.leafletMap || !window.L) return;
    if (state.leafletTileLayer) state.leafletMap.removeLayer(state.leafletTileLayer);
    const isLocalHost = ['127.0.0.1', 'localhost'].includes(window.location.hostname);
    const useOsmLocal = forceOsmFallback || (isLocalHost && !state.cartoKey);

    if (useOsmLocal) {
      state.basemapSource = 'osm_fallback';
      state.basemapNote = forceOsmFallback
        ? 'Basemap: OpenStreetMap fallback (tile CARTO gagal/ditolak di lokal)'
        : 'Basemap: OpenStreetMap lokal (CARTO_BASEMAP_KEY kosong di .env lokal; produksi aktif via /riset/graf/api/config)';
      state.leafletTileLayer = window.L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: "&copy; <a href='https://www.openstreetmap.org/copyright'>OpenStreetMap</a> contributors",
        maxZoom: 19,
      }).addTo(state.leafletMap);
      updateBasemapStatusChip();
      return;
    }

    const styleName = state.mapTheme === 'dark' ? 'dark_all' : 'light_all';
    const keySuffix = state.cartoKey ? `?key=${encodeURIComponent(state.cartoKey)}` : '';
    const tileUrl = `https://{s}.basemaps.cartocdn.com/${styleName}/{z}/{x}/{y}{r}.png${keySuffix}`;
    state.basemapSource = 'carto';
    state.basemapNote = state.cartoKey
      ? 'Basemap: CARTO (API key aktif)'
      : 'Basemap: CARTO (CARTO_BASEMAP_KEY belum terpasang pada server)';
    let errCount = 0;
    const layer = window.L.tileLayer(tileUrl, {
      attribution: "&copy; <a href='https://carto.com/'>CARTO</a> &copy; OpenStreetMap contributors",
      subdomains: 'abcd',
      maxZoom: 19,
    });
    if (isLocalHost) {
      layer.on('tileerror', () => {
        errCount += 1;
        if (errCount >= 3 && state.basemapSource === 'carto') {
          applyCartoBasemap(true);
        }
      });
    }
    state.leafletTileLayer = layer.addTo(state.leafletMap);
    updateBasemapStatusChip();
  };

  const applyMapPreset = (presetKey) => {
    state.mapPreset = presetKey;
    const spec = MAP_PRESETS[presetKey] || MAP_PRESETS.westkust;
    if (state.leafletMap) state.leafletMap.setView(spec.center, spec.zoom);
  };

  const buildCurvedLatLngs = (lat1, lon1, lat2, lon2, steps = 20) => {
    const DEG = Math.PI / 180;
    const toVec = (lat, lon) => [Math.cos(lat * DEG) * Math.cos(lon * DEG), Math.cos(lat * DEG) * Math.sin(lon * DEG), Math.sin(lat * DEG)];
    const u = toVec(lat1, lon1);
    const v = toVec(lat2, lon2);
    const dot = Math.max(-1, Math.min(1, u[0] * v[0] + u[1] * v[1] + u[2] * v[2]));
    const omega = Math.acos(dot);
    const sinOm = Math.sin(omega);
    const dLat = lat2 - lat1;
    const dLon = lon2 - lon1;
    const distDeg = Math.hypot(dLat, dLon) || 1;
    const bend = Math.min(1.8, distDeg * 0.14);
    const nx = -dLat / distDeg;
    const ny = dLon / distDeg;
    const pts = [];
    for (let i = 0; i <= steps; i += 1) {
      const t = i / steps;
      let lat;
      let lon;
      if (omega < 1e-6 || Math.abs(sinOm) < 1e-6) {
        lat = lat1 + dLat * t;
        lon = lon1 + dLon * t;
      } else {
        const a = Math.sin((1 - t) * omega) / sinOm;
        const b = Math.sin(t * omega) / sinOm;
        const x = a * u[0] + b * v[0];
        const y = a * u[1] + b * v[1];
        const z = a * u[2] + b * v[2];
        lat = Math.atan2(z, Math.hypot(x, y)) / DEG;
        lon = Math.atan2(y, x) / DEG;
      }
      const arc = Math.sin(Math.PI * t) * bend;
      pts.push([lat + ny * arc, lon + nx * arc]);
    }
    return pts;
  };

  const computeMapPairs = (sub) => {
    const placeSet = new Set(state.data.places.map((p) => p.place_id));
    const focusTargets = new Set([state.place, state.comparePlace].filter(Boolean));
    const pairMap = new Map();
    const recordPair = (p1, p2, actorNode, edgeObj, strong) => {
      if (!p1 || !p2 || p1 === p2 || !placeSet.has(p1) || !placeSet.has(p2)) return;
      if (focusTargets.size && !focusTargets.has(p1) && !focusTargets.has(p2)) return;
      const [a, b] = p1 < p2 ? [p1, p2] : [p2, p1];
      const key = `${a}__${b}`;
      if (!pairMap.has(key)) pairMap.set(key, { a, b, actors: new Map(), edges: [], hasStrong: false });
      const rec = pairMap.get(key);
      if (actorNode) rec.actors.set(actorNode.key, actorNode);
      if (edgeObj) rec.edges.push(edgeObj);
      if (strong) rec.hasStrong = true;
    };

    const mapEdges = sub.allActiveEdges || sub.activeEdges;
    const actorPlaces = new Map();
    const focusActors = new Set();
    const STRONG_TIERS = new Set(['REVIEWED_G6', 'KORPUS_CETAK', 'HTR_DIVERIFIKASI_PENELITI', 'TRANSKRIPSI_PENELITI_DOCX', 'GT_PAGEXML_NA']);

    const addActorPlace = (ak, pid, edge, strong) => {
      if (!actorPlaces.has(ak)) actorPlaces.set(ak, []);
      actorPlaces.get(ak).push({ pid, edge, strong });
    };

    mapEdges.forEach((e) => {
      const strong = STRONG_TIERS.has(e.epistemic_tier);
      const pids = e.place_ids || [];
      for (let i = 0; i < pids.length; i += 1) {
        for (let j = i + 1; j < pids.length; j += 1) {
          recordPair(pids[i], pids[j], null, e, strong);
        }
      }
      const sn = sub.nodeByKey.get(e.source);
      const tn = sub.nodeByKey.get(e.target);
      if (sn && tn) {
        if (sn.kind !== 'PLACE') focusActors.add(sn.key);
        if (tn.kind !== 'PLACE') focusActors.add(tn.key);
        if (!focusTargets.size) {
          if (sn.kind !== 'PLACE' && tn.kind === 'PLACE') addActorPlace(sn.key, tn.key, e, strong);
          else if (tn.kind !== 'PLACE' && sn.kind === 'PLACE') addActorPlace(tn.key, sn.key, e, strong);
        }
      }
    });

    if (focusTargets.size) {
      state.data.edges.forEach((e) => {
        if (!edgeMatchesFilter(e, sub.nodeByKey, { applyPlace: false })) return;
        const sn = sub.nodeByKey.get(e.source);
        const tn = sub.nodeByKey.get(e.target);
        if (!sn || !tn) return;
        const strong = STRONG_TIERS.has(e.epistemic_tier);
        if (sn.kind !== 'PLACE' && tn.kind === 'PLACE' && focusActors.has(sn.key)) {
          addActorPlace(sn.key, tn.key, e, strong);
        } else if (tn.kind !== 'PLACE' && sn.kind === 'PLACE' && focusActors.has(tn.key)) {
          addActorPlace(tn.key, sn.key, e, strong);
        }
      });
    }

    actorPlaces.forEach((links, actorKey) => {
      const actor = sub.nodeByKey.get(actorKey);
      for (let i = 0; i < links.length; i += 1) {
        for (let j = i + 1; j < links.length; j += 1) {
          recordPair(links[i].pid, links[j].pid, actor, links[i].edge, links[i].strong && links[j].strong);
        }
      }
    });
    return pairMap;
  };

  const renderMapSvgFallback = (stage, sub, pairMap) => {
    const W = 880;
    const H = 520;
    const project = (lat, lon) => {
      if (lon < 80) return { x: 75, y: 445 };
      if (lon > 112) return { x: 805, y: 445 };
      const x = 90 + ((lon - 94.5) / (108.0 - 94.5)) * 720;
      const y = 40 + ((6.0 - lat) / (6.0 - (-6.8))) * 430;
      return { x, y };
    };
    const pos = {};
    state.data.places.forEach((p) => { pos[p.place_id] = project(p.lat, p.lon); });
    const pairs = [...pairMap.entries()];
    const arcsHtml = pairs.map(([pairKey, rec]) => {
      const a = pos[rec.a];
      const b = pos[rec.b];
      const mx = (a.x + b.x) / 2;
      const my = (a.y + b.y) / 2 - Math.min(45, Math.hypot(b.x - a.x, b.y - a.y) * 0.16);
      const count = rec.actors.size + rec.edges.length;
      const selected = state.selectedMapPair && state.selectedMapPair.key === pairKey;
      const stroke = selected ? '#d9480f' : (rec.hasStrong ? '#1d6f5f' : '#b07d1c');
      const dash = rec.hasStrong ? '' : 'stroke-dasharray="4 3"';
      const sw = selected ? 3.2 : Math.min(2.6, 1.1 + count * 0.2);
      const pNameA = state.data.places.find((x) => x.place_id === rec.a)?.canonical_label || rec.a;
      const pNameB = state.data.places.find((x) => x.place_id === rec.b)?.canonical_label || rec.b;
      return `<path class="map-arc" data-map-pair="${esc(pairKey)}" d="M${a.x},${a.y} Q${mx},${my} ${b.x},${b.y}" fill="none" stroke="${stroke}" stroke-width="${sw}" stroke-opacity="0.65" ${dash} style="cursor:pointer">
        <title>${esc(pNameA)} ↔ ${esc(pNameB)}: ${rec.actors.size} tokoh bersama, ${rec.edges.length} tautan (klik untuk detail)</title>
      </path>`;
    }).join('');
    const dots = state.data.places.map((p) => {
      const { x, y } = pos[p.place_id];
      const active = p.place_id === state.place || p.place_id === state.comparePlace;
      const r = active ? 9 : Math.min(8, 3.5 + (p.connected_node_count || 0) * 0.11);
      const fill = active ? '#b3261e' : (p.zone === 'DAREK' ? '#6d4c8a' : (p.zone === 'RANTAU_TIMUR' ? '#b07d1c' : '#1d6f5f'));
      return `<g class="map-node" data-map-place="${esc(p.place_id)}" style="cursor:pointer">
        <circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="#fff" stroke-width="1.3"></circle>
        <text x="${x + 9}" y="${y + 3}" font-size="9.5" font-weight="${active ? '700' : '400'}">${esc(p.canonical_label.split(' (')[0])}</text>
        <title>${esc(p.canonical_label)} (${p.connected_node_count} simpul)</title>
      </g>`;
    }).join('');

    stage.innerHTML = `<div class="network-wrap">
      <div class="network-legend">
        <span class="muted-note">Mode cadangan SVG (CDN Leaflet/CARTO offline). ${pairs.length} pasangan wilayah penghubung.</span>
      </div>
      <svg width="100%" height="520" viewBox="0 0 ${W} ${H}">
        <rect width="${W}" height="${H}" fill="#f7f5ef"></rect>
        ${arcsHtml}${dots}
      </svg>
    </div>`;

    stage.querySelectorAll('[data-map-place]').forEach((g) => {
      g.addEventListener('click', () => {
        state.place = g.dataset.mapPlace;
        state.selectedKey = state.place;
        state.selectedMapPair = null;
        syncUrl();
        renderAll();
      });
    });
    stage.querySelectorAll('[data-map-pair]').forEach((el) => {
      el.addEventListener('click', () => {
        const rec = pairMap.get(el.dataset.mapPair);
        if (!rec) return;
        state.selectedMapPair = { key: el.dataset.mapPair, a: rec.a, b: rec.b, actors: [...rec.actors.values()], edges: rec.edges };
        state.selectedKey = '';
        state.selectedEdgeId = '';
        renderDetail(sub);
      });
    });
  };

  const renderMapView = (stage, sub) => {
    const pairMap = computeMapPairs(sub);
    if (!window.L) {
      renderMapSvgFallback(stage, sub, pairMap);
      return;
    }

    const pairs = [...pairMap.entries()];
    const existingHost = document.getElementById('graf-leaflet-map');
    if (!existingHost || !state.leafletMap) {
      destroyLeafletMap();
      const presetBtns = Object.entries(MAP_PRESETS).map(([k, sp]) =>
        `<button type="button" class="seg-btn ${state.mapPreset === k ? 'active' : ''}" data-map-preset="${k}">${esc(sp.label)}</button>`
      ).join('');
    stage.innerHTML = `<div class="map-toolbar">
          <div class="seg-group" id="graf-map-presets">
            <span class="seg-label">Kamera:</span>
            ${presetBtns}
            <button type="button" id="btn-map-theme" class="seg-btn">${state.mapTheme === 'dark' ? 'Peta Terang' : 'Peta Gelap'}</button>
          </div>
          <div class="map-toggle-row">
            <label><input type="checkbox" id="chk-map-bridges" ${state.mapShowBridges ? 'checked' : ''}> Jembatan Tokoh (<span id="map-pair-count">${pairs.length}</span>)</label>
            <label><input type="checkbox" id="chk-map-paksi" ${state.mapShowPaksi ? 'checked' : ''}> 7 Paksi &amp; Traktat</label>
            <label><input type="checkbox" id="chk-map-banda" ${state.mapShowBanda ? 'checked' : ''}> Koridor Banda Sapuluah</label>
          </div>
        </div>
        <div class="network-legend" style="margin-bottom:6px">
          <span class="legend-chip"><span class="legend-swatch" style="background:#1d6f5f"></span> Pesisir Barat</span>
          <span class="legend-chip"><span class="legend-swatch" style="background:#6d4c8a"></span> Darek</span>
          <span class="legend-chip"><span class="legend-swatch" style="background:#b07d1c"></span> Rantau Timur</span>
          <span class="legend-chip"><span class="legend-swatch" style="background:#4a5568"></span> Eksternal &amp; Diaspora</span>
          <span class="legend-chip"><span class="legend-swatch" style="background:#d9480f"></span> Terpilih / Mode Bandingkan</span>
          <span id="basemap-status-chip" class="basemap-status-chip">Basemap: CARTO</span>
          <span class="muted-note">Klik garis busur untuk daftar tokoh penghubung.</span>
        </div>
        <div id="graf-leaflet-map" class="leaflet-graf-map" role="region" aria-label="Peta spasial Leaflet dan CARTO Graf v2"></div>`;

      const initPreset = MAP_PRESETS[state.mapPreset] || MAP_PRESETS.westkust;
      state.leafletMap = window.L.map('graf-leaflet-map', {
        center: initPreset.center,
        zoom: initPreset.zoom,
        zoomControl: true,
      });
      applyCartoBasemap();
      state.leafletLayers = {
        paksi: window.L.layerGroup().addTo(state.leafletMap),
        banda: window.L.layerGroup().addTo(state.leafletMap),
        arcs: window.L.layerGroup().addTo(state.leafletMap),
        places: window.L.layerGroup().addTo(state.leafletMap),
      };
      setTimeout(() => state.leafletMap?.invalidateSize(), 60);

      stage.querySelectorAll('[data-map-preset]').forEach((btn) => {
        btn.addEventListener('click', () => {
          applyMapPreset(btn.dataset.mapPreset);
          stage.querySelectorAll('[data-map-preset]').forEach((b) => b.classList.toggle('active', b.dataset.mapPreset === state.mapPreset));
        });
      });
      document.getElementById('btn-map-theme').addEventListener('click', (ev) => {
        state.mapTheme = state.mapTheme === 'dark' ? 'light' : 'dark';
        ev.currentTarget.textContent = state.mapTheme === 'dark' ? 'Peta Terang' : 'Peta Gelap';
        applyCartoBasemap();
      });
      document.getElementById('chk-map-bridges').addEventListener('change', (ev) => {
        state.mapShowBridges = ev.target.checked;
        renderMapView(stage, getFilteredSubgraph());
      });
      document.getElementById('chk-map-paksi').addEventListener('change', (ev) => {
        state.mapShowPaksi = ev.target.checked;
        renderMapView(stage, getFilteredSubgraph());
      });
      document.getElementById('chk-map-banda').addEventListener('change', (ev) => {
        state.mapShowBanda = ev.target.checked;
        renderMapView(stage, getFilteredSubgraph());
      });
    } else {
      const cntEl = document.getElementById('map-pair-count');
      if (cntEl) cntEl.textContent = String(pairs.length);
    }

    const { paksi, banda, arcs, places } = state.leafletLayers;
    paksi.clearLayers();
    banda.clearLayers();
    arcs.clearLayers();
    places.clearLayers();

    if (state.mapShowPaksi && state.paksiGeo) {
      window.L.geoJSON(state.paksiGeo, {
        style: (feature) => {
          const p = feature.properties || {};
          if (p.geometry_semantics === 'TREATY_ENCLOSURE_BOUNDARY') {
            return { color: p.color || '#b91c1c', weight: 3.2, opacity: 0.9 };
          }
          return {
            color: p.color || '#4f6d7a',
            fillColor: p.color || '#4f6d7a',
            fillOpacity: 0.13,
            weight: 1.4,
            opacity: 0.72,
            dashArray: '4 4',
          };
        },
        onEachFeature: (feature, layer) => {
          const p = feature.properties || {};
          if (p.geometry_semantics === 'TREATY_ENCLOSURE_BOUNDARY') {
            layer.bindTooltip(`<strong>${esc(p.name)}</strong><br>${esc(p.treaty_ref || '')}`, { sticky: true, className: 'graf-map-tip' });
          } else {
            layer.bindTooltip(`<strong>${esc(p.name)}</strong><br>Zona pengaruh kontekstual — bukan batas wilayah modern`, { sticky: true, className: 'graf-map-tip' });
            layer.bindPopup(
              `<div style="max-width:290px;font-size:12px;line-height:1.4">
                <strong>${esc(p.name)}</strong><br>
                <em>Zona pengaruh kontekstual (NONBOUNDARY_ZONE)</em><br>
                <strong>Otoritas:</strong> ${esc(p.authority || '—')}<br>
                <strong>Sumber:</strong> ${esc(p.sources || '—')}
              </div>`
            );
          }
        },
      }).addTo(paksi);
    }

    if (state.mapShowBanda && state.bandaGeo) {
      window.L.geoJSON(state.bandaGeo, {
        style: () => ({ color: '#9e2a35', weight: 2.1, opacity: 0.76, dashArray: '5 4' }),
        pointToLayer: (feature, latlng) => window.L.circleMarker(latlng, {
          radius: 4.5, color: '#9e2a35', weight: 1.5, fillColor: '#fff', fillOpacity: 0.95,
        }),
        onEachFeature: (feature, layer) => {
          const p = feature.properties || {};
          const title = p.label_supplied || p.label || 'Banda Sapuluah';
          const note = p.geometry_semantics === 'NONBOUNDARY_CONTEXT_LINE'
            ? `${title} (koridor konteks peneliti — bukan batas kedaulatan)`
            : `${title} (${p.place_id || 'Banda X'})`;
          layer.bindTooltip(esc(note), { direction: 'top', className: 'graf-map-tip' });
        },
      }).addTo(banda);
    }

    const placeById = new Map(state.data.places.map((p) => [p.place_id, p]));
    if (state.mapShowBridges) {
      const compareKey = (state.place && state.comparePlace && state.place !== state.comparePlace)
        ? (state.place < state.comparePlace ? `${state.place}__${state.comparePlace}` : `${state.comparePlace}__${state.place}`)
        : '';
      pairs.forEach(([pairKey, rec]) => {
        const pa = placeById.get(rec.a);
        const pb = placeById.get(rec.b);
        if (!pa || !pb || pa.lat == null || pb.lat == null) return;
        const selected = (state.selectedMapPair && state.selectedMapPair.key === pairKey) || (compareKey && pairKey === compareKey);
        const color = selected ? '#d9480f' : (rec.hasStrong ? '#1d6f5f' : '#b07d1c');
        const count = rec.actors.size + rec.edges.length;
        const weight = selected ? 3.5 : Math.min(3.0, 1.3 + count * 0.18);
        const latlngs = buildCurvedLatLngs(pa.lat, pa.lon, pb.lat, pb.lon);
        const poly = window.L.polyline(latlngs, {
          color,
          weight,
          opacity: selected ? 0.95 : 0.72,
          dashArray: rec.hasStrong ? null : '5 4',
        }).addTo(arcs);
        poly.bindTooltip(
          `<strong>${esc(pa.canonical_label.split(' (')[0])} ↔ ${esc(pb.canonical_label.split(' (')[0])}</strong><br>${rec.actors.size} tokoh bersama · ${rec.edges.length} tautan (klik untuk detail)`,
          { sticky: true, className: 'graf-map-tip' },
        );
        poly.on('click', () => {
          state.selectedMapPair = { key: pairKey, a: rec.a, b: rec.b, actors: [...rec.actors.values()], edges: rec.edges };
          state.selectedKey = '';
          state.selectedEdgeId = '';
          renderMapView(stage, sub);
          renderDetail(sub);
        });
      });
    }

    state.data.places.forEach((p) => {
      if (p.lat == null || p.lon == null) return;
      const active = p.place_id === state.place || p.place_id === state.comparePlace;
      const fillColor = active
        ? '#b3261e'
        : (p.zone === 'DAREK' ? '#6d4c8a' : (p.zone === 'RANTAU_TIMUR' ? '#b07d1c' : (p.zone === 'KOLONIAL_LUAR' ? '#4a5568' : '#1d6f5f')));
      const radius = active ? 8.5 : Math.min(8, 4.0 + (p.connected_node_count || 0) * 0.08);
      const marker = window.L.circleMarker([p.lat, p.lon], {
        radius,
        color: '#ffffff',
        weight: 1.5,
        fillColor,
        fillOpacity: 0.94,
      }).addTo(places);
      marker.bindTooltip(`<strong>${esc(p.canonical_label)}</strong><br>${p.connected_node_count || 0} simpul`, { direction: 'top', className: 'graf-map-tip' });
      marker.on('click', () => {
        state.place = p.place_id;
        state.selectedKey = p.place_id;
        state.selectedMapPair = null;
        syncUrl();
        renderAll();
      });
    });
  };

  const formatBreakdownPills = (obj, labelMap = {}) => {
    const entries = Object.entries(obj || {}).sort((a, b) => Number(b[1]) - Number(a[1]));
    if (!entries.length) return '<span class="muted-note">—</span>';
    return `<div class="pill-row">${entries.map(([k, v]) =>
      `<span class="stat-pill"><span>${esc(labelMap[k] || k)}</span><strong>${esc(v)}</strong></span>`
    ).join('')}</div>`;
  };

  const openNarrativeModal = () => {
    const modal = document.getElementById('narrative-modal');
    const body = document.getElementById('narrative-modal-body');
    if (!modal || !body) return;
    renderNarrativeView(body);
    modal.hidden = false;
  };

  const closeNarrativeModal = () => {
    const modal = document.getElementById('narrative-modal');
    if (modal) modal.hidden = true;
  };

  const applyNarrativePreset = (preset, targetView = 'network') => {
    closeNarrativeModal();
    if (!preset) {
      state.view = targetView;
      syncUrl();
      renderAll();
      return;
    }
    state.domain = preset.domain || 'ALL';
    state.place = preset.place || '';
    state.comparePlace = preset.comparePlace || '';
    state.yearMin = preset.yearMin || 1600;
    state.yearMax = preset.yearMax || 1799;
    state.dhLens = preset.dhLens || 'ALL';
    state.showEvidenceNodes = Boolean(preset.showEvidenceNodes);
    state.selectedKey = state.place || '';
    state.selectedEdgeId = '';
    state.selectedMapPair = null;
    state.view = targetView;

    const dSel = document.getElementById('select-domain');
    if (dSel) dSel.value = state.domain;
    const lSel = document.getElementById('select-dh-lens');
    if (lSel) lSel.value = state.dhLens;
    const y0 = document.getElementById('year-min');
    if (y0) y0.value = String(state.yearMin);
    const y1 = document.getElementById('year-max');
    if (y1) y1.value = String(state.yearMax);
    const evCb = document.getElementById('toggle-evidence-nodes');
    if (evCb) evCb.checked = state.showEvidenceNodes;

    syncUrl();
    renderAll();
  };

  const renderNarrativeView = (stage) => {
    const chaptersHtml = NARRATIVE_CHAPTERS.map((ch) => {
      const actionBtns = ch.preset
        ? `<button type="button" class="btn-primary" data-ch-net="${esc(ch.id)}">Buka Subgraf Babak Ini di Jaringan →</button>
           <button type="button" class="btn-subtle" data-ch-map="${esc(ch.id)}">Lihat di Peta Spasial</button>`
        : `<button type="button" class="btn-primary" data-ch-audit="1">Buka Audit, Absence Risk, &amp; FAIR/CARE →</button>`;
      return `<article class="story-chapter">
        <div class="story-chapter-head">
          <h3>${esc(ch.title)}</h3>
          <span class="badge">${esc(ch.era)}</span>
        </div>
        <div class="story-grid">
          <div class="story-col">
            <h4>Rujukan &amp; Kutipan Traceable</h4>
            <p><strong>${esc(ch.literature)}</strong></p>
            <blockquote class="story-quote">${esc(ch.quote)}</blockquote>
          </div>
          <div class="story-col is-gap">
            <h4>Celah / Pertanyaan Terbuka</h4>
            <p>${esc(ch.gap)}</p>
          </div>
          <div class="story-col is-answer">
            <h4>Temuan Graf v2 &amp; HTR</h4>
            <p>${esc(ch.answer)}</p>
          </div>
        </div>
        <div class="story-actions">${actionBtns}</div>
      </article>`;
    }).join('');

    stage.innerHTML = `<div class="narrative-shell">
      <div class="narrative-intro">
        <h2>Pembacaan Terpandu: Dari Arsip Kolonial ke Bukti Komputasional (1600–1799)</h2>
        <p><strong>Catatan Cakupan:</strong> Lima babak di bawah ini adalah <strong>studi kasus tematik terpilih</strong> atas subgraf tertentu (Pagaruyung–Rantau Timur, <em>Legal Boomerang</em> 1663–1693, Sungai Pagu–Salido–Limo Kaum, dan 18 simpul <em>Raja Perempuan</em>)—bukan uraian otomatis untuk seluruh ${esc(state.data.summary.total_nodes)} simpul. Klik tombol pada tiap babak untuk menguji subgrafnya langsung di kanvas.</p>
      </div>
      ${chaptersHtml}
    </div>`;

    stage.querySelectorAll('[data-ch-net]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const ch = NARRATIVE_CHAPTERS.find((x) => x.id === btn.dataset.chNet);
        if (ch) applyNarrativePreset(ch.preset, 'network');
      });
    });
    stage.querySelectorAll('[data-ch-map]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const ch = NARRATIVE_CHAPTERS.find((x) => x.id === btn.dataset.chMap);
        if (ch) applyNarrativePreset(ch.preset, 'map');
      });
    });
    stage.querySelectorAll('[data-ch-audit]').forEach((btn) => {
      btn.addEventListener('click', () => applyNarrativePreset(null, 'adjudication'));
    });
  };

  const renderAdjudicationView = (stage) => {
    const adj = state.data.adjudication_summary;
    const dh = state.data.network_metrics?.dh_typology_summary || {};
    const absData = state.data.network_metrics?.absence_risk_by_place || {};
    const absPlaces = (absData.places || []).filter((r) => r.risk_band === 'HIGH' || r.risk_band === 'MODERATE').slice(0, 14);
    const fair = state.data.metadata?.fair_care_metadata || {};
    const rp = dh.raja_perempuan_subgraph_summary || {};
    const guards = adj.anti_conflation_guards.map((g) => {
      const extraLink = g.id === 'GUARD-RADJA-ALAM-5-HOMONYMS'
        ? `<p style="margin-top:6px"><a class="btn-subtle" href="./regen/#regen-transcription-section">Buka Pembaca Folio Paralel 14 Berkas Mahkota (Panglima → Regen) →</a></p>`
        : '';
      return `<div class="data-card"><h3><span class="badge badge-guard">${esc(g.id)}</span> ${esc(g.title)}</h3><p>${esc(g.summary)}</p>${extraLink}</div>`;
    }).join('');
    const tier1 = Object.entries(adj.tier1_na_packets || {}).map(([k, v]) =>
      `<span class="badge badge-tier" style="background:#2b6cb0">${esc(k)} · ${esc(v)}</span>`
    ).join(' ');
    const audits = (state.data.audit_edges || []).map((e) =>
      `<li><strong>${esc(e.edge_id)}</strong> (${esc(e.source)} → ${esc(e.target)}) · <span class="badge badge-guard">${esc(e.edge_status)}</span><br><span class="muted-note">${esc(e.rejection_reason)}</span></li>`
    ).join('');
    const rejActors = (state.data.audit_rejected_actors || []).map((a) =>
      `<li><strong>${esc(a.candidate_id)}</strong> — ${esc(a.display_label)} <span class="badge badge-guard">${esc(a.identity_status)}</span><br><span class="muted-note">${esc(a.blocking_reason || 'Audit only, 0 sisi historis')}</span></li>`
    ).join('');
    const absRowsHtml = absPlaces.map((r) =>
      `<li><strong>${esc(r.canonical_label)}</strong> <span class="badge">${esc(r.risk_band)} (${esc(r.absence_risk_score)})</span> · ${esc(r.actor_count)} aktor, ${esc(r.unique_locators)} lokator, HTR unchecked ${(Number(r.htr_unchecked_ratio || 0) * 100).toFixed(0)}%</li>`
    ).join('');
    const carePrincipHtml = Object.entries(fair.care_principles || {}).map(([k, v]) =>
      `<li><strong>${esc(k)}:</strong> ${esc(v)}</li>`
    ).join('');
    const relPills = formatBreakdownPills(adj.g6_relation_breakdown, {
      ARCHIVAL_ATTESTATION: 'Atestasi Arsip',
      CO_OCCURRENCE_ONLY: 'Ko-sebutan',
      RELATION_NOT_REVIEWED: 'Belum Ditinjau',
      RELATION_SUPPORTED: 'Didukung Sumber',
      CANDIDATE_RELATION: 'Kandidat Relasi',
      RELATION_NOT_TESTABLE: 'Tak Teruji',
    });
    const genderPills = formatBreakdownPills(dh.gender_breakdown, {
      MAN: 'Laki-laki',
      WOMAN: 'Perempuan',
      COLLECTIVE: 'Kolektif/Dewan',
      UNSPECIFIED: 'Tak Disebut',
    });
    const termPills = formatBreakdownPills(dh.term_origin_breakdown, {
      ADAT_LOCAL_TITLE: 'Gelar Adat Lokal',
      VOC_COLONIAL_TERM: 'Istilah Kolonial VOC',
      MIXED: 'Campuran Adat × VOC',
      UNCLASSIFIED: 'Umum/Lainnya',
    });
    const rpTierPills = formatBreakdownPills(rp.epistemic_tier_breakdown, {
      KORPUS_CETAK: 'Korpus Cetak',
      HTR_UNCHECKED: 'HTR Unchecked',
    });

    stage.innerHTML = `
      <div class="card-grid" style="margin-bottom:12px">
        <div class="data-card">
          <h3>Status Adjudikasi G6 (${esc(adj.g6_total_decisions_in_csv)} Baris)</h3>
          <p><strong>Identitas/Split diterapkan:</strong> ${esc(adj.g6_identity_split_applied)} · <strong>Relasi diterapkan:</strong> ${esc(adj.g6_relation_decisions_applied)}</p>
          ${relPills}
          <p class="muted-note">Integritas: ${esc(adj.orphaned_nodes_count)} simpul yatim · ${esc(adj.dangling_active_edges_count + adj.dangling_audit_edges_count)} sisi menggantung · ${esc(adj.empty_places_count)} wilayah kosong</p>
        </div>
        <div class="data-card">
          <h3>Verifikasi Citra Asli Nationaal Archief (20/20 Tier 1 + ${esc(adj.gt_pagexml_count)} GT)</h3>
          <div>${tier1}</div>
        </div>
      </div>
      <div class="card-grid" style="margin-bottom:12px">
        <div class="data-card">
          <h3>Tipologi Entitas DH &amp; Subgraf Raja Perempuan</h3>
          <p><strong>Sebaran Gender Simpul Non-Tempat:</strong></p>
          ${genderPills}
          <p><strong>Asal Istilah (Term Origin):</strong></p>
          ${termPills}
          <p><strong>Arah Sisi:</strong> ${esc(dh.directed_edges_count || 0)} sisi berarah · ${esc(dh.undirected_edges_count || 0)} sisi tak berarah</p>
          <p><strong>Raja Perempuan:</strong> ${esc(rp.node_count || 0)} simpul otoritas perempuan (${esc((rp.year_span || []).join('–'))})</p>
          ${rpTierPills}
          <button type="button" id="btn-open-raja-perempuan" class="btn-primary">Buka Subgraf Raja Perempuan di Jaringan</button>
        </div>
        <div class="data-card">
          <h3>Risiko Silensi Arsip (Absence Risk per Wilayah)</h3>
          <p class="muted-note">${esc(absData.summary?.caution || '')}</p>
          <ul class="detail-list">${absRowsHtml || '<li class="muted-note">Tidak ada wilayah berisiko tinggi/sedang.</li>'}</ul>
        </div>
      </div>
      <div class="data-card" style="margin-bottom:12px">
        <h3>Tata Kelola FAIR &amp; CARE (${esc(fair.license || 'CC-BY-4.0')} · v${esc(fair.dataset_version || '2.2.0')})</h3>
        <p><strong>Status URI:</strong> ${esc(fair.external_uri_status || '—')} · <strong>Sitasi:</strong> ${esc(fair.citation || '—')}</p>
        <ul class="detail-list">${carePrincipHtml}</ul>
      </div>
      <h3>${esc(adj.anti_conflation_guards.length)} Pagar Anti-Konflasi Aktif</h3>
      <div class="card-grid" style="margin-bottom:12px">${guards}</div>
      <div class="card-grid">
        <div class="data-card">
          <h3>Sisi Ditolak (Audit Only — ${esc((state.data.audit_edges || []).length)} Sisi)</h3>
          <ul class="detail-list">${audits}</ul>
        </div>
        <div class="data-card">
          <h3>Aktor Ditolak (Audit Only — ${esc((state.data.audit_rejected_actors || []).length)} Aktor)</h3>
          <ul class="detail-list">${rejActors}</ul>
        </div>
      </div>`;
    const rpBtn = document.getElementById('btn-open-raja-perempuan');
    if (rpBtn) {
      rpBtn.addEventListener('click', () => {
        state.domain = 'ALL';
        state.place = '';
        state.comparePlace = '';
        state.dhLens = 'FEMALE_ADAT_SOVEREIGN_OR_REGENT';
        state.view = 'network';
        const dSel = document.getElementById('select-domain');
        if (dSel) dSel.value = 'ALL';
        const lSel = document.getElementById('select-dh-lens');
        if (lSel) lSel.value = 'FEMALE_ADAT_SOVEREIGN_OR_REGENT';
        syncUrl();
        renderAll();
      });
    }
  };

  const renderDetail = (sub) => {
    const pane = document.getElementById('detail-pane');
    if (state.selectedMapPair) {
      const mp = state.selectedMapPair;
      const pA = state.data.places.find((x) => x.place_id === mp.a)?.canonical_label || mp.a;
      const pB = state.data.places.find((x) => x.place_id === mp.b)?.canonical_label || mp.b;
      const actorItems = mp.actors.map((a) => `<li data-node-pick="${esc(a.key)}"><strong>${esc(a.label)}</strong><br><span class="muted-note">${esc(a.epistemic_tier)} · ${esc(a.source_locator || '')}</span></li>`).join('');
      const edgeItems = mp.edges.slice(0, 12).map((e) => `<li data-edge-click="${esc(e.edge_id)}"><strong>${esc(e.label)}</strong> (${e.year_start})<br><span class="muted-note">${esc(e.source_locator || '')}</span></li>`).join('');
      pane.innerHTML = `
        <div class="detail-section">
          <h3>Jembatan Peta: ${esc(pA)} ↔ ${esc(pB)}</h3>
          <p><strong>Tokoh/Simpul Penghubung Bersama:</strong> ${mp.actors.length} · <strong>Tautan Langsung:</strong> ${mp.edges.length}</p>
          <button type="button" id="btn-open-map-compare" class="btn-primary">Buka di Mode Banding Jaringan</button>
        </div>
        <div class="detail-section">
          <h3>Daftar Tokoh Penghubung</h3>
          <ul class="detail-list">${actorItems || '<li class="muted-note">Hanya sisi langsung antar-wilayah.</li>'}</ul>
        </div>
        <div class="detail-section">
          <h3>Bukti Sisi Terkait</h3>
          <ul class="detail-list">${edgeItems}</ul>
        </div>`;
      document.getElementById('btn-open-map-compare').addEventListener('click', () => {
        state.place = mp.a;
        state.comparePlace = mp.b;
        state.view = 'network';
        state.selectedMapPair = null;
        syncUrl();
        renderAll();
      });
      pane.querySelectorAll('[data-node-pick]').forEach((li) => {
        li.addEventListener('click', () => { state.selectedKey = li.dataset.nodePick; state.selectedMapPair = null; renderDetail(sub); });
      });
      pane.querySelectorAll('[data-edge-click]').forEach((li) => {
        li.addEventListener('click', () => { state.selectedEdgeId = li.dataset.edgeClick; state.selectedMapPair = null; renderDetail(sub); });
      });
      return;
    }

    if (state.selectedEdgeId) {
      const e = [...(sub.allActiveEdges || sub.activeEdges), ...sub.auditEdges].find((x) => x.edge_id === state.selectedEdgeId);
      if (!e) return;
      pane.innerHTML = `
        <div class="detail-section">
          <h3>Sisi ${esc(e.edge_id)} (${esc(e.edge_kind)})</h3>
          <span class="badge badge-tier" style="background:${esc(tierColor(e.epistemic_tier))}">${esc(e.epistemic_tier)}</span>
          <span class="badge">${esc(e.domain)}</span>
          <span class="badge">${e.directed ? 'Berarah (Directed)' : 'Tak Berarah (Undirected)'}</span>
          <p><strong>Dari:</strong> ${esc(sub.nodeByKey.get(e.source)?.label || e.source)}</p>
          <p><strong>Ke:</strong> ${esc(sub.nodeByKey.get(e.target)?.label || e.target)}</p>
        </div>
        <div class="detail-section">
          <h3>Status Relasi (Dipisah dari Identitas)</h3>
          <p><strong>Status Relasi:</strong> ${esc(e.relation_status)} · <strong>Basis Arah:</strong> ${esc(e.direction_basis || '—')}</p>
          ${e.reviewed_by ? `<p><strong>Peninjau:</strong> ${esc(e.reviewed_by)} (${esc(e.reviewed_at || '')})</p>` : '<p class="muted-note">Belum melalui tinjauan G6 terpisah.</p>'}
          <p><strong>Penyatuan identitas otomatis:</strong> ${e.is_identity_merge ? 'Ya' : 'Tidak (pagar aktif)'}</p>
        </div>
        <div class="detail-section">
          <h3>Lokator, Kutipan, &amp; Catatan Kritis</h3>
          <p><strong>Lokator:</strong> ${esc(e.source_locator || '—')}</p>
          ${e.corrected_locator ? `<p><strong>Koreksi Lokator (${esc(e.locator_correction_id)}):</strong> ${esc(e.corrected_locator)}</p>` : ''}
          ${e.quote ? `<p><strong>Kutipan/Isi:</strong> “${esc(e.quote)}”</p>` : ''}
          ${e.anti_conflation_note ? `<p class="muted-note">${esc(e.anti_conflation_note)}</p>` : ''}
        </div>`;
      return;
    }

    const key = state.selectedKey || state.place;
    const n = key ? sub.nodeByKey.get(key) : null;
    if (!n) {
      pane.innerHTML = `<div class="detail-section">
        <h3>Panduan Pembacaan Graf v2</h3>
        <p>Gunakan panel kiri untuk memilih wilayah (mis. <strong>Tiku / TP-C002</strong>, <strong>Salido / TP-C005</strong>, <strong>Painan ↔ Indrapura</strong>, atau <strong>Limo Kaum ↔ Painan</strong>), lensa domain, dan lapis bukti.</p>
        <p class="muted-note">Setiap simpul menjaga pemisahan <em>status identitas</em> vs <em>status relasi</em> serta mempertahankan ejaan sumber asli.</p>
      </div>`;
      return;
    }

    const relEdgesAll = [...(sub.allActiveEdges || sub.activeEdges), ...sub.auditEdges].filter((e) => e.source === n.key || e.target === n.key);
    const actorEdges = relEdgesAll.filter((e) => {
      const other = sub.nodeByKey.get(e.source === n.key ? e.target : e.source);
      return !isEvidenceNode(other);
    });
    const evidenceEdges = relEdgesAll.filter((e) => {
      const other = sub.nodeByKey.get(e.source === n.key ? e.target : e.source);
      return isEvidenceNode(other);
    });
    const formatEdgeLi = (e) => {
      const otherKey = e.source === n.key ? e.target : e.source;
      const otherNode = sub.nodeByKey.get(otherKey);
      const otherLbl = otherNode ? (isEvidenceNode(otherNode) ? otherNode.label : cleanDisplayLabel(otherNode)) : otherKey;
      const clickAttr = (otherNode && !isEvidenceNode(otherNode) && otherNode.kind !== 'PLACE')
        ? `data-node-pick="${esc(otherKey)}"`
        : `data-edge-click="${esc(e.edge_id)}"`;
      return `<li ${clickAttr}><strong>${esc(otherLbl)}</strong> · <em>${esc(e.label)}</em> <span class="muted-note">(${e.year_start})</span></li>`;
    };
    const listHtml = actorEdges.slice(0, 60).map(formatEdgeLi).join('');
    const evListHtml = evidenceEdges.slice(0, 40).map(formatEdgeLi).join('');

    pane.innerHTML = `
      <div class="detail-section">
        <h3>${esc(n.label)}</h3>
        <span class="badge">${esc(n.kind)}</span>
        <span class="badge badge-tier" style="background:${esc(tierColor(n.epistemic_tier))}">${esc(n.epistemic_tier)}</span>
        <span class="badge">${esc(n.domain)}</span>
        ${n.gender ? `<span class="badge">Gender: ${esc(n.gender)}</span>` : ''}
        ${n.term_origin ? `<span class="badge">Istilah: ${esc(n.term_origin)}</span>` : ''}
        ${(n.kind === 'PLACE' && n.key !== state.place) ? `<div style="margin-top:8px"><button type="button" id="btn-focus-this-place" class="btn-mini">Fokus Wilayah Ini</button></div>` : ''}
      </div>
      <div class="detail-section">
        <h3>Status Identitas (Terpisah dari Relasi)</h3>
        <p><strong>Status Identitas:</strong> ${esc(n.identity_status || '—')} · <strong>Peran DH:</strong> ${esc(n.role_category || '—')}</p>
        <p><strong>Rentang Tahun:</strong> ${esc(n.year_start)}–${esc(n.year_end)} · <strong>Korpus:</strong> ${esc(n.source_corpus)}</p>
        ${n.kind === 'PLACE' ? (() => {
          const ar = (state.data.network_metrics?.absence_risk_by_place?.places || []).find((x) => x.place_id === n.key);
          const esta = n.external_ids?.esta_location_id;
          return `<p><strong>Absence Risk:</strong> ${ar ? `${esc(ar.risk_band)} (${esc(ar.absence_risk_score)})` : '—'} · <strong>ESTA ID:</strong> ${esta ? esc(esta) : esc(n.external_authority_status || '—')}</p>`;
        })() : ''}
        ${n.reviewed_by ? `<p><strong>Peninjau:</strong> ${esc(n.reviewed_by)} (${esc(n.reviewed_at || '')})</p>` : ''}
        ${(n.source_variants || []).length ? `<p><strong>Varian Ejaan Sumber:</strong> ${esc(n.source_variants.join(', '))}</p>` : ''}
      </div>
      ${(() => {
        const blurb = n.kind === 'PLACE'
          ? PLACE_NARRATIVE_BLURBS[n.key]
          : (n.role_category === 'FEMALE_ADAT_SOVEREIGN_OR_REGENT'
            ? 'Pemegang jabatan politik perempuan adat (Radja Parampoan / Radja Dewi) yang bekerja melalui jabatan kolektif serentak (ibu–putri Padang 1705; ibu–adik ibu Indrapura 1707), perwalian matrilineal, penjamin hukum (borge), serta diplomasi lintas bandar. Dijaga terpisah oleh pagar GUARD-RAJA-PEREMPUAN.'
            : '');
        return blurb ? `<div class="detail-narrative-box"><h3>Konteks Historiografis</h3><p>${esc(blurb)}</p></div>` : '';
      })()}
      ${n.researcher_gloss ? `<div class="detail-section">
        <h3>Glosa Peneliti</h3>
        <p><strong>${esc(n.researcher_gloss.gloss)}</strong></p>
        <p class="muted-note">${esc(n.researcher_gloss.authority || '')}</p>
      </div>` : ''}
      ${n.anti_conflation_note ? `<div class="detail-section">
        <h3>Pagar Anti-Konflasi &amp; Bukti</h3>
        <p>${esc(n.anti_conflation_note)}</p>
        <p class="muted-note">Lokator: ${esc(n.source_locator || '—')}</p>
      </div>` : ''}
      <div class="detail-section">
        <h3>Tokoh, Dewan &amp; Relasi Aktor (${actorEdges.length})</h3>
        <ul class="detail-list">${listHtml || '<li class="muted-note">Belum ada aktor di saringan ini.</li>'}</ul>
      </div>
      ${evidenceEdges.length ? `<div class="detail-section">
        <h3>Dokumen &amp; Bukti Arsip Terkait (${evidenceEdges.length})</h3>
        <ul class="detail-list">${evListHtml}</ul>
      </div>` : ''}
      ${(() => {
        const regenCouncils = {
          'PL-PADANG': 'Padang: Panglima Radja → Hoofd Regent & 12 Penghulu (suku Balaimansiang ≠ Pagaruyung, NA 8505).',
          'PL-SALIDO': 'Salido: Panglima Siri Nara + 8 Penghulu (4 Salido + 4 ampek suku), gaji kawal 4 rd/bln, & pengasingan Sungai Pagu.',
          'PL-PAINAN': 'Painan (de Pijnang): Sultan Samporna → Hooft Regent Soutan Tjaja Lading (1712) & pembuangan Radja Carbouw (1743).',
          'PL-INDRAPURA': 'Indrapura: Kesultanan/Keizerrijk + 20 Mantri, perwalian regent, sumpah Al-Qur’an 1731, & kontrak 1755–1756.',
          'PL-PARIAMAN': 'Pariaman: 12 Regenten + 2 Hoofd-Ponglous; pemakzulan & pardon Radja Ibrahim van Batoe (1712), kriteria de naaste, & poros Agam.',
          'PL-TIKU': 'Tiku: Panglima Radja Ebrahim sebagai eerste regent representerende d’E. Comp. (NA 8491_0019) + dewan 6 penghulu.',
          'PL-BAROS': 'Barus: Dualisme Radja Hulu–Hilir → Radja Baros (daur-ulang putra Radja Lelewangsa, NA 8503_0062) & dilema bequaamste 1731.',
          'PL-AGAM': 'Luhak Agam: Mitra sekaligus tekanan pedalaman paling intens bagi Pariaman, Ulakan, & Tiku (tol 1688, VII Koto, 1740-an).',
          'PL-LIMA_PULUH_KOTA': 'Lima Puluh Kota (Luhak nan Bungsu): Hanya sekali disebut di GM V:227 (1688); rantau adat & emasnya mengalir ke timur lewat Kampar–Patapahan–Siak.',
          'PL-SIAK_KUANTAN': 'Patapahan – Kampar – Siak: Dato Bendahara Patapahan (NA 8589_0076), misi Casper Temmer 1685, & desakan VOC Padang menutup jalur emas timur.',
          'PL-MALAKA': 'Malaka: Gerbang niaga timur bagi kain–timah–emas Patapahan & Siak (inv. 8589, 8064, 8591, 8628).',
        };
        const targetPid = regenCouncils[n.key] ? n.key : (n.place_ids || []).find((p) => regenCouncils[p]);
        if (!targetPid) return '';
        return `<div class="detail-section" style="background:#f6f1e4;border-left:4px solid #8f2326;padding:8px 10px;border-radius:4px">
          <h3 style="margin-top:0;color:#8f2326">Panel Panglima → Regen &amp; Rantau Timur (1663–1775)</h3>
          <p style="margin:4px 0 8px;font-size:0.82rem">${esc(regenCouncils[targetPid])}</p>
          <div style="display:flex;flex-wrap:wrap;gap:6px">
            <button type="button" id="btn-filter-regen-domain" class="btn-mini">Saring Subgraf Panglima → Regen</button>
            <a class="btn-link" href="./regen/">Buka Folio &amp; Prosopografi (20 Berkas) →</a>
          </div>
        </div>`;
      })()}
      <div class="detail-section">
        <h3>Tautan Lintas Aplikasi</h3>
        <a class="btn-link" href="./regen/">Panglima → Regen ↗</a>
        <a class="btn-link" href="../ranji-3d/">Buka di Ranji 3D ↗</a>
        <a class="btn-link" href="../enclosure/">Buka Enclosure Salido ↗</a>
      </div>`;

    if (document.getElementById('btn-filter-regen-domain')) {
      document.getElementById('btn-filter-regen-domain').addEventListener('click', () => {
        state.domain = 'PANGLIMA_REGEN';
        const sel = document.getElementById('select-domain');
        if (sel) sel.value = 'PANGLIMA_REGEN';
        syncUrl();
        renderAll();
      });
    }

    if (document.getElementById('btn-focus-this-place')) {
      document.getElementById('btn-focus-this-place').addEventListener('click', () => {
        state.selectedMapPair = null;
        state.place = n.key;
        state.selectedKey = n.key;
        state.selectedEdgeId = '';
        syncUrl();
        renderAll();
      });
    }
    pane.querySelectorAll('[data-node-pick]').forEach((li) => {
      li.addEventListener('click', () => {
        state.selectedKey = li.dataset.nodePick;
        state.selectedEdgeId = '';
        renderDetail(sub);
        if (state.applyHighlight) state.applyHighlight();
      });
    });
    pane.querySelectorAll('[data-edge-click]').forEach((li) => {
      li.addEventListener('click', () => {
        state.selectedEdgeId = li.dataset.edgeClick;
        state.selectedKey = '';
        renderDetail(sub);
        if (state.applyHighlight) state.applyHighlight();
      });
    });
  };

  const downloadBlob = (content, filename, mime) => {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  const renderDhLabView = (stage) => {
    const models = state.dhModels?.models || [];
    const spacyAudit = state.dhModels?.spacy_validation_audit || null;
    if (!models.length) {
      stage.innerHTML = `<div class="data-card"><h3>Lab DH (Model Matematis 1–8 &amp; Audit spaCy)</h3><p class="muted-note">Ringkasan model DH belum dimuat. Jalankan <code>tools/dh_models/run_all_dh_models.py</code> terlebih dahulu.</p></div>`;
      return;
    }
    const active = models.find((m) => m.id === state.activeDhModel) || models[0];
    const renderModelBody = (m) => {
      const kpisHtml = (m.kpis || []).map((k) =>
        `<div class="dhlab-kpi"><span>${esc(k.label)}</span><strong>${esc(k.value)}</strong></div>`
      ).join('');
      const frameCls = (m.id === 'm3' || m.id === 'm4') ? 'visual-sankey-frame xtall' : 'visual-sankey-frame tall';
      const spot = m.dyad_spotlight;
      const spotMeta = (spot && typeof spot.direct_edges_count === 'number')
        ? `<p class="muted-note" style="margin:4px 0 6px">Jejak Graf v2: <strong>${esc(spot.direct_edges_count)} sisi langsung</strong> &amp; <strong>${esc(spot.shared_nodes_count)} simpul bersama</strong> (${esc((spot.shared_node_labels || []).slice(0, 5).join(' · '))}).</p>`
        : '';
      const spotPts = (spot && Array.isArray(spot.points)) ? spot.points : [];
      const spotHtml = spot ? `
        <details class="dhlab-disclosure">
          <summary>Klik selengkapnya: ${esc(spot.title)} (${spotPts.length} butir bukti)</summary>
          <div class="dhlab-spotlight-box">
            ${spotMeta}
            <ul class="bridge-seq-list">${spotPts.map((pt) => `<li>${esc(pt)}</li>`).join('')}</ul>
          </div>
        </details>` : '';
      return `
        <div class="visual-stage-box is-entering">
          <div class="dhlab-kpi-row">${kpisHtml}</div>
          <iframe class="${frameCls}" src="${esc(m.interactive_html)}?v=20261231c" title="${esc(m.title)}" loading="lazy" sandbox="allow-scripts allow-same-origin"></iframe>
          ${spotHtml}
          <details class="dhlab-disclosure dhlab-caution-disclosure">
            <summary>Pagar Historiografis &amp; Tautan Unduhan (${esc(m.id.toUpperCase())})</summary>
            <div class="dhlab-caution-box">${esc(m.caution || '')}</div>
            <div class="visual-caption-bar">
              <span class="muted-note">Seluruh metrik bersumber langsung dari korpus lokal tanpa pemaksaan hukum universal.</span>
              <div class="visual-caption-actions">
                <a class="btn-mini" href="${esc(m.interactive_html)}?v=20261231c" target="_blank" rel="noopener">Buka Interaktif Penuh ↗</a>
                <a class="btn-mini" href="${esc(m.svg_path)}?v=20261231c" target="_blank" rel="noopener">Unduh Cetak SVG ↗</a>
              </div>
            </div>
          </details>
        </div>`;
    };

    const renderSpacyAuditCard = (au) => {
      if (!au) return '';
      const p100 = au.precision_at_100 || {};
      const byMod = p100.by_modality || {};
      const t50 = byMod.triplets_50 || {};
      const c50 = byMod.commodities_50 || {};
      const errTax = Object.entries(p100.error_taxonomy || {}).slice(0, 12);
      const strictPct = typeof p100.strict_tp_rate === 'number' ? `${Math.round(p100.strict_tp_rate * 100)}%` : '—';
      const lenPct = typeof p100.lenient_tp_rate === 'number' ? `${Math.round(p100.lenient_tp_rate * 100)}%` : '—';
      const southHits = au.southern_corridor_hits_by_place || {};
      return `
        <div class="data-card spacy-audit-card" style="margin-top:14px">
          <div class="spacy-audit-head">
            <div>
              <h4 style="margin:0">Audit Validasi spaCy &amp; Koridor Selatan</h4>
              <p class="muted-note" style="margin:2px 0 0">Status epistemik terukur untuk ekstraksi HTR berskala korpus sebelum dipakai ke inferensi historis.</p>
            </div>
            <span class="badge">${esc(au.epistemic_status || '')}</span>
          </div>
          <div class="dhlab-kpi-row" style="margin-top:10px">
            <div class="dhlab-kpi"><span>Precision@100 (Ketat / Longgar)</span><strong>${esc(strictPct)} / ${esc(lenPct)}</strong></div>
            <div class="dhlab-kpi"><span>Toponim &amp; Aktor Terkurasi</span><strong>${esc(au.toponyms_reviewed)} toponim · ${esc(au.actors_reviewed)} aktor</strong></div>
            <div class="dhlab-kpi"><span>Registri &amp; IIIF Gelombang 4</span><strong>${esc(au.registry_places_count)} wilayah · ${esc(au.wave4_htr_checked)}/16 HTR</strong></div>
            <div class="dhlab-kpi"><span>Koridor Selatan (HTR Sweep)</span><strong>${esc(au.southern_corridor_matched_folios)} folio · Amping Parak ${esc(southHits.AMPING_PARAK || 0)} · Bantal ${esc(southHits.BANTAL_FRONTIER || 0)}</strong></div>
          </div>
          <details class="dhlab-disclosure" style="margin-top:10px">
            <summary>Klik selengkapnya: Rincian CI Wilson 95% per Modalitas &amp; Taksonomi Galat (${errTax.length} kategori utama)</summary>
            <div class="spacy-audit-detail">
              <div class="table-wrap">
                <table class="mini-audit-table">
                  <thead><tr><th>Modalitas (n=50)</th><th>TP Ketat</th><th>Partial OCR</th><th>False Positive</th><th>Laju Ketat (Wilson 95% CI)</th><th>Laju Longgar (Wilson 95% CI)</th></tr></thead>
                  <tbody>
                    <tr><td>Triplet Relasi</td><td>${esc(t50.true_positive)}</td><td>${esc(t50.partial_ocr_valid)}</td><td>${esc(t50.false_positive)}</td><td>${esc(t50.strict_tp_rate)} ${esc(JSON.stringify(t50.strict_wilson_95ci || []))}</td><td>${esc(t50.lenient_tp_rate)} ${esc(JSON.stringify(t50.lenient_wilson_95ci || []))}</td></tr>
                    <tr><td>Kuantitas Komoditas</td><td>${esc(c50.true_positive)}</td><td>${esc(c50.partial_ocr_valid)}</td><td>${esc(c50.false_positive)}</td><td>${esc(c50.strict_tp_rate)} ${esc(JSON.stringify(c50.strict_wilson_95ci || []))}</td><td>${esc(c50.lenient_tp_rate)} ${esc(JSON.stringify(c50.lenient_wilson_95ci || []))}</td></tr>
                  </tbody>
                </table>
              </div>
              <div class="err-chip-grid">${errTax.map(([k, v]) => `<span class="err-chip"><code>${esc(k)}</code> · ${esc(v)}</span>`).join('')}</div>
            </div>
          </details>
        </div>`;
    };

    stage.innerHTML = `
      <div class="paradox-banner paradox-compact" role="note">
        <span><strong>Lab Pemodelan DH (Model 1–8):</strong> Hitungan empiris korpus (1600–1799) sebagai alat audit negatif dan kompas <em>close reading</em>.</span>
        <details class="guardrail-more">
          <summary>Catatan Metodologi</summary>
          <p>Setiap model dipisahkan oleh pagar epistemik (<code>KORPUS_CETAK</code> vs <code>HTR_CHECKED</code> vs <code>SPACY_VALIDATED_SAMPLE_CHECKED</code>) agar tidak diperlakukan sebagai hukum deterministik atas sejarah.</p>
        </details>
      </div>
      <div class="data-card">
        <div class="visual-tab-bar" role="tablist" aria-label="Pilih Model Digital Humanities">
          ${models.map((m) => `<button type="button" class="visual-tab-btn" role="tab" aria-selected="${m.id === active.id ? 'true' : 'false'}" data-dh-model="${esc(m.id)}">${esc(m.title)}</button>`).join('')}
        </div>
        <div id="dhlab-stage">${renderModelBody(active)}</div>
      </div>
      ${renderSpacyAuditCard(spacyAudit)}`;

    stage.querySelectorAll('[data-dh-model]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.activeDhModel = btn.dataset.dhModel;
        syncUrl();
        stage.querySelectorAll('[data-dh-model]').forEach((b) => {
          b.setAttribute('aria-selected', b.dataset.dhModel === state.activeDhModel ? 'true' : 'false');
        });
        const nextM = models.find((m) => m.id === state.activeDhModel) || models[0];
        const box = document.getElementById('dhlab-stage');
        if (box) box.innerHTML = renderModelBody(nextM);
      });
    });
  };

  const renderColonialMalfeasanceView = (stage) => {
    const RUMPUN_MAP = {
      MORSHANDEL_DAN_KORUPSI_KAS: 'Dagang Pribadi & Morshandel',
      PRIVATE_TRADE_MORSHANDEL: 'Dagang Pribadi & Morshandel',
      MANIPULASI_TAKARAN_DAN_KADAR: 'Takaran, Kadar, & Selisih Harga',
      WEIGHT_ASSAY_PRICE_FRAUD: 'Takaran, Kadar, & Selisih Harga',
      PEMERASAN_DAN_EKSPLOITASI: 'Utang Paksa, Bunga, & Ekstraksi Kerja',
      COERCIVE_DEBT_SLAVERY_AND_EXTORTION: 'Utang Paksa, Bunga, & Ekstraksi Kerja',
      BRIBERY_OFFICE_ABUSE: 'Wewenang Jabatan, Suap, & Yurisdiksi',
      PELAMPAUAN_WEWENANG_HUKUM_POLITIK: 'Wewenang Jabatan, Suap, & Yurisdiksi',
      KOLUSI_DAN_SELEKSI_BUDAK: 'Jaringan Budak & Perantara Lintas-Bendera',
      FOREIGN_INTERMEDIARY_COLLUSION: 'Jaringan Budak & Perantara Lintas-Bendera',
    };
    const allCases = (state.data.colonial_malfeasance_cases || []).map((c) => ({
      ...c,
      rumpun: RUMPUN_MAP[c.category] || 'Wewenang Jabatan, Suap, & Yurisdiksi',
    }));
    const blocLabels = { VOC: 'VOC', EIC: 'EIC / Inggris', FOREIGN_INTERMEDIARY: 'Perantara & Asing' };
    const blocCls = { VOC: 'bloc-badge-voc', EIC: 'bloc-badge-eic', FOREIGN_INTERMEDIARY: 'bloc-badge-foreign' };

    const cntVoc = allCases.filter((c) => c.actor_bloc === 'VOC').length;
    const cntEic = allCases.filter((c) => c.actor_bloc === 'EIC').length;
    const cntFor = allCases.filter((c) => c.actor_bloc === 'FOREIGN_INTERMEDIARY').length;
    const cntHtr = allCases.filter((c) => c.epistemic_tier === 'HTR_UNCHECKED').length;

    const vizTabs = [
      {
        id: 'timeline',
        label: '1. Peta Cerita Kronologis Beranotasi (1635–1793)',
        src: './assets/dh_models/m7_colonial_annotated_timeline.html?v=20261225z',
        frameCls: 'visual-sankey-frame tall',
        note: 'Menampilkan seluruh 43 perkara pada 3 lajur blok (VOC, EIC, Perantara Asing) lengkap dengan 10 catatan editorial di kanvas. Arahkan kursor ke titik mana pun untuk membaca pelaku, modus, dan kutipan sumbernya.',
      },
      {
        id: 'sankey',
        label: '2. Alur Praktik → Respons Kelembagaan (Sankey)',
        src: './assets/dh_models/m7_colonial_foreign_sankey.html?v=20261225z',
        frameCls: 'visual-sankey-frame',
        note: 'Menghubungkan Blok Aktor → 5 Rumpun Praktik → 4 Tipe Respons Kelembagaan (7 perkara berujung proses hukum/pemecatan/denda, 13 teguran/audit, 3 reformasi aturan, 20 tercatat/HTR).',
      },
      {
        id: 'matrix',
        label: '3. Matriks Pelabuhan × Rumpun Praktik',
        src: './assets/dh_models/m7_colonial_port_matrix.html?v=20261225z',
        frameCls: 'visual-sankey-frame',
        note: 'Menunjukkan konsentrasi perkara per pelabuhan utama (Padang, Salido, Pulau Cingkuak, Silebar, Barus, Nias, Indrapura, Banda Sapuluah, Air Haji, Natal).',
      },
    ];
    const activeViz = vizTabs.find((v) => v.id === state.colonialVizTab) || vizTabs[0];

    const tableRowsHtml = allCases.map((c) => {
      const bLbl = blocLabels[c.actor_bloc] || c.actor_bloc;
      const bClass = blocCls[c.actor_bloc] || 'bloc-badge-voc';
      const placeBtns = (c.place_ids || []).map((pid, idx) => {
        const pLbl = (c.place_labels && c.place_labels[idx]) || pid;
        return `<button type="button" class="btn-mini" data-jump-place="${esc(pid)}" data-jump-node="${esc(c.node_key)}">${esc(pLbl)} ↗</button>`;
      }).join(' ');
      return `
        <tr>
          <td><strong>${esc(c.year)}</strong><br><span class="muted-note" style="font-size:0.72rem">${esc(c.date_label)}</span></td>
          <td><span class="bloc-badge ${bClass}">${esc(bLbl)}</span><br><span class="badge" style="margin-top:3px">${esc(c.case_id)}</span></td>
          <td><strong>${esc(c.actors)}</strong></td>
          <td>${esc(c.rumpun)}</td>
          <td>${placeBtns}</td>
          <td><span class="badge">${esc(c.epistemic_tier)}</span></td>
          <td>
            <div>${esc(c.modus_operandi)}</div>
            <div class="muted-note" style="margin-top:3px"><strong>Respons:</strong> ${esc(c.institutional_response)}</div>
            <div class="muted-note" style="margin-top:2px"><strong>Sumber:</strong> ${esc(c.source_citation)}</div>
            ${c.verbatim_excerpt ? `<details class="colonial-quote-details"><summary>Lihat kutipan sumber</summary><div class="colonial-quote-box">“${esc(c.verbatim_excerpt)}”</div></details>` : ''}
          </td>
        </tr>`;
    }).join('');

    stage.innerHTML = `
      <div class="paradox-banner" role="note">
        <strong>Aktor Kolonial &amp; Asing (VOC · EIC · Perantara): Praktik Ekonomi-Politik, Dagang Pribadi, &amp; Tata Kelola (1635–1793)</strong> —
        Menyeimbangkan pembacaan sejarah Pantai Barat dengan memetakan seluruh 43 perkara terstruktur secara utuh dalam grafik beranotasi Python (tanpa kotak pencarian atau penyaringan yang menyembunyikan data).
      </div>
      <div class="dhlab-kpi-row">
        <div class="dhlab-kpi"><span>Total Perkara Utuh</span><strong>${allCases.length} perkara (1635–1793)</strong></div>
        <div class="dhlab-kpi"><span>Blok VOC (Salido &amp; Westkust)</span><strong>${cntVoc} perkara</strong></div>
        <div class="dhlab-kpi"><span>Blok EIC / Inggris (BL IOR)</span><strong>${cntEic} perkara</strong></div>
        <div class="dhlab-kpi"><span>Perantara Asing / HTR Unchecked</span><strong>${cntFor} asing · ${cntHtr} HTR</strong></div>
      </div>
      <div class="data-card" style="margin-bottom:12px">
        <div class="visual-tab-bar" role="tablist" aria-label="Pilih Grafik Beranotasi Python">
          ${vizTabs.map((v) => `<button type="button" class="visual-tab-btn" aria-selected="${v.id === activeViz.id ? 'true' : 'false'}" data-col-viz="${v.id}">${v.label}</button>`).join('')}
        </div>
        <iframe class="${activeViz.frameCls}" src="${esc(activeViz.src)}" title="${esc(activeViz.label)}" loading="lazy" sandbox="allow-scripts allow-same-origin"></iframe>
        <p class="muted-note" style="margin:8px 0 6px;font-size:0.8rem">${esc(activeViz.note)}</p>
        <div class="visual-caption-bar">
          <span class="muted-note">Dibangun dengan Python (<code>pandas</code> + <code>plotly</code> + <code>matplotlib</code> 300 DPI) dari korpus terstruktur lokal.</span>
          <div class="visual-caption-actions">
            <a class="btn-mini" href="${esc(activeViz.src)}" target="_blank" rel="noopener">Buka Grafik Penuh ↗</a>
            <a class="btn-mini" href="./assets/dh_models/m7_colonial_foreign.svg?v=20261225z" target="_blank" rel="noopener">Unduh Cetak SVG 300 DPI ↗</a>
          </div>
        </div>
      </div>
      <details class="data-card">
        <summary style="cursor:pointer;font-weight:700;font-size:0.9rem;color:#17232c">Lampiran Daftar Utuh ${allCases.length} Sumber Primer Aktor Kolonial &amp; Asing (1635–1793) — Klik untuk Membuka Tabel</summary>
        <div class="colonial-table-wrap" style="margin-top:10px">
          <table class="colonial-data-table">
            <thead><tr><th>Tahun</th><th>Kode &amp; Blok</th><th>Pelaku</th><th>Rumpun Praktik</th><th>Lokus</th><th>Status Bukti</th><th>Praktik, Respons, &amp; Sumber</th></tr></thead>
            <tbody>${tableRowsHtml}</tbody>
          </table>
        </div>
      </details>`;

    stage.querySelectorAll('[data-col-viz]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.colonialVizTab = btn.dataset.colViz;
        renderColonialMalfeasanceView(stage);
      });
    });
    stage.querySelectorAll('[data-jump-place]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.place = btn.dataset.jumpPlace;
        state.selectedKey = btn.dataset.jumpNode || btn.dataset.jumpPlace;
        state.showEvidenceNodes = true;
        const evCb = document.getElementById('toggle-evidence-nodes');
        if (evCb) evCb.checked = true;
        state.view = 'network';
        syncUrl();
        renderAll();
      });
    });
  };

  const triggerStageTransition = () => {
    const stage = document.getElementById('view-stage');
    if (!stage) return;
    stage.classList.remove('is-entering');
    void stage.offsetWidth;
    stage.classList.add('is-entering');
  };

  const runWithViewTransition = (fn, nextView = state.view) => {
    const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!reduced && nextView !== 'map' && typeof document.startViewTransition === 'function') {
      document.startViewTransition(() => {
        fn();
      });
      return;
    }
    fn();
    triggerStageTransition();
  };

  const renderAll = () => {
    if (state.view === 'narrative') {
      state.view = 'network';
      openNarrativeModal();
    }
    const sub = getFilteredSubgraph();
    renderKpis(sub);
    renderControls();
    renderPlaceList(sub);
    renderHeaderAndCompareBanner(sub);

    const stage = document.getElementById('view-stage');
    if (state.view !== 'network' && state.simulation) {
      state.simulation.stop();
      state.simulation = null;
    }
    if (state.view !== 'map') destroyLeafletMap();
    if (state.view === 'network') renderNetworkView(stage, sub);
    else if (state.view === 'flow') renderFlowView(stage, sub);
    else if (state.view === 'time') renderTimeView(stage, sub);
    else if (state.view === 'matrix') renderMatrixView(stage, sub);
    else if (state.view === 'map') {
      renderMapView(stage, sub);
      if (state.leafletMap) {
        requestAnimationFrame(() => state.leafletMap?.invalidateSize());
      }
    }
    else if (state.view === 'dhlab') renderDhLabView(stage);
    else if (state.view === 'colonial') renderColonialMalfeasanceView(stage);
    else if (state.view === 'adjudication') renderAdjudicationView(stage);

    renderDetail(sub);
  };

  const bindStaticEvents = () => {
    if (document.getElementById('toggle-evidence-nodes')) {
      document.getElementById('toggle-evidence-nodes').addEventListener('change', (ev) => {
        state.showEvidenceNodes = Boolean(ev.target.checked);
        renderAll();
      });
    }
    document.getElementById('select-domain').addEventListener('change', (ev) => {
      state.domain = ev.target.value;
      state.showAll = false;
      syncUrl();
      renderAll();
    });
    document.getElementById('place-search').addEventListener('input', (ev) => {
      state.search = ev.target.value;
      renderPlaceList();
    });
    document.getElementById('actor-search').addEventListener('input', (ev) => {
      state.actorQuery = ev.target.value;
      syncUrl();
      renderAll();
    });
    const dhSel = document.getElementById('select-dh-lens');
    if (dhSel) {
      dhSel.addEventListener('change', (ev) => {
        state.dhLens = ev.target.value;
        syncUrl();
        renderAll();
      });
    }
    document.getElementById('year-min').addEventListener('change', (ev) => {
      state.activeBifurcationId = '';
      state.yearMin = Math.max(1600, Number(ev.target.value) || 1600);
      syncUrl();
      renderAll();
    });
    document.getElementById('year-max').addEventListener('change', (ev) => {
      state.activeBifurcationId = '';
      state.yearMax = Math.min(1785, Number(ev.target.value) || 1785);
      syncUrl();
      renderAll();
    });
    document.getElementById('compare-place').addEventListener('change', (ev) => {
      state.comparePlace = ev.target.value;
      syncUrl();
      renderAll();
    });
    document.getElementById('btn-all-places').addEventListener('click', () => {
      state.place = '';
      state.comparePlace = '';
      state.selectedKey = '';
      state.selectedEdgeId = '';
      state.selectedMapPair = null;
      syncUrl();
      renderAll();
    });
    document.getElementById('btn-reset-all').addEventListener('click', () => {
      state.domain = 'ALL';
      state.place = '';
      state.comparePlace = '';
      state.view = 'network';
      state.search = '';
      state.actorQuery = '';
      state.dhLens = 'ALL';
      state.yearMin = 1600;
      state.yearMax = 1799;
      state.selectedKey = '';
      state.selectedEdgeId = '';
      state.selectedMapPair = null;
      state.showAll = false;
      state.showEvidenceNodes = false;
      state.activeBifurcationId = '';
      state.data.metadata.epistemic_tiers.forEach((t) => state.activeTiers.add(t.id));
      document.getElementById('place-search').value = '';
      document.getElementById('actor-search').value = '';
      const dhEl = document.getElementById('select-dh-lens');
      if (dhEl) dhEl.value = 'ALL';
      document.getElementById('year-min').value = '1600';
      document.getElementById('year-max').value = '1799';
      const evCb = document.getElementById('toggle-evidence-nodes');
      if (evCb) evCb.checked = false;
      syncUrl();
      renderAll();
    });
    document.getElementById('btn-reset-zoom').addEventListener('click', () => {
      if (state.view === 'map' && state.leafletMap) {
        applyMapPreset(state.mapPreset);
      } else if (state.fitGraphToViewport) {
        state.fitGraphToViewport(true);
      } else if (state.svgEl && state.zoomBehavior) {
        d3.select(state.svgEl).transition().duration(250).call(state.zoomBehavior.transform, d3.zoomIdentity);
      }
    });
    document.getElementById('btn-export-json').addEventListener('click', () => {
      const sub = getFilteredSubgraph();
      const payload = { domain: state.domain, place: state.place, compare: state.comparePlace, years: [state.yearMin, state.yearMax], nodes: sub.visibleNodes, edges: sub.activeEdges };
      downloadBlob(JSON.stringify(payload, null, 2), 'graf_v2_subgraf.json', 'application/json;charset=utf-8');
    });
    document.getElementById('btn-export-csv').addEventListener('click', () => {
      const sub = getFilteredSubgraph();
      const head = ['edge_id', 'source', 'target', 'edge_kind', 'domain', 'epistemic_tier', 'relation_status', 'year_start', 'year_end', 'source_locator'];
      const escCsv = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
      const lines = [head.join(',')].concat(sub.activeEdges.map((e) => head.map((k) => escCsv(e[k])).join(',')));
      downloadBlob(lines.join('\n'), 'graf_v2_sisi.csv', 'text/csv;charset=utf-8');
    });
    document.querySelectorAll('#view-tabs [data-view]').forEach((tab) => {
      tab.addEventListener('click', () => {
        const nextView = tab.dataset.view;
        runWithViewTransition(() => {
          state.view = nextView;
          state.selectedMapPair = null;
          syncUrl();
          renderAll();
        }, nextView);
      });
    });
    document.querySelectorAll('[data-hero-view]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const nextView = btn.dataset.heroView;
        runWithViewTransition(() => {
          state.view = nextView;
          state.selectedMapPair = null;
          syncUrl();
          renderAll();
        }, nextView);
        const tabsEl = document.getElementById('view-tabs');
        if (tabsEl) tabsEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      });
    });
    const heroEssayBtn = document.getElementById('btn-hero-essay');
    if (heroEssayBtn) heroEssayBtn.addEventListener('click', openNarrativeModal);
    const openNarrBtn = document.getElementById('btn-open-narrative');
    if (openNarrBtn) openNarrBtn.addEventListener('click', openNarrativeModal);
    const closeNarrBtn = document.getElementById('btn-close-narrative');
    if (closeNarrBtn) closeNarrBtn.addEventListener('click', closeNarrativeModal);
    const narrModal = document.getElementById('narrative-modal');
    if (narrModal) {
      narrModal.addEventListener('click', (ev) => {
        if (ev.target === narrModal) closeNarrativeModal();
      });
    }
    document.addEventListener('keydown', (ev) => {
      if (ev.key === 'Escape') closeNarrativeModal();
    });
  };

  Promise.all([
    fetch(DATA_URL, { cache: 'no-store', credentials: 'same-origin' }).then((r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    }),
    fetch('./api/config', { credentials: 'same-origin' })
      .then((r) => (r.ok ? r.json() : fetch('../enclosure/api/config', { credentials: 'same-origin' }).then((x) => (x.ok ? x.json() : {}))))
      .catch(() => ({})),
    fetch('./data/paksi_pesisir_selatan_v1.geojson', { credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).catch(() => null),
    fetch('./data/banda_sapuluah_v1.geojson', { credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).catch(() => null),
    fetch('./data/dh_models_summary.json?v=20261231c', { cache: 'no-store', credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).catch(() => null),
  ])
    .then(([data, cfg, paksiGeo, bandaGeo, dhModels]) => {
      state.data = data;
      state.cartoKey = (cfg && cfg.carto_basemap_key) || '';
      state.paksiGeo = paksiGeo;
      state.bandaGeo = bandaGeo;
      state.dhModels = dhModels;
      data.metadata.epistemic_tiers.forEach((t) => state.activeTiers.add(t.id));
      configureNav();
      readUrlParams();
      bindStaticEvents();
      renderAll();
    })
    .catch((err) => {
      document.getElementById('view-stage').innerHTML = `<div class="clutter-gate"><p>Gagal memuat data graf v2: ${esc(err.message)}</p></div>`;
    });
})();
