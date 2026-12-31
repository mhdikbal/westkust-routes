(() => {
  let DATA = null;
  let IISH_COMP = null;
  let MODEL5B = null;
  let GLOSSARY = { dutch_wnt_entries: [], non_wnt_german_and_technical_terms: [] };
  let CARTO_KEY = "";
  let lastCitation = "";
  let map = null;
  let tileLayer = null;
  let routesLayer = null;
  let portsLayer = null;
  let bandaSapuluahLayer = null;
  let bandaSapuluahGeo = null;
  let paksiSelatanLayer = null;
  let paksiSelatanGeo = null;
  let routeGeomMod = null;

  const state = {
    activeTab: "peta",
    heroCollapsed: false,
    mapCategory: "ALL",
    mapView: "ocean",
    showBandaSapuluah: true,
    showPaksiSelatan: true,
    manifestCategory: "ALL",
    manifestSort: "YEAR_ASC",
    manifestSearch: "",
    crossScope: "ALL",
    verdict: "ALL",
    selectedCrossId: null,
    selectedId: null,
    layer: "ALL",
    origin: "ALL",
    corpusSearch: "",
    lapis4Layer: "ALL",
    lapis4Pathway: "ALL",
    lapis4Search: "",
    rvjCategory: "ALL",
    rvjGroup: "ALL",
    rvjSearch: "",
    subalternFilter: "ALL",
    misconductCategory: "ALL",
    misconductLayer: "ALL",
    misconductSearch: "",
    payrollPeriod: "ALL",
    payrollLayer: "ALL",
    payrollSearch: "",
    htrStatus: "ALL",
    htrOpsi: "ALL",
    htrPhase: "ALL",
    htrSearch: "",
    htrInventoryFilter: "",
    econScope: "ALL",
    matriksSubView: "na",
    matriksLocalStatus: "ALL",
    matriksPriority: "ALL",
    matriksActivity: "ALL",
    matriksSearch: "",
    glossaryKind: "ALL",
    glossarySearch: "",
    showHtr: true,
    showVoc7964: true,
    m5bTornadoMode: "ALL",
    sourceOpen: false,
    theme: "light"
  };

  const $ = (id) => document.getElementById(id);

  const esc = (s) =>
    String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");

  function highlight(text, q) {
    const safe = esc(text);
    const term = (q || "").trim();
    if (term.length < 2) return safe;
    const escaped = term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return safe.replace(new RegExp(`(${escaped})`, "ig"), "<mark>$1</mark>");
  }

  function layerAllowed(layer) {
    if (!state.showHtr && layer === "HTR_UNCHECKED") return false;
    if (!state.showVoc7964 && layer === "VOC_7964_DOCX") return false;
    return true;
  }

  // Exact coordinates aligned with production Atlas (/var/www/salido/dist/js/atlas.js FORT_COORDS)
  // plus wider Indian Ocean slave/cargo transit ports.
  const PORTS = {
    KAAP: { latLng: [-25.9, 39.2], label: "Kaap (Afrika Selatan)", sub: "Keberangkatan ekspedisi Madagaskar" },
    MAURITIUS: { latLng: [-20.16, 57.50], label: "Mauritius", sub: "Transit pasokan & budak (Hazenbergh 1677)" },
    MADAGASKAR: { latLng: [-15.72, 46.32], label: "Teluk Magalage (Madagaskar)", sub: "d'Elisabet 1679 · Sillida 1682 · Djambi 1687" },
    MALABAR_CEYLON: { latLng: [7.50, 79.20], label: "Malabar & Ceylon", sub: "Budak Madura/Malabar (Yselsteyn, Ceylon 1678)" },
    ARAKAN: { latLng: [20.59, 93.19], label: "Arakan (Mrauk-U)", sub: "Pemasok beras & budak ke Batavia (1661, 1663)" },
    BARUS: { latLng: [2.0144566, 98.3993198], label: "Barus", sub: "Jalur kamper & kemenyan Westkust" },
    NIAS: { latLng: [1.10, 97.60], label: "Pulau Nias", sub: "7 kontrak CD 1693 · de Wind 1701 · Residen 1760" },
    AIR_BANGIS: { latLng: [0.1974875, 99.3755554], label: "Air Bangis", sub: "Kontrak CD IV DXLV (1693, fn. 63 Hägerdal)" },
    PADANG: { latLng: [-0.9655545, 100.3538894], label: "Padang", sub: "Hooftcomptoir VOC Westkust" },
    SALIDO: { latLng: [-1.3528370, 100.5599951], label: "Salido & Pulau Cingkuak", sub: "Enklave Tambang Emas VOC & pos Cingkuak", enclave: true },
    INDRAPURA: { latLng: [-2.07, 100.90], label: "Indrapura", sub: "Koridor lada selatan Westkust" },
    JAMBI: { latLng: [-1.0984482, 104.1757178], label: "Jambi", sub: "Casteel van Medenblick (1666)" },
    BATAVIA: { latLng: [-6.1165019, 106.8165121], label: "Batavia (Kasteel & de Bayert)", sub: "Pusat Dagh-Register & faktur cargasoen", hub: true },
    BANDA: { latLng: [-4.52, 129.89], label: "Banda (Neira)", sub: "Wapen van Delft 1636 · Malabar 1661" }
  };

  function resolveWaypoints(m) {
    if (m.manifest_id === "SM-DR1679-ELISABET") return [PORTS.MADAGASKAR.latLng, PORTS.SALIDO.latLng, PORTS.BATAVIA.latLng];
    if (m.manifest_id === "SM-HTR8488-SILLIDA-1682") return [PORTS.KAAP.latLng, PORTS.MADAGASKAR.latLng, PORTS.PADANG.latLng, PORTS.SALIDO.latLng];
    if (m.manifest_id === "SM-DR1671-SANTLOPER") return [PORTS.KAAP.latLng, PORTS.MADAGASKAR.latLng, PORTS.SALIDO.latLng, PORTS.BATAVIA.latLng];
    if (m.manifest_id === "SM-DR1677-HASENBERGH-OUT") return [PORTS.BATAVIA.latLng, PORTS.MAURITIUS.latLng, PORTS.MADAGASKAR.latLng];
    if (m.manifest_id === "SM-DR1677-HASENBERGH-RET") return [PORTS.MADAGASKAR.latLng, PORTS.MAURITIUS.latLng, PORTS.BATAVIA.latLng];
    if (m.manifest_id === "SM-GM6-DEWIND-1701") return [PORTS.NIAS.latLng, PORTS.PADANG.latLng, PORTS.BATAVIA.latLng];
    if (m.manifest_id === "SM-DR1677-DAMACQ" || m.manifest_id === "SM-DR1678-SPARENDAM" || m.manifest_id === "SM-DR1679-WAPENVANDERGOES" || m.manifest_id === "SM-DR1681-GEELEBEER") {
      return [PORTS.PADANG.latLng, PORTS.SALIDO.latLng, PORTS.BATAVIA.latLng];
    }
    if (m.manifest_id === "SM-DR1663-WAATERHOEN") return [PORTS.KAAP.latLng, PORTS.MADAGASKAR.latLng];
    if (m.manifest_id === "SM-DR1636-WAPENDELFT") return [PORTS.BATAVIA.latLng, PORTS.BANDA.latLng];
    if (m.manifest_id === "SM-DR1661-REMEDIE" || m.manifest_id === "SM-DR1663-ARNEMUYDEN") return [PORTS.ARAKAN.latLng, PORTS.BATAVIA.latLng];
    if (m.manifest_id === "SM-DR1666-MEDENBLICK") return [PORTS.JAMBI.latLng, PORTS.BATAVIA.latLng];
    if (m.manifest_id === "SM-DR1678-YSELSTEYN" || m.manifest_id === "SM-DR1678-CEYLON") return [PORTS.MALABAR_CEYLON.latLng, PORTS.BATAVIA.latLng];
    return [PORTS.SALIDO.latLng, PORTS.BATAVIA.latLng];
  }

  // Explicit cross-test pairs linking HTR NA 1.04.02 extractions with printed/VOC7964 corpus baselines
  const HTR_CROSS_PAIRS = [
    {
      cross_id: "HTR-XT-01",
      title: "Jagtje Sillida 1682: Kedatangan 64 penyintas Madagaskar di Padang & Salido",
      verdict: "DILENGKAPI_DR_GM_PB",
      htr_id: "ES-HTR-8488-0048",
      htr_summary: "Melaporkan 75 anak muda & perempuan Madagaskar diturunkan sakit di Padang (17 wafat), lalu 64 sisanya diantar Sijlvius ke Berghopman Olitz di tambang emas Salido; menyebut pagger Kaijman dan Lompo.",
      baseline_ids: ["ES-DR1681-SILLIDA-SHIP", "ES-VOC7964-MADA64"],
      baseline_summary: "DR 1681 hlm. 425-426 merekam instruksi Heeren XVII agar yacht Sillida mengambil budak di Madagaskar menuju Sumatra Barat; VOC 7964 (9 Feb 1682) merinci tepat 64 orang (30 volle meijden, 10 halfwasse meijden, 10 volle jongens, 8 halfwasse jongens, 6 cleene kinders)."
    },
    {
      cross_id: "HTR-XT-02",
      title: "Pembukuan nilai kargo & mortalitas pelayaran Sillida 1682 (f 10.509 → f 6.189)",
      verdict: "TIDAK_TERCAKUP_HAGERDAL",
      htr_id: "ES-HTR-8488-0403",
      htr_summary: "Mencatat 236 budak Madagaskar dibeli seharga f 10.509:4:5, hanya 139 tiba hidup Feb 1682 senilai f 6.189:15:- (41,1% wafat di laut), dan sekitar separuhnya meninggal lagi hingga Juli; mencatat juga krisis pangan Baros-Nias.",
      baseline_ids: ["ES-DR1679-MADAGASCAR", "ES-VOC7964-MADA64"],
      baseline_summary: "Menunjukkan pola mortalitas pelayaran yang sejajar dengan ekspedisi korpus cetak sebelumnya (d'Elisabet DR 1679: 114 dibeli, 65 tiba hidup di Padang = 43,0% wafat di laut). Wajib cek scan sebelum memakai angka f 10.509 dalam model kuantitatif."
    },
    {
      cross_id: "HTR-XT-03",
      title: "Taksonomi etnis bawah tanah Salido 1685 ('el master'/'massrs' vs Niassers & Caffers)",
      verdict: "PERLU_KEPUTUSAN_PENELITI",
      htr_id: "ES-HTR-8490-0270",
      htr_summary: "Laporan dari dalam tambang Salido membandingkan 'el master'/'massrs' (sangat mudah dilatih bekerja tambang), kekurangan 'bequaame niassers', 'Madagascaaren' bertubuh kekar namun takut terowongan, dan 'Caffers' yang cakap menjadi pandai besi.",
      baseline_ids: ["ES-DR1681-MINETAX"],
      baseline_summary: "DR 1681 hlm. 68-69 (Pit de Jonge & Dr. Grim) menolak Melayu, Malabar ('Mallahaarse'), Makassar/Timur serta menilai Madagaskar mahal/mortalitas tinggi dan Nias berguna namun sukar didapat. Pembacaan kata HTR 'el master'/'massrs' sengaja ditahan sampai verifikasi scan."
    },
    {
      cross_id: "HTR-XT-04",
      title: "Kelahiran di dalam enklave & mortalitas di siekenhuijs Salido (1690/1691)",
      verdict: "TIDAK_TERCAKUP_HAGERDAL",
      htr_id: "ES-HTR-8494-0338",
      htr_summary: "Catatan bulanan tambang Salido (ult. Jul 1690) merekam kelahiran bayi laki-laki dari perempuan Madagaskar ('madagaskerse meyt'), 20-30 orang sakit, dan wafatnya budak Nias di siekenhuijs.",
      baseline_ids: ["ES-GM5-SALIDO-1687"],
      baseline_summary: "Korpus cetak GM V (1687 hlm. 136) mencatat kategori 90 impoten/sakit dan 70 anak di Salido; HTR 8494 memperlihatkan bagaimana kategori anak dan sakit berlangsung di tingkat harian enclave (belum diperiksa scan)."
    },
    {
      cross_id: "HTR-XT-05",
      title: "Kerja upahan Melayu & Nias memperbaiki jalan pagger Salido (Agustus 1732)",
      verdict: "TIDAK_TERCAKUP_HAGERDAL",
      htr_id: "ES-HTR-8520-0142",
      htr_summary: "Mencatat pembagian upah bagi 'maleijts en niasse arbeijders' bersama pekerja kontrak/sewa untuk memperbaiki jalan dari Sillida hingga ke dalam pagger.",
      baseline_ids: ["ES-PB4-NIAS-MENSCHENVLEYS-1732", "ES-PB3-HOOFD-SILIDA-1679"],
      baseline_summary: "Sezaman dengan larangan Plakaatboek IV (10 Mei 1732) atas penyelundupan budak Nias ('menschenvleys') memakai kapal patroli Padang, menunjukkan koeksistensi kerja paksa dan buruh upahan Nias pada dekade 1730-an."
    },
    {
      cross_id: "HTR-XT-06",
      title: "Kedatangan budak Madagaskar 1738 menghentikan pembelian budak Nias (32 rd)",
      verdict: "TIDAK_TERCAKUP_HAGERDAL",
      htr_id: "ES-HTR-8535-0096",
      htr_summary: "Kedatangan 'madagaskorse slaeven' pada Jan 1738 langsung dipakai menghentikan pembelian budak Nias (hanya 3 orang terbawa @ 32 rd) dan memberhentikan buruh upahan bendungan serta parit pagger.",
      baseline_ids: ["ES-GM7-NIAS-EIC-1719", "ES-CD6-NATAL-NIAS-1760"],
      baseline_summary: "Memperlihatkan keterlanjutan sirkuit Madagaskar-Nias melampaui batas korpus cetak HTR/GM hingga abad ke-18 sebelum pos residen Nias di CD VI (1760)."
    },
    {
      cross_id: "HTR-XT-07",
      title: "Opsi B · Faktur Kapal Sillida 1682 (HTR 8488_0403 vs Kaap 8584_0085 × GM IV)",
      verdict: "DILENGKAPI_DR_GM_PB",
      htr_id: "SM-HTR8488-SILLIDA-1682",
      htr_summary: "Faktur pelayaran tunggal di salido_dr_ship_cargoes.csv berstatus HTR_UNCHECKED: 236 dibeli seharga f 10.509:4:5, 139 diserahkan hidup di Padang (f 6.189:15:-).",
      baseline_ids: ["HTR-P1-05", "HTR-P1-06", "ES-VOC7964-MADA64"],
      baseline_summary: "Diperiksa silang dengan GM IV (hlm. 24721-24723: 139 budak tiba 7 Feb 1682), Kaap 8584_0085 (varian 244->144 dipertahankan terpisah), dan pembagian 64 penyintas ke Salido di VOC 7964."
    },
    {
      cross_id: "HTR-XT-08",
      title: "Opsi B · Kolasi Transkribus 8488_p396-397 (Akta Borgtogt Salido & Sultan Indrapura 1682)",
      verdict: "DILENGKAPI_DR_GM_PB",
      htr_id: "HTR-BGT-01",
      htr_summary: "Kolasi penuh transkrip Transkribus docs/NL-HaNA_1.04.02_8488_p396-397_transkribus.md terhadap HTR 8488_0412-0413: borgtogt 26 Jun 1682 oleh Radja van Cambang & empat penghulu Salido serta jaminan Sultan Indrapura 7 Jul 1682.",
      baseline_ids: ["HTR-BGT-02", "ES-CD3-PAUH-1680"],
      baseline_summary: "Merekam pengakuan yurisdiksi politik-dagang di benteng Salido oleh penguasa Indrapura ('sultgan mametchia') dan penghulu setempat berstatus HTR_DIVERIFIKASI_PENELITI."
    },
    {
      cross_id: "HTR-XT-09",
      title: "Jembatan EIC × VOC · BL IOR G/35/198 ff. 87–90 (18 Sep 1686) × NA 8492 f.0070 (Batang Kapas & Silebar)",
      verdict: "DILENGKAPI_DR_GM_PB",
      htr_id: "HTR-EL-11",
      htr_summary: "Surat Benjamin Bloome dari York Fort ke Samuel Potts & Thomas Stubbs (18 Sep 1686, via Oramkey Lillo) mencatat tulisan Melayu bertanda tangan Potts atas nama 'Raja Mannacabo' (klaim Barrose-Sillibar, pos di Bantam Capas), kritik bahwa konsesi kertas tak berdaya tanpa first possession & pasukan, serta efek domino ke Silebar ('Some great men from ye King of Bantam', stigma 'Bravado').",
      baseline_ids: ["HTR-EL-11", "HTR-EL-01", "ES-CD3-SAPOULO-1687"],
      baseline_summary: "Sejajar kronologis-geografis dengan HTR 8492_0070 & GM V hlm. 52 (hadiah 1.000 rd EIC kepada Radjas Duachelas untuk bazaar op Batang Capas, Jul 1686) sebelum Akta Submissie 24 Jun 1687 (HTR-EL-01), serta mengoreksi Veevers (2020: 197) bahwa Batang Kapas di utara Indrapura."
    },
    {
      cross_id: "HTR-XT-10",
      title: "Berkas Rampasan Samuel Potts · NA 8492 ff. 0153–0176 (Jul 1686–Jan 1687) × BL IOR/G/35/2 & Saksi 8491–8494",
      verdict: "DILENGKAPI_DR_GM_PB",
      htr_id: "HTR-EL-11",
      htr_summary: "Lampiran No. 12–14 Missive 11 Mar 1687 memuat utusan 'minancabou de keijser van Sumatra' & sketsa benteng Potts (8492_0160), surat Potts ke Tomas Stubs (8492_0166–0167, HTR_DIVERIFIKASI_PENELITI_IKBAL menunggu cek citra NA) ttg 'ampatnan doachelas' (Mentri Ampat nan Duo Selo) dan 11 negeri Sapoelaboad (Singeton→Sungai Tunu, Sahitan→Lakitan, Piaman Pare→Amping Parak, Sinedan terbuka), Sultan Ameh Rajo Lelo Bayang & Orang Kaya Raja Hitam Tarusan (8492_0170), serta kontras retorika Potts 22 Agt OS ke Joan van Mechelen (8492_0171–0172) vs 29 Agt OS ke Bengkulu (BL IOR/G/35/2).",
      baseline_ids: ["HTR-EL-11", "HTR-EL-10", "HTR-EL-01", "ES-CD3-SAPOULO-1687"],
      baseline_summary: "Disilangkan lintas-inventaris dengan NA 8491_0196 (warga Batang Kapas turut merobohkan paggertje EIC), NA 8492_0080–0081 (penyergapan malam 26–27 Jan 1687 terhadap Radjas Duachelas di rumah Panglima Sirij Narra Salido), surat Sultan Indrapura merujuk 'de radja van minancabou Jnde negorij pagger roedjong' & Vaandrig De Lima di Bantayan (8492_0176), NA 8493_0138, serta NA 8494_0133 (jaringan Radja Hitam Tarusan–Zoutan Bessar–Radja dZjaliel–Radja Dosela–Radja Piaman pare di Salido)."
    },
    {
      cross_id: "HTR-XT-11",
      title: "Fixed-Cost Multiplier Perbudakan · Ekstradisi 8 rx (8491_0098) & Penarikan 120 Budak Tambang (8496_0114)",
      verdict: "DILENGKAPI_DR_GM_PB",
      htr_id: "HTR-SLV-01",
      htr_summary: "Pasal 8 naskah 12 Apr 1686 (HTR-SLV-01) mematok imbalan tangkap buronan 8 rd per budak tambang/Salido/Cingkuk di 10 Bandar sebelum diturunkan menjadi 4 rx pada Jun 1687 (CDXCVIII Pasal 12), sementara pada 5 Mei 1692 (HTR-SLV-02) 120 budak laki-laki terkuat ditarik dari tambang emas untuk ekspedisi militer pesisir.",
      baseline_ids: ["HTR-SLV-01", "HTR-SLV-02", "HTR-P2-03"],
      baseline_summary: "Disilangkan dengan GM V hlm. 137 & 414 (rugi f 138.310 periode 1671–1686, 90 impotenten + 70 anak ≈ 24% beban non-produktif, serta 150 sakit & 70 lemah pada 1690) dan catatan Vogel (shift 04.00/20.00 bersenjata, premi 3 Thaler 18 Groschen, ransum anak budak HTR-P2-03): perbudakan tambang bekerja sebagai pengganda biaya tetap (fixed-cost multiplier) dengan subsidi silang militer."
    },
    {
      cross_id: "HTR-XT-12",
      title: "Calculative Enclosure Kematian & Kemerdekaan · Yudisial Salido 1733, Boedel Cingkuk 1762, & Emansipasi Padang",
      verdict: "DILENGKAPI_DR_GM_PB",
      htr_id: "HTR-SLV-03",
      htr_summary: "Di dalam enklave Tambang Salido (HTR-SLV-03 & HTR-SLV-04, 12–14 Mar 1733), sekretaris tambang E. A. Ziegenhertt dan 8 pejabat Vergaderinge van Justitie mengesahkan wasiat penambang Christoph Willem Phielip Bergen; pada 18 Apr 1762 (HTR-SLV-05 & HTR-SLV-06) boedel pejabat Pulau Cingkuk mencatat 28 coppen claven pribadi beserta piutang lokal 5.116 rx 16.8 atas Koning van Zillida & Radja Carbouw; sedangkan akta Dina van Padang di Ambon 1782 (HTR-SLV-07) & Diana van Padang di Batavia (HTR-TST-09) memagari emansipasi lewat biaya surat dari boedel.",
      baseline_ids: ["HTR-SLV-03", "HTR-SLV-04", "HTR-SLV-05", "HTR-SLV-06", "HTR-SLV-07", "HTR-TST-09", "HTR-P2-16"],
      baseline_summary: "Memperlihatkan sisi otentik-prosedural, asimetris, dan asketis-biurokratis pembukuan VOC: wasiat pekerja tambang Eropa diaudit untuk pencairan gaji di Belanda (tetap dipisahkan dari wasiat Jacob Broeg di kapal Meijenberg 6880_0701), pejabat Pulau Cingkuk memelihara jejaring kredit pribadi lintas paksi hingga 1762, dan pembebasan budak perempuan Padang tetap berada di bawah pagar hitung biaya legal."
    }
  ];

  function configureProdNav() {
    if (!window.location.pathname.includes("/riset/")) return;
    const dashLink = $("link-dashboard");
    const grafLink = $("link-graf");
    const ranjiLink = $("link-ranji-3d");
    const signoutLink = $("link-signout");
    if (dashLink) dashLink.hidden = false;
    if (grafLink) grafLink.hidden = false;
    if (signoutLink) signoutLink.hidden = false;
    if (ranjiLink) {
      ranjiLink.href = "../ranji-3d/";
      ranjiLink.removeAttribute("target");
      ranjiLink.removeAttribute("rel");
      ranjiLink.textContent = "Ranji 3D";
    }
  }

  async function init() {
    configureProdNav();
    const [encRes, iishRes, m5bRes, glossRes, cfgRes, geoRes, paksiRes, geomMod] = await Promise.all([
      fetch("./api/enclosure").then((r) => (r.ok ? r : fetch("./data/enclosure_data.json?v=20261231c"))).then((r) => r.json()),
      fetch("./data/salido_iish_dataverse_comparative.json?v=20261224i").then((r) => (r.ok ? r.json() : null)).catch(() => null),
      fetch("./data/model5b_counter_accounting.json?v=20261231e").then((r) => (r.ok ? r.json() : null)).catch(() => null),
      fetch("./api/glossary").then((r) => (r.ok ? r : fetch("./data/wnt_salido_glossary.json?v=20261223d"))).then((r) => (r.ok ? r.json() : {})).catch(() => ({})),
      fetch("./api/config").then((r) => (r.ok ? r.json() : {})).catch(() => ({})),
      fetch("./data/banda_sapuluah_v1.geojson?v=20261223d").then((r) => (r.ok ? r.json() : null)).catch(() => null),
      fetch("./data/paksi_pesisir_selatan_v1.geojson?v=20261223d").then((r) => (r.ok ? r.json() : null)).catch(() => null),
      import("./js/atlas-route-geometry.mjs").catch(() => null)
    ]);
    DATA = encRes;
    IISH_COMP = iishRes;
    MODEL5B = m5bRes;
    GLOSSARY = {
      dutch_wnt_entries: Array.isArray(glossRes && glossRes.dutch_wnt_entries) ? glossRes.dutch_wnt_entries : [],
      non_wnt_german_and_technical_terms: Array.isArray(glossRes && glossRes.non_wnt_german_and_technical_terms) ? glossRes.non_wnt_german_and_technical_terms : []
    };
    CARTO_KEY = (cfgRes && cfgRes.carto_basemap_key) || "";
    bandaSapuluahGeo = geoRes;
    paksiSelatanGeo = paksiRes;
    routeGeomMod = geomMod;

    populateHtrPhases();
    initLeafletMap();
    renderAll();
    bindEvents();
    document.body.dataset.ready = "1";
  }

  function applyCartoBasemap() {
    if (!map || !window.L) return;
    if (tileLayer) map.removeLayer(tileLayer);
    const styleName = state.theme === "dark" ? "dark_all" : "light_all";
    const keySuffix = CARTO_KEY ? `?key=${encodeURIComponent(CARTO_KEY)}` : "";
    const url = `https://{s}.basemaps.cartocdn.com/${styleName}/{z}/{x}/{y}{r}.png${keySuffix}`;
    tileLayer = window.L.tileLayer(url, {
      attribution: "&copy; <a href='https://carto.com/'>CARTO</a> &copy; OpenStreetMap contributors",
      subdomains: "abcd",
      maxZoom: 19
    }).addTo(map);
  }

  function initLeafletMap() {
    const el = $("leafletMap");
    if (!el || !window.L) {
      if (el) {
        el.innerHTML = `<div style="padding:18px;color:var(--muted)">Peta Leaflet membutuhkan akses CDN Leaflet/CARTO; gunakan daftar pelayaran di sebelah kanan untuk melihat rute &amp; faktur.</div>`;
      }
      return;
    }
    map = window.L.map("leafletMap", {
      center: [-4.0, 86.0],
      zoom: 4,
      zoomControl: true
    });
    applyCartoBasemap();
    routesLayer = window.L.layerGroup().addTo(map);
    portsLayer = window.L.layerGroup().addTo(map);
    paksiSelatanLayer = window.L.layerGroup().addTo(map);
    bandaSapuluahLayer = window.L.layerGroup().addTo(map);

    if (paksiSelatanGeo) {
      window.L.geoJSON(paksiSelatanGeo, {
        style: (feature) => {
          const p = feature.properties || {};
          if (p.geometry_semantics === "TREATY_ENCLOSURE_BOUNDARY") {
            return {
              color: p.color || "#b91c1c",
              weight: 3.4,
              opacity: 0.92,
              dashArray: null
            };
          }
          return {
            color: p.color || "#4f6d7a",
            fillColor: p.color || "#4f6d7a",
            fillOpacity: 0.14,
            weight: 1.4,
            opacity: 0.72,
            dashArray: "4 4"
          };
        },
        onEachFeature: (feature, layer) => {
          const p = feature.properties || {};
          if (p.geometry_semantics === "TREATY_ENCLOSURE_BOUNDARY") {
            layer.bindTooltip(`<strong>${esc(p.name)}</strong><br>${esc(p.treaty_ref || "")}`, { sticky: true });
            layer.bindPopup(
              `<div style="max-width:300px;font-size:12px;line-height:1.45">` +
              `<strong>${esc(p.name)}</strong><br>` +
              `<span style="color:#b91c1c;font-weight:600">Garis Traktat Enclosure</span><br>` +
              `<div><strong>Rujukan:</strong> ${esc(p.treaty_ref)}</div>` +
              `<div style="margin-top:4px">${esc(p.clause_summary)}</div>` +
              `</div>`
            );
          } else {
            layer.bindTooltip(
              `<strong>${esc(p.name)}</strong><br>Zona pengaruh kontekstual — bukan batas wilayah modern`,
              { sticky: true }
            );
            layer.bindPopup(
              `<div style="max-width:310px;font-size:12px;line-height:1.45">` +
              `<strong>${esc(p.name)}</strong><br>` +
              `<em style="color:#666">Zona pengaruh kontekstual (NONBOUNDARY_ZONE) — bukan batas kedaulatan modern</em>` +
              `<div style="margin-top:5px"><strong>Otoritas:</strong> ${esc(p.authority)}</div>` +
              `<div><strong>Garam / Fiskal:</strong> ${esc(p.salt_quota)}</div>` +
              `<div><strong>Fungsi Enclosure:</strong> ${esc(p.enclosure_role)}</div>` +
              `<div style="margin-top:4px;font-size:11px;color:#555"><strong>Sumber:</strong> ${esc(p.sources)}</div>` +
              `</div>`
            );
          }
        }
      }).addTo(paksiSelatanLayer);
    }

    if (bandaSapuluahGeo) {
      window.L.geoJSON(bandaSapuluahGeo, {
        style: () => ({
          color: "#9e2a35",
          weight: 2.2,
          opacity: 0.78,
          dashArray: "5 4"
        }),
        pointToLayer: (feature, latlng) =>
          window.L.circleMarker(latlng, {
            radius: 4.5,
            color: "#9e2a35",
            weight: 1.5,
            fillColor: "#fff",
            fillOpacity: 0.95
          }),
        onEachFeature: (feature, layer) => {
          const p = feature.properties || {};
          const title = p.label_supplied || p.label || "Banda Sapuluah";
          const note = p.geometry_semantics === "NONBOUNDARY_CONTEXT_LINE"
            ? `${title} (koridor konteks peneliti — bukan batas kedaulatan)`
            : `${title} (${p.place_id || "Banda X"} · ${p.port_status || "konteks"})`;
          layer.bindTooltip(note, { direction: "top" });
        }
      }).addTo(bandaSapuluahLayer);
    }

    map.on("zoomend", () => drawLeafletRoutesAndPorts());
    setTimeout(() => map.invalidateSize(), 120);
  }

  function setMapView(view) {
    state.mapView = view;
    document.querySelectorAll("#mapViewPresets .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
    if (!map) return;
    if (view === "salido") {
      map.setView([-1.38, 100.60], 9);
    } else if (view === "paksi") {
      map.setView([-1.65, 100.70], 9);
    } else {
      map.setView([-4.0, 86.0], 4);
    }
  }

  function drawLeafletRoutesAndPorts() {
    const manifests = filteredManifests(state.mapCategory, "");
    $("mapVoyageCount").textContent = `${manifests.length} pelayaran tampil`;

    $("mapVoyageList").innerHTML = manifests
      .map((m) => {
        const active = state.selectedId === m.manifest_id ? "active" : "";
        const slavesTag = m.enslaved_in_cargo_count > 0 ? ` · ${m.enslaved_in_cargo_count} budak` : "";
        return `<button type="button" class="voyage-item ${active}" data-mid="${esc(m.manifest_id)}">
          <div class="v-top">
            <strong>${esc(m.year)} · <i>${esc(m.ship_name)}</i></strong>
            <span class="loc">${esc(m.cargo_value_raw.split(" (")[0])}</span>
          </div>
          <div class="v-sub">${esc(m.route_from)} → ${esc(m.route_to)}${esc(slavesTag)}</div>
        </button>`;
      })
      .join("");

    if (!map || !window.L || !routesLayer || !portsLayer) return;
    routesLayer.clearLayers();
    portsLayer.clearLayers();

    if (paksiSelatanLayer) {
      if (state.showPaksiSelatan && !map.hasLayer(paksiSelatanLayer)) map.addLayer(paksiSelatanLayer);
      if (!state.showPaksiSelatan && map.hasLayer(paksiSelatanLayer)) map.removeLayer(paksiSelatanLayer);
    }

    if (bandaSapuluahLayer) {
      if (state.showBandaSapuluah && !map.hasLayer(bandaSapuluahLayer)) map.addLayer(bandaSapuluahLayer);
      if (!state.showBandaSapuluah && map.hasLayer(bandaSapuluahLayer)) map.removeLayer(bandaSapuluahLayer);
    }

    // Group parallel corridors cleanly using Atlas route-geometry algorithm
    const corridorGroups = new Map();
    manifests.forEach((m) => {
      const wps = resolveWaypoints(m);
      const key = routeGeomMod
        ? routeGeomMod.corridorKey(wps[0].join(","), wps[wps.length - 1].join(","))
        : `${wps[0]}|${wps[wps.length - 1]}`;
      if (!corridorGroups.has(key)) corridorGroups.set(key, []);
      corridorGroups.get(key).push({ m, wps });
    });

    corridorGroups.forEach((items) => {
      items.forEach(({ m, wps }, idx) => {
        const color =
          m.manifest_category === "WESTKUST_EXTRACTION_CARGO"
            ? "#7c4120"
            : m.manifest_category === "SLAVE_PROCUREMENT_CARGO"
              ? "#3f507a"
              : m.source_layer === "HTR_UNCHECKED"
                ? "#8f4f00"
                : "#1b4d3e";
        const selected = state.selectedId === m.manifest_id;
        const dim = state.selectedId && state.selectedId.startsWith("SM-") && !selected;
        const geom = routeGeomMod && typeof routeGeomMod.buildDisplayPath === "function"
          ? routeGeomMod.buildDisplayPath(map, wps, m.manifest_id, idx, items.length, {
              curvature: 0.04,
              maxCurvePx: 18,
              maxParallelSpreadPx: 16
            })
          : { latLngs: wps, arrow: null };

        const line = window.L.polyline(geom.latLngs, {
          color,
          weight: selected ? 3.4 : 2.1,
          opacity: dim ? 0.2 : selected ? 0.98 : 0.78,
          dashArray: m.source_layer === "HTR_UNCHECKED" ? "6 4" : null
        }).addTo(routesLayer);

        line.bindTooltip(
          `<strong>${m.year} · ${esc(m.ship_name)}</strong><br>${esc(m.route_from)} → ${esc(m.route_to)}<br>${esc(m.cargo_value_raw.split(" (")[0])}`,
          { sticky: true }
        );
        line.on("click", () => showManifestSource(m.manifest_id));

        if (geom.arrow && !dim) {
          const icon = window.L.divIcon({
            className: "route-direction-marker",
            html: `<span class="route-direction-chevron" style="--route-color:${color};transform:rotate(${geom.arrow.angle.toFixed(1)}deg)">›</span>`,
            iconSize: [18, 18],
            iconAnchor: [9, 9]
          });
          window.L.marker(geom.arrow.latLng, { icon, interactive: false, keyboard: false }).addTo(routesLayer);
        }
      });
    });

    Object.entries(PORTS).forEach(([key, pt]) => {
      const color = pt.enclave ? "#9e2a35" : pt.hub ? "#1b4d3e" : "#274c5e";
      const marker = window.L.circleMarker(pt.latLng, {
        radius: pt.enclave ? 7.5 : pt.hub ? 6.5 : 5,
        color: "#ffffff",
        weight: 1.6,
        fillColor: color,
        fillOpacity: 0.95
      }).addTo(portsLayer);

      if (pt.enclave || pt.hub || key === "NIAS" || key === "MADAGASKAR" || key === "MALABAR_CEYLON" || key === "ARAKAN") {
        marker.bindTooltip(pt.label, {
          permanent: map.getZoom() >= 4,
          direction: pt.enclave ? "left" : "top",
          className: "enc-port-label"
        });
      } else {
        marker.bindTooltip(`<strong>${esc(pt.label)}</strong><br>${esc(pt.sub)}`, { direction: "top" });
      }

      marker.on("click", () => {
        const match = manifests.find((m) => resolveWaypoints(m).some((w) => w[0] === pt.latLng[0] && w[1] === pt.latLng[1]));
        if (match) showManifestSource(match.manifest_id);
      });
    });
  }

  function renderAll() {
    renderHeaderStats();
    renderHero();
    drawLeafletRoutesAndPorts();
    renderManifestTable();
    renderCrossTest();
    renderMineEconomics();
    renderDemographySvg();
    renderAttritionSvg();
    renderPotretLists();
    renderLiquidationAnomaliesCare();
    renderCorpusTable();
    renderLapis4();
    renderRvj();
    renderSubalternBifurcations();
    renderMisconduct();
    renderPayrollLedgers();
    renderAkuntansiPanel();
    renderHtrPackets();
    renderMatriksNa();
    renderGlossary();
  }

  function renderHeaderStats() {
    const s = DATA.summary;
    const totalSlaves = (DATA.ship_manifests || []).reduce((a, m) => a + (m.enslaved_in_cargo_count || 0), 0);
    const totalPkt = s.total_htr_packets || (DATA.htr_packets || []).length;
    const totalInv = s.total_inventories || (DATA.inventory_matrix || []).length;
    const totalL4 = s.total_settlement_cases || ((DATA.settlement_4layers && DATA.settlement_4layers.cases) || []).length;
    const totalRvj = s.total_raad_verdicts || ((DATA.raad_justitie && DATA.raad_justitie.verdicts) || []).length;
    const totalMc = s.total_voc_misconduct || ((DATA.voc_misconduct && DATA.voc_misconduct.cases) || []).length;
    const totalPay = s.total_payroll_ledgers || ((DATA.payroll_ledgers && DATA.payroll_ledgers.rows) || []).length;
    $("stats").textContent = `${totalPkt} HTR/GT · ${totalInv} inv. NA · ${s.total_ship_manifests || 0} faktur (${totalSlaves} budak) · ${totalL4 + totalRvj} kasus hukum/sosial`;
    $("epistemicNote").textContent = "Potret 1681 (214), 1682 (244+64), 1687 (510+90+70), & 1738 (67+172) dipisahkan; HTR NA 1.04.02 dilabeli per status bacaan.";
  }

  function renderHero() {
    const heroEl = $("editorialHero");
    const metricsEl = $("heroMetrics");
    if (!heroEl || !metricsEl) return;
    heroEl.hidden = !!state.heroCollapsed;
    if ($("btn-toggle-hero")) {
      $("btn-toggle-hero").setAttribute("aria-pressed", state.heroCollapsed ? "false" : "true");
    }

    const s = DATA.summary || {};
    const hs = s.htr_by_reading_status || {};
    const totalPkt = s.total_htr_packets || (DATA.htr_packets || []).length;
    const totalInv = s.total_inventories || (DATA.inventory_matrix || []).length;
    const outInv = s.inventories_outside_batch ?? 6;
    const totalVis = s.total_visum_afschrijving || (DATA.visum_afschrijving || []).length || 20;
    const totalMe = s.total_mine_economics || (DATA.mine_economics || []).length || 20;

    const tiles = [
      {
        num: totalPkt,
        lbl: "Paket HTR & GT",
        sub: `${hs.GT_PAGEXML_NA || 17} GT · ${hs.HTR_DIVERIFIKASI_PENELITI || 86} Terverifikasi`,
        tab: "htr",
        msub: ""
      },
      {
        num: totalInv,
        lbl: "Inventaris NA",
        sub: `${s.inventories_local ?? 234} lokal · ${outInv} di luar batch`,
        tab: "matriks",
        msub: "na"
      },
      {
        num: s.total_ship_manifests || 18,
        lbl: "Pelayaran & Faktur",
        sub: "Peta geodesik Atlas + CARTO",
        tab: "peta",
        msub: ""
      },
      {
        num: `${totalVis}+${totalMe}`,
        lbl: "Visum & Neraca",
        sub: "Sankey kohort, E1–E6, & IISH",
        tab: "akuntansi",
        msub: ""
      }
    ];

    metricsEl.innerHTML = tiles
      .map(
        (t) => `<button type="button" class="hero-tile" data-jump-tab="${esc(t.tab)}" data-msub="${esc(t.msub)}">
          <div class="hero-tile-num">${esc(t.num)}</div>
          <div class="hero-tile-lbl">${esc(t.lbl)}</div>
          <div class="hero-tile-sub">${esc(t.sub)}</div>
        </button>`
      )
      .join("");
  }

  function renderHeroQuickResults(rawQuery) {
    const box = $("heroQuickResults");
    if (!box) return;
    const q = (rawQuery || "").trim().toLowerCase();
    if (q.length < 2) {
      box.hidden = true;
      box.innerHTML = "";
      return;
    }

    const hits = [];
    for (const p of DATA.htr_packets || []) {
      const hay = `${p.packet_id} ${p.inventory} ${p.scan} ${p.date_label} ${p.translation_id} ${p.verbatim_quote} ${p.critical_accounting_note}`.toLowerCase();
      if (hay.includes(q)) {
        hits.push({
          kind: "HTR",
          id: p.packet_id,
          badge: `${p.packet_id} · inv. ${p.inventory}_${p.scan}`,
          title: p.translation_id.slice(0, 110),
          sub: p.reading_status
        });
      }
      if (hits.length >= 6) break;
    }

    for (const m of DATA.ship_manifests || []) {
      const hay = `${m.manifest_id} ${m.ship_name} ${m.route_from} ${m.route_to} ${m.cargo_items_summary} ${m.verbatim_quote}`.toLowerCase();
      if (hay.includes(q)) {
        hits.push({
          kind: "MANIFEST",
          id: m.manifest_id,
          badge: `${m.manifest_id} · ${m.year}`,
          title: `${m.ship_type} ${m.ship_name} (${m.route_from} -> ${m.route_to})`,
          sub: m.cargo_value_raw
        });
      }
      if (hits.length >= 9) break;
    }

    for (const c of (DATA.settlement_4layers && DATA.settlement_4layers.cases) || []) {
      const hay = `${c.case_id} ${c.actors_summary} ${c.analytical_summary} ${c.verbatim_quote}`.toLowerCase();
      if (hay.includes(q)) {
        hits.push({
          kind: "LAPIS4",
          id: c.case_id,
          badge: `${c.case_id} · Lapis ${c.layer_num}`,
          title: `${c.year} · ${c.actors_summary}`,
          sub: c.settlement_pathway
        });
      }
      if (hits.length >= 11) break;
    }

    for (const v of (DATA.raad_justitie && DATA.raad_justitie.verdicts) || []) {
      const hay = `${v.verdict_id} ${v.accused_and_actors} ${v.offense_summary} ${v.sentence_summary} ${v.verbatim_quote}`.toLowerCase();
      if (hay.includes(q)) {
        hits.push({
          kind: "RVJ",
          id: v.verdict_id,
          badge: `${v.verdict_id} · ${v.year}`,
          title: `${v.accused_and_actors} — ${v.sentence_summary.slice(0, 80)}`,
          sub: v.punishment_category
        });
      }
      if (hits.length >= 13) break;
    }

    for (const mc of (DATA.voc_misconduct && DATA.voc_misconduct.cases) || []) {
      const hay = `${mc.misconduct_id} ${mc.category} ${mc.place_context} ${mc.officials_and_actors} ${mc.modus_operandi} ${mc.batavia_or_audit_response} ${mc.verbatim_quote}`.toLowerCase();
      if (hay.includes(q)) {
        hits.push({
          kind: "MISCONDUCT",
          id: mc.misconduct_id,
          badge: `${mc.misconduct_id} · ${mc.year}`,
          title: `${mc.officials_and_actors} — ${mc.modus_operandi.slice(0, 80)}`,
          sub: mc.category
        });
      }
      if (hits.length >= 15) break;
    }

    for (const pl of (DATA.payroll_ledgers && DATA.payroll_ledgers.rows) || []) {
      const hay = `${pl.ledger_id} ${pl.period_group} ${pl.account_layer} ${pl.site_scope} ${pl.ranks_or_actors} ${pl.recorded_amount_raw} ${pl.accounting_mechanism} ${pl.critical_accounting_note} ${pl.verbatim_quote}`.toLowerCase();
      if (hay.includes(q)) {
        hits.push({
          kind: "PAY",
          id: pl.ledger_id,
          badge: `${pl.ledger_id} · ${pl.year}`,
          title: `${pl.ranks_or_actors} — ${pl.recorded_amount_raw.slice(0, 80)}`,
          sub: pl.account_layer
        });
      }
      if (hits.length >= 18) break;
    }

    for (const w of GLOSSARY.dutch_wnt_entries) {
      const hay = `${w.modern_lemma} ${w.archival_forms} ${w.bab4_note}`.toLowerCase();
      if (hay.includes(q)) {
        hits.push({
          kind: "GLOSS",
          id: w.modern_lemma,
          badge: `WNT · ${w.modern_lemma}`,
          title: `${w.archival_forms} — ${w.bab4_note}`,
          sub: w.status
        });
      }
      if (hits.length >= 15) break;
    }

    for (const pl of (DATA.payroll_ledgers && DATA.payroll_ledgers.rows) || []) {
      const hay = `${pl.ledger_id} ${pl.period_group} ${pl.account_layer} ${pl.site_scope} ${pl.ranks_or_actors} ${pl.recorded_amount_raw} ${pl.accounting_mechanism} ${pl.critical_accounting_note} ${pl.verbatim_quote}`.toLowerCase();
      if (hay.includes(q)) {
        hits.push({
          kind: "PAY",
          id: pl.ledger_id,
          badge: `${pl.ledger_id} · ${pl.year}`,
          title: `${pl.ranks_or_actors} — ${pl.recorded_amount_raw.slice(0, 80)}`,
          sub: pl.account_layer
        });
      }
      if (hits.length >= 18) break;
    }

    for (const t of GLOSSARY.non_wnt_german_and_technical_terms) {
      const hay = `${t.term} ${t.archival_variants} ${t.meaning_id}`.toLowerCase();
      if (hay.includes(q)) {
        hits.push({
          kind: "GLOSS",
          id: t.term,
          badge: `Istilah Tambang · ${t.term}`,
          title: `${t.archival_variants} — ${t.meaning_id}`,
          sub: t.source
        });
      }
      if (hits.length >= 16) break;
    }

    for (const me of DATA.mine_economics || []) {
      const hay = `${me.year_fiscal} ${me.scope} ${me.revenue_raw} ${me.cost_raw} ${me.net_raw} ${me.ore_qty_raw} ${me.source_document} ${me.confidence_note}`.toLowerCase();
      if (hay.includes(q)) {
        hits.push({
          kind: "ECON",
          id: me.year_fiscal,
          badge: `Ekonomi Opsi B · ${me.year_fiscal}`,
          title: `${me.scope}: ${me.net_raw || me.revenue_raw || me.ore_qty_raw}`,
          sub: me.source_document
        });
      }
      if (hits.length >= 18) break;
    }

    box.hidden = false;
    if (!hits.length) {
      box.innerHTML = `<div class="hero-search-item muted">Tidak ditemukan kecocokan untuk "${esc(rawQuery)}".</div>`;
      return;
    }
    box.innerHTML = hits
      .map(
        (h) => `<button type="button" class="hero-search-item" data-qkind="${esc(h.kind)}" data-qid="${esc(h.id)}">
          <div style="display:flex;justify-content:space-between;gap:8px;align-items:center">
            <code>${esc(h.badge)}</code>
            <span class="loc">${esc(h.sub)}</span>
          </div>
          <div style="font-size:12px;margin-top:2px">${highlight(h.title, rawQuery)}</div>
        </button>`
      )
      .join("");
  }

  function filteredManifests(catFilter, searchTerm) {
    const q = (searchTerm || "").trim().toLowerCase();
    const list = (DATA.ship_manifests || []).filter((m) => {
      if (!layerAllowed(m.source_layer)) return false;
      if (catFilter !== "ALL" && m.manifest_category !== catFilter) return false;
      if (q) {
        const hay = `${m.manifest_id} ${m.ship_name} ${m.route_from} ${m.route_to} ${m.cargo_value_raw} ${m.cargo_items_summary} ${m.enslaved_in_cargo_note} ${m.verbatim_quote}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
    list.sort((a, b) => {
      if (state.manifestSort === "GUILDERS_DESC") return b.cargo_guilders_approx - a.cargo_guilders_approx || a.year - b.year;
      if (state.manifestSort === "SLAVES_DESC") return b.enslaved_in_cargo_count - a.enslaved_in_cargo_count || a.year - b.year;
      return a.year - b.year || a.manifest_id.localeCompare(b.manifest_id);
    });
    return list;
  }

  function renderManifestTable() {
    const rows = filteredManifests(state.manifestCategory, state.manifestSearch);
    $("manifestMeta").textContent = `${rows.length} dari ${(DATA.ship_manifests || []).length} faktur`;
    if (!rows.length) {
      $("manifestTableBody").innerHTML = `<tr><td colspan="6" class="muted">Tidak ada faktur kapal yang cocok.</td></tr>`;
      return;
    }
    $("manifestTableBody").innerHTML = rows
      .map((m) => {
        const active = state.selectedId === m.manifest_id ? "active" : "";
        return `<tr class="clickable ${active}" data-mid="${esc(m.manifest_id)}">
          <td><strong>${esc(m.year)}</strong><div class="loc">${esc(m.date_label)}</div></td>
          <td>${highlight(m.ship_type, state.manifestSearch)} <i><strong>${highlight(m.ship_name, state.manifestSearch)}</strong></i><div class="loc">${esc(m.manifest_category)}</div></td>
          <td>${highlight(m.route_from, state.manifestSearch)} → ${highlight(m.route_to, state.manifestSearch)}</td>
          <td class="num">${highlight(m.cargo_value_raw.split(" (")[0], state.manifestSearch)}</td>
          <td class="num">${m.enslaved_in_cargo_count > 0 ? `<strong>${m.enslaved_in_cargo_count}</strong>` : "0"}</td>
          <td>
            <span class="badge layer-${esc(m.source_layer)}">${esc(m.source_layer)}</span>
            ${highlight(m.cargo_items_summary, state.manifestSearch)}
            <div class="loc">${esc(m.source_citation)} · ${esc(m.file_path)}:${m.line_start}-${m.line_end}</div>
          </td>
        </tr>`;
      })
      .join("");
  }

  function buildUnifiedCrossItems() {
    const lit = (DATA.claims || []).map((c) => ({
      id: c.claim_id,
      scope: "LITERATUR_CETAK",
      scopeLabel: "Hägerdal (2024) × VOC",
      title: c.hagerdal_theme,
      verdict: c.verdict,
      leftHeading: "Tesis Jurnal Hägerdal (2024)",
      leftBody: c.hagerdal_claim,
      leftLoc: c.hagerdal_locator,
      rightHeading: "Uji Silang Korpus Primer VOC / HTR",
      rightBody: c.corpus_test_summary,
      evidenceIds: c.supporting_evidence_ids
    }));

    const htrItems = state.showHtr
      ? HTR_CROSS_PAIRS.map((h) => ({
          id: h.cross_id,
          scope: "KORPUS_HTR",
          scopeLabel: "HTR NA 1.04.02 × Korpus Cetak",
          title: h.title,
          verdict: h.verdict,
          leftHeading: "Transkrip HTR NA 1.04.02 (HTR_UNCHECKED)",
          leftBody: h.htr_summary,
          leftLoc: `ID HTR: ${h.htr_id} · Status wajib periksa citra scan`,
          rightHeading: "Padanan Korpus Cetak / Model VOC 7964",
          rightBody: h.baseline_summary,
          evidenceIds: [h.htr_id, ...h.baseline_ids]
        }))
      : [];

    return [...lit, ...htrItems];
  }

  function renderCrossTest() {
    const all = buildUnifiedCrossItems();
    const rows = all.filter((x) => {
      if (state.crossScope !== "ALL" && x.scope !== state.crossScope) return false;
      if (state.verdict !== "ALL" && x.verdict !== state.verdict) return false;
      return true;
    });
    $("crossMeta").textContent = `${rows.length} dari ${all.length} entri uji silang`;
    if (!rows.some((r) => r.id === state.selectedCrossId) && rows.length) {
      state.selectedCrossId = rows[0].id;
    }

    $("crossListPane").innerHTML = rows.length
      ? rows
          .map((c) => {
            const active = state.selectedCrossId === c.id ? "active" : "";
            return `<button type="button" class="claim-nav-btn ${active}" data-xid="${esc(c.id)}">
              <div style="display:flex;justify-content:space-between;gap:6px;align-items:center">
                <code>${esc(c.id)}</code>
                <span class="badge verdict-${esc(c.verdict)}">${esc(c.verdict)}</span>
              </div>
              <div style="margin-top:4px;font-weight:600;font-size:12.5px">${esc(c.title)}</div>
              <div class="loc" style="margin-top:2px">${esc(c.scopeLabel)}</div>
            </button>`;
          })
          .join("")
      : `<div style="padding:12px" class="muted">Tidak ada entri uji silang yang cocok.</div>`;

    const sel = rows.find((c) => c.id === state.selectedCrossId) || rows[0];
    if (!sel) {
      $("crossDetailPane").innerHTML = `<p class="muted">Pilih entri di sebelah kiri untuk membaca perbandingan uji silang.</p>`;
      return;
    }
    const chips = sel.evidenceIds
      .map((id) => {
        const cls = id.startsWith("ES-HTR-") || id.startsWith("HTR-BGT-") ? "ev-link-btn htr-chip" : "ev-link-btn";
        return `<button type="button" class="${cls}" data-eid="${esc(id)}">${esc(id)}</button>`;
      })
      .join("");

    const leftHead = sel.id === "HTR-XT-08"
      ? "Kolasi Transkribus × HTR (HTR_DIVERIFIKASI_PENELITI)"
      : sel.leftHeading;

    $("crossDetailPane").innerHTML = `
      <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center">
        <div><code>${esc(sel.id)}</code> · <span class="loc">${esc(sel.scopeLabel)}</span> · <strong>${esc(sel.title)}</strong></div>
        <span class="badge verdict-${esc(sel.verdict)}">${esc(sel.verdict)}</span>
      </div>
      <div class="claim-compare-grid">
        <div class="compare-col">
          <h4>${esc(leftHead)}</h4>
          <p style="margin:0 0 8px">${esc(sel.leftBody)}</p>
          <div class="loc">${esc(sel.leftLoc)}</div>
        </div>
        <div class="compare-col">
          <h4>${esc(sel.rightHeading)}</h4>
          <p style="margin:0 0 8px">${esc(sel.rightBody)}</p>
          <div class="loc">Sumber penopang (klik untuk buka kutipan di Panel Sumber):</div>
          <div>${chips}</div>
        </div>
      </div>`;
  }

  function renderMineEconomics() {
    const bodyEl = $("mineEconomicsBody");
    if (!bodyEl) return;
    const all = DATA.mine_economics || [];
    const rows = all.filter((me) => {
      if (state.econScope === "SALIDO") return me.scope.startsWith("salida");
      if (state.econScope === "WESTKUST") return !me.scope.startsWith("salida");
      return true;
    });
    if ($("econMeta")) $("econMeta").textContent = `${rows.length} dari ${all.length} entri`;
    if (!rows.length) {
      bodyEl.innerHTML = `<tr><td colspan="5" class="muted">Tidak ada entri ekonomi tambang yang cocok.</td></tr>`;
      return;
    }

    const suggestPacket = (me) => {
      if (me.year_fiscal === "1679") return "HTR-P0-01";
      if (me.year_fiscal === "1683") return "HTR-P1-06";
      if (me.year_fiscal === "1685/86" || me.year_fiscal === "1687") return "HTR-P1-23";
      if (me.year_fiscal.includes("1682-1687") || me.year_fiscal === "1686/87") return "HTR-P1-21";
      return "HTR-BGT-01";
    };

    bodyEl.innerHTML = rows
      .map((me) => {
        const pid = suggestPacket(me);
        const moneyParts = [
          me.revenue_raw ? `Masuk: <b>${esc(me.revenue_raw)}</b>` : "",
          me.cost_raw ? `Biaya: <b>${esc(me.cost_raw)}</b>` : "",
          me.net_raw ? `Neto/Defisit: <b>${esc(me.net_raw)}</b>` : ""
        ].filter(Boolean).join("<br>");
        return `<tr>
          <td><strong>${esc(me.year_fiscal)}</strong><div class="loc">${esc(me.period)}</div></td>
          <td><code>${esc(me.scope)}</code><div class="loc">${esc(me.metric_type)}</div></td>
          <td class="num">${moneyParts || "<span class='muted'>—</span>"}</td>
          <td class="num">${me.ore_qty_raw ? esc(me.ore_qty_raw) : "<span class='muted'>—</span>"}</td>
          <td>
            <div class="loc"><b>${esc(me.source_document)}</b> (${esc(me.source_ref)})</div>
            <div style="margin:3px 0">${esc(me.confidence_note)}</div>
            <button type="button" class="ev-link-btn" data-pid="${esc(pid)}">Buka HTR Terkait (${esc(pid)})</button>
          </td>
        </tr>`;
      })
      .join("");
  }

  function renderDemographySvg() {
    const sn = DATA.snapshots;
    const rows = [
      {
        y: 28,
        title: "Feb 1681 (DR 1681)",
        eid: "ES-DR1681-MINETAX",
        segs: [
          { v: sn.dr_1681.enslaved_total, c: "var(--cetak)", l: `${sn.dr_1681.enslaved_total} budak` },
          { v: sn.dr_1681.europeans_and_guards, c: "var(--gold)", l: `${sn.dr_1681.europeans_and_guards} Eropa/militer` }
        ]
      },
      {
        y: 82,
        title: "Jan+Feb 1682 (VOC 7964)",
        eid: "ES-VOC7964-244",
        segs: [
          { v: sn.salido_1682.total_base_jan_1682, c: "var(--voc)", l: `${sn.salido_1682.total_base_jan_1682} dasar Jan` },
          { v: sn.salido_1682.madagascar_feb_1682, c: "var(--cetak)", l: `+${sn.salido_1682.madagascar_feb_1682} Sillida Feb` }
        ]
      },
      {
        y: 136,
        title: "Des 1687 (GM V)",
        eid: "ES-GM5-SALIDO-1687",
        segs: [
          { v: sn.gm5_1687.working_slaves, c: "var(--sea)", l: `${sn.gm5_1687.working_slaves} pekerja` },
          { v: sn.gm5_1687.impotent_or_sick, c: "var(--warn)", l: `${sn.gm5_1687.impotent_or_sick} sakit` },
          { v: sn.gm5_1687.children, c: "var(--muted)", l: `${sn.gm5_1687.children} anak` }
        ]
      }
    ];

    const scaleR = (v) => Math.max(5.5, Math.min(18, Math.sqrt(v) * 0.88));
    const body = rows
      .map((r) => {
        let cx = 178;
        const dots = r.segs
          .map((s) => {
            const rad = scaleR(s.v);
            const px = cx + rad;
            const out = `<circle cx="${px.toFixed(1)}" cy="${r.y + 10}" r="${rad.toFixed(1)}" fill="${s.c}" fill-opacity="0.22" stroke="${s.c}" stroke-width="2" />
              <text x="${px.toFixed(1)}" y="${r.y + 13.5}" text-anchor="middle" font-size="9" font-weight="700" font-family="ui-monospace, monospace" fill="var(--ink)">${s.v}</text>`;
            cx = px + rad + 18;
            return out;
          })
          .join("");
        return `<g style="cursor:pointer" data-eid="${r.eid}">
          <line x1="168" y1="${r.y + 10}" x2="${Math.max(cx - 10, 260)}" y2="${r.y + 10}" stroke="var(--line)" stroke-width="1" stroke-dasharray="2 3" />
          <text x="4" y="${r.y + 14}" font-size="11.5" font-weight="600" fill="var(--ink)">${esc(r.title)}</text>
          ${dots}
          <text x="${cx + 2}" y="${r.y + 14}" font-size="10" font-family="ui-monospace, monospace" fill="var(--muted)">${esc(r.segs.map((s) => s.l).join(" · "))}</text>
        </g>`;
      })
      .join("");

    $("demographySvgWrap").innerHTML = `<svg viewBox="0 0 600 176" xmlns="http://www.w3.org/2000/svg">
      <text x="168" y="13" font-size="9.5" font-family="ui-monospace, monospace" fill="var(--warn)">LINGKARAN KOHORT TERPISAH (NON-BATANG) — KLIK UNTUK KUTIPAN</text>
      ${body}
      <line x1="4" y1="64" x2="596" y2="64" stroke="var(--line-strong)" stroke-dasharray="4 4" />
      <line x1="4" y1="118" x2="596" y2="118" stroke="var(--line-strong)" stroke-dasharray="4 4" />
    </svg>`;
  }

  function renderAttritionSvg() {
    const va = DATA.voyage_attrition || [];
    const x0 = 18;
    const body = va
      .map((item, i) => {
        const y = 30 + i * 50;
        const xTot = x0 + Math.round((item.purchased / 245) * 320);
        const xSurv = x0 + Math.round((item.survived_arrival / 245) * 320);
        const isHtr = item.verification_status !== "KORPUS_CETAK";
        const lossCol = isHtr ? "var(--htr)" : "var(--warn)";
        return `<g>
          <text x="4" y="${y}" font-size="11" font-weight="600" fill="${isHtr ? "var(--htr)" : "var(--ink)"}">${esc(item.label)}</text>
          <line x1="${x0}" y1="${y + 14}" x2="${xSurv}" y2="${y + 14}" stroke="var(--cetak)" stroke-width="2.4" />
          <line x1="${xSurv}" y1="${y + 14}" x2="${xTot}" y2="${y + 14}" stroke="${lossCol}" stroke-width="2.4" ${isHtr ? 'stroke-dasharray="4 3"' : ""} />
          <circle cx="${xSurv}" cy="${y + 14}" r="5.5" fill="var(--cetak)" stroke="var(--bg)" stroke-width="1.2" />
          <circle cx="${xTot}" cy="${y + 14}" r="5.5" fill="var(--bg)" stroke="${lossCol}" stroke-width="2.2" />
          <text x="${xTot + 12}" y="${y + 18}" font-size="10.2" font-family="ui-monospace, monospace" fill="var(--muted)">${esc(item.death_rate_label)}</text>
        </g>`;
      })
      .join("");

    $("attritionSvgWrap").innerHTML = `<svg viewBox="0 0 600 182" xmlns="http://www.w3.org/2000/svg">
      <circle cx="9" cy="8" r="4.5" fill="var(--cetak)" /><text x="19" y="12" font-size="10" fill="var(--muted)">Tiba hidup</text>
      <circle cx="91" cy="8" r="4.5" fill="var(--bg)" stroke="var(--warn)" stroke-width="2" /><text x="101" y="12" font-size="10" fill="var(--muted)">Dimuat / susut laut (cetak)</text>
      <circle cx="248" cy="8" r="4.5" fill="var(--bg)" stroke="var(--htr)" stroke-width="2" /><text x="258" y="12" font-size="10" fill="var(--htr)">HTR_UNCHECKED (garis putus)</text>
      ${body}
    </svg>`;
  }

  function renderPotretLists() {
    const sn = DATA.snapshots;
    $("madaCohorts").innerHTML = sn.salido_1682.madagascar_cohorts
      .map((g) => `<span class="cohort-item">${esc(g.label)}: <b>${g.count}</b> (${esc(g.sex_category)})</span>`)
      .join("");

    const ordRows = DATA.evidence.filter(
      (e) => e.source_layer === "PB_CETAK" || (e.source_layer === "CD_CETAK" && e.origin_group === "WESTKUST_ENCLOSURE_REGIME")
    );
    $("ordinanceList").innerHTML = ordRows
      .map(
        (e) => `<li><strong>${esc(e.year)} (${esc(e.source_citation)}):</strong> ${esc(e.analytical_summary)} <span class="loc">[${esc(e.headcount_note)}]</span></li>`
      )
      .join("");

    $("locationChips").innerHTML = sn.salido_1682.locations
      .filter((l) => l.location_id)
      .slice(0, 14)
      .map((l) => `<span class="cohort-item" title="${esc(l.location_type)}">${esc(l.label)}</span>`)
      .join("");
  }

  function renderLiquidationAnomaliesCare() {
    const liq = DATA.snapshots && DATA.snapshots.liquidation_1738;
    if (liq && $("liquidationBody")) {
      const totalBar = liq.padang_reallocated + liq.de_boot_batavia + liq.afschrijving_count;
      const wPad = Math.round((liq.padang_reallocated / totalBar) * 100);
      const wBoot = Math.round((liq.de_boot_batavia / totalBar) * 100);
      const wAfs = Math.max(8, 100 - wPad - wBoot);
      $("liquidationBody").innerHTML = `
        <div class="liq-metrics">
          <div class="liq-stat"><strong>${esc(liq.padang_reallocated)} jiwa</strong><span>Ke Padang (${esc(liq.padang_breakdown)})</span></div>
          <div class="liq-stat"><strong>${esc(liq.de_boot_batavia)} jiwa</strong><span>Ke Batavia via <i>De Boot</i> (${esc(liq.de_boot_breakdown)})</span></div>
          <div class="liq-stat"><strong>${esc(liq.afschrijving_count)} budak</strong><span><i>Afschrijving</i> kematian &amp; pelarian (verklaring 1736–1737)</span></div>
          <div class="liq-stat"><strong>${esc(liq.lastpost_net)}</strong><span><i>Lastpost</i> neto (bruto ${esc(liq.lastpost_gross)}) · sewa ${esc(liq.lease_annual_rd)} rd/thn</span></div>
        </div>
        <div class="liq-bar-wrap" title="Proporsi tiga kohort akuntansi akhir 1737–1738">
          <div class="liq-seg-padang" style="width:${wPad}%"></div>
          <div class="liq-seg-boot" style="width:${wBoot}%"></div>
          <div class="liq-seg-afschr" style="width:${wAfs}%"></div>
        </div>
        <div class="loc" style="margin-bottom:8px">
          Hijau: ${liq.padang_reallocated} Padang · Biru: ${liq.de_boot_batavia} <i>De Boot</i> · Merah: ${liq.afschrijving_count} <i>afschrijving</i> · Henti kerja: <b>${esc(liq.stop_date)}</b> · Rata pagar: <b>${esc(liq.raze_pagger_date)}</b>
        </div>
        <div class="loc" style="margin-bottom:8px">
          <b>Kesinambungan batas susut &le; 3%:</b> <code>${esc(liq.shrinkage_rule)}</code> (<code>8530_0260</code> 1735 &rarr; <code>8585_0080</code> 1736 &rarr; <code>8536_0015/0093</code> 1738).<br>
          <b>Penyewa 1738–1742:</b> ${esc(liq.lease_lessees)} — tiga tahap nama (<i>Malua Soetan</i> &ne; <i>Racia Mangsati</i> &ne; <i>Radja Nangsatti + Malim Soetan</i>) dipisahkan.
        </div>
        <div>
          <button type="button" class="ev-link-btn" data-pid="HTR-P3-08">HTR-P3-08 (67 Padang)</button>
          <button type="button" class="ev-link-btn" data-pid="HTR-P3-11">HTR-P3-11 (172 De Boot GT)</button>
          <button type="button" class="ev-link-btn" data-pid="HTR-P3-12">HTR-P3-12 (Batas 3%)</button>
          <button type="button" class="ev-link-btn" data-pid="HTR-P3-13">HTR-P3-13 (36 Afschrijving)</button>
          <button type="button" class="ev-link-btn" data-pid="HTR-P3-28">HTR-P3-28 (Sewa Nangsatti)</button>
          <button type="button" class="ev-link-btn" data-pid="HTR-P3-30">HTR-P3-30 (Rata Pagger)</button>
        </div>`;
    }

    const anoms = DATA.numeric_anomalies || [];
    if ($("anomaliesBody")) {
      $("anomaliesBody").innerHTML = anoms
        .map(
          (a) => `<div class="anomaly-item">
            <div style="display:flex;justify-content:space-between;gap:8px;align-items:center;flex-wrap:wrap">
              <strong><code>${esc(a.anomaly_id)}</code> · ${esc(a.title)}</strong>
              <button type="button" class="ev-link-btn" data-pid="${esc(a.packet_id)}">${esc(a.packet_id)} (${esc(a.source_ref)})</button>
            </div>
            <div class="anomaly-vals">
              <div><span class="loc">Angka Tertulis Naskah:</span><br><b>${esc(a.archival_value)}</b></div>
              <div><span class="loc">Hitung Ulang / Varian:</span><br><b>${esc(a.recalculated_value)}</b></div>
            </div>
            <div class="loc"><span class="badge rstatus-${esc(a.reading_status)}">${esc(a.reading_status)}</span> · ${esc(a.delta_note)} — ${esc(a.audit_rule)}</div>
          </div>`
        )
        .join("");
    }

    const care = DATA.care_named_individuals || [];
    if ($("careBody")) {
      $("careBody").innerHTML = care
        .map(
          (c) => `<button type="button" class="care-card" data-pid="${esc(c.packet_id)}">
            <div style="display:flex;justify-content:space-between;gap:6px;align-items:center;flex-wrap:wrap">
              <code>${esc(c.year_label)} · ${esc(c.packet_id)}</code>
              <span class="badge rstatus-${esc(c.reading_status)}">${esc(c.reading_status === "HTR_DIVERIFIKASI_PENELITI" ? "DIVERIFIKASI" : "HTR_UNCHECKED")}</span>
            </div>
            <div class="care-card-title">${esc(c.name)} <span class="loc">(${esc(c.origin_or_group)})</span></div>
            <div class="loc">Istilah VOC (dikritik): <code>${esc(c.colonial_term)}</code></div>
            <div style="font-size:12px">${esc(c.agency_or_event_note)}</div>
          </button>`
        )
        .join("");
    }
  }

  const SUBALTERN_BIFURCATIONS = [
    {
      id: "SUB-1681-PETISI",
      filterGroup: "AGENSI",
      period: "1681",
      category: "Petisi Upah & Tunjangan",
      title: "Petisi Istri Pekerja Pulau Cingkuk Menentang Pemotongan Costgelt (6½ → 3½ rx)",
      trigger: "Pada 8 Mei 1681 (NA 1369_0684), istri-istri pejabat dan penambang yang dipindahkan dari Padang ke pos tambang Pulau Cingkuk mengajukan petisi tertulis karena tunjangan costgelt mereka dipotong hampir separuh (dari 6½ rx + 6 kannen seck menjadi 3½ rx) dan gaji ditahan sejak Desember 1680.",
      accounting_impact: "Menyingkap celah antara tarif resmi di Padang dengan pencairan riil di sub-pos tambang Cingkuk, sekaligus menunjukkan bagaimana ambiguitas redaksi surat Batavia dipakai pengurus lokal untuk menekan beban kas.",
      effect: "Membuka sengketa administrasi gaji antara pos induk Padang dan enklave Cingkuk-Salido sebelum integrasi paksa rekening soldij ke negotieboek (PAY-1681-01).",
      links: [
        { kind: "pid", id: "HTR-P1-02", label: "NA 1369_0684 (PAY-1681-02)" }
      ]
    },
    {
      id: "SUB-1682",
      filterGroup: "PELARIAN",
      period: "1682–1684",
      category: "Pelarian & Perlawanan Kolektif",
      title: "Pelarian 19 Budak Rote (Luto & Toeleboe) → Rezim Bounty Adat & Permukiman Maroon 7 Rumah",
      trigger: "Sepulang dari pasar Minggu Muaro Tambang (20 Sep 1682), 19 budak Rote baru (13 laki-laki, 6 perempuan) melarikan diri atas hasutan Luto (terungkap di manuskrip NA 7964_0130, tidak disebut di buku cetak Vogel); Toeleboe bertarung dengan tombak Assagay di Salido Kecil.",
      accounting_impact: "Memunculkan pos biaya berburu manusia (3 Thaler 18 Groschen per jiwa) serta pengurangan aset tenaga kerja mendadak di luar catatan buku cetak Vogel.",
      effect: "VOC menetapkan hadiah buru kepada Radja Nang Satty dan Pongolou Cauwa (mengubah relasi adat menjadi rezim pemburu bayaran), mengusulkan pemancangan kepala Toeleboe di barak untuk memutus kabar rahasia (täglich Kundschafft), dan pada 1684 tercatat permukiman maroon 7 rumah di hutan sekitar Salido.",
      links: [
        { kind: "pid", id: "HTR-VG-01", label: "HTR-VG-01 (7964_0130 Luto)" },
        { kind: "pid", id: "HTR-P1-16C", label: "HTR-P1-16C (Maroon 1684)" },
        { kind: "cid", id: "SL-L1-07", label: "SL-L1-07 (7 Rumah Maroon)" }
      ]
    },
    {
      id: "SUB-1690",
      filterGroup: "PELARIAN",
      period: "1690–1695",
      category: "Agensi Penebusan vs Pengapalan",
      title: "Penebusan Tunai 17 Budak Rote (1690) vs Pengapalan Paksa 92 Budak Eenhoorn (1695)",
      trigger: "Pemangkasan kuota budak Padang ke 50 jiwa serta pemindahan ke tambang Salido memicu inisiatif kelompok Rote pada 4 Agustus 1690.",
      accounting_impact: "Pemasukan kas penebusan tunai (50 rx untuk dewasa, 40 rx untuk anak) pada 1690 berbalik menjadi transfer nilai buku aset manusia (f 6.520:10:10 untuk 92 budak) ke Batavia pada 1695.",
      effect: "Sebanyak 17 budak Rote menebus kemerdekaan secara tunai agar tetap menetap di Pantai Barat, bertolak belakang dengan penghentian fase I tanggal 7 Januari 1695 ketika 92 budak tersehat justru dikapalkan paksa ke Batavia per Eenhoorn tanpa emansipasi.",
      links: [
        { kind: "pid", id: "HTR-ST-05", label: "HTR-ST-05 (8494_0183)" },
        { kind: "pid", id: "HTR-ST-06", label: "HTR-ST-06 (8494_0184)" },
        { kind: "pid", id: "HTR-ST-07", label: "HTR-ST-07 (11 Rote)" },
        { kind: "cid", id: "SL-L1-03", label: "SL-L1-03 (Penebusan 1690)" },
        { kind: "pid", id: "HTR-P2-08", label: "HTR-P2-08 (Eenhoorn 1695)" }
      ]
    },
    {
      id: "SUB-1691-KLEY",
      filterGroup: "MORTALITAS",
      period: "1691",
      category: "Krisis Kalori & Rekening Ongelden",
      title: "Plafon 40 lb Beras Habis 20–24 Hari → Budak Memakan Tanah Liat (Kley) & Inisiatif Tebus Diri",
      trigger: "Pada Desember 1691 (NA 8495_0137, PAY-1691-07), jatah baku Batavia sebesar 40 pon beras per bulan bagi budak tambang habis dalam 20–24 hari, memaksa para budak memakan sejenis tanah liat gunung (seker soort van kley van 't gebergte) saat paceklik.",
      accounting_impact: "Membongkar kesenjangan antara norma catuan kalori di atas kertas (PROVISIE_NATURA) dan kelangsungan hidup biologis pekerja di lubang galian, bersamaan dengan evaluasi rekening ongelden saat penarikan Van Werdinghoff.",
      effect: "Krisis pangan tersebut mendorong sejumlah budak dari berbagai asal mengajukan permohonan menebus diri dengan uang tunai, sebelum penutupan sementara fase I tiga tahun kemudian.",
      links: [
        { kind: "pid", id: "HTR-P2-07", label: "NA 8495_0136/0137 (Kley 1691)" }
      ]
    },
    {
      id: "SUB-1728-1782-EMANSIPASI",
      filterGroup: "AGENSI",
      period: "1728–1782",
      category: "Jerat Rentenir Upah & Emansipasi Testamentaria",
      title: "Bunga Rentenir Mettenius (1728) → Ancaman Eksodus Nagari hingga Emansipasi Dina van Padang (1782)",
      trigger: "Pada 3 Apr 1728 (NA 8519_0066, VOC-MC-04), Bergmeester Nicolaus Mettenius memungut bunga 8 stuivers per 1 rijksdaalder/bulan (~16,7%) atas pinjaman upah kuli lokal (huurlingen); di jalur panjang pasca-tambang, budak perempuan asal Padang menuntut pembebasan hukum lewat wasiat (NA 6854_0765).",
      accounting_impact: "Menghubungkan manipulasi kostgeld rolle (1/8 rd/hari untuk 4 budak Nias lemah, PAY-1728-14) dengan pembebanan biaya akta emansipasi dan bekal 25 rx ke atas harta peninggalan Volkman bagi Dina van Padang di Ambon (1782/1784).",
      effect: "Pemerasan upah di Salido dikhawatirkan inspeksi bakal mengosongkan nagari sekitar (de geheele negorije welhaast souden de peupleeren), sementara jalur diaspora hingga Ambon dan Batavia merekam perlawanan hukum melalui akta emansipasi berbiaya.",
      links: [
        { kind: "cid", id: "SL-L2-17", label: "SL-L2-17 (Dina van Padang 1782)" },
        { kind: "cid", id: "SL-L2-16", label: "SL-L2-16 (Diana Batavia)" }
      ]
    },
    {
      id: "SUB-1733-BAROS",
      filterGroup: "STRUKTUR",
      period: "1733–1734",
      category: "Perubahan Sistem Kerja VOC",
      title: "Pelarian Lintas-Laut 7 Budak Nias (Silen & Tintinde) → Henti Budak Baros & Sewa 10 Vrije Niassers",
      trigger: "Kelompok 7 budak pembakaran kapur asal Nias (Silen alias Badjiloe dan Tintinde) membunuh mandor Belanda serta pelaut di Eijland de Keijser (1733) lalu membajak perahu kembali ke Nias.",
      accounting_impact: "Menghentikan pos pengeluaran pembelian budak tetap di Baros dan menggantinya dengan pos upah sewa tenaga kerja merdeka (vrije Niassers) di bawah mandor merdeka.",
      effect: "Dari 30 budak di Baros (12 kabur, 14 mati), tersisa hanya 4 orang. Melalui Resolusi 23 Okt / 15 Des 1733, Dewan Padang menghentikan pengiriman budak ke Baros dan memberi izin menyewa 10 orang Nias merdeka.",
      links: [
        { kind: "vid", id: "RVJ-04", label: "RVJ-04 (Silen 8528_0028)" },
        { kind: "vid", id: "RVJ-05", label: "RVJ-05 (Vrije Niassers)" },
        { kind: "vid", id: "RVJ-06", label: "RVJ-06 (Tintinde)" },
        { kind: "cid", id: "SL-L3-12", label: "SL-L3-12 (Baros 1733)" }
      ]
    },
    {
      id: "SUB-1733-SALIDO",
      filterGroup: "STRUKTUR",
      period: "1733–1734",
      category: "Sabotase & Konflik Yurisdiksi",
      title: "Sabotase Pembakaran Pekerja Melayu & Pemberat 50 Pon → Benturan Dewan Padang vs Salido",
      trigger: "Dakwaan pembakaran rumah Opperhooft Tambang Salido oleh buruh upahan Melayu (Soetan Radja Odaro/Canoen, Radja Gumojang, Soetan Bano); di bawah siksaan pemberat kaki 50 pon, pengakuan dicabut, sementara Mansslaven VOC dipaksa menjadi algojo.",
      accounting_impact: "Menampakkan biaya kontrol kekerasan yudisial dan perpecahan otoritas pemeriksaan antara buku pos Padang dan administrasi otonom Tambang Salido pada saat beban 1733 mencapai f 171.441:14:8.",
      effect: "Dewan Padang (4 Des 1733) mencurigai keabsahan pemeriksaan dan meminta penyerahan tahanan serta berkas, tetapi perwira Tambang Salido menolaknya secara resmi (GM IX) — membelah yurisdiksi peradilan internal VOC.",
      links: [
        { kind: "vid", id: "RVJ-01", label: "RVJ-01 (Bakar Salido)" },
        { kind: "vid", id: "RVJ-02", label: "RVJ-02 (Pemberat 50 pon)" },
        { kind: "vid", id: "RVJ-03", label: "RVJ-03 (Konflik GM IX)" }
      ]
    },
    {
      id: "SUB-1732-1738",
      filterGroup: "MORTALITAS",
      period: "1732–1738",
      category: "Mortalitas → Relokasi & Likuidasi",
      title: "Kematian Massal Budak Madagaskar → Pindah RS ke Tambang (1733), 20 Akta Visum, & Tutup 1738",
      trigger: "Mortalitas beruntun kapal Binnewijsend (190 → 151), 't Huijs ten Donk (208 → 201), dan 24 jiwa (kematian & pelarian) dalam 20 akta visum notarial menjelang akhir operasi (8 Okt 1736 – 10 Des 1737).",
      accounting_impact: "Melahirkan 20 akta visum notarial sebagai instrumen penghapusan buku aset manusia (afschrijving), menyumbang lonjakan beban tutup buku 1733 (f 171.441:14:8) hingga penutupan lastpost 1737/38 (f 40.635:1:-).",
      effect: "Memaksa relokasi Rumah Sakit utama dari Pulau Cingkuk ke kompleks tambang (20 Des 1733) dan menyusutkan tenaga kerja hingga evakuasi 172 budak (De Boot) + 67 (Padang) pada 26 Jan 1738 serta sewa huurlingen Kroonenburg (1739).",
      links: [
        { kind: "pid", id: "HTR-P2-14", label: "HTR-P2-14 (Binnewijsend)" },
        { kind: "mid", id: "MC-DOCX1733-HUIJS-TEN-DONK", label: "MC-DOCX1733 (201/208)" },
        { kind: "pid", id: "HTR-P3-13", label: "HTR-P3-13 (36 Visum)" },
        { kind: "pid", id: "HTR-P3-11", label: "HTR-P3-11 (172 De Boot)" },
        { kind: "pid", id: "HTR-P3-08", label: "HTR-P3-08 (67 Padang)" }
      ]
    },
    {
      id: "SUB-1736-1757",
      filterGroup: "PELARIAN",
      period: "1736–1757",
      category: "Ruang Marronage & Lintas-Etnis",
      title: "Pelarian Lintas-Etnis (Oeijlo–Kielie) & Tragedi Penolakan Kabur 3 Budak Nias (1757)",
      trigger: "Persekongkolan pelarian lintas-etnis Tionghoa–Melayu (Oeijlo & Kielie Mantarie, 1736) serta pembunuhan 3 budak Nias (Siontong, Sifolalah, Tilida, 1757) yang menolak dibujuk lari oleh Simadang dkk.",
      accounting_impact: "Menunjukkan biaya kehilangan aset manusia di luar galian tambang dan pengetatan pengawasan hukum Raad van Justitie Padang atas mobilitas lintas batas pos.",
      effect: "Membentuk yurisprudensi gradasi hukuman antara penggagas dan penunjuk jalan di Raad van Justitie Padang sekaligus memperlihatkan bahwa pelarian bukanlah pilihan seragam, melainkan arena ketegangan antarkelompok.",
      links: [
        { kind: "vid", id: "RVJ-13", label: "RVJ-13 (Oeijlo & Kielie)" },
        { kind: "vid", id: "RVJ-21", label: "RVJ-21 (3 Budak Nias)" },
        { kind: "vid", id: "RVJ-22", label: "RVJ-22 (Simaloua & Gisouw)" }
      ]
    },
    {
      id: "SUB-1733-BROEG",
      filterGroup: "MORTALITAS",
      period: "24 Feb 1733",
      category: "Wasiat Pekerja Tambang (Testamenten)",
      title: "Wasiat Bergwercker Jacob Broeg van Siefshooven di Kapal Meijenberg (NA 6880_0701–0709)",
      trigger: "Jacob Broeg van Siefshooven, pekerja tambang (bergwercker) dalam dinas VOC, jatuh sakit dalam pelayaran pulang di kapal Meijenberg dari Batavia menuju Tanjung Harapan (24 Feb 1733).",
      accounting_impact: "Memperlihatkan jalur akuntansi personel Eropa tambang di luar pos Pantai Barat: wasiat kapal dicatat oleh boekhouder Christoffel Hentzl agar penyelesaian upah (soldij) dan warisan tidak tertahan di rekening terbuka VOC.",
      effect: "Menyediakan pembanding langsung antara perlakuan hukum-akuntansi bagi pekerja tambang Eropa yang berhak mewariskan harta (6880_0701–0709) dengan pencatatan budak tambang sebagai roerende goederen (HTR_UNCHECKED, menunggu cek citra).",
      links: [
        { url: "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@6880/file/NL-HaNA_1.04.02_6880_0701", label: "Scan NA 6880_0701" }
      ]
    },
    {
      id: "SUB-1778-DIANA",
      filterGroup: "PENEBUSAN",
      period: "1778 (Testamenten)",
      category: "Emansipasi Wasiat (Diana / Padang)",
      title: "Pembebasan & Legasi 100 Rijksdaalder dalam Wasiat Godefridus Weyerman (NA 6847_0829–0830)",
      trigger: "Mantan Gouverneur titulair & Commandeur Malabar Godefridus Weyerman menyusun wasiat di Batavia yang melegasikan 50 rijksdaalder masing-masing (total 100 rx) serta akta emansipasi bagi Diana dan pasangannya (6847_0830).",
      accounting_impact: "Mengikat pelaksana wasiat (boedel) untuk menerbitkan emancipatiebrieven dalam 6 minggu pasca-wafat dan menyalurkan dana tunai bertahan hidup sesuai resolusi manumisi Batavia 1766 & 1773.",
      effect: "Membuka jejak mobilitas diaspora perempuan asal Padang di jaringan rumah tangga elite VOC Batavia; status bacaan HTR masih memerlukan pemeriksaan visual langsung atas penyebutan asal Padang pada 6847_0829–0830.",
      links: [
        { url: "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@6847/file/NL-HaNA_1.04.02_6847_0829", label: "Scan NA 6847_0829" },
        { url: "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@6847/file/NL-HaNA_1.04.02_6847_0830", label: "Scan NA 6847_0830" }
      ]
    },
    {
      id: "SUB-1782-DINA",
      filterGroup: "PENEBUSAN",
      period: "27 Nov 1782 / Jun 1784",
      category: "Emansipasi Wasiat (Dina van Padang)",
      title: "Pembebasan Dina van Padang & Legasi 25 Rijksdaalder di Amboina (NA 6854_0765)",
      trigger: "Herman Gustaaff Coenraad Volkman (Baas der Huijstimmerlieden di Kastil Nieuw Victoria, Amboina) mewasiatkan pembebasan bagi 'de slavinne genaamt Dina van Padang' (27 Nov 1782, dibuka Jun 1784).",
      accounting_impact: "Biaya penerbitan emancipatiebrieff dibebankan langsung ke harta warisan (nalatenschap), ditambah legasi tunai 25 rijksdaalder untuk Dina van Padang.",
      effect: "Menunjukkan sebaran diaspora perempuan asal Padang hingga ke Maluku pada akhir abad ke-18 serta mekanisme hukum perdata VOC dalam membiayai biaya administrasi emansipasi dari boedel (HTR_UNCHECKED, menunggu cek citra).",
      links: [
        { url: "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@6854/file/NL-HaNA_1.04.02_6854_0765", label: "Scan NA 6854_0765" }
      ]
    },
    {
      id: "SUB-1733-PAGGER9372",
      filterGroup: "PERLAWANAN",
      period: "1733–1735",
      category: "Kebakaran Tambang & Pembobolan Pagger",
      title: "Kebakaran Tambang 7 Maret 1733, Mantan Pongal Cawal Jamporna Manad, & Pengakuan Pagger (NA 9372)",
      trigger: "Kebakaran di Tambang Salido (7 Mar 1733) memicu kesaksian 2 budak Malabar (Nagappa, Carpa), Ranca van Macassar (9372_0237), pengakuan masuknya aktor Melayu—Sutan Rajo Bano (HTR: Joetam/saetam Radja bano), Radja Mare / Rajo Marah (HTR: Radja Marc/Mare), Radja Gumayang (HTR: Radja Gumajang), Sipinge [?], serta penyebutan Soetan Barat, Mananti Pier, Jndje Plouwan (0258)—ke pagger, serta penahanan mantan Pongal Cawal Jamporna Manad (9372_0195).",
      accounting_impact: "Mengganggu kontinuitas produksi pasca-pembelian 190 budak Madagaskar (1732) dan memaksa Dewan Tambang (Willem Maurits Bruynink) menggelar Vergadering van Justitie langsung di tambang (19 Des 1734, 9372_0079).",
      effect: "Menunjukkan bahwa batas pagar tambang (pagger) dan struktur pengamanan lokal (Pongal Cawal) bersifat berpori terhadap persekutuan maupun perselisihan internal di sekitar kompleks tambang (HTR_UNCHECKED, menunggu cek citra).",
      links: [
        { url: "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@9372/file/NL-HaNA_1.04.02_9372_0195", label: "Scan NA 9372_0195" },
        { url: "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@9372/file/NL-HaNA_1.04.02_9372_0237", label: "Scan NA 9372_0237" },
        { url: "https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@9372/file/NL-HaNA_1.04.02_9372_0243", label: "Scan NA 9372_0243" }
      ]
    }
  ];

  function renderSubalternBifurcations() {
    const host = $("subalternBifurcationBody");
    if (!host) return;
    const rows = SUBALTERN_BIFURCATIONS.filter(
      (item) => state.subalternFilter === "ALL" || item.filterGroup === state.subalternFilter
    );
    if ($("subalternMeta")) {
      $("subalternMeta").textContent = `${rows.length} dari ${SUBALTERN_BIFURCATIONS.length} rantai bifurkasi`;
    }
    host.innerHTML = rows.map((item) => {
      const btns = item.links
        .map((lnk) =>
          lnk.url
            ? `<a class="ev-link-btn" href="${esc(lnk.url)}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;display:inline-block">${esc(lnk.label)} ↗</a>`
            : `<button type="button" class="ev-link-btn" data-${esc(lnk.kind)}="${esc(lnk.id)}">${esc(lnk.label)}</button>`
        )
        .join("");
      return `<article class="subaltern-bif-card">
        <div class="subaltern-bif-head">
          <code>${esc(item.period)} · ${esc(item.id)}</code>
          <span class="badge">${esc(item.category)}</span>
        </div>
        <div class="subaltern-bif-title">${esc(item.title)}</div>
        <div class="subaltern-bif-chain">
          <div><strong>1. Pemicu dari bawah:</strong> ${esc(item.trigger)}</div>
          <div><strong>2. Dampak pembukuan &amp; aturan VOC:</strong> ${esc(item.accounting_impact || "—")}</div>
          <div><strong>3. Efek struktural jangka panjang:</strong> ${esc(item.effect)}</div>
        </div>
        <div class="subaltern-bif-links">${btns}</div>
      </article>`;
    }).join("");
  }

  function populateHtrPhases() {
    const sel = $("htrPhaseSelect");
    if (!sel || !DATA) return;
    const prev = state.htrPhase;
    const phases = Array.from(new Set((DATA.htr_packets || []).map((p) => p.phase).filter(Boolean)));
    sel.innerHTML = `<option value="ALL">Semua Fase &amp; Tema (${phases.length})</option>` +
      phases.map((ph) => `<option value="${esc(ph)}">${esc(ph)}</option>`).join("");
    if (prev !== "ALL" && phases.includes(prev)) {
      sel.value = prev;
    } else {
      state.htrPhase = "ALL";
      sel.value = "ALL";
    }
  }

  function setHtrOpsiFilter(opsiKey) {
    state.htrOpsi = opsiKey;
    document.querySelectorAll("#htrOpsiFilters .seg-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.hop === opsiKey);
    });
    renderHtrPackets();
  }

  function renderHtrPackets() {
    const bodyEl = $("htrTableBody");
    if (!bodyEl) return;
    const all = DATA.htr_packets || [];
    const q = state.htrSearch.trim().toLowerCase();
    const chip = $("htrInvChip");
    if (chip) {
      if (state.htrInventoryFilter) {
        chip.hidden = false;
        chip.innerHTML = `Filter inv.nr. <b>${esc(state.htrInventoryFilter)}</b> <button type="button" id="btnClearHtrInv" title="Hapus filter inventaris">✕</button>`;
      } else {
        chip.hidden = true;
        chip.innerHTML = "";
      }
    }

    const bannerEl = $("htrOpsiBanner");
    if (bannerEl) {
      if (state.htrOpsi === "ALL") {
        bannerEl.hidden = true;
        bannerEl.innerHTML = "";
      } else if (state.htrOpsi === "OPSI_A") {
        bannerEl.hidden = false;
        bannerEl.innerHTML = `<div><strong>Opsi A Aktif · Ekstraksi OBP Padat &amp; Sapu Bersih GT PAGE XML:</strong> Menampilkan <b>28 paket <code>HTR-OBP-*</code></b> (termasuk jilid target <code>8518</code>, <code>8511</code>, <code>8364</code>, <code>7619</code>, <code>8537</code>, <code>8529</code>, <code>8538</code>, <code>8541</code>) + <b>17 paket <code>GT_PAGEXML_NA</code></b> (<code>7964</code>, <code>8536</code>, dll.).</div>
        <div><button type="button" class="ev-link-btn" data-hop-reset="ALL">Tampilkan Semua 237</button></div>`;
      } else if (state.htrOpsi === "OPSI_B") {
        bannerEl.hidden = false;
        bannerEl.innerHTML = `<div><strong>Opsi B Aktif · Kolasi Transkribus &amp; Uji Silang Korpus Cetak:</strong> Mencakup <code>HTR-BGT-01/02</code> (<code>8488_p396-397_transkribus.md</code>) serta paket <code>HTR_UNCHECKED</code> dengan rujukan silang GM/DR/PB/Vogel &amp; <code>salido_mine_economics_extraction.csv</code>.</div>
        <div><button type="button" class="ev-link-btn" id="btnJumpOpsiBEcon">Buka Tabel Uji Silang &amp; Ekonomi ↗</button></div>`;
      } else if (state.htrOpsi === "OPSI_C") {
        bannerEl.hidden = false;
        bannerEl.innerHTML = `<div><strong>Opsi C Aktif · Ekstraksi 35 Jilid <i>Oost-Indische Testamenten</i> (14 Paket + Koreksi Arsip):</strong> Memisahkan Kategori C1 (Lokal SWK: Pulau Cingkuk/Padang termasuk revisi <i>Ida Bela Griese &times; Thomas van Kempen Jansz.</i>) dan Kategori C2 (Diaspora SWK di Batavia), sambil mengeluarkan berkas luar wilayah <code>6849_0421</code>.</div>
        <div style="display:flex;gap:6px;flex-wrap:wrap">
          <button type="button" class="ev-link-btn" id="btnJumpOpsiCMatrix">39 Jilid di Matriks NA ↗</button>
          <button type="button" class="ev-link-btn" id="btnJumpOpsiCLapis4">12 Kasus di 4 Lapis ↗</button>
        </div>`;
      }
    }

    const rows = all.filter((p) => {
      if (!state.showHtr && p.reading_status === "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI") return false;
      if (state.htrOpsi === "OPSI_A") {
        if (p.reading_status !== "GT_PAGEXML_NA" && !p.packet_id.startsWith("HTR-OBP-")) return false;
      } else if (state.htrOpsi === "OPSI_B") {
        const isBgt = p.packet_id.startsWith("HTR-BGT-");
        const isUncheckedWithRefs =
          p.reading_status === "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI" &&
          (p.printed_cross_refs || "").trim().length > 0;
        if (!isBgt && !isUncheckedWithRefs) return false;
      } else if (state.htrOpsi === "OPSI_C") {
        if (!p.packet_id.startsWith("HTR-TST-")) return false;
      }
      if (state.htrInventoryFilter && p.inventory !== state.htrInventoryFilter) return false;
      if (state.htrStatus !== "ALL" && p.reading_status !== state.htrStatus) return false;
      if (state.htrPhase !== "ALL" && p.phase !== state.htrPhase) return false;
      if (q) {
        const hay = `${p.packet_id} ${p.inventory} ${p.scan} ${p.date_label} ${p.phase} ${p.bab4_subchapter} ${p.ce_dimension} ${p.verbatim_quote} ${p.translation_id} ${p.critical_accounting_note} ${p.numeric_or_reading_flag}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("htrMeta").textContent = `${rows.length} dari ${all.length} paket`;
    if (!rows.length) {
      bodyEl.innerHTML = `<tr><td colspan="5" class="muted">Tidak ada paket HTR/GT yang cocok pada tapis saat ini.</td></tr>`;
      return;
    }

    bodyEl.innerHTML = rows
      .map((p) => {
        const active = state.selectedId === p.packet_id ? "active" : "";
        const flagHtml = p.numeric_or_reading_flag
          ? `<div class="loc" style="margin-top:4px"><code>${highlight(p.numeric_or_reading_flag, state.htrSearch)}</code></div>`
          : "";
        return `<tr class="clickable ${active}" data-pid="${esc(p.packet_id)}">
          <td><code>${highlight(p.packet_id, state.htrSearch)}</code><div style="margin-top:3px"><strong>${highlight(p.date_label, state.htrSearch)}</strong></div><div class="loc">${esc(p.bab4_subchapter)}</div></td>
          <td>
            <strong>inv. ${highlight(p.inventory, state.htrSearch)}_${highlight(p.scan, state.htrSearch)}</strong>
            <div style="margin-top:4px"><span class="badge rstatus-${esc(p.reading_status)}">${esc(p.reading_status)}</span></div>
            <div class="loc">${esc(p.source_layer)}</div>
          </td>
          <td><div>${esc(p.phase)}</div><div class="loc"><code>${esc(p.ce_dimension)}</code></div></td>
          <td>
            <div>${highlight(p.translation_id, state.htrSearch)}</div>
            <div class="loc" style="margin-top:4px">${highlight(p.critical_accounting_note, state.htrSearch)}</div>
            ${flagHtml}
          </td>
          <td><p class="quote">"${highlight(p.verbatim_quote, state.htrSearch)}"</p><div class="loc">${esc(p.extract_file)}:${p.line_start}-${p.line_end}</div></td>
        </tr>`;
      })
      .join("");
  }

  function showHtrPacketSource(pid) {
    const p = (DATA.htr_packets || []).find((x) => x.packet_id === pid);
    if (!p) return;
    const warn =
      p.reading_status === "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI"
        ? `<div class="source-warn"><b>HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI:</b> Teks mesin mentah NA 1.04.02; wajib cek citra pindai asli sebelum diperlakukan sebagai pembacaan final.</div>`
        : p.reading_status === "GT_PAGEXML_NA"
          ? `<div class="source-verified"><b>GT_PAGEXML_NA:</b> Transkripsi acuan pelatihan <i>Ground Truth PAGE XML</i> NA / GLOBALISE.</div>`
          : `<div class="source-verified"><b>HTR_DIVERIFIKASI_PENELITI:</b> Telah diperiksa bernomor baris dan disilangkan peneliti lintas inventaris.</div>`;

    const html = `
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
        <code>${esc(p.packet_id)}</code>
        <span class="badge rstatus-${esc(p.reading_status)}">${esc(p.reading_status)}</span>
      </div>
      ${warn}
      <div class="source-kv"><strong>Inventaris &amp; Scan:</strong> <code>NL-HaNA 1.04.02 ${esc(p.inventory)}_${esc(p.scan)}</code><br><strong>Tanggal:</strong> ${esc(p.date_label)}<br><strong>Fase / Sub-bab:</strong> ${esc(p.phase)} · ${esc(p.bab4_subchapter)} · <code>${esc(p.ce_dimension)}</code></div>
      <div class="source-kv"><strong>Terjemahan Setia:</strong> ${esc(p.translation_id)}<br><strong>Analisis Akuntansi Kritis:</strong> ${esc(p.critical_accounting_note)}</div>
      ${p.numeric_or_reading_flag ? `<div class="source-kv"><strong>Penanda Numerik/Filologi:</strong> <code>${esc(p.numeric_or_reading_flag)}</code></div>` : ""}
      ${p.printed_cross_refs ? `<div class="source-kv"><strong>Rujukan Silang:</strong> <span class="loc">${esc(p.printed_cross_refs)}</span></div>` : ""}
      <div class="source-quote">"${esc(p.verbatim_quote)}"</div>
      <div class="loc">Berkas: <code>${esc(p.extract_file)}:${p.line_start}-${p.line_end}</code></div>`;
    openSourcePanel(
      p.packet_id,
      `${p.packet_id} · inv. ${p.inventory}_${p.scan}`,
      html,
      `NL-HaNA 1.04.02 inv.nr. ${p.inventory} scan ${p.scan} (${p.date_label}) [${p.extract_file}:${p.line_start}-${p.line_end}]`
    );
  }

  function renderMatriksNa() {
    const subNa = $("subMatriksNa");
    const subGl = $("subGlosarium");
    if (subNa && subGl) {
      subNa.hidden = state.matriksSubView !== "na";
      subGl.hidden = state.matriksSubView !== "glossary";
    }
    if (!$("matriksBody")) return;

    const all = DATA.inventory_matrix || [];
    const outsideRows = all.filter((m) => m.local_status === "TIDAK_TERSEDIA_LOKAL");
    if ($("outsideBatchBox")) {
      $("outsideBatchBox").innerHTML =
        `<strong>Celah Arsip di Luar Batch HTR Lokal <code>7527–9540</code> (${outsideRows.length} Inventaris NA):</strong> ` +
        `Tidak dikutip secara <i>verbatim</i> langsung sebagai teks HTR; diakses lewat jembatan sumber lokal teraudit. Klik chip untuk rincian jembatan:` +
        `<div class="gap-chips">${outsideRows
          .map((m) => `<button type="button" class="ev-link-btn" data-inv="${esc(m.inventory)}">inv. ${esc(m.inventory)} (${esc(m.year_range)})</button>`)
          .join("")}</div>`;
    }

    const q = state.matriksSearch.trim().toLowerCase();
    const rows = all.filter((m) => {
      if (state.matriksLocalStatus !== "ALL" && m.local_status !== state.matriksLocalStatus) return false;
      if (state.matriksPriority !== "ALL" && m.priority_bab4 !== state.matriksPriority) return false;
      if (state.matriksActivity !== "ALL" && m.activity_status !== state.matriksActivity) return false;
      if (q) {
        const hay = `${m.inventory} ${m.archive_series} ${m.priority_bab4} ${m.year_range} ${m.phase} ${m.sample_key_scans} ${m.local_bridge_or_notes}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("matriksMeta").textContent = `${rows.length} dari ${all.length} inventaris`;
    if (!rows.length) {
      $("matriksBody").innerHTML = `<tr><td colspan="5" class="muted">Tidak ada inventaris NA yang cocok.</td></tr>`;
      return;
    }

    const packetInvSet = new Set((DATA.htr_packets || []).map((p) => p.inventory));
    $("matriksBody").innerHTML = rows
      .map((m) => {
        const active = state.selectedId === `INV-${m.inventory}` ? "active" : "";
        const pktBtn = packetInvSet.has(m.inventory)
          ? `<button type="button" class="ev-link-btn" data-jump-inv="${esc(m.inventory)}">Lihat paket inv. ${esc(m.inventory)}</button>`
          : "";
        return `<tr class="clickable ${active}" data-inv="${esc(m.inventory)}">
          <td><strong><code>inv. ${highlight(m.inventory, state.matriksSearch)}</code></strong><div class="loc">${esc(m.archive_series)}</div><div class="loc">${highlight(m.year_range, state.matriksSearch)} · ${esc(m.phase)}</div></td>
          <td>
            <span class="badge lstatus-${esc(m.local_status)}">${esc(m.local_status)}</span>
            <div class="loc" style="margin-top:4px"><b>${esc(m.priority_bab4)}</b></div>
          </td>
          <td class="num"><b>${m.total_scans}</b> scan<div class="loc">${m.gt_pagexml_scans} GT XML</div></td>
          <td class="num">${m.salido_scans} Salido<div class="loc">${m.mine_enclave_scans} tambang · ${m.salido_slave_scans} budak</div></td>
          <td>
            <code>${esc(m.activity_status)}</code>
            ${m.sample_key_scans ? `<div class="loc">Scan kunci: <code>${esc(m.sample_key_scans)}</code></div>` : ""}
            ${m.local_bridge_or_notes ? `<div style="margin-top:3px">${highlight(m.local_bridge_or_notes, state.matriksSearch)}</div>` : ""}
            ${pktBtn}
          </td>
        </tr>`;
      })
      .join("");
  }

  function showInventorySource(invNo) {
    const m = (DATA.inventory_matrix || []).find((x) => x.inventory === invNo);
    if (!m) return;
    const isGap = m.local_status === "TIDAK_TERSEDIA_LOKAL";
    const warn = isGap
      ? `<div class="source-warn"><b>DI LUAR BATCH LOKAL (7527–9540):</b> Citra dan HTR bundel <code>inv.nr. ${esc(m.inventory)}</code> belum tersedia lokal; gunakan jembatan sumber tertera dan hindari kutipan langsung atas nama bundel ini.</div>`
      : `<div class="source-verified"><b>TERSEDIA LOKAL:</b> <code>${m.total_scans}</code> scan total (${m.gt_pagexml_scans} GT PAGE XML) telah dipetakan dalam batch lokal.</div>`;
    const relatedPkts = (DATA.htr_packets || []).filter((p) => p.inventory === m.inventory);
    const pktHtml = relatedPkts.length
      ? `<div class="source-kv"><strong>Paket Ekstrak Lokal (${relatedPkts.length}):</strong><br>${relatedPkts
          .slice(0, 8)
          .map((p) => `<button type="button" class="ev-link-btn" data-pid="${esc(p.packet_id)}">${esc(p.packet_id)} (${esc(p.scan)})</button>`)
          .join("")}</div>`
      : "";
    const html = `
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
        <code>NL-HaNA 1.04.02 inv.nr. ${esc(m.inventory)}</code>
        <span class="badge lstatus-${esc(m.local_status)}">${esc(m.local_status)}</span>
      </div>
      ${warn}
      <div class="source-kv"><strong>Seri &amp; Tahun:</strong> ${esc(m.archive_series)} · ${esc(m.year_range)}<br><strong>Prioritas / Fase:</strong> ${esc(m.priority_bab4)} · ${esc(m.phase)}<br><strong>Aktivitas:</strong> <code>${esc(m.activity_status)}</code></div>
      <div class="source-kv"><strong>Statistik Pindai:</strong> Total <b>${m.total_scans}</b> · GT XML <b>${m.gt_pagexml_scans}</b> · Salido <b>${m.salido_scans}</b> · Tambang <b>${m.mine_enclave_scans}</b> · Ko-okurensi Budak <b>${m.salido_slave_scans}</b></div>
      ${m.sample_key_scans ? `<div class="source-kv"><strong>Contoh Scan Kunci:</strong> <code>${esc(m.sample_key_scans)}</code></div>` : ""}
      ${m.local_bridge_or_notes ? `<div class="source-quote">${esc(m.local_bridge_or_notes)}</div>` : ""}
      ${pktHtml}`;
    openSourcePanel(
      `INV-${m.inventory}`,
      `inv.nr. ${m.inventory} (${m.year_range})`,
      html,
      `NL-HaNA 1.04.02 inv.nr. ${m.inventory} [${m.local_status}]`
    );
  }

  function renderGlossary() {
    const listEl = $("glossaryList");
    if (!listEl) return;
    const wntItems = (GLOSSARY.dutch_wnt_entries || []).map((w) => {
      const firstEntry = (w.entries && w.entries[0]) || {};
      return {
        kind: "WNT",
        lemma: w.modern_lemma || "",
        forms: w.archival_forms || "",
        status: w.status || "FOUND_WNT",
        note: w.bab4_note || "",
        excerpt: firstEntry.definition_excerpt || "",
        meta: firstEntry.woordsoort ? `${firstEntry.lemma || ""} (${firstEntry.woordsoort})` : "",
        url: firstEntry.url || ""
      };
    });
    const techItems = (GLOSSARY.non_wnt_german_and_technical_terms || []).map((t) => ({
      kind: "TECH",
      lemma: t.term || "",
      forms: t.archival_variants || "",
      status: t.status || "NON_WNT_TECHNICAL",
      note: t.meaning_id || "",
      excerpt: "",
      meta: t.source || "",
      url: ""
    }));
    const all = [...wntItems, ...techItems];
    const q = state.glossarySearch.trim().toLowerCase();
    const rows = all.filter((item) => {
      if (state.glossaryKind !== "ALL" && item.kind !== state.glossaryKind) return false;
      if (q) {
        const hay = `${item.lemma} ${item.forms} ${item.note} ${item.excerpt} ${item.meta}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("glossaryMeta").textContent = `${rows.length} dari ${all.length} lema`;
    if (!rows.length) {
      listEl.innerHTML = `<div class="muted">Tidak ada istilah glosarium yang cocok.</div>`;
      return;
    }

    listEl.innerHTML = rows
      .map((item) => {
        const urlLink = item.url ? `<a class="loc" href="${esc(item.url)}" target="_blank" rel="noopener">WNT IVdNT ↗</a>` : "";
        return `<article class="glossary-card">
          <div class="glossary-head">
            <span class="glossary-lemma">${highlight(item.lemma, state.glossarySearch)}</span>
            <span class="badge layer-${item.kind === "WNT" ? "CD_CETAK" : "VOC_7964_DOCX"}">${esc(item.status)}</span>
          </div>
          <div class="loc">Bentuk arsip: <code>${highlight(item.forms, state.glossarySearch)}</code></div>
          <div>${highlight(item.note, state.glossarySearch)}</div>
          ${item.excerpt ? `<div class="glossary-excerpt">${highlight(item.excerpt, state.glossarySearch)}</div>` : ""}
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:auto;padding-top:4px">
            <span class="loc">${esc(item.meta)}</span>
            <div style="display:flex;gap:8px;align-items:center">
              ${urlLink}
              <button type="button" class="ev-link-btn" data-jump-term="${esc(item.lemma)}">Cari di HTR</button>
            </div>
          </div>
        </article>`;
      })
      .join("");
  }

  function renderCorpusTable() {
    const q = state.corpusSearch.trim().toLowerCase();
    const rows = DATA.evidence.filter((e) => {
      if (!layerAllowed(e.source_layer)) return false;
      if (state.layer !== "ALL" && e.source_layer !== state.layer) return false;
      if (state.origin !== "ALL" && e.origin_group !== state.origin) return false;
      if (q) {
        const hay = `${e.evidence_id} ${e.verbatim_quote} ${e.analytical_summary} ${e.source_citation} ${e.place_context}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("corpusMeta").textContent = `${rows.length} dari ${DATA.evidence.length} baris`;
    $("evidenceBody").innerHTML = rows
      .map((e) => {
        const active = state.selectedId === e.evidence_id ? "active" : "";
        return `<tr class="clickable ${active}" data-eid="${esc(e.evidence_id)}">
          <td><strong>${esc(e.year)}</strong><div class="loc">${esc(e.date_label)}</div><div class="loc">${esc(e.date_type)}</div></td>
          <td><span class="badge layer-${esc(e.source_layer)}">${esc(e.source_layer)}</span><div class="loc">${esc(e.verification_status)}</div></td>
          <td><code>${esc(e.origin_group)}</code><div class="loc">${highlight(e.place_context, state.corpusSearch)}</div></td>
          <td>${highlight(e.analytical_summary, state.corpusSearch)}<div class="loc"><b>${esc(e.headcount_note)}</b></div></td>
          <td><p class="quote">"${highlight(e.verbatim_quote, state.corpusSearch)}"</p><div class="loc">${esc(e.source_citation)} · ${esc(e.file_path)}:${e.line_start}-${e.line_end}</div></td>
        </tr>`;
      })
      .join("");
  }

  function renderLapis4() {
    const s4 = DATA.settlement_4layers;
    if (!s4 || !$("lapis4Cards")) return;

    const layers = s4.layers || [];
    const pathways = s4.pathways || [];
    const gaps = s4.structural_gaps || [];
    const allCases = s4.cases || [];

    $("lapis4Cards").innerHTML = layers
      .map((l) => {
        const active = String(state.lapis4Layer) === String(l.layer_num) ? "active" : "";
        return `<button type="button" class="lapis-card epi-${esc(l.epistemic_status)} ${active}" data-lnum="${esc(l.layer_num)}">
          <div class="lapis-card-top">
            <span class="badge epi-${esc(l.epistemic_status)}">${esc(l.epistemic_status)}</span>
            <span class="mono-meta">${l.case_count} berkas</span>
          </div>
          <div class="lapis-card-title">${esc(l.title)}</div>
          <div class="lapis-card-sub">${esc(l.summary)}</div>
        </button>`;
      })
      .join("");

    $("lapis4Pathways").innerHTML =
      `<span class="ev-legend-title">5 Jalur Penetapan</span>` +
      pathways
        .map((p) => {
          const active = state.lapis4Pathway === p.pathway_code ? "active" : "";
          return `<button type="button" class="pathway-chip ${active}" data-pway="${esc(p.pathway_code)}" title="${esc(p.summary)}">
            <strong>${esc(p.title)}</strong> <span>(${esc(p.period)} · ${p.case_count})</span>
          </button>`;
        })
        .join("");

    const showGap = state.lapis4Layer === "ALL" || String(state.lapis4Layer) === "4";
    $("lapis4BoundaryNote").hidden = !showGap;
    if (showGap) {
      $("lapis4BoundaryNote").innerHTML =
        `<strong>Batas Bukti Lapis 4 (Transparansi Anti-Overklaim):</strong> ` +
        `Belum ditemukan akta pernikahan formal antara eks-budak Tambang Salido dengan anggota suku adat Minangkabau di Nagari Salido pada korpus 1670–1738:` +
        `<ul class="plain-list">${gaps.map((g) => `<li>${esc(g)}</li>`).join("")}</ul>`;
    }

    const q = state.lapis4Search.trim().toLowerCase();
    const rows = allCases.filter((c) => {
      if (!layerAllowed(c.source_layer)) return false;
      if (state.lapis4Layer !== "ALL" && String(c.layer_num) !== String(state.lapis4Layer)) return false;
      if (state.lapis4Pathway !== "ALL" && c.settlement_pathway !== state.lapis4Pathway) return false;
      if (q) {
        const hay = `${c.case_id} ${c.layer_code} ${c.place_context} ${c.actors_summary} ${c.analytical_summary} ${c.verbatim_quote} ${c.source_citation}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("lapis4Meta").textContent = `${rows.length} dari ${allCases.length} berkas`;
    if (!rows.length) {
      $("lapis4Body").innerHTML = `<tr><td colspan="5" class="muted">Tidak ada berkas yang cocok pada tapis saat ini.</td></tr>`;
      return;
    }

    $("lapis4Body").innerHTML = rows
      .map((c) => {
        const active = state.selectedId === c.case_id ? "active" : "";
        return `<tr class="clickable ${active}" data-cid="${esc(c.case_id)}">
          <td><strong>${esc(c.year)}</strong><div class="loc">${esc(c.date_label)}</div><div class="loc">${highlight(c.place_context, state.lapis4Search)}</div></td>
          <td>
            <span class="badge epi-${esc(c.epistemic_status)}">Lapis ${c.layer_num} · ${esc(c.epistemic_status)}</span>
            <div style="margin-top:4px"><span class="badge layer-${esc(c.source_layer)}">${esc(c.source_layer)}</span></div>
            <div class="loc">${esc(c.verification_status)}</div>
          </td>
          <td><code>${esc(c.settlement_pathway)}</code><div class="loc">${highlight(c.actors_summary, state.lapis4Search)}</div></td>
          <td>${highlight(c.analytical_summary, state.lapis4Search)}</td>
          <td><p class="quote">"${highlight(c.verbatim_quote, state.lapis4Search)}"</p><div class="loc">${esc(c.source_citation)} · ${esc(c.file_path)}:${c.line_start}-${c.line_end}</div></td>
        </tr>`;
      })
      .join("");
  }

  function showSettlementSource(cid) {
    const s4 = DATA.settlement_4layers;
    if (!s4) return;
    const c = (s4.cases || []).find((x) => x.case_id === cid);
    if (!c) return;
    const warn =
      c.source_layer === "HTR_UNCHECKED"
        ? `<div class="source-warn"><b>HTR_UNCHECKED:</b> Transkrip mesin NA 1.04.02 ini belum diperiksa terhadap citra scan asli.</div>`
        : c.source_layer === "HTR_VERIFIED"
          ? `<div class="source-verified"><b>HTR_VERIFIED (DIVERIFIKASI_PENELITI):</b> Berkas <code>NA 1.04.02</code> ini telah diperiksa dan diuji silang oleh peneliti.</div>`
          : c.source_layer === "TRANSKRIPSI_PENELITI_DOCX"
            ? `<div class="source-verified"><b>TRANSKRIPSI_PENELITI_DOCX (TRANSKRIPSI_MANUAL_PENELITI):</b> Transkripsi manual &amp; terjemahan peneliti dari bundel <code>NA 1.04.02</code>.</div>`
            : "";
    const html = `
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
        <code>${esc(c.case_id)}</code>
        <span class="badge epi-${esc(c.epistemic_status)}">Lapis ${c.layer_num} · ${esc(c.epistemic_status)}</span>
        <span class="badge layer-${esc(c.source_layer)}">${esc(c.source_layer)}</span>
      </div>
      ${warn}
      <div class="source-kv"><strong>Jalur Penetapan:</strong> <code>${esc(c.settlement_pathway)}</code><br><strong>Tanggal:</strong> ${esc(c.date_label)}<br><strong>Lokasi:</strong> ${esc(c.place_context)}</div>
      <div class="source-kv"><strong>Aktor:</strong> ${esc(c.actors_summary)}<br><strong>Ringkasan:</strong> ${esc(c.analytical_summary)}</div>
      <div class="source-quote">"${esc(c.verbatim_quote)}"</div>
      <div class="loc">Sumber: ${esc(c.source_citation)}<br>Berkas: <code>${esc(c.file_path)}:${c.line_start}-${c.line_end}</code></div>`;
    openSourcePanel(c.case_id, `${c.case_id} (${c.year})`, html, `${c.source_citation} [${c.file_path}:${c.line_start}-${c.line_end}]`);
  }

  function renderRvj() {
    const rvj = DATA.raad_justitie;
    if (!rvj || !$("rvjCards")) return;

    const cats = rvj.categories || [];
    const allVerdicts = rvj.verdicts || [];

    $("rvjCards").innerHTML = cats
      .map((cat) => {
        const active = state.rvjCategory === cat.category_code ? "active" : "";
        return `<button type="button" class="lapis-card punish-${esc(cat.category_code)} ${active}" data-rcat="${esc(cat.category_code)}">
          <div class="lapis-card-top">
            <span class="badge punish-${esc(cat.category_code)}">${esc(cat.category_code)}</span>
            <span class="mono-meta">${cat.verdict_count} berkas</span>
          </div>
          <div class="lapis-card-title">${esc(cat.title)}</div>
          <div class="lapis-card-sub">${esc(cat.epistemic_note)}</div>
        </button>`;
      })
      .join("");

    const q = state.rvjSearch.trim().toLowerCase();
    const rows = allVerdicts.filter((v) => {
      if (!layerAllowed(v.source_layer)) return false;
      if (state.rvjCategory !== "ALL" && v.punishment_category !== state.rvjCategory) return false;
      if (state.rvjGroup !== "ALL" && v.defendant_group !== state.rvjGroup) return false;
      if (q) {
        const hay = `${v.verdict_id} ${v.punishment_category} ${v.court_forum} ${v.defendant_group} ${v.place_context} ${v.accused_and_actors} ${v.offense_summary} ${v.sentence_summary} ${v.causal_cross_test_note} ${v.verbatim_quote} ${v.source_citation}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("rvjMeta").textContent = `${rows.length} dari ${allVerdicts.length} berkas`;
    if (!rows.length) {
      $("rvjBody").innerHTML = `<tr><td colspan="5" class="muted">Tidak ada putusan Raad yang cocok pada tapis saat ini.</td></tr>`;
      return;
    }

    $("rvjBody").innerHTML = rows
      .map((v) => {
        const active = state.selectedId === v.verdict_id ? "active" : "";
        return `<tr class="clickable ${active}" data-vid="${esc(v.verdict_id)}">
          <td><strong>${esc(v.year)}</strong><div class="loc">${esc(v.date_label)}</div><div class="loc"><code>${esc(v.court_forum)}</code></div><div class="loc">${highlight(v.place_context, state.rvjSearch)}</div></td>
          <td>
            <span class="badge punish-${esc(v.punishment_category)}">${esc(v.punishment_category)}</span>
            <div style="margin-top:4px"><span class="badge layer-${esc(v.source_layer)}">${esc(v.source_layer)}</span></div>
            <div class="loc">${esc(v.verification_status)}</div>
          </td>
          <td><code>${esc(v.defendant_group)}</code><div class="loc">${highlight(v.accused_and_actors, state.rvjSearch)}</div></td>
          <td>
            <div><strong>Dakwaan:</strong> ${highlight(v.offense_summary, state.rvjSearch)}</div>
            <div style="margin-top:4px"><strong>Vonis:</strong> ${highlight(v.sentence_summary, state.rvjSearch)}</div>
            <div class="loc" style="margin-top:4px"><strong>Uji Kausal:</strong> ${highlight(v.causal_cross_test_note, state.rvjSearch)}</div>
          </td>
          <td><p class="quote">"${highlight(v.verbatim_quote, state.rvjSearch)}"</p><div class="loc">${esc(v.source_citation)} · ${esc(v.file_path)}:${v.line_start}-${v.line_end}</div></td>
        </tr>`;
      })
      .join("");
  }

  function showRvjSource(vid) {
    const rvj = DATA.raad_justitie;
    if (!rvj) return;
    const v = (rvj.verdicts || []).find((x) => x.verdict_id === vid);
    if (!v) return;
    const warn =
      v.source_layer === "HTR_UNCHECKED"
        ? `<div class="source-warn"><b>HTR_UNCHECKED:</b> Berkas pengadilan NA 1.04.02 ini berasal dari transkrip mesin dan belum diperiksa citra scan aslinya.</div>`
        : v.source_layer === "HTR_VERIFIED"
          ? `<div class="source-verified"><b>HTR_VERIFIED (DIVERIFIKASI_PENELITI):</b> Berkas <code>NA 1.04.02 inv.nr. 8582</code> ini telah diperiksa peneliti dan diuji silang dengan <i>Padang Abad XVII–XVIII</i> (Arsya &amp; Ikbal, 2024).</div>`
          : v.source_layer === "TRANSKRIPSI_PENELITI_DOCX"
            ? `<div class="source-verified"><b>TRANSKRIPSI_PENELITI_DOCX (TRANSKRIPSI_MANUAL_PENELITI):</b> Transkripsi manual &amp; terjemahan peneliti dari bundel <code>NA 1.04.02</code>.</div>`
            : "";
    const html = `
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
        <code>${esc(v.verdict_id)}</code>
        <span class="badge punish-${esc(v.punishment_category)}">${esc(v.punishment_category)}</span>
        <span class="badge layer-${esc(v.source_layer)}">${esc(v.source_layer)}</span>
      </div>
      ${warn}
      <div class="source-kv"><strong>Forum:</strong> <code>${esc(v.court_forum)}</code><br><strong>Terhukum:</strong> <code>${esc(v.defendant_group)}</code><br><strong>Tanggal &amp; Lokasi:</strong> ${esc(v.date_label)} · ${esc(v.place_context)}</div>
      <div class="source-kv"><strong>Aktor:</strong> ${esc(v.accused_and_actors)}<br><strong>Dakwaan:</strong> ${esc(v.offense_summary)}<br><strong>Putusan:</strong> ${esc(v.sentence_summary)}<br><strong>Uji Kausal:</strong> ${esc(v.causal_cross_test_note)}</div>
      <div class="source-quote">"${esc(v.verbatim_quote)}"</div>
      <div class="loc">Sumber: ${esc(v.source_citation)}<br>Berkas: <code>${esc(v.file_path)}:${v.line_start}-${v.line_end}</code></div>`;
    openSourcePanel(v.verdict_id, `${v.verdict_id} (${v.year})`, html, `${v.source_citation} [${v.file_path}:${v.line_start}-${v.line_end}]`);
  }

  function renderMisconduct() {
    const vmc = DATA.voc_misconduct;
    if (!vmc || !$("misconductCards")) return;

    const cats = vmc.categories || [];
    const allCases = vmc.cases || [];

    $("misconductCards").innerHTML = cats
      .map((cat) => {
        const active = state.misconductCategory === cat.category_code ? "active" : "";
        return `<button type="button" class="lapis-card misconduct-${esc(cat.category_code)} ${active}" data-mcat="${esc(cat.category_code)}">
          <div class="lapis-card-top">
            <span class="badge misconduct-${esc(cat.category_code)}">${esc(cat.category_code)}</span>
            <span class="mono-meta">${cat.case_count} kasus</span>
          </div>
          <div class="lapis-card-title">${esc(cat.title)}</div>
          <div class="lapis-card-sub">${esc(cat.epistemic_note)}</div>
        </button>`;
      })
      .join("");

    const q = state.misconductSearch.trim().toLowerCase();
    const rows = allCases.filter((mc) => {
      if (!layerAllowed(mc.source_layer)) return false;
      if (state.misconductCategory !== "ALL" && mc.category !== state.misconductCategory) return false;
      if (state.misconductLayer !== "ALL" && mc.source_layer !== state.misconductLayer) return false;
      if (q) {
        const hay = `${mc.misconduct_id} ${mc.category} ${mc.date_label} ${mc.place_context} ${mc.officials_and_actors} ${mc.modus_operandi} ${mc.batavia_or_audit_response} ${mc.verbatim_quote} ${mc.source_citation}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("misconductMeta").textContent = `${rows.length} dari ${allCases.length} berkas`;
    if (!rows.length) {
      $("misconductBody").innerHTML = `<tr><td colspan="5" class="muted">Tidak ada kasus audit pegawai VOC yang cocok pada tapis saat ini.</td></tr>`;
      return;
    }

    $("misconductBody").innerHTML = rows
      .map((mc) => {
        const active = state.selectedId === mc.misconduct_id ? "active" : "";
        return `<tr class="clickable ${active}" data-mcid="${esc(mc.misconduct_id)}">
          <td><strong>${esc(mc.year)}</strong><div class="loc">${esc(mc.date_label)}</div><div class="loc">${highlight(mc.place_context, state.misconductSearch)}</div></td>
          <td>
            <span class="badge misconduct-${esc(mc.category)}">${esc(mc.category)}</span>
            <div style="margin-top:4px"><span class="badge layer-${esc(mc.source_layer)}">${esc(mc.source_layer)}</span></div>
            <div class="loc">${esc(mc.verification_status)}</div>
          </td>
          <td><code>${esc(mc.misconduct_id)}</code><div class="loc">${highlight(mc.officials_and_actors, state.misconductSearch)}</div></td>
          <td>
            <div><strong>Modus:</strong> ${highlight(mc.modus_operandi, state.misconductSearch)}</div>
            <div class="loc" style="margin-top:4px"><strong>Respons / Status:</strong> ${highlight(mc.batavia_or_audit_response, state.misconductSearch)}</div>
          </td>
          <td><p class="quote">"${highlight(mc.verbatim_quote, state.misconductSearch)}"</p><div class="loc">${esc(mc.source_citation)} · ${esc(mc.file_path)}:${mc.line_start}-${mc.line_end}</div></td>
        </tr>`;
      })
      .join("");
  }

  function showMisconductSource(mcid) {
    const vmc = DATA.voc_misconduct;
    if (!vmc) return;
    const mc = (vmc.cases || []).find((x) => x.misconduct_id === mcid);
    if (!mc) return;
    const warn =
      mc.source_layer === "HTR_UNCHECKED"
        ? `<div class="source-warn"><b>HTR_UNCHECKED:</b> Berkas audit NA 1.04.02 ini berasal dari transkrip mesin dan belum diperiksa citra scan aslinya.</div>`
        : mc.source_layer === "HTR_VERIFIED" || mc.source_layer === "GT_PAGEXML_NA"
          ? `<div class="source-verified"><b>${esc(mc.verification_status)}:</b> Berkas arsip <code>NA 1.04.02</code> terverifikasi langsung pada transkripsi ground-truth/scan terkait.</div>`
          : "";
    const html = `
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
        <code>${esc(mc.misconduct_id)}</code>
        <span class="badge misconduct-${esc(mc.category)}">${esc(mc.category)}</span>
        <span class="badge layer-${esc(mc.source_layer)}">${esc(mc.source_layer)}</span>
      </div>
      ${warn}
      <div class="source-kv"><strong>Tanggal &amp; Lokasi:</strong> ${esc(mc.date_label)} · ${esc(mc.place_context)}<br><strong>Status Verifikasi:</strong> <code>${esc(mc.verification_status)}</code></div>
      <div class="source-kv"><strong>Pejabat &amp; Aktor:</strong> ${esc(mc.officials_and_actors)}<br><strong>Modus Operandi:</strong> ${esc(mc.modus_operandi)}<br><strong>Respons Batavia / Hasil Audit:</strong> ${esc(mc.batavia_or_audit_response)}</div>
      <div class="source-quote">"${esc(mc.verbatim_quote)}"</div>
      <div class="loc">Sumber: ${esc(mc.source_citation)}<br>Berkas: <code>${esc(mc.file_path)}:${mc.line_start}-${mc.line_end}</code></div>`;
    openSourcePanel(mc.misconduct_id, `${mc.misconduct_id} (${mc.year})`, html, `${mc.source_citation} [${mc.file_path}:${mc.line_start}-${mc.line_end}]`);
  }

  function renderPayrollLedgers() {
    const pay = DATA.payroll_ledgers;
    if (!pay || !$("payrollCards")) return;

    const periods = pay.period_groups || [];
    const allRows = pay.rows || [];

    $("payrollCards").innerHTML = periods
      .map((pg) => {
        const active = state.payrollPeriod === pg.code ? "active" : "";
        return `<button type="button" class="lapis-card payroll-${esc(pg.code)} ${active}" data-ppg="${esc(pg.code)}">
          <div class="lapis-card-top">
            <span class="badge payroll-${esc(pg.code)}">${esc(pg.code)}</span>
            <span class="mono-meta">${pg.row_count} entri</span>
          </div>
          <div class="lapis-card-title">${esc(pg.title)}</div>
          <div class="lapis-card-sub">${esc(pg.epistemic_note)}</div>
        </button>`;
      })
      .join("");

    const q = state.payrollSearch.trim().toLowerCase();
    const rows = allRows.filter((pl) => {
      if (!layerAllowed(pl.source_layer)) return false;
      if (state.payrollPeriod !== "ALL" && pl.period_group !== state.payrollPeriod) return false;
      if (state.payrollLayer !== "ALL" && pl.account_layer !== state.payrollLayer) return false;
      if (q) {
        const hay = `${pl.ledger_id} ${pl.period_group} ${pl.account_layer} ${pl.date_label} ${pl.site_scope} ${pl.ranks_or_actors} ${pl.currency_unit} ${pl.recorded_amount_raw} ${pl.accounting_mechanism} ${pl.critical_accounting_note} ${pl.verbatim_quote} ${pl.source_citation}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("payrollMeta").textContent = `${rows.length} dari ${allRows.length} berkas`;
    if (!rows.length) {
      $("payrollBody").innerHTML = `<tr><td colspan="5" class="muted">Tidak ada entri pembukuan gaji atau tunjangan yang cocok pada tapis saat ini.</td></tr>`;
      return;
    }

    $("payrollBody").innerHTML = rows
      .map((pl) => {
        const active = state.selectedId === pl.ledger_id ? "active" : "";
        return `<tr class="clickable ${active}" data-payid="${esc(pl.ledger_id)}">
          <td><strong>${esc(pl.year)}</strong><div class="loc">${esc(pl.date_label)}</div><div class="loc">${highlight(pl.site_scope, state.payrollSearch)}</div></td>
          <td>
            <span class="badge payroll-${esc(pl.period_group)}">${esc(pl.period_group)}</span>
            <div style="margin-top:4px"><span class="badge paylayer-${esc(pl.account_layer)}">${esc(pl.account_layer)}</span></div>
            <div style="margin-top:4px"><span class="badge layer-${esc(pl.source_layer)}">${esc(pl.source_layer)}</span></div>
          </td>
          <td><code>${esc(pl.ledger_id)}</code><div class="loc">${highlight(pl.ranks_or_actors, state.payrollSearch)}</div><div class="loc">Unit: ${esc(pl.currency_unit)}</div></td>
          <td>
            <div><strong>Nominal/Tarif:</strong> ${highlight(pl.recorded_amount_raw, state.payrollSearch)}</div>
            <div style="margin-top:4px"><strong>Mekanisme:</strong> ${highlight(pl.accounting_mechanism, state.payrollSearch)}</div>
            <div class="loc" style="margin-top:4px"><strong>Catatan Kritis:</strong> ${highlight(pl.critical_accounting_note, state.payrollSearch)}</div>
          </td>
          <td><p class="quote">"${highlight(pl.verbatim_quote, state.payrollSearch)}"</p><div class="loc">${esc(pl.source_citation)} · ${esc(pl.file_path)}:${pl.line_start}-${pl.line_end}</div></td>
        </tr>`;
      })
      .join("");
  }

  function showPayrollSource(pid) {
    const pay = DATA.payroll_ledgers;
    if (!pay) return;
    const pl = (pay.rows || []).find((x) => x.ledger_id === pid);
    if (!pl) return;
    const warn =
      pl.source_layer === "HTR_UNCHECKED"
        ? `<div class="source-warn"><b>${esc(pl.verification_status)}:</b> Berkas arsip <code>NA 1.04.02</code> ini berasal dari korpus HTR dan belum diperiksa langsung pada citra scan aslinya.</div>`
        : `<div class="source-verified"><b>${esc(pl.verification_status)}:</b> Berkas arsip <code>NA 1.04.02</code>.</div>`;
    const m = pl.file_path.match(/NL-HaNA_1\.04\.02_(\d+)_(\d+)/);
    const naLink = m
      ? `<div class="loc" style="margin-top:6px"><a href="https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/@${esc(m[1])}/file/NL-HaNA_1.04.02_${esc(m[1])}_${esc(m[2])}" target="_blank" rel="noopener">Buka Scan NA 1.04.02 inv. ${esc(m[1])}_${esc(m[2])} ↗</a></div>`
      : "";
    const html = `
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
        <code>${esc(pl.ledger_id)}</code>
        <span class="badge payroll-${esc(pl.period_group)}">${esc(pl.period_group)}</span>
        <span class="badge paylayer-${esc(pl.account_layer)}">${esc(pl.account_layer)}</span>
        <span class="badge layer-${esc(pl.source_layer)}">${esc(pl.source_layer)}</span>
      </div>
      ${warn}
      <div class="source-kv"><strong>Tanggal &amp; Situs:</strong> ${esc(pl.date_label)} · ${esc(pl.site_scope)}<br><strong>Aktor / Pangkat:</strong> ${esc(pl.ranks_or_actors)}<br><strong>Satuan / Mata Uang:</strong> ${esc(pl.currency_unit)}</div>
      <div class="source-kv"><strong>Nominal / Tarif Arsip:</strong> ${esc(pl.recorded_amount_raw)}<br><strong>Mekanisme Pembukuan:</strong> ${esc(pl.accounting_mechanism)}<br><strong>Catatan Kritis Bab IV:</strong> ${esc(pl.critical_accounting_note)}</div>
      <div class="source-quote">"${esc(pl.verbatim_quote)}"</div>
      <div class="loc">Sumber: ${esc(pl.source_citation)}<br>Berkas: <code>${esc(pl.file_path)}:${pl.line_start}-${pl.line_end}</code></div>
      ${naLink}`;
    openSourcePanel(pl.ledger_id, `${pl.ledger_id} (${pl.year})`, html, `${pl.source_citation} [${pl.file_path}:${pl.line_start}-${pl.line_end}]`);
  }

  function openSourcePanel(id, title, html, citation) {
    state.selectedId = id;
    state.sourceOpen = true;
    lastCitation = citation;
    $("sourceTitle").textContent = title;
    $("sourceBody").innerHTML = html;
    $("copyStatus").textContent = "";
    $("btnCopyCitation").disabled = false;
    $("sourcePanel").hidden = false;
    $("workspaceLayout").classList.add("has-source");
    $("btn-toggle-source").setAttribute("aria-pressed", "true");
    drawLeafletRoutesAndPorts();
    renderManifestTable();
    renderCorpusTable();
    renderLapis4();
    renderRvj();
    renderSubalternBifurcations();
    renderMisconduct();
    renderPayrollLedgers();
    renderAkuntansiPanel();
    renderHtrPackets();
    renderMatriksNa();
    if (map) setTimeout(() => map.invalidateSize(), 60);
  }

  function closeSourcePanel() {
    state.sourceOpen = false;
    $("sourcePanel").hidden = true;
    $("workspaceLayout").classList.remove("has-source");
    $("btn-toggle-source").setAttribute("aria-pressed", "false");
    if (map) setTimeout(() => map.invalidateSize(), 60);
  }

  function showVisumUnitSource(unitId) {
    if (!MODEL5B || !MODEL5B.unit_dot_strip) return;
    const u = (MODEL5B.unit_dot_strip.units || []).find((x) => x.unit_id === unitId);
    if (!u) return;
    const html = `
      <div class="src-meta-grid">
        <div><span>Unit / Akta</span><strong>${esc(u.unit_id)} · ${esc(u.visum_id)}</strong></div>
        <div><span>Tanggal Akta</span><strong>${esc(u.act_date)}</strong></div>
        <div><span>Jenis Kelamin (Naskah)</span><strong>${esc(u.gender_label || "—")}</strong></div>
        <div><span>Asal Tercatat</span><strong>${esc(u.origin)}</strong></div>
      </div>
      <div class="src-block">
        <h4>Subjek &amp; Sebab Tercatat (Anti-Death-Dealing)</h4>
        <p><strong>${esc(u.name)}</strong> — ${esc(u.recorded_cause)}</p>
        <p class="mono-meta">Tanggal wafat/hilang: ${esc(u.death_date)} · Pemeriksa: ${esc(u.surgeon)} · Panitera: ${esc(u.secretary)}</p>
      </div>
      <div class="src-block">
        <h4>Kutipan Verbatum Naskah</h4>
        <blockquote>${esc(u.verbatim_excerpt)}</blockquote>
        <p class="mono-meta">${esc(u.file_path)} L${esc(String(u.line_start))}–L${esc(String(u.line_end))}</p>
      </div>
    `;
    const cit = `${u.visum_id} (${u.act_date}), ${u.name} — ${u.file_path} L${u.line_start}-L${u.line_end}`;
    openSourcePanel(u.unit_id, `${u.name} · ${u.visum_id}`, html, cit);
  }

  function showModel5BEpisodeSource(epId) {
    if (!MODEL5B) return;
    const wf = (MODEL5B.waterfall_episodes || []).find((x) => x.step_id === epId);
    const ca = ((MODEL5B.counter_accounting_tornado && MODEL5B.counter_accounting_tornado.episodes) || []).find((x) => x.episode_id === epId);
    const item = wf || ca;
    if (!item) return;
    if (ca && ca.source_kind === "MISCONDUCT" && ca.source_id) {
      showMisconductSource(ca.source_id);
      return;
    }
    if (ca && ca.source_kind === "MANIFEST" && ca.source_id) {
      showManifestSource(ca.source_id);
      return;
    }
    if (ca && ca.source_kind === "HTR" && ca.source_id) {
      showHtrPacketSource(ca.source_id);
      return;
    }
    const valBlock = wf
      ? `<p><strong>Angka Buku:</strong> ${esc(wf.display_raw)}</p>`
      : `<p><strong>Klaim Buku VOC:</strong> ${esc(ca.claimed_raw)}<br><strong>Beban / Kebocoran:</strong> ${esc(ca.cost_raw)}</p>`;
    const html = `
      <div class="src-meta-grid">
        <div><span>Episode</span><strong>${esc(item.year || item.period)}</strong></div>
        <div><span>Lapisan Epistemik</span><strong>${esc(item.epistemic_layer)}</strong></div>
        <div><span>Rujukan</span><strong>${esc(item.source_ref)}</strong></div>
      </div>
      <div class="src-block">
        <h4>Catatan Critical Accounting</h4>
        ${valBlock}
        <p>${esc(item.critical_note)}</p>
      </div>
    `;
    openSourcePanel(epId, `${item.year || item.period} · ${item.label}`, html, `${item.source_ref} (${item.epistemic_layer})`);
  }

  function renderModel5BCounterAccounting() {
    if (!MODEL5B) return "";
    const wf = MODEL5B.waterfall_episodes || [];
    const strip = MODEL5B.unit_dot_strip || {};
    const units = strip.units || [];
    const torWrap = MODEL5B.counter_accounting_tornado || {};
    const allTor = torWrap.episodes || [];
    const sens = torWrap.epistemic_sensitivity_bootstrap || {};
    const shadow = MODEL5B.unmonetized_shadow_costs || [];

    // 1) Dual-Layer SVG: Top = Ledger Waterfall (ribu gulden), Bottom = Anti-Death-Dealing Human-Figure Matrix (Isotype Laki-laki / Perempuan / Anak / Silensi)
    const wfW = 1080, wfH = 592;
    const topY0 = 40, topPlotH = 186, zeroY = topY0 + 112;
    const maxPos = Math.max(1, ...wf.filter((w) => w.amount_f > 0).map((w) => w.amount_f));
    const maxNeg = Math.max(1, ...wf.filter((w) => w.amount_f < 0).map((w) => Math.abs(w.amount_f)));
    const scalePos = 92 / maxPos;
    const scaleNeg = 66 / maxNeg;
    const barW = 84, slotW = (wfW - 104) / Math.max(1, wf.length);

    const wfPts = wf.map((w, i) => {
      const cx = 64 + i * slotW + slotW / 2;
      const isPos = w.amount_f >= 0;
      const h = isPos ? Math.max(10, Math.round(w.amount_f * scalePos)) : Math.max(10, Math.round(Math.abs(w.amount_f) * scaleNeg));
      const py = isPos ? zeroY - h : zeroY + h;
      return { w, cx, py, isPos };
    });
    const wfBridgeLine = wfPts.length > 1
      ? `<polyline points="${wfPts.map((p) => `${p.cx.toFixed(1)},${p.py.toFixed(1)}`).join(" ")}" fill="none" stroke="var(--line-strong)" stroke-width="1.5" stroke-dasharray="4 3" />`
      : "";
    const wfBars = wfBridgeLine + wfPts.map(({ w, cx, py, isPos }) => {
      const fill = isPos ? (w.kind === "CAPITALIZED_ASSET" ? "#2f6b9a" : "#1d7a64") : "#b83b35";
      const isUnchecked = w.epistemic_layer === "HTR_UNCHECKED";
      const valLbl = `${w.amount_f >= 0 ? "+" : ""}${(w.amount_f / 1000).toFixed(1)}k${isUnchecked ? "*" : ""}`;
      const valY = isPos ? py - 12 : py + 18;
      return `<g class="m5b-click" data-m5b-ep="${esc(w.step_id)}">
        <title>${esc(w.year)} · ${esc(w.label)}\n${esc(w.display_raw)}\n${esc(w.epistemic_layer)} — ${esc(w.critical_note)}</title>
        <line x1="${cx.toFixed(1)}" y1="${zeroY}" x2="${cx.toFixed(1)}" y2="${py.toFixed(1)}" stroke="${fill}" stroke-width="2.4" ${isUnchecked ? 'stroke-dasharray="4 2"' : ""} />
        <circle cx="${cx.toFixed(1)}" cy="${py.toFixed(1)}" r="7.2" fill="${isUnchecked ? "var(--bg)" : fill}" stroke="${fill}" stroke-width="2.2" />
        <text x="${cx.toFixed(1)}" y="${valY.toFixed(1)}" text-anchor="middle" font-size="10.5" font-weight="700" font-family="ui-monospace, monospace" fill="var(--ink)">${esc(valLbl)}</text>
        <text x="${cx.toFixed(1)}" y="${topY0 + topPlotH + 22}" text-anchor="middle" font-size="10.5" font-weight="700" fill="var(--ink)">${esc(w.year)}</text>
        <text x="${cx.toFixed(1)}" y="${topY0 + topPlotH + 36}" text-anchor="middle" font-size="9.5" fill="var(--muted)">${esc(w.label)}</text>
      </g>`;
    }).join("");

    // Helper: siluet manusia Isotype (berpusat di (cx, cy), tinggi ~24px)
    const renderHumanIcon = (cx, cy, gCode, color, hollow) => {
      const scale = gCode === "L_ANAK" ? 0.8 : 1.0;
      const yShift = gCode === "L_ANAK" ? 2.2 : 0;
      const fillAttr = hollow ? "var(--surface)" : color;
      const strokeAttr = hollow ? color : "var(--bg)";
      const sw = hollow ? "1.35" : "0.7";
      const dash = hollow ? ' stroke-dasharray="2.4 1.6"' : "";
      let bodyPath = "";
      if (gCode === "P") {
        // Siluet perempuan: gaun A-line + dua kaki
        bodyPath = `
          <circle cx="0" cy="-7.6" r="2.7" fill="${fillAttr}" stroke="${strokeAttr}" stroke-width="${sw}"${dash}/>
          <path d="M-2.2 -3.9 L2.2 -3.9 L5.2 4.4 L2.4 4.4 L2.4 10.2 L0.5 10.2 L0.5 4.6 L-0.5 4.6 L-0.5 10.2 L-2.4 10.2 L-2.4 4.4 L-5.2 4.4 Z" fill="${fillAttr}" stroke="${strokeAttr}" stroke-width="${sw}" stroke-linejoin="round"${dash}/>`;
      } else if (gCode === "U" || gCode === "SILENSI") {
        // Siluet netral (tidak disebut jenis kelamin / silensi arsip)
        bodyPath = `
          <circle cx="0" cy="-7.6" r="2.7" fill="${fillAttr}" stroke="${strokeAttr}" stroke-width="${sw}"${dash}/>
          <path d="M-3.4 -3.8 C-4.2 -3.8 -4.6 -3.1 -4.6 -2.2 L-4.6 3.8 L-2.5 3.8 L-2.5 10.2 L2.5 10.2 L2.5 3.8 L4.6 3.8 L4.6 -2.2 C4.6 -3.1 4.2 -3.8 3.4 -3.8 Z" fill="${fillAttr}" stroke="${strokeAttr}" stroke-width="${sw}" stroke-linejoin="round"${dash}/>`;
      } else {
        // Siluet laki-laki (L / L_ANAK): bahu tegas + dua kaki
        bodyPath = `
          <circle cx="0" cy="-7.6" r="2.7" fill="${fillAttr}" stroke="${strokeAttr}" stroke-width="${sw}"${dash}/>
          <path d="M-3.6 -3.9 C-4.6 -3.9 -5.1 -3.1 -5.1 -2.0 L-5.1 2.8 L-3.4 2.8 L-3.4 10.2 L-0.6 10.2 L-0.6 3.6 L0.6 3.6 L0.6 10.2 L3.4 10.2 L3.4 2.8 L5.1 2.8 L5.1 -2.0 C5.1 -3.1 4.6 -3.9 3.6 -3.9 Z" fill="${fillAttr}" stroke="${strokeAttr}" stroke-width="${sw}" stroke-linejoin="round"${dash}/>`;
      }
      return `<g transform="translate(${cx.toFixed(1)}, ${(cy + yShift).toFixed(1)}) scale(${scale})">${bodyPath}</g>`;
    };

    const gCounts = strip.counts_by_gender || {};
    const genderLegendY = 334;
    const genderLegendItems = [
      { code: "L", lbl: `Laki-laki (${gCounts.L || 0})`, col: "var(--ink)", hollow: false, x: 24 },
      { code: "L_ANAK", lbl: `Anak laki-laki (${gCounts.L_ANAK || 0})`, col: "var(--ink)", hollow: false, x: 162 },
      { code: "P", lbl: `Perempuan (${gCounts.P || 0})`, col: "var(--ink)", hollow: false, x: 332 },
      { code: "U", lbl: `Tak disebut (${gCounts.U || 0})`, col: "var(--muted)", hollow: false, x: 478 },
      { code: "SILENSI", lbl: `Silensi arsip (${gCounts.SILENSI || 0})`, col: "#6b7280", hollow: true, x: 632 },
    ];
    const genderLegendSvg = genderLegendItems.map((it) => `<g>
      ${renderHumanIcon(it.x, genderLegendY, it.code, it.col, it.hollow)}
      <text x="${it.x + 12}" y="${genderLegendY + 4}" font-size="10" font-weight="600" fill="var(--ink)">${esc(it.lbl)}</text>
    </g>`).join("");

    // Bottom Human-Figure Matrix: 5 baris rapi (1 kategori = 1 baris, 1 figur manusia = 1 jiwa)
    const causeGroups = [
      { code: "DEMAM_TINGGI", label: "Demam tinggi yang hebat", fill: "#b83b35", hollow: false },
      { code: "DISENTRI_MERANA", label: "Disentri, anasarca, & merana", fill: "#c26a2b", hollow: false },
      { code: "PENYAKIT_LAIN", label: "Penyakit alami / M. Gallicum", fill: "#8c6d1f", hollow: false },
      { code: "PELARIAN", label: "Pelarian (Loeppo · VIS-13)", fill: "#2f6b9a", hollow: false },
      { code: "SILENSI_ARSIP", label: "Silensi arsip (tanpa akta visum)", fill: "#6b7280", hollow: true },
    ];
    const rowStartY = 382;
    const rowStepY = 38;
    const dotStartX = 306;
    const dotStepX = 27;
    const dotElems = [];
    const grpLabels = [];
    causeGroups.forEach((g, rIdx) => {
      const sub = units.filter((u) => u.cause_code === g.code);
      if (!sub.length) return;
      const ry = rowStartY + rIdx * rowStepY;
      const nL = sub.filter((u) => u.gender_code === "L" || u.gender_code === "L_ANAK").length;
      const nP = sub.filter((u) => u.gender_code === "P").length;
      const subMeta = g.hollow
        ? `${sub.length} jiwa`
        : `${sub.length} (${nL}L · ${nP}P${sub.length - nL - nP > 0 ? ` · ${sub.length - nL - nP}?` : ""})`;
      grpLabels.push(`<g>
        <text x="16" y="${ry + 4}" font-size="11" font-weight="700" fill="var(--ink)">${esc(g.label)}</text>
        <text x="282" y="${ry + 4}" text-anchor="end" font-size="10" font-weight="700" font-family="ui-monospace, monospace" fill="${g.fill}">${esc(subMeta)}</text>
        <line x1="292" y1="${ry - 12}" x2="292" y2="${ry + 12}" stroke="var(--line)" stroke-width="1"/>
      </g>`);
      sub.forEach((u, j) => {
        const cx = dotStartX + j * dotStepX;
        dotElems.push(`<g class="m5b-unit-dot" data-m5b-unit="${esc(u.unit_id)}">
          <title>${esc(u.name)} — ${esc(u.gender_label || "—")} (${esc(u.visum_id)} · ${esc(u.act_date)})\nAsal: ${esc(u.origin)}\nSebab: ${esc(u.recorded_cause)}\nKlik untuk membuka kutipan naskah.</title>
          ${renderHumanIcon(cx, ry, u.gender_code || (g.hollow ? "SILENSI" : "U"), g.fill, g.hollow)}
        </g>`);
      });
      const endX = dotStartX + (sub.length - 1) * dotStepX;
      const sampleNames = g.hollow
        ? "Selisih 36 afschrijving − 23 wafat berakta visum"
        : sub.slice(0, 4).map((u) => u.name.split(" ")[0]).join(", ") + (sub.length > 4 ? `, +${sub.length - 4} lainnya` : "");
      grpLabels.push(`<text x="${endX + 18}" y="${ry + 4}" font-size="9.5" fill="var(--muted)">${esc(sampleNames)}</text>`);
    });

    // 2) Diverging Counter-Accounting Tornado SVG (kolom label & area batang terpisah tegas -> nol tumpang tindih)
    const mode = state.m5bTornadoMode || "ALL";
    const visTor = mode === "VERIFIED"
      ? allTor.filter((r) => r.epistemic_layer !== "HTR_UNCHECKED")
      : allTor;
    const activeBoot = mode === "VERIFIED"
      ? (sens.verified_and_printed_only || {})
      : (sens.all_layers_including_htr_unchecked || {});
    const verBoot = sens.verified_and_printed_only || {};
    const allBoot = sens.all_layers_including_htr_unchecked || {};

    const torW = 1120;
    const rowH = 50;
    const torH = 66 + visTor.length * rowH + 22;
    const labelColRight = 352;
    const axisX = 724;
    const halfSpan = 250;
    const maxTor = Math.max(1, ...visTor.map((r) => Math.max(r.claimed_book_f, r.externalized_cost_f)));
    const trunc = (s, n) => (s && s.length > n ? s.slice(0, n - 1) + "…" : s || "");

    const torRowsSvg = visTor.map((r, i) => {
      const y = 58 + i * rowH;
      const barY = y + 6;
      const wL = r.claimed_book_f > 0 ? Math.max(6, Math.round((r.claimed_book_f / maxTor) * halfSpan)) : 0;
      const wR = r.externalized_cost_f > 0 ? Math.max(6, Math.round((r.externalized_cost_f / maxTor) * halfSpan)) : 0;
      const isUnchecked = r.epistemic_layer === "HTR_UNCHECKED";
      const tag = isUnchecked ? " · HTR_UNCHECKED" : "";
      const stripe = i % 2 === 1
        ? `<rect x="8" y="${y - 4}" width="${torW - 16}" height="${rowH - 4}" rx="4" fill="var(--surface)" opacity="0.55"/>`
        : "";
      const cy = barY + 11;
      const leftBar = wL > 0
        ? `<line x1="${axisX}" y1="${cy}" x2="${axisX - wL}" y2="${cy}" stroke="#1d7a64" stroke-width="2.6" ${isUnchecked ? 'stroke-dasharray="4 3"' : ""}/>
           <circle cx="${axisX - wL}" cy="${cy}" r="6.5" fill="${isUnchecked ? "var(--bg)" : "#1d7a64"}" stroke="#1d7a64" stroke-width="2.2"/>
           <text x="${axisX - wL - 11}" y="${cy + 4}" text-anchor="end" font-size="10.5" font-weight="700" font-family="ui-monospace, monospace" fill="var(--ink)">${(r.claimed_book_f / 1000).toFixed(1)}k</text>`
        : `<text x="${axisX - 10}" y="${cy + 4}" text-anchor="end" font-size="9.5" font-family="ui-monospace, monospace" fill="var(--muted)">0</text>`;
      const rightBar = wR > 0
        ? `<line x1="${axisX}" y1="${cy}" x2="${axisX + wR}" y2="${cy}" stroke="#b83b35" stroke-width="2.6" ${isUnchecked ? 'stroke-dasharray="4 3"' : ""}/>
           <polygon points="${axisX + wR},${cy - 7} ${axisX + wR + 7},${cy} ${axisX + wR},${cy + 7} ${axisX + wR - 7},${cy}" fill="${isUnchecked ? "var(--bg)" : "#b83b35"}" stroke="#b83b35" stroke-width="2"/>
           <text x="${axisX + wR + 12}" y="${cy + 4}" text-anchor="start" font-size="10.5" font-weight="700" font-family="ui-monospace, monospace" fill="var(--ink)">${(r.externalized_cost_f / 1000).toFixed(1)}k</text>`
        : `<text x="${axisX + 10}" y="${cy + 4}" text-anchor="start" font-size="9.5" fill="var(--muted)">celah biaya</text>`;
      return `<g class="m5b-click" data-m5b-ep="${esc(r.episode_id)}">
        <title>${esc(r.period)} · ${esc(r.label)} (${esc(r.epistemic_layer)})\nKlaim buku: ${esc(r.claimed_raw)}\nBeban/kebocoran: ${esc(r.cost_raw)}\n${esc(r.critical_note)}\nKlik untuk membuka sumber.</title>
        ${stripe}
        <text x="16" y="${barY + 9}" font-size="11" font-weight="700" fill="var(--ink)">${esc(trunc(`${r.period} · ${r.label}`, 40))}</text>
        <text x="16" y="${barY + 23}" font-size="9.5" fill="var(--muted)">${esc(trunc(`${r.source_ref}${tag}`, 46))}</text>
        ${leftBar}${rightBar}
      </g>`;
    }).join("");

    const shadowRows = shadow.map((s) => `<tr>
      <td><strong>${esc(s.year)}</strong><br><span class="mono-meta">${esc(s.category)}</span></td>
      <td><strong>${esc(s.title)}</strong><br><span class="mono-meta">${esc(s.note)}</span></td>
      <td><strong>${esc(s.raw_measure)}</strong></td>
      <td><span class="badge">${esc(s.epistemic_layer)}</span><br><span class="mono-meta">${esc(s.source_ref)}</span></td>
    </tr>`).join("");

    return `
      <section id="e1b-counter-accounting" class="ak-card m5b-section">
        <div class="ak-card-head m5b-head">
          <div>
            <span class="m5b-kicker">MODEL 5B · PYTHON CRITICAL ACCOUNTING ENGINE</span>
            <h3>Dual-Layer <i>Afschrijving</i> Waterfall + Unit-Dot Tubuh Manusia &amp; Counter-Accounting Tornado</h3>
            <p class="box-sub">Membongkar bagaimana pembukuan VOC mengubah nyawa pekerja tambang menjadi pos buku (<i>Effecten</i> / <i>afschrijving</i>), memisahkan ilusi kapitalisasi dari beban riil, serta mengembalikan setiap individu ke ruang visual (<b>1 titik = 1 manusia</b>).</p>
          </div>
          <div class="m5b-kpi-strip" aria-label="Ringkasan sensitivitas epistemik Model 5B">
            <div class="m5b-kpi">
              <span class="m5b-kpi-num">${esc((verBoot.observed_asymmetry_ratio ?? 2.02).toFixed(2))}&times;</span>
              <span class="m5b-kpi-lbl">Rasio Beban/Klaim<br><small>Cetak &amp; Terverifikasi</small></span>
            </div>
            <div class="m5b-kpi">
              <span class="m5b-kpi-num">${esc((allBoot.observed_asymmetry_ratio ?? 1.0).toFixed(2))}&times;</span>
              <span class="m5b-kpi-lbl">Saat <i>Effecten</i> Masuk<br><small>Ilusi Kapitalisasi HTR</small></span>
            </div>
            <div class="m5b-kpi">
              <span class="m5b-kpi-num">${esc(String(strip.named_or_recorded_subjects || 24))} + ${esc(String(strip.archival_silence_unvisumed_deaths || 13))}</span>
              <span class="m5b-kpi-lbl">Unit-Dot Jiwa (1736–38)<br><small>24 Visum + 13 Silensi</small></span>
            </div>
          </div>
        </div>

        <div class="m5b-block">
          <div class="m5b-subhead">
            <h4>1. Dual-Layer <i>Afschrijving</i> Waterfall &amp; Strip Individu (<i>Anti-Death-Dealing</i>)</h4>
            <span class="mono-meta">Klik batang atau titik individu untuk membaca kutipan sumber di panel kanan &middot; Arsiran = <code>HTR_UNCHECKED</code></span>
          </div>
          <div class="sankey-frame">
            <svg id="m5bWaterfallUnitDotSvg" width="100%" viewBox="0 0 ${wfW} ${wfH}" role="img" aria-label="Dual-Layer Waterfall pembukuan Salido dan unit-dot individu 20 akta visum plus 13 silensi arsip">
              <defs>
                <pattern id="m5bHatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
                  <line x1="0" y1="0" x2="0" y2="8" stroke="rgba(255,255,255,0.52)" stroke-width="2.2"/>
                </pattern>
              </defs>
              <text x="16" y="20" font-size="10.5" font-weight="700" letter-spacing="0.05em" fill="var(--muted)">LAPISAN ATAS &middot; JEMBATAN PEMBUKUAN VOC (RIBU GULDEN PER EPISODE TERPISAH, NON-POOLED)</text>
              <line x1="36" y1="${zeroY}" x2="${wfW - 24}" y2="${zeroY}" stroke="var(--line-strong)" stroke-width="1.2"/>
              <text x="28" y="${zeroY + 4}" text-anchor="end" font-size="9.5" font-family="ui-monospace, monospace" fill="var(--muted)">0</text>
              ${wfBars}
              <line x1="16" y1="286" x2="${wfW - 16}" y2="286" stroke="var(--line)" stroke-dasharray="4 4" stroke-width="1"/>
              <text x="16" y="308" font-size="10.5" font-weight="700" letter-spacing="0.05em" fill="var(--muted)">LAPISAN BAWAH &middot; 1 FIGUR MANUSIA = 1 JIWA (20 AKTA VISUM = 24 SUBJEK BERNAMA/TERCATAT + 13 SILENSI ARSIP DARI 36 AFSCHRIJVING 1737–1738)</text>
              ${genderLegendSvg}
              ${dotElems.join("")}
              ${grpLabels.join("")}
              <text x="16" y="572" font-size="10" fill="var(--muted)">Catatan anti-penjumlahan: realokasi 1738 (67 Padang + 172 Batavia per De Boot = 239) dipisahkan dari angka stok 1681 (214), 1682 (244+64), dan 1687 (510).</text>
            </svg>
          </div>
        </div>

        <div class="m5b-block">
          <div class="m5b-subhead">
            <div>
              <h4>2. Diverging <i>Counter-Accounting</i> &amp; Kebocoran Kas Tornado (Sensitivitas Bootstrap 10.000&times;)</h4>
              <p class="box-sub" style="margin:2px 0 0">Kiri (hijau) = penerimaan / aset buku diklaim VOC; Kanan (merah) = beban operasi, susut laut <i>Sillida</i>, defisit, dan kebocoran aparat. Bootstrap 95% CI rasio beban/klaim: <b>${esc(String((activeBoot.bootstrap_ratio_ci95 || [])[0] ?? "—"))}&times;–${esc(String((activeBoot.bootstrap_ratio_ci95 || [])[1] ?? "—"))}&times;</b> (P[beban &gt; klaim] = <b>${esc(((activeBoot.prob_cost_exceeds_claimed || 0) * 100).toFixed(1))}%</b>).</p>
            </div>
            <div class="filter-group" id="m5bTornadoSwitch" role="group" aria-label="Filter lapisan epistemik Counter-Accounting Tornado">
              <button type="button" class="seg-btn ${mode === "ALL" ? "active" : ""}" data-m5b-mode="ALL">Semua Lapisan (${allTor.length})</button>
              <button type="button" class="seg-btn ${mode === "VERIFIED" ? "active" : ""}" data-m5b-mode="VERIFIED">Cetak &amp; Terverifikasi (${allTor.filter((r) => r.epistemic_layer !== "HTR_UNCHECKED").length})</button>
            </div>
          </div>
          <div class="sankey-frame">
            <svg id="m5bCounterTornadoSvg" width="100%" viewBox="0 0 ${torW} ${torH}" role="img" aria-label="Diverging Counter-Accounting Tornado membandingkan klaim buku VOC dengan beban dan kebocoran kas">
              <defs>
                <pattern id="m5bHatchTor" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
                  <line x1="0" y1="0" x2="0" y2="8" stroke="rgba(255,255,255,0.52)" stroke-width="2.2"/>
                </pattern>
              </defs>
              <text x="16" y="26" font-size="10.5" font-weight="700" letter-spacing="0.04em" fill="var(--muted)">EPISODE &amp; RUJUKAN SUMBER</text>
              <line x1="${labelColRight}" y1="14" x2="${labelColRight}" y2="${torH - 14}" stroke="var(--line)" stroke-dasharray="3 3" stroke-width="1"/>
              <text x="${axisX - 14}" y="26" text-anchor="end" font-size="10.5" font-weight="700" fill="#1d7a64">&larr; KLAIM BUKU VOC (RIBU ƒ)</text>
              <text x="${axisX + 14}" y="26" text-anchor="start" font-size="10.5" font-weight="700" fill="#b83b35">BEBAN, SUSUT &amp; KEBOCORAN KAS (RIBU ƒ) &rarr;</text>
              <line x1="${axisX}" y1="40" x2="${axisX}" y2="${torH - 14}" stroke="var(--line-strong)" stroke-width="1.3"/>
              <text x="${axisX}" y="37" text-anchor="middle" font-size="9" font-family="ui-monospace, monospace" fill="var(--muted)">0</text>
              ${torRowsSvg}
            </svg>
          </div>
        </div>

        <details class="ak-inline-details">
          <summary>Biaya Bayangan Non-Gulden &amp; Eksternalitas Tidak Dikonversi (${shadow.length} pos: logistik beras/bir, hadiah pelarian 8 rd, bunga rentenir, piutang 1762, &amp; 23 kasus misconduct)</summary>
          <div class="ak-disclosure-inner">
            <p class="box-sub" style="margin-bottom:8px">Pos-pos berikut sengaja <b>tidak dikonversi paksa ke gulden</b> guna menghindari distorsi kurs historis, namun membentuk biaya sosial-koersif nyata di luar neraca tambang.</p>
            <div class="table-wrap"><table class="ledger-table"><thead><tr><th>Tahun &amp; Kategori</th><th>Pos Biaya Bayangan</th><th>Ukuran Asli Arsip</th><th>Lapisan &amp; Rujukan</th></tr></thead><tbody>${shadowRows}</tbody></table></div>
          </div>
        </details>
      </section>
    `;
  }

  function renderAkuntansiPanel() {
    const host = $("akuntansiContent");
    if (!host) return;
    const me = DATA.mine_economics || [];
    const vis = DATA.visum_afschrijving || [];
    const debts = DATA.local_elite_debts || [];
    const assets = DATA.assets_consumptie || [];
    const std = DATA.assay_currency_standards || {};
    const curList = std.monetary_conversions || [];
    const asyList = std.assay_weights_standards || [];

    const totalSubjects = vis.reduce((s, v) => s + (Number(v.subject_count) || 0), 0);

    // E1 SVG timeline: key quantitative gulden/lease milestones without fabricating missing years
    const milestones = [
      { yr: "1674/75", lbl: "Westkust net +47,1k ƒ", val: 47120, pos: true },
      { yr: "1677 (6m)", lbl: "Salido rugi -3,1k ƒ", val: 3100, pos: false },
      { yr: "1682 awal", lbl: "Defisit awal -280k ƒ", val: 280000, pos: false },
      { yr: "1687 Jun", lbl: "Jual 403,1k vs beban 473,1k ƒ", val: 403133, pos: true },
      { yr: "1687 Jul", lbl: "Effecten 529,1k ƒ", val: 529078, pos: true },
      { yr: "1695", lbl: "Transfer 92 budak 6,5k ƒ", val: 6520, pos: true },
      { yr: "1733", lbl: "Tutup buku -164,4k ƒ", val: 164368, pos: false },
      { yr: "1737/38", lbl: "Likuidasi -40,6k ƒ", val: 40635, pos: false },
    ];
    const maxV = Math.max(1, ...milestones.map((m) => m.val));
    const W = 860, H = 200, padL = 52, padB = 38, barW = 68, gap = 28;
    const baseLineY = H - padB;
    const e1Pts = milestones.map((m, i) => {
      const cx = padL + i * (barW + gap) + barW / 2;
      const bh = Math.max(10, Math.round((m.val / maxV) * (H - padB - 32)));
      return { m, cx, py: baseLineY - bh };
    });
    const e1Trail = `<polyline points="${e1Pts.map((p) => `${p.cx},${p.py}`).join(" ")}" fill="none" stroke="var(--line-strong)" stroke-width="1.5" stroke-dasharray="4 3" />`;
    const svgBars = e1Trail + e1Pts.map(({ m, cx, py }) => {
      const fill = m.pos ? "#1b7a68" : "#b83b35";
      return `<g>
        <line x1="${cx}" y1="${baseLineY}" x2="${cx}" y2="${py}" stroke="${fill}" stroke-width="2.2" />
        <circle cx="${cx}" cy="${py}" r="6.2" fill="${fill}" stroke="var(--bg)" stroke-width="1.5" />
        <text x="${cx}" y="${py - 10}" text-anchor="middle" font-size="10" font-weight="700" font-family="ui-monospace, monospace" fill="var(--ink)">${esc((m.val / 1000).toFixed(1))}k</text>
        <text x="${cx}" y="${H - 18}" text-anchor="middle" font-size="10" font-weight="700" fill="var(--ink)">${esc(m.yr)}</text>
        <text x="${cx}" y="${H - 4}" text-anchor="middle" font-size="8.5" fill="var(--muted)">${esc(m.lbl.slice(0, 18))}</text>
      </g>`;
    }).join("");

    const e1Rows = me.map((r) => `<tr>
      <td><strong>${esc(r.year_fiscal)}</strong><br><span class="mono-meta">${esc(r.scope)}</span></td>
      <td><span class="badge">${esc(r.metric_type)}</span><br><span class="mono-meta">${esc(r.period)}</span></td>
      <td>${esc(r.revenue_raw || "—")}</td>
      <td>${esc(r.cost_raw || "—")}</td>
      <td><strong>${esc(r.net_raw || "—")}</strong>${r.ore_qty_raw ? `<br><span class="mono-meta">${esc(r.ore_qty_raw)}</span>` : ""}</td>
      <td>${esc(r.confidence_note)}<br><span class="mono-meta">${esc(r.source_document)} (${esc(r.source_ref)})</span></td>
    </tr>`).join("");

    const e2Rows = vis.map((v) => `<tr>
      <td><strong>${esc(v.visum_id)}</strong><br><span class="mono-meta">${esc(v.act_date)}</span></td>
      <td><strong>${esc(v.subjects_named)}</strong> (${esc(String(v.subject_count))} jiwa)<br><span class="mono-meta">Asal: ${esc(v.origin_recorded)} · Wafat/Hilang: ${esc(v.death_date_recorded)}</span></td>
      <td>${esc(v.surgeon_name)}<br><span class="mono-meta">Panitera: ${esc(v.secretary_name)}</span></td>
      <td>${esc(v.recorded_cause)}<br><span class="mono-meta">${esc(v.accounting_function)}</span></td>
      <td><em>"${esc(v.verbatim_excerpt)}"</em><br><span class="mono-meta">${esc(v.file_path)} L${esc(String(v.line_start))}–L${esc(String(v.line_end))}</span></td>
    </tr>`).join("");

    const e3Rows = debts.map((d) => `<tr>
      <td><strong>${esc(d.debt_id)}</strong> · ${esc(String(d.year))}<br><span class="mono-meta">${esc(d.date_label)}</span></td>
      <td><strong>${esc(d.local_counterparty)}</strong><br><span class="mono-meta">${esc(d.site_scope)}</span></td>
      <td><span class="badge">${esc(d.contract_type)}</span><br><strong>${esc(d.amount_raw)}</strong></td>
      <td>${esc(d.accounting_mechanism)}<br><span class="mono-meta">${esc(d.political_effect_note)}</span></td>
      <td><span class="badge">${esc(d.verification_status)}</span><br><span class="mono-meta">${esc(d.source_citation)}</span></td>
    </tr>`).join("");

    const e4Rows = assets.map((a) => `<tr>
      <td><strong>${esc(a.asset_id)}</strong> · ${esc(String(a.year))}<br><span class="mono-meta">${esc(a.category)}</span></td>
      <td><strong>${esc(a.item_name)}</strong><br><span class="mono-meta">${esc(a.site_scope)}</span></td>
      <td><strong>${esc(a.quantity_or_value_raw)}</strong></td>
      <td>${esc(a.accounting_treatment)}</td>
      <td><span class="badge">${esc(a.verification_status)}</span><br><span class="mono-meta">${esc(a.source_citation)}</span></td>
    </tr>`).join("");

    const e5CurRows = curList.map((c) => `<tr>
      <td><strong>${esc(c.unit_name)}</strong></td>
      <td>${esc(c.subdivision)}</td>
      <td>${esc(c.voc_accounting_context)}</td>
      <td><span class="mono-meta">${esc(c.source_ref)}</span></td>
    </tr>`).join("");

    const e5AsyRows = asyList.map((a) => `<tr>
      <td><strong>${esc(a.measure)}</strong></td>
      <td>${esc(a.ratio_definition)}</td>
      <td>${esc(a.salido_application)}</td>
      <td><span class="mono-meta">${esc(a.anomaly_crossref)}</span></td>
    </tr>`).join("");

    // E0 Sankey SVG: Publikasi-grade stacked Bezier ribbons (tidak menjumlahkan populasi lintas tahun)
    const skW = 1040, skH = 420;
    const sNodes = [
      { id: "S1682", col: 0, x: 228, y: 66, w: 14, h: 86, fill: "#2f6b9a", title: "Jagt Sillida (1682)", sub: "236 dibeli · f 10.509:4:5", align: "left" },
      { id: "S1732", col: 0, x: 228, y: 178, w: 14, h: 72, fill: "#1d7a64", title: "Binnenwijzend (1732)", sub: "190 dimuat di Boina · NA 11257", align: "left" },
      { id: "S1733", col: 0, x: 228, y: 276, w: 14, h: 78, fill: "#6e5294", title: "'t Huijs ten Donk (1733)", sub: "208 dimuat · dari-sillida-1733", align: "left" },

      { id: "M_MORT", col: 1, x: 514, y: 62, w: 14, h: 84, fill: "#b83b35", title: "Wafat di Laut / Pascatiba", sub: "172 (1682) · 39 (1732) · 7 (1733)", align: "top" },
      { id: "M_SAL", col: 1, x: 514, y: 188, w: 14, h: 176, fill: "#9a6420", title: "Simpul Padang → Cingkuk → Salido", sub: "64 (1682) · 151 (1732) · 201 (1733)", align: "top" },

      { id: "O_ROTE", col: 2, x: 786, y: 62, w: 14, h: 32, fill: "#1d7a64", title: "Tebus Tunai Rote (1690)", sub: "17 jiwa · 40–50 rx (NA 8494)", align: "right" },
      { id: "O_EEN", col: 2, x: 786, y: 118, w: 14, h: 58, fill: "#2f6b9a", title: "Eenhoorn → Batavia (1695)", sub: "92 budak · f 6.520:10:10", align: "right" },
      { id: "O_VIS", col: 2, x: 786, y: 200, w: 14, h: 38, fill: "#b83b35", title: "20 Akta Visum (1736–1737)", sub: "24 jiwa afschrijving (salida-1738)", align: "right" },
      { id: "O_LIQ", col: 2, x: 786, y: 262, w: 14, h: 108, fill: "#4f5b66", title: "Likuidasi 26 Jan 1738", sub: "172 Batavia (De Boot) + 67 Padang", align: "right" },
    ];
    const sMap = Object.fromEntries(sNodes.map((n) => [n.id, n]));
    const sLinks = [
      { a: "S1682", b: "M_MORT", qty: 172, lbl: "172 wafat (1682)" },
      { a: "S1682", b: "M_SAL", qty: 64, lbl: "64 tiba (1682)" },
      { a: "S1732", b: "M_MORT", qty: 39, lbl: "39 wafat (1732)" },
      { a: "S1732", b: "M_SAL", qty: 151, lbl: "151 di Salido (1732)" },
      { a: "S1733", b: "M_MORT", qty: 7, lbl: "7 wafat (1733)" },
      { a: "S1733", b: "M_SAL", qty: 201, lbl: "201 tiba (1733)" },
      { a: "M_SAL", b: "O_ROTE", qty: 17, lbl: "17 tebus Rote (1690)" },
      { a: "M_SAL", b: "O_EEN", qty: 92, lbl: "92 dikirim Batavia (1695)" },
      { a: "M_SAL", b: "O_VIS", qty: 24, lbl: "24 akta visum (1736–1737)" },
      { a: "M_SAL", b: "O_LIQ", qty: 239, lbl: "239 kohort likuidasi (1738)" },
    ];
    const outSum = {};
    const inSum = {};
    for (const l of sLinks) {
      outSum[l.a] = (outSum[l.a] || 0) + l.qty;
      inSum[l.b] = (inSum[l.b] || 0) + l.qty;
    }
    const outCur = {};
    const inCur = {};
    const sankeyGrads = [];
    const sankeyRibbons = [];
    const sankeyFlowTags = [];
    sLinks.forEach((l, idx) => {
      const na = sMap[l.a];
      const nb = sMap[l.b];
      const hA = (l.qty / outSum[l.a]) * na.h;
      const hB = (l.qty / inSum[l.b]) * nb.h;
      const y1t = na.y + (outCur[l.a] || 0);
      const y1b = y1t + hA;
      outCur[l.a] = (outCur[l.a] || 0) + hA;

      const y2t = nb.y + (inCur[l.b] || 0);
      const y2b = y2t + hB;
      inCur[l.b] = (inCur[l.b] || 0) + hB;

      const x1 = na.x + na.w;
      const x2 = nb.x;
      const mx = (x1 + x2) / 2;
      const gid = `skGrad_${idx}`;
      sankeyGrads.push(`<linearGradient id="${gid}" gradientUnits="userSpaceOnUse" x1="${x1}" y1="0" x2="${x2}" y2="0"><stop offset="0%" stop-color="${na.fill}"/><stop offset="100%" stop-color="${nb.fill}"/></linearGradient>`);
      const d = `M ${x1} ${y1t.toFixed(1)} C ${mx} ${y1t.toFixed(1)}, ${mx} ${y2t.toFixed(1)}, ${x2} ${y2t.toFixed(1)} L ${x2} ${y2b.toFixed(1)} C ${mx} ${y2b.toFixed(1)}, ${mx} ${y1b.toFixed(1)}, ${x1} ${y1b.toFixed(1)} Z`;
      sankeyRibbons.push(`<path class="sankey-ribbon" d="${d}" fill="url(#${gid})"><title>${esc(l.lbl)}</title></path>`);

      const midX = (x1 + x2) / 2;
      const midY = (y1t + y1b + y2t + y2b) / 4;
      sankeyFlowTags.push(`<g pointer-events="none"><rect x="${midX - 15}" y="${midY - 8}" width="30" height="16" rx="8" fill="var(--surface)" stroke="var(--line)" stroke-width="0.9"/><text x="${midX}" y="${midY + 3.5}" text-anchor="middle" font-size="9.5" font-weight="700" font-family="ui-monospace, monospace" fill="var(--ink)">${l.qty}</text></g>`);
    });

    const sankeyGuides = [
      { x: 235, lbl: "1 · PEMBELIAN & KAPAL" },
      { x: 521, lbl: "2 · PENYUSUTAN LAUT & SALIDO" },
      { x: 793, lbl: "3 · KELUARAN BUKU (1690–1738)" },
    ].map((g) => `<g>
      <line x1="${g.x}" y1="44" x2="${g.x}" y2="394" stroke="var(--line)" stroke-dasharray="3 4" stroke-width="1"/>
      <text x="${g.x}" y="26" text-anchor="middle" font-size="10" font-weight="700" letter-spacing="0.06em" fill="var(--muted)">${g.lbl}</text>
    </g>`).join("");

    const sankeyRects = sNodes.map((n) => {
      let lblHtml = "";
      if (n.align === "left") {
        lblHtml = `
          <text x="${n.x - 10}" y="${n.y + n.h / 2 - 4}" text-anchor="end" font-size="12" font-weight="700" fill="var(--ink)">${esc(n.title)}</text>
          <text x="${n.x - 10}" y="${n.y + n.h / 2 + 12}" text-anchor="end" font-size="10.5" fill="var(--muted)">${esc(n.sub)}</text>`;
      } else if (n.align === "right") {
        lblHtml = `
          <text x="${n.x + n.w + 10}" y="${n.y + n.h / 2 - 4}" text-anchor="start" font-size="12" font-weight="700" fill="var(--ink)">${esc(n.title)}</text>
          <text x="${n.x + n.w + 10}" y="${n.y + n.h / 2 + 12}" text-anchor="start" font-size="10.5" fill="var(--muted)">${esc(n.sub)}</text>`;
      } else {
        const ty = n.id === "M_MORT" ? n.y - 24 : n.y + n.h + 18;
        lblHtml = `
          <text x="${n.x + n.w / 2}" y="${ty}" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--ink)">${esc(n.title)}</text>
          <text x="${n.x + n.w / 2}" y="${ty + 14}" text-anchor="middle" font-size="10" fill="var(--muted)">${esc(n.sub)}</text>`;
      }
      return `<g>
        <rect x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" rx="4" fill="${n.fill}"></rect>
        ${lblHtml}
      </g>`;
    }).join("");

    host.innerHTML = `
      <section id="e0-sankey" class="ak-card">
        <div class="ak-card-head">
          <div>
            <h3>Pencacahan Arus Manusia yang Diperbudak (Sankey Kohort 1682–1738)</h3>
            <p class="box-sub">Pelayaran langsung Madagaskar (termasuk <b><i>Binnenwijzend</i> 1732</b> di Boina, <code>NA 11257</code>) hingga penyusutan laut, tebus tunai, 20 akta <i>visum</i>, dan likuidasi 1738. <b>Catatan epistemik:</b> angka antar-tahun berbeda <b>tidak dijumlahkan</b> menjadi populasi serentak.</p>
          </div>
        </div>
        <div class="sankey-frame">
          <svg id="sankeyEnslavedSvg" width="100%" viewBox="0 0 ${skW} ${skH}" role="img" aria-label="Diagram Sankey pencacahan budak Tambang Salido 1682-1738">
            <defs>${sankeyGrads.join("")}</defs>
            ${sankeyGuides}${sankeyRibbons}${sankeyRects}${sankeyFlowTags.join("")}
          </svg>
        </div>
      </section>

      ${renderModel5BCounterAccounting()}

      <section id="e1-neraca" class="ak-card">
        <div class="ak-card-head">
          <div>
            <h3>E1 &middot; Deret Waktu Neraca &amp; Sewa Tambang Salido (1674–1738 &middot; ${me.length} Baris)</h3>
            <p class="box-sub">Hijau = nilai jual / aset (<i>Effecten</i>) / transfer; Merah = kerugian / <i>lastpost</i> / defisit (satuan ribu gulden, tidak dijumlahkan lintas tahun).</p>
          </div>
        </div>
        <div class="sankey-frame" style="margin-bottom:10px">
          <svg width="100%" viewBox="0 0 ${W} ${H}" role="img" aria-label="Tonggak neraca Tambang Salido 1674-1738">${svgBars}</svg>
        </div>
        <details class="ak-inline-details">
          <summary>Lihat Tabel Lengkap Neraca E1 (${me.length} baris 1674–1738)</summary>
          <div class="ak-disclosure-inner">
            <p class="box-sub" style="margin-bottom:10px">Pembukuan tambang VOC memisahkan neraca aset akumulatif (<i>wesentlijke Effecten</i>, <code>f 529.078:4:4</code> pada 1687) dari akun beban berjalan (<i>lastpost</i>) sebelum beralih ke sewa tahunan (<code>80–160 rd/th</code>).</p>
            <div class="table-wrap"><table class="ledger-table"><thead><tr><th>Tahun &amp; Cakupan</th><th>Metrik</th><th>Pendapatan / Aset</th><th>Beban</th><th>Saldo / Kuantitas</th><th>Catatan &amp; Sumber</th></tr></thead><tbody>${e1Rows}</tbody></table></div>
          </div>
        </details>
      </section>

      <details id="e0-nias" class="ak-disclosure">
        <summary>
          <span><strong>Skema Pengadaan Budak Nias, 7 Kontrak 1693, &amp; Rujukan Sumber Luar (ESTA / IISH)</strong><small>4 tahap pengadaan (1668–1733), Radja Sillibo, &amp; studi Thi&eacute;baut (2015)</small></span>
          <span class="badge">1668–1733</span>
        </summary>
        <div class="ak-disclosure-body">
          <p style="margin:0 0 8px"><b>Bagaimana skema budak Nias dan apakah VOC menjalin hubungan dengan penguasa di Nias?</b> Arsip <i>Corpus Diplomaticum</i> dan <i>Generale Missiven</i> menunjukkan pengadaan budak Nias bertumpu pada kontrak proteksi politik dengan raja/regenten Nias serta perantara Padang:</p>
          <ol style="margin:0 0 10px 18px;padding:0;display:grid;gap:6px">
            <li><b>1668–1669 (Kontrak Proteksi Awal):</b> Ancaman serangan perbudakan dari Aceh mendorong kepala negeri Nias Utara, Nias Selatan, dan Hinako mencari perjanjian perlindungan ke pos VOC Padang.</li>
            <li><b>1675–1680-an (Tiga Kanal Pengadaan Paralel, <code>GM IV</code> L497, L11564, L15891):</b> Kapal <i>opkoop</i> langsung dari Padang (mis. <code>f 11.178:13:1</code>), lisensi dagang budak bagi tiga warga Tionghoa Padang, serta perantara Melayu sekitar <code>f 36–40</code> per jiwa.</li>
            <li><b>Januari–Mei 1693 (Ekspedisi Vaandrig Joannes Sas, <code>CD IV</code> <code>DIL–DLVI</code>, hlm. 13–54):</b> Penandatanganan <b>7 traktat resmi</b>—termasuk dengan <b>Radja Sillibo</b> (<code>26 April 1693</code>) dan 8 desa <i>Kleyn Gido</i> (<code>2–3 Mei 1693</code>)—yang mematok monopoli pembelian budak dan pengembalian pelarian.</li>
            <li><b>1733 (Krisis &amp; Peralihan di Baros, <code>RVJ-04/05</code>):</b> Pasca-pelarian 7 budak pembakaran kapur asal Nias, Dewan Padang menghentikan pengiriman budak ke Baros dan menyewa <b>10 <i>vrije Niassers</i></b> (pekerja Nias merdeka).</li>
          </ol>
          <p style="margin:0"><b>Rujukan Silang Sumber Luar (<code>dataverse.nl</code>, ESTA / IISH, &amp; Thi&eacute;baut 2015):</b> Terhubung ke proyek <b>ESTA (IISH Amsterdam)</b>, riset <b>Rafa&euml;l Thi&eacute;baut (2015)</b> atas pelayaran <i>Binnenwijzend</i> 1732 (<code>NA 1.04.02 inv. 11257</code>, Boina, <i>Don Jan Sandpinder</i> &amp; <i>Crismis</i>), serta <b>GLOBALISE</b>.</p>
        </div>
      </details>

      <details id="e2-visum" class="ak-disclosure">
        <summary>
          <span><strong>E2 &middot; Register 20 Akta <i>Visum</i> Forensik &amp; <i>Afschrijving</i> Budak (1736–1737)</strong><small>Legalisasi notarial Christoffel Stigehuijs &amp; 3 ahli bedah menjelang likuidasi 1738</small></span>
          <span class="badge">${vis.length} akta &middot; ${totalSubjects} jiwa</span>
        </summary>
        <div class="ak-disclosure-body">
          <p class="box-sub" style="margin:0 0 10px">Penghapusan aset tubuh manusia dari buku tambang wajib dilegalisasi lewat akta notarial dan visum ahli bedah (Thomas Wildschut, Christiaan August M&uuml;ller, Jan Barents Lont), termasuk pelarian <i>Loeppo</i> asal Malabar (<code>VIS-13</code>).</p>
          <div class="table-wrap"><table class="ledger-table"><thead><tr><th>ID &amp; Tanggal Akta</th><th>Subjek &amp; Asal</th><th>Pemeriksa &amp; Panitera</th><th>Sebab &amp; Fungsi Akuntansi</th><th>Kutipan Naskah (<code>salida-1738.md</code>)</th></tr></thead><tbody>${e2Rows}</tbody></table></div>
        </div>
      </details>

      <details id="e3-piutang" class="ak-disclosure">
        <summary>
          <span><strong>E3 &middot; Buku Piutang &amp; Kontrak Fiskal Elite Lokal (1681–1762)</strong><small>Mekanisme <i>settling-up</i>, penyitaan <i>gerechtigheid</i> Indrapura, &amp; tunggakan elite Salido</small></span>
          <span class="badge">${debts.length} entri</span>
        </summary>
        <div class="ak-disclosure-body">
          <p class="box-sub" style="margin:0 0 10px">Pembukuan Pulau Cingkuk menahan hak upeti tahunan (<i>gerechtigheid</i>) Indrapura dan Majutta (<i>vereffening</i>) sambil menjaga pokok utang debit dan mencatat tunggakan elite Painan–Salido–Sungai Pagu.</p>
          <div class="table-wrap"><table class="ledger-table"><thead><tr><th>ID &amp; Tahun</th><th>Pihak Lokal</th><th>Jenis &amp; Nominal</th><th>Mekanisme Pembukuan &amp; Dampak Politik</th><th>Status &amp; Sumber</th></tr></thead><tbody>${e3Rows}</tbody></table></div>
        </div>
      </details>

      <details id="e4-aset" class="ak-disclosure">
        <summary>
          <span><strong>E4 &middot; Inventaris Aset Tetap, <i>Consumptie</i> Bahan, &amp; Likuidasi Perkakas (1682–1741)</strong><small>Terowongan tambang, mesiu, rumah sakit Cingkuk, &amp; perataan <i>bepaggering</i> 1738</small></span>
          <span class="badge">${assets.length} entri</span>
        </summary>
        <div class="ak-disclosure-body">
          <p class="box-sub" style="margin:0 0 10px">Buku terpisah (<i>mijns consumptie boeckje</i>) mencatat mesiu, timah, arang, perak murni uji, aset terowongan (<i>Princenstolle</i>, <i>Van Cloon</i>), hingga pembongkaran pagar 1738 sebelum pos digeser ke <b>Kroonenburg</b>.</p>
          <div class="table-wrap"><table class="ledger-table"><thead><tr><th>ID &amp; Kategori</th><th>Item / Infrastruktur</th><th>Kuantitas / Nilai</th><th>Perlakuan Akuntansi</th><th>Status &amp; Sumber</th></tr></thead><tbody>${e4Rows}</tbody></table></div>
        </div>
      </details>

      <details id="e5-assay" class="ak-disclosure">
        <summary>
          <span><strong>E5 &middot; Standar <i>Assay</i> Kadar Bijih &amp; Konversi Kurs Moneter VOC</strong><small>Gulden:stuiver:penning, rijksdaalder, agio opgelt, &amp; Centner–Pond–Mark–Loth–Grein</small></span>
          <span class="badge">${curList.length + asyList.length} standar</span>
        </summary>
        <div class="ak-disclosure-body">
          <p class="box-sub" style="margin:0 0 10px">Pemetaan konversi satuan rekening Eropa, koin sirkulasi Hindia, serta bobot uji logam mulia yang menjelaskan disparitas leleh Batavia vs Amsterdam 1679 dan anomali <code>AN-001..AN-005</code>.</p>
          <div class="table-wrap" style="margin-bottom:12px"><table class="ledger-table"><thead><tr><th>Satuan Moneter</th><th>Subdivisi / Kurs</th><th>Konteks Pembukuan VOC</th><th>Rujukan</th></tr></thead><tbody>${e5CurRows}</tbody></table></div>
          <div class="table-wrap"><table class="ledger-table"><thead><tr><th>Standar Bobot / Tarif Assay</th><th>Definisi Rasio</th><th>Penerapan di Salido</th><th>Tautan Anomali</th></tr></thead><tbody>${e5AsyRows}</tbody></table></div>
        </div>
      </details>
      ${renderIishComparativeSection()}
    `;

    ($("panel-akuntansi") || host).querySelectorAll('a[href^="#e"]').forEach((lnk) => {
      lnk.addEventListener("click", () => {
        const tgt = document.querySelector(lnk.getAttribute("href"));
        if (tgt && tgt.tagName === "DETAILS") tgt.open = true;
      });
    });
  }

  function renderIishComparativeSection() {
    if (!IISH_COMP || !IISH_COMP.summary_stats) return "";
    const st = IISH_COMP.summary_stats;
    const cmp = IISH_COMP.salido_consumption_comparison || {};
    const fmtStats = (o) => (o && o.count ? `${o.count} entri · min fl ${o.min_fl} · median fl ${o.median_fl} · rerata fl ${o.mean_fl} · maks fl ${o.max_fl}` : "—");
    const sampleRows = (IISH_COMP.slave_price_rows || [])
      .filter((r) => r.dutch_guilders_per_person != null && /Nias|Padang|Madagas/i.test(r.place_std || ""))
      .slice(0, 10)
      .map(
        (r) => `<tr>
          <td><code>${esc(r.year || r.date || "—")}</code></td>
          <td>${esc(r.place_std)}</td>
          <td>${r.n != null ? esc(String(r.n)) : "—"}</td>
          <td>${r.price_raw != null ? `${esc(String(r.price_raw))} ${esc(r.currency || "")}` : "—"}</td>
          <td><code>fl ${esc(Number(r.dutch_guilders_per_person).toFixed(2))}</code></td>
          <td>${esc(r.source || "—")}</td>
        </tr>`
      )
      .join("");
    const bgbRows = (IISH_COMP.bgb_westkust_rows || [])
      .slice(0, 8)
      .map(
        (r) => `<tr>
          <td><code>${esc(r.year || r.book_year || "—")}</code></td>
          <td>${esc(r.ship || "—")}</td>
          <td>${esc(r.departure)} → ${esc(r.arrival)}</td>
          <td>${r.n != null ? esc(String(r.n)) : "—"}</td>
          <td>${r.dutch_guilders_per_slave != null ? `<code>fl ${esc(String(r.dutch_guilders_per_slave))}</code>` : "nvt"}</td>
        </tr>`
      )
      .join("");
    return `
      <details id="e6-iish-dataverse" class="ak-disclosure">
        <summary>
          <span><strong>E6 &middot; Komparasi Sumber Luar DataverseNL / ESTA–IISH (<code>JPJJ0M</code> &amp; <code>ZXZNLL</code>)</strong><small>Stratifikasi harga beli BGB/VOC di Madagaskar, Nias, &amp; Padang serta pelayaran 1677–1780</small></span>
          <span class="badge">IISH Dataverse</span>
        </summary>
        <div class="ak-disclosure-body">
          <div class="boundary-box" style="margin-bottom:12px">
            <p style="margin:0 0 6px"><b>Stratifikasi Harga Beli Budak BGB/VOC (Gulden Belanda/jiwa, <code>doi:10.34894/JPJJ0M</code>):</b> <b>Madagaskar Borongan VOC (1677–1686)</b> (${esc(fmtStats(st.madagascar_voc_wholesale_1677_1686))}) · <b>Nias (1679–1700)</b> (${esc(fmtStats(st.nias_dutch_fl_per_person))}) · <b>Padang Era Tambang VOC (1675–1700)</b> (${esc(fmtStats(st.padang_voc_mine_era_1675_1700))}) · <b>Padang Pasca-Tambang Swasta (1750–1780)</b> (${esc(fmtStats(st.padang_post_mine_private_1750_1780))}).</p>
            <p style="margin:0 0 6px"><b>Peringatan Metodologis (Anti-Bias Agregasi):</b> ${esc(st.critical_methodological_note || "")}</p>
            <p style="margin:0 0 6px"><b>Kontras Biaya Pemeliharaan Tahunan:</b> ${esc(cmp.note || "")}</p>
            <p style="margin:0"><b>Dataset Terbatas (Agenda Konsultasi IISH Amsterdam):</b> Tiga dataset Madagaskar/VOC di DataverseNL masih berstatus <code>restricted=True</code> (<i>Jane Hooper</i> <code>doi:10.34894/CWOEDA</code>, <i>Rafaël Thiébaut</i> <code>doi:10.34894/BTZ0NE</code>, dan <i>VOC References</i> <code>doi:10.34894/16PABV</code>).</p>
          </div>
          <div class="table-wrap" style="margin-bottom:12px">
            <table class="ledger-table">
              <thead><tr><th>Tahun</th><th>Wilayah (IISH)</th><th>Jumlah</th><th>Harga Asli</th><th>Dutch fl/jiwa</th><th>Sumber Arsip (JPJJ0M)</th></tr></thead>
              <tbody>${sampleRows}</tbody>
            </table>
          </div>
          <div class="table-wrap">
            <table class="ledger-table">
              <thead><tr><th>Boekjaar</th><th>Kapal (BGB)</th><th>Rute</th><th>Jumlah</th><th>Dutch fl/jiwa</th></tr></thead>
              <tbody>${bgbRows}</tbody>
            </table>
          </div>
        </div>
      </details>
    `;
  }

  function showEvidenceSource(eid) {
    const ev = DATA.evidence.find((x) => x.evidence_id === eid);
    if (!ev) return;
    const warn =
      ev.source_layer === "HTR_UNCHECKED"
        ? `<div class="source-warn"><b>HTR_UNCHECKED:</b> Teks mesin NA 1.04.02 ini belum diperiksa terhadap citra scan asli.</div>`
        : ev.source_layer === "VOC_7964_DOCX"
          ? `<div class="source-warn"><b>DOCX_TIDAK_DIPERIKSA:</b> Model mikro-arsip <code>VOC 7964</code>; terpisah dari korpus cetak Batavia.</div>`
          : ev.source_layer === "TRANSKRIPSI_PENELITI_DOCX"
            ? `<div class="source-verified"><b>TRANSKRIPSI_PENELITI_DOCX (TRANSKRIPSI_MANUAL_PENELITI):</b> Transkripsi manual &amp; terjemahan peneliti dari bundel <code>NA 1.04.02</code>.</div>`
            : "";
    const html = `
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
        <code>${esc(ev.evidence_id)}</code>
        <span class="badge layer-${esc(ev.source_layer)}">${esc(ev.source_layer)}</span>
      </div>
      ${warn}
      <div class="source-kv"><strong>Tanggal:</strong> ${esc(ev.date_label)} (${esc(ev.date_type)})<br><strong>Tempat:</strong> ${esc(ev.place_context)}</div>
      <div class="source-kv"><strong>Ringkasan:</strong> ${esc(ev.analytical_summary)}<br><strong>Catatan angka/norma:</strong> ${esc(ev.headcount_note)}</div>
      <div class="source-quote">"${esc(ev.verbatim_quote)}"</div>
      <div class="loc">Sumber: ${esc(ev.source_citation)}<br>Berkas: <code>${esc(ev.file_path)}:${ev.line_start}-${ev.line_end}</code></div>`;
    openSourcePanel(ev.evidence_id, `${ev.evidence_id} (${ev.year})`, html, `${ev.source_citation} [${ev.file_path}:${ev.line_start}-${ev.line_end}]`);
  }

  function showManifestSource(mid) {
    const m = (DATA.ship_manifests || []).find((x) => x.manifest_id === mid);
    if (!m) return;
    const warn =
      m.source_layer === "HTR_UNCHECKED"
        ? `<div class="source-warn"><b>HTR_UNCHECKED:</b> Pembukuan kapal <i>${esc(m.ship_name)}</i> ini berasal dari ekstrak HTR belum terverifikasi scan.</div>`
        : m.source_layer === "TRANSKRIPSI_PENELITI_DOCX"
          ? `<div class="source-verified"><b>TRANSKRIPSI_PENELITI_DOCX (TRANSKRIPSI_MANUAL_PENELITI):</b> Transkripsi manual &amp; terjemahan peneliti atas pengiriman kapal <i>${esc(m.ship_name)}</i>.</div>`
          : "";
    const html = `
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
        <code>${esc(m.manifest_id)}</code>
        <span class="badge layer-${esc(m.source_layer)}">${esc(m.source_layer)}</span>
        <span class="badge">${esc(m.manifest_category)}</span>
      </div>
      ${warn}
      <div class="source-kv"><strong>Kapal:</strong> ${esc(m.ship_type)} <i>${esc(m.ship_name)}</i><br><strong>Rute:</strong> ${esc(m.route_from)} → ${esc(m.route_to)}<br><strong>Tanggal:</strong> ${esc(m.date_label)}</div>
      <div class="source-kv"><strong>Nilai Faktur:</strong> <code>${esc(m.cargo_value_raw)}</code><br><strong>Budak di Kargo:</strong> ${esc(m.enslaved_in_cargo_count)} (${esc(m.enslaved_in_cargo_note)})</div>
      <div class="source-kv"><strong>Isi Muatan:</strong> ${esc(m.cargo_items_summary)}</div>
      <div class="source-quote">"${esc(m.verbatim_quote)}"</div>
      <div class="loc">Sumber: ${esc(m.source_citation)}<br>Berkas: <code>${esc(m.file_path)}:${m.line_start}-${m.line_end}</code></div>`;
    openSourcePanel(
      m.manifest_id,
      `${m.ship_type} ${m.ship_name} (${m.year})`,
      html,
      `${m.ship_type} ${m.ship_name} (${m.date_label}) — ${m.source_citation} [${m.file_path}:${m.line_start}-${m.line_end}]`
    );
  }

  function switchTab(tabName) {
    state.activeTab = tabName;
    document.querySelectorAll(".top-tabs .tab-btn").forEach((b) => {
      const on = b.dataset.tab === tabName;
      b.classList.toggle("active", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
    document.querySelectorAll(".tab-panel").forEach((p) => {
      p.hidden = p.id !== `panel-${tabName}`;
    });
    if (tabName === "peta" && map) {
      setTimeout(() => {
        map.invalidateSize();
        drawLeafletRoutesAndPorts();
      }, 60);
    }
  }

  function bindEvents() {
    document.querySelector(".top-tabs").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-tab]");
      if (btn) switchTab(btn.dataset.tab);
    });

    if ($("btn-toggle-hero")) {
      $("btn-toggle-hero").addEventListener("click", () => {
        state.heroCollapsed = !state.heroCollapsed;
        renderHero();
      });
    }

    if ($("heroOpsiPills")) {
      $("heroOpsiPills").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-opsi]");
        if (!btn) return;
        const o = btn.dataset.opsi;
        if (o === "A") {
          state.htrInventoryFilter = "";
          state.htrStatus = "ALL";
          state.htrPhase = "ALL";
          if ($("htrPhaseSelect")) $("htrPhaseSelect").value = "ALL";
          document.querySelectorAll("#htrStatusFilters .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.rstatus === "ALL"));
          setHtrOpsiFilter("OPSI_A");
          switchTab("htr");
        } else if (o === "B") {
          state.crossScope = "KORPUS_HTR";
          document.querySelectorAll("#crossScopeFilters .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.scope === "KORPUS_HTR"));
          renderCrossTest();
          renderMineEconomics();
          switchTab("uji");
        } else if (o === "C") {
          state.htrInventoryFilter = "";
          state.htrStatus = "ALL";
          state.htrPhase = "ALL";
          if ($("htrPhaseSelect")) $("htrPhaseSelect").value = "ALL";
          document.querySelectorAll("#htrStatusFilters .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.rstatus === "ALL"));
          setHtrOpsiFilter("OPSI_C");
          switchTab("htr");
        } else if (o === "MISCONDUCT") {
          state.misconductCategory = "ALL";
          state.misconductLayer = "ALL";
          state.misconductSearch = "";
          if ($("misconductCatSelect")) $("misconductCatSelect").value = "ALL";
          if ($("misconductLayerSelect")) $("misconductLayerSelect").value = "ALL";
          if ($("misconductSearch")) $("misconductSearch").value = "";
          renderMisconduct();
          switchTab("misconduct");
        }
      });
    }

    if ($("heroPhasePills")) {
      $("heroPhasePills").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-jump-tab]");
        if (!btn) return;
        const tab = btn.dataset.jumpTab;
        const phase = btn.dataset.phase || "";
        if (tab === "htr" && phase) {
          state.htrPhase = phase;
          state.htrInventoryFilter = "";
          if ($("htrPhaseSelect")) $("htrPhaseSelect").value = phase;
          renderHtrPackets();
        }
        switchTab(tab);
      });
    }

    if ($("heroMetrics")) {
      $("heroMetrics").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-jump-tab]");
        if (!btn) return;
        const tab = btn.dataset.jumpTab;
        const msub = btn.dataset.msub || "";
        if (tab === "matriks" && msub) {
          state.matriksSubView = msub;
          document.querySelectorAll("#matriksSubSwitch .seg-btn").forEach((b) => {
            b.classList.toggle("active", b.dataset.msub === msub);
          });
          renderMatriksNa();
        }
        switchTab(tab);
      });
    }

    if ($("heroQuickSearch")) {
      $("heroQuickSearch").addEventListener("input", (ev) => {
        renderHeroQuickResults(ev.target.value);
      });
      $("heroQuickSearch").addEventListener("focus", (ev) => {
        if ((ev.target.value || "").trim().length >= 2) renderHeroQuickResults(ev.target.value);
      });
    }

    if ($("heroQuickResults")) {
      $("heroQuickResults").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-qkind]");
        if (!btn) return;
        const kind = btn.dataset.qkind;
        const id = btn.dataset.qid;
        $("heroQuickResults").hidden = true;
        if (kind === "HTR") {
          switchTab("htr");
          showHtrPacketSource(id);
        } else if (kind === "MANIFEST") {
          switchTab("faktur");
          showManifestSource(id);
        } else if (kind === "LAPIS4") {
          switchTab("lapis4");
          showSettlementSource(id);
        } else if (kind === "RVJ") {
          switchTab("rvj");
          showRvjSource(id);
        } else if (kind === "MISCONDUCT") {
          switchTab("misconduct");
          showMisconductSource(id);
        } else if (kind === "PAY") {
          switchTab("payroll");
          showPayrollSource(id);
        } else if (kind === "GLOSS") {
          state.matriksSubView = "glossary";
          state.glossaryKind = "ALL";
          state.glossarySearch = id;
          if ($("glossarySearch")) $("glossarySearch").value = id;
          document.querySelectorAll("#matriksSubSwitch .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.msub === "glossary"));
          renderMatriksNa();
          renderGlossary();
          switchTab("matriks");
        } else if (kind === "ECON") {
          state.econScope = "ALL";
          if ($("econScopeFilter")) $("econScopeFilter").value = "ALL";
          renderMineEconomics();
          switchTab("uji");
        }
      });
    }

    document.addEventListener("click", (ev) => {
      if ($("heroQuickResults") && !ev.target.closest(".hero-search-wrap")) {
        $("heroQuickResults").hidden = true;
      }
      const pidBtn = ev.target.closest("[data-pid]");
      if (pidBtn && !pidBtn.closest("#htrTableBody")) {
        showHtrPacketSource(pidBtn.dataset.pid);
      }
    });

    $("btn-toggle-source").addEventListener("click", () => {
      if (state.sourceOpen) closeSourcePanel();
      else {
        $("sourcePanel").hidden = false;
        state.sourceOpen = true;
        $("workspaceLayout").classList.add("has-source");
        $("btn-toggle-source").setAttribute("aria-pressed", "true");
        if (map) setTimeout(() => map.invalidateSize(), 60);
      }
    });

    $("btnCloseSource").addEventListener("click", closeSourcePanel);
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") {
        if ($("heroQuickResults") && !$("heroQuickResults").hidden) {
          $("heroQuickResults").hidden = true;
        } else if (state.sourceOpen) {
          closeSourcePanel();
        }
      }
    });

    $("btnCopyCitation").addEventListener("click", async () => {
      if (!lastCitation) return;
      try {
        await navigator.clipboard.writeText(lastCitation);
        $("copyStatus").textContent = "Sitasi disalin";
      } catch {
        $("copyStatus").textContent = lastCitation;
      }
    });

    $("btn-theme").addEventListener("click", () => {
      state.theme = state.theme === "light" ? "dark" : "light";
      document.documentElement.dataset.theme = state.theme === "dark" ? "dark" : "";
      $("btn-theme").textContent = state.theme === "dark" ? "Terang" : "Gelap";
      applyCartoBasemap();
    });

    $("toggleHtr").addEventListener("change", (ev) => {
      state.showHtr = ev.target.checked;
      renderAll();
    });
    $("toggleVoc7964").addEventListener("change", (ev) => {
      state.showVoc7964 = ev.target.checked;
      renderAll();
    });

    $("mapCatFilters").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-mcat]");
      if (!btn) return;
      state.mapCategory = btn.dataset.mcat;
      document.querySelectorAll("#mapCatFilters .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      drawLeafletRoutesAndPorts();
    });

    $("mapViewPresets").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-view]");
      if (btn) setMapView(btn.dataset.view);
    });

    $("toggleBandaSapuluah").addEventListener("change", (ev) => {
      state.showBandaSapuluah = ev.target.checked;
      drawLeafletRoutesAndPorts();
    });

    if ($("togglePaksiSelatan")) {
      $("togglePaksiSelatan").addEventListener("change", (ev) => {
        state.showPaksiSelatan = ev.target.checked;
        drawLeafletRoutesAndPorts();
      });
    }

    $("mapVoyageList").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-mid]");
      if (btn) showManifestSource(btn.dataset.mid);
    });

    $("manifestSearch").addEventListener("input", (ev) => {
      state.manifestSearch = ev.target.value;
      renderManifestTable();
    });
    $("manifestCatSelect").addEventListener("change", (ev) => {
      state.manifestCategory = ev.target.value;
      renderManifestTable();
    });
    $("manifestSort").addEventListener("change", (ev) => {
      state.manifestSort = ev.target.value;
      renderManifestTable();
    });
    $("manifestTableBody").addEventListener("click", (ev) => {
      const tr = ev.target.closest("tr[data-mid]");
      if (tr) showManifestSource(tr.dataset.mid);
    });

    $("crossScopeFilters").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-scope]");
      if (!btn) return;
      state.crossScope = btn.dataset.scope;
      document.querySelectorAll("#crossScopeFilters .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      renderCrossTest();
    });
    $("verdictSelect").addEventListener("change", (ev) => {
      state.verdict = ev.target.value;
      renderCrossTest();
    });
    $("crossListPane").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-xid]");
      if (!btn) return;
      state.selectedCrossId = btn.dataset.xid;
      renderCrossTest();
    });
    $("crossDetailPane").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-eid]");
      if (!btn) return;
      const id = btn.dataset.eid;
      if (id.startsWith("SM-")) showManifestSource(id);
      else if (id.startsWith("HTR-") || id.startsWith("GT-")) showHtrPacketSource(id);
      else showEvidenceSource(id);
    });
    if ($("econScopeFilter")) {
      $("econScopeFilter").addEventListener("change", (ev) => {
        state.econScope = ev.target.value;
        renderMineEconomics();
      });
    }

    $("demographySvgWrap").addEventListener("click", (ev) => {
      const g = ev.target.closest("[data-eid]");
      if (g) showEvidenceSource(g.dataset.eid);
    });

    $("corpusSearch").addEventListener("input", (ev) => {
      state.corpusSearch = ev.target.value;
      renderCorpusTable();
    });
    $("layerFilter").addEventListener("change", (ev) => {
      state.layer = ev.target.value;
      renderCorpusTable();
    });
    $("originFilter").addEventListener("change", (ev) => {
      state.origin = ev.target.value;
      renderCorpusTable();
    });
    $("evidenceBody").addEventListener("click", (ev) => {
      const tr = ev.target.closest("tr[data-eid]");
      if (tr) showEvidenceSource(tr.dataset.eid);
    });

    const syncLapis4LayerBtns = () => {
      document.querySelectorAll("#lapis4LayerFilters .seg-btn").forEach((b) => {
        b.classList.toggle("active", b.dataset.lnum === String(state.lapis4Layer));
      });
    };

    $("lapis4Cards").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-lnum]");
      if (!btn) return;
      state.lapis4Layer = String(state.lapis4Layer) === btn.dataset.lnum ? "ALL" : btn.dataset.lnum;
      syncLapis4LayerBtns();
      renderLapis4();
    });
    $("lapis4LayerFilters").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-lnum]");
      if (!btn) return;
      state.lapis4Layer = btn.dataset.lnum;
      syncLapis4LayerBtns();
      renderLapis4();
    });
    $("lapis4Pathways").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-pway]");
      if (!btn) return;
      state.lapis4Pathway = state.lapis4Pathway === btn.dataset.pway ? "ALL" : btn.dataset.pway;
      $("lapis4PathwaySelect").value = state.lapis4Pathway;
      renderLapis4();
    });
    $("lapis4PathwaySelect").addEventListener("change", (ev) => {
      state.lapis4Pathway = ev.target.value;
      renderLapis4();
    });
    $("lapis4Search").addEventListener("input", (ev) => {
      state.lapis4Search = ev.target.value;
      renderLapis4();
    });
    $("lapis4Body").addEventListener("click", (ev) => {
      const tr = ev.target.closest("tr[data-cid]");
      if (tr) showSettlementSource(tr.dataset.cid);
    });

    $("rvjCards").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-rcat]");
      if (!btn) return;
      state.rvjCategory = state.rvjCategory === btn.dataset.rcat ? "ALL" : btn.dataset.rcat;
      $("rvjCatSelect").value = state.rvjCategory;
      renderRvj();
    });
    $("rvjCatSelect").addEventListener("change", (ev) => {
      state.rvjCategory = ev.target.value;
      renderRvj();
    });
    $("rvjGroupSelect").addEventListener("change", (ev) => {
      state.rvjGroup = ev.target.value;
      renderRvj();
    });
    $("rvjSearch").addEventListener("input", (ev) => {
      state.rvjSearch = ev.target.value;
      renderRvj();
    });
    $("rvjBody").addEventListener("click", (ev) => {
      const tr = ev.target.closest("tr[data-vid]");
      if (tr) showRvjSource(tr.dataset.vid);
    });

    if ($("misconductCards")) {
      $("misconductCards").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-mcat]");
        if (!btn) return;
        state.misconductCategory = state.misconductCategory === btn.dataset.mcat ? "ALL" : btn.dataset.mcat;
        if ($("misconductCatSelect")) $("misconductCatSelect").value = state.misconductCategory;
        renderMisconduct();
      });
    }
    if ($("misconductGuardNote")) {
      $("misconductGuardNote").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-mcid]");
        if (btn) showMisconductSource(btn.dataset.mcid);
      });
    }
    if ($("misconductCatSelect")) {
      $("misconductCatSelect").addEventListener("change", (ev) => {
        state.misconductCategory = ev.target.value;
        renderMisconduct();
      });
    }
    if ($("misconductLayerSelect")) {
      $("misconductLayerSelect").addEventListener("change", (ev) => {
        state.misconductLayer = ev.target.value;
        renderMisconduct();
      });
    }
    if ($("misconductSearch")) {
      $("misconductSearch").addEventListener("input", (ev) => {
        state.misconductSearch = ev.target.value;
        renderMisconduct();
      });
    }
    if ($("misconductBody")) {
      $("misconductBody").addEventListener("click", (ev) => {
        const tr = ev.target.closest("tr[data-mcid]");
        if (tr) showMisconductSource(tr.dataset.mcid);
      });
    }

    if ($("payrollCards")) {
      $("payrollCards").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-ppg]");
        if (!btn) return;
        state.payrollPeriod = state.payrollPeriod === btn.dataset.ppg ? "ALL" : btn.dataset.ppg;
        if ($("payrollPeriodSelect")) $("payrollPeriodSelect").value = state.payrollPeriod;
        renderPayrollLedgers();
      });
    }
    if ($("payrollPeriodSelect")) {
      $("payrollPeriodSelect").addEventListener("change", (ev) => {
        state.payrollPeriod = ev.target.value;
        renderPayrollLedgers();
      });
    }
    if ($("payrollLayerSelect")) {
      $("payrollLayerSelect").addEventListener("change", (ev) => {
        state.payrollLayer = ev.target.value;
        renderPayrollLedgers();
      });
    }
    if ($("payrollSearch")) {
      $("payrollSearch").addEventListener("input", (ev) => {
        state.payrollSearch = ev.target.value;
        renderPayrollLedgers();
      });
    }
    if ($("payrollBody")) {
      $("payrollBody").addEventListener("click", (ev) => {
        const tr = ev.target.closest("tr[data-payid]");
        if (tr) showPayrollSource(tr.dataset.payid);
      });
    }

    if ($("htrOpsiFilters")) {
      $("htrOpsiFilters").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-hop]");
        if (btn) setHtrOpsiFilter(btn.dataset.hop);
      });
    }
    if ($("htrOpsiBanner")) {
      $("htrOpsiBanner").addEventListener("click", (ev) => {
        if (ev.target.dataset.hopReset) {
          setHtrOpsiFilter("ALL");
        } else if (ev.target.id === "btnJumpOpsiBEcon") {
          state.crossScope = "KORPUS_HTR";
          document.querySelectorAll("#crossScopeFilters .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.scope === "KORPUS_HTR"));
          renderCrossTest();
          renderMineEconomics();
          switchTab("uji");
        } else if (ev.target.id === "btnJumpOpsiCMatrix") {
          state.matriksSubView = "na";
          state.matriksPriority = "Testamenten";
          state.matriksLocalStatus = "ALL";
          state.matriksActivity = "ALL";
          if ($("matriksPriorityFilter")) $("matriksPriorityFilter").value = "Testamenten";
          if ($("matriksLocalFilter")) $("matriksLocalFilter").value = "ALL";
          if ($("matriksActivityFilter")) $("matriksActivityFilter").value = "ALL";
          document.querySelectorAll("#matriksSubSwitch .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.msub === "na"));
          renderMatriksNa();
          switchTab("matriks");
        } else if (ev.target.id === "btnJumpOpsiCLapis4") {
          state.lapis4Layer = "ALL";
          state.lapis4Pathway = "EMANSIPASI_TESTAMENTARIA";
          if ($("lapis4PathwaySelect")) $("lapis4PathwaySelect").value = "EMANSIPASI_TESTAMENTARIA";
          document.querySelectorAll("#lapis4LayerFilters .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.lnum === "ALL"));
          renderLapis4();
          switchTab("lapis4");
        }
      });
    }

    if ($("htrStatusFilters")) {
      $("htrStatusFilters").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-rstatus]");
        if (!btn) return;
        state.htrStatus = btn.dataset.rstatus;
        document.querySelectorAll("#htrStatusFilters .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
        renderHtrPackets();
      });
    }
    if ($("htrPhaseSelect")) {
      $("htrPhaseSelect").addEventListener("change", (ev) => {
        state.htrPhase = ev.target.value;
        renderHtrPackets();
      });
    }
    if ($("htrSearch")) {
      $("htrSearch").addEventListener("input", (ev) => {
        state.htrSearch = ev.target.value;
        renderHtrPackets();
      });
    }
    if ($("htrInvChip")) {
      $("htrInvChip").addEventListener("click", (ev) => {
        if (ev.target.id === "btnClearHtrInv") {
          state.htrInventoryFilter = "";
          renderHtrPackets();
        }
      });
    }
    if ($("htrTableBody")) {
      $("htrTableBody").addEventListener("click", (ev) => {
        const tr = ev.target.closest("tr[data-pid]");
        if (tr) showHtrPacketSource(tr.dataset.pid);
      });
    }

    if ($("matriksSubSwitch")) {
      $("matriksSubSwitch").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-msub]");
        if (!btn) return;
        state.matriksSubView = btn.dataset.msub;
        document.querySelectorAll("#matriksSubSwitch .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
        renderMatriksNa();
      });
    }
    if ($("matriksLocalFilter")) {
      $("matriksLocalFilter").addEventListener("change", (ev) => {
        state.matriksLocalStatus = ev.target.value;
        renderMatriksNa();
      });
    }
    if ($("matriksPriorityFilter")) {
      $("matriksPriorityFilter").addEventListener("change", (ev) => {
        state.matriksPriority = ev.target.value;
        renderMatriksNa();
      });
    }
    if ($("matriksActivityFilter")) {
      $("matriksActivityFilter").addEventListener("change", (ev) => {
        state.matriksActivity = ev.target.value;
        renderMatriksNa();
      });
    }
    if ($("matriksSearch")) {
      $("matriksSearch").addEventListener("input", (ev) => {
        state.matriksSearch = ev.target.value;
        renderMatriksNa();
      });
    }
    if ($("outsideBatchBox")) {
      $("outsideBatchBox").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-inv]");
        if (btn) showInventorySource(btn.dataset.inv);
      });
    }
    if ($("matriksBody")) {
      $("matriksBody").addEventListener("click", (ev) => {
        const jumpBtn = ev.target.closest("button[data-jump-inv]");
        if (jumpBtn) {
          ev.stopPropagation();
          state.htrInventoryFilter = jumpBtn.dataset.jumpInv;
          state.htrStatus = "ALL";
          state.htrPhase = "ALL";
          if ($("htrPhaseSelect")) $("htrPhaseSelect").value = "ALL";
          document.querySelectorAll("#htrStatusFilters .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.rstatus === "ALL"));
          renderHtrPackets();
          switchTab("htr");
          return;
        }
        const tr = ev.target.closest("tr[data-inv]");
        if (tr) showInventorySource(tr.dataset.inv);
      });
    }

    if ($("glossaryKindFilters")) {
      $("glossaryKindFilters").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-gkind]");
        if (!btn) return;
        state.glossaryKind = btn.dataset.gkind;
        document.querySelectorAll("#glossaryKindFilters .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
        renderGlossary();
      });
    }
    if ($("glossarySearch")) {
      $("glossarySearch").addEventListener("input", (ev) => {
        state.glossarySearch = ev.target.value;
        renderGlossary();
      });
    }
    if ($("glossaryList")) {
      $("glossaryList").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-jump-term]");
        if (!btn) return;
        const term = btn.dataset.jumpTerm;
        state.htrSearch = term;
        state.htrInventoryFilter = "";
        state.htrStatus = "ALL";
        state.htrPhase = "ALL";
        if ($("htrSearch")) $("htrSearch").value = term;
        if ($("htrPhaseSelect")) $("htrPhaseSelect").value = "ALL";
        document.querySelectorAll("#htrStatusFilters .seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.rstatus === "ALL"));
        renderHtrPackets();
        switchTab("htr");
      });
    }
    if ($("subalternFilters")) {
      $("subalternFilters").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-sbf]");
        if (!btn) return;
        state.subalternFilter = btn.dataset.sbf;
        document.querySelectorAll("#subalternFilters .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
        renderSubalternBifurcations();
      });
    }
    if ($("subalternBifurcationBody")) {
      $("subalternBifurcationBody").addEventListener("click", (ev) => {
        const btn = ev.target.closest("button");
        if (!btn) return;
        if (btn.dataset.pid) showHtrPacketSource(btn.dataset.pid);
        else if (btn.dataset.vid) showRvjSource(btn.dataset.vid);
        else if (btn.dataset.cid) showSettlementSource(btn.dataset.cid);
        else if (btn.dataset.mid) showManifestSource(btn.dataset.mid);
      });
    }
    if ($("akuntansiContent")) {
      $("akuntansiContent").addEventListener("click", (ev) => {
        const modeBtn = ev.target.closest("button[data-m5b-mode]");
        if (modeBtn) {
          state.m5bTornadoMode = modeBtn.dataset.m5bMode;
          renderAkuntansiPanel();
          return;
        }
        const unitDot = ev.target.closest("[data-m5b-unit]");
        if (unitDot) {
          showVisumUnitSource(unitDot.dataset.m5bUnit);
          return;
        }
        const epNode = ev.target.closest("[data-m5b-ep]");
        if (epNode) {
          showModel5BEpisodeSource(epNode.dataset.m5bEp);
        }
      });
    }
  }

  init().catch((err) => {
    $("stats").textContent = "Gagal memuat data: " + err;
  });
})();
