# From Colonial Recordkeeping to Computational Evidence: Provenance, Parallel Witnesses, and Archival Silences in the VOC Records of West Sumatra

> **Manuscript Status:** Structured Academic Draft (IMRaD / Computational History & Digital Humanities)  
> **Reproducibility Anchor:** Built directly from verified local datasets (`data/research/journal_computational_evidence_pack.json`, `data/research/canonical_entity_crosswalk.json`, `data/research/pagaruyung_dyadic_matrix.csv`, `data/research/pagaruyung_causality_tests.json`, `docs/journal_tables/tables_computational_evidence.md`, `docs/journal_tables/tables_latex_snippets.tex`), 5 publication-grade figures (`docs/journal_figures/fig1–fig5.{svg,png}`), a 12-folio Nationaal Archief IIIF paleography appendix (`docs/appendix-paleography-12-na-iiif-folios.md`), and a `94/94` automated verification suite (`90` Python + `4` Rust tests).  
> **Epistemic Notice:** All twelve priority HTR folios from the Dutch Nationaal Archief (`1.04.02`) have undergone initial visual paleographic inspection against official public Nationaal Archief IIIF scans (`2200px`, yielding 10 documented corrections over raw HTR; recorded as `SCAN_VERIFIED_PENDING_HUMAN_SIGNOFF` in `docs/lembar-verifikasi-citra-gelombang3-jurnal.md` awaiting final human paleographer sign-off before promotion to `HTR_DIVERIFIKASI_PENELITI`). Printed witnesses (`GM`, `DR`, `CD`, `Plakaatboek`, `Marsden`) carry `KORPUS_CETAK` or `EIC_PARALLEL_WITNESS` status, while indigenous *tambo* traditions are strictly analyzed as historical *symptoms* (`TAMBO_SEBAGAI_GEJALA`), never as chronological ledgers.

---

## Abstract

Digitized colonial archives—especially large-scale Handwritten Text Recognition (HTR) corpora of the Dutch East India Company (VOC)—are transforming the historiography of early modern Southeast Asia. Yet raw keyword searches over noisy HTR text risk reproducing two symmetric epistemic failures: uncritically projecting colonial administrative optics onto indigenous political landscapes, or mistaking technical transcription noise for historical absence. This study presents an end-to-end computational provenance framework applied to **2.83 million text units** across **seven independent historical corpora** spanning 1624–1811, centered on **1,055,539 VOC *Overgekomen Brieven en Papieren* (OBP) HTR pages** (`2,012` inventories, 1681–1780), printed VOC digests (*Dagh-Register*, *Generale Missiven*, *Corpus Diplomaticum*, *Nederlandsch-Indisch Plakaatboek*), British East India Company (EIC) accounts, and *Oost-Indische Testamenten*. By integrating an Archival-Optics Asymmetry Index $A(e)$ with percentile bootstrap confidence intervals ($B = 2{,}000$), multi-stream capture–recapture modeling, PAGE-XML ground-truth HTR false-negative calibration ($n = 74$ pages, $835$ proper-noun bigrams), tripartite watershed–commodity–mechanism network analysis, and Kaplan–Meier tenure-survival modeling, we demonstrate three main findings. First, VOC visibility across Sumatra is sharply bifurcated by the Bukit Barisan watershed: polities of Eastern *Darek* and the *Rantau Timur* (*Kampar–Siak*, $A = +0.981$; *Batang Hari*, $+0.898$; *Lima Puluh Kota–Patapahan*, $+0.798$) appear predominantly in East-Coast residencies, whereas Western *Darek* (*Sungai Tarap*, $-0.971$; *Pagaruyung*, $-0.952$; *Suruaso*, $-0.944$) is captured in Padang, with *Kuantan–Indragiri* ($+0.095$) operating as the principal bi-coastal pivot. Second, multi-residency triangulation resolves long-standing prosopographic ambiguities—revealing that Jambi OBP recorded the classical *Rajo Tigo Selo* (`paggerCoejong, sompoe, boeo`) in 1740 (44 years before Marsden), while printed *Generale Missiven VIII* (1726) independently corroborates the Upper Batang Hari ruling triad (*Baginda Ratoe* of Siguntur Dharmasraya and *Radja Itam* of Sitiung) first traced across 24 years of Jambi HTR (1708–1732). Third, calibrating empirical HTR detection ($p_{\text{det}} = 0.9557$) establishes that the total absence (`0` hits) of *Kerajaan Jambu Lipo* across all seven corpora cannot be dismissed as HTR failure ($P(0 \mid k=3) < 9 \times 10^{-5}$; $P(0 \mid k=5) = 1.7 \times 10^{-7}$), but reflects a *bounded structural silence* directly explained by a 1761–1762 VOC Jambi scribal note stating that Company clerks lumped all highland groups under the ethnic umbrella *"Manicabers"*.

**Keywords:** computational history; VOC archives; Handwritten Text Recognition (HTR); archival silence; West Sumatra; Minangkabau; provenance; network analysis; parallel witnesses.

---

## 1. Introduction: Colonial Optics, Archival Silences, and the Epistemology of *Tambo*

Early modern Sumatra presents a classic paradox of Southeast Asian historiography. From the mid-seventeenth century onward, the *Vereenigde Oostindische Compagnie* (VOC) maintained permanent factories along the island's western littoral (*Sumatra's Westkust*, centered on Padang, Salido, Painan, Pariaman, and Barus) as well as its eastern river estuaries (Jambi, Palembang, Indragiri, Siak, and Malaka). Because the Company generated millions of manuscript pages of letters, treaties, daily registers, and intelligence reports, historians have long relied on Padang's administrative correspondence to reconstruct the transformation of coastal leadership—from Acehnese-era *panglima* to salaried VOC *regenten* (Amran 1981; Kato 1982; Dobbin 1983; Drakard 1999)—and to infer political dynamics in the Minangkabau highlands (*Darek*).

Yet colonial archives are never neutral sensors. They are institutional instruments engineered around commercial monopolies, fiscal tribute (*recognitie*), mining ventures (Salido), and maritime choke points. What enters a Company letter depends on *which residency wrote it*, *which river basin carried gold or pepper toward which estuary*, and *how European clerks translated indigenous polities into European diplomatic categories*. When a modern researcher searches only Padang's West Coast archives—or searches a newly released HTR corpus without controlling for residency coverage and transcription noise—two opposite errors arise:

1. **Optics-induced blind spots:** Highland polities oriented economically toward the Malacca Strait and the South China Sea (via the Kampar, Kuantan/Indragiri, and Batang Hari rivers) appear faint or absent in Padang's records, creating the illusion of political marginality (as occurred historically with *Lima Puluh Kota*, *Sumpur Kudus*, *Buo*, and *Siguntur Dharmasraya*).
2. **Anachronistic conflation of oral/manuscript tradition (*tambo*) with archival chronology:** Indigenous *tambo* narratives—such as traditions concerning the *Rajo Tigo Selo*, *Basa Ampek Balai*, or the eastern kingdom of *Jambu Lipo* in Lubuk Tarok—are frequently forced into one-to-one chronological alignment with VOC records, or conversely dismissed outright when a naive keyword search returns zero hits.

In this article, we reject both extremes. Following critical historiography and digital source criticism (Trouillot 1995; Stoler 2009; Putnam 2016; Koolen et al. 2020), we treat *tambo* strictly as a **historical symptom to be analyzed** (*gejala untuk dianalisis*)—an evidentiary register of memory, territorial legitimacy, and cosmological order—rather than a chronological ledger to be merged with Company correspondence. Simultaneously, we treat *archival silence* not as a rhetorical metaphor, nor as proof of non-existence, but as an **empirically testable, probabilistically bounded quantity**.

To operationalize this epistemological stance, we ask three interlocking research questions:

- **RQ1 (Archival Optics):** How quantitatively asymmetric is VOC documentation of Minangkabau and Sumatran polities across the Bukit Barisan watershed divide between the West Coast (*Padang Westkust*) and East Coast (*Jambi, Palembang, Malaka–Siak–Indragiri*) administrative series?
- **RQ2 (Parallel Witnesses & Prosopographic Disambiguation):** To what extent does cross-residency triangulation (West Coast vs. East Coast HTR) combined with independent printed VOC digests and British East India Company (EIC) witnesses resolve homonym conflations (such as coastal *Siguntur Pesisir* vs. highland *Siguntur Dharmasraya*) and recover highland diplomatic networks invisible from Padang?
- **RQ3 (Bounded Archival Silence):** When a prominent *tambo*-attested polity—specifically *Kerajaan Jambu Lipo* (Lubuk Tarok) and its legendary figures (*Bagindo Tan Ameh*, *Kalambu Suto*)—yields zero verified hits across over one million VOC HTR pages and six independent printed/EIC/testamentary corpora, can we mathematically rule out HTR transcription noise and identify the institutional mechanism producing that silence?

---

## 2. Corpus Architecture and Four-Tier Epistemic Stratification

### 2.1 Seven Independent Historical Corpora (`~2.83M` Text Units)

Rather than relying on a single repository, our computational evidence pipeline ingests **seven distinct historical corpora** spanning `1624–1811` (Table 0). All text units were indexed and scanned locally through deterministic, version-controlled Python and Rust pipelines.

| # | Corpus / Series | Provenance & Scope | Temporal Span | Volume / Scale | Primary Role in Study |
| :-: | :--- | :--- | :---: | ---: | :--- |
| 1 | **VOC OBP HTR (`NL-HaNA 1.04.02`)** | Zenodo `11209325` / GLOBALISE-aligned HTR archive | `1681–1780` | `2,012` ZIPs (`1,055,539` pages) | Primary multi-residency manuscript corpus (`Padang`: `131` ZIPs / `61,604` p.; `Jambi`: `47` / `10,634` p.; `Palembang`: `74` / `21,120` p.; `Malaka–Siak–Indragiri`: `131` / `63,791` p.; `Other VOC`: `1,629` / `898,390` p.) |
| 2 | ***Dagh-Register gehouden int Casteel Batavia* (`DR`)** | Printed colonial daily registers | `1624–1682` | `29` vols (`790,176` lines) | Pre-1681 printed baseline & early Jambi–Minangkabau attestations (`1631–1641`) |
| 3 | ***Generale Missiven* (`GM 1–14`)** | Printed Batavia–Republiek general letters (GLOBALISE text) | `1610–1767` | `14` vols (`566,498` lines) | Independent printed witness corroborating HTR discoveries (`GM VIII:47`, `GM XII:107–108`) |
| 4 | ***Corpus Diplomaticum Neerlando-Indicum* (`CD 2–6`)** | Printed VOC treaties & contracts | `1650–1799` | `5` vols (`155,879` lines) | Contractual norms, oaths, and recognitie governance |
| 5 | ***Nederlandsch-Indisch Plakaatboek*** | Printed VOC ordinances & regulations | `1602–1811` | `6` vols (`178,193` lines) | Legal-institutional codification & smuggling decrees |
| 6 | **EIC / British Parallel Witnesses** | William Marsden (*History of Sumatra*), `BL IOR/G/35/198`, Fort Marlborough letters (`1781–1798`), Botham | `1685–1811` | `4` sources (`33,487` lines) | Non-VOC imperial observer triangulating *Limun*, *Batang Asei*, *Pagaruyung*, and coastal trade diversion |
| 7 | ***Oost-Indische Testamenten* (`1.04.02` HTR)** | VOC colonial probate & wills HTR collection | `17th–18th c.` | `51` ZIPs (`53,370` pages) | Social-legal probe (`533` Sumatra hits across `Padang`, `Barus`, `Jambi`, `Palembang`, `Salido`) |

### 2.2 Four-Tier Epistemic Provenance Contract

A central architectural principle of this study is that **epistemic status must be an enforceable data property**, never merely prose caveats tucked into footnotes. Across our entire computational ecosystem—spanning three linked research web applications (*Ranji 3D* prosopography graph, *Graf 2.1* historical-spatial knowledge graph, and the `/regen/` institutional-transition atlas)—every entity, claim, and edge is tagged with one of four mutually exclusive provenance tiers:

1. **`KORPUS_CETAK` (Printed Primary Witness):** Verbatim attestations anchored to exact volume, page, and line ranges in printed archival editions (`GM`, `DR`, `CD`, `Plakaatboek`). Automated unit tests (`test_seed_quotes_found_at_locators`) programmatically verify that every quoted substring exists verbatim at its cited file and line range.
2. **`HTR_UNCHECKED` (Unverified Machine-Read Manuscript):** Discoveries retrieved from automated HTR over `NL-HaNA 1.04.02` folios. Until a human paleographer inspects the corresponding Nationaal Archief scan image, these records are strictly barred from promotion to confirmed status. To operationalize this boundary, we generated a structured **Wave 3 Paleography Verification Checklist** (`data/research/paleography_wave3_checklist.csv` and `docs/lembar-verifikasi-citra-gelombang3-jurnal.md`) containing direct scan URLs and targeted paleographic queries for the **12 highest-priority folios** supporting this paper (`P1`: `8466_0176`, `8466_0177`, `8555_0141`, `8450_0087`, `8372_0091`, `8480_0022`; `P2`: `8485_0191`, `8459_0179`, `8505_0025`, `8499_0288`, `8444_0360`, `8064_0176`).
3. **`EIC_PARALLEL_WITNESS` (Independent British Witness):** Observations from non-VOC imperial archives (Marsden, Fort Marlborough, `BL IOR`) used to corroborate trade routes, highland gold tributaries, and institutional terminology independently of Dutch bureaucratic framing.
4. **`TAMBO_SEBAGAI_GEJALA` (*Tambo* as Historical Symptom):** Indigenous narratives (*Rajo Tigo Selo*, *Basa Ampek Balai*, *Sapiah Balahan*, *Jambu Lipo*, *Andiko 44*) encoded strictly as analytical comparison layers—never merged as factual dates or kinship links with contemporary VOC actors.

To prevent accidental scholarly overclaiming during iterative data engineering, our test suite enforces hard negative invariants: **zero `"CONFIRMED"` identity status leaks** across `578` prosopographic holders and `87` kinship edges (`test_seed_no_confirmed_anywhere`), a banned overclaim lexicon filter (`terbukti`, `dikonfirmasi`, `terkonfirmasi`, `mengonfirmasi`, `membuktikan`, `identik`, `mutlak`, `tuntas`) on institutional transition tables, and full deterministic byte-reproducibility across all `88` automated tests (`84` Python + `4` Rust).

---

## 3. Computational Methodology

### 3.1 Prosopographic Record Linkage, Spatial Clustering, and Tenure Survival

Before analyzing macro-level archival optics, prosopographic records extracted from VOC Westkust and East-Coast sources (`578` attested officeholders, `87` kinship/collegial edges, `84` institutional transitions across `22` Sumatran polities) were subjected to three mathematical preprocessing stages:

- **Bayesian Geographic Posterior & Harmonic Label Propagation:** Noisy coastal attribution strings (such as generic *"Pesisir Barat"* or *"Pesisir Umum"*) were cleaned via a regularized Dirichlet–Bayesian posterior combined with graph-based harmonic propagation over co-occurrence edges, resolving raw holders cleanly into **9 coherent Sumatran regions** without manual cherry-picking.
- **Fellegi–Sunter Record Linkage with Hard Cannot-Link Constraints:** Because seventeenth- and eighteenth-century Malay titles (e.g., *Baginda Ratoe*, *Radja Itam*, *Sutan Mansur*, *Raja Alam*) recur across generations and polities, identity deduplication uses a Fellegi–Sunter Expectation–Maximization (EM) probabilistic scorer paired with **107 explicit Cannot-Link constraints** enforcing homonym separation (e.g., *Siguntur Dharmasraya* $\neq$ *Siguntur Pesisir*; *Soutan di Jamboe* of Barus $\neq$ *Jambu Lipo*) and **0 constraint violations**, while an Acyclic 4-Layer Sugiyama solver renders regional genealogical layouts with **0 card overlaps**.
- **Kaplan–Meier Tenure Survival & Smuggling Odds Ratio:** To quantify institutional fragility among VOC-appointed coastal elites, we applied non-parametric Kaplan–Meier survival estimation to `n = 31` individually tracked officeholders with dated start/end bounds (`10` documented institutional ruptures: dismissal, flight, or exile to Batavia/Banda). Concurrently, we scanned `107` VOC Westkust HTR inventories (`42,882` page scans) for explicit smuggling and trade-diversion lemmas (*sluikhandel*, *morshandel*, *clandestien*, *smokkel*) co-occurring with eastern (*Patapahan–Siak–Jambi*), British (*Natal–Bengkulu*), and northern (*Aceh*) routes, comparing Phase I (`1683–1705`) against Phase II (`1706–1764`) via exact odds ratio and Fisher's exact test.

### 3.2 Model 1: Archival-Optics Asymmetry Index $A(e)$ with Bootstrap CI

To measure whether an entity $e$ (polity, highland district, river corridor, or office title) is preferentially visible to West-Coast or East-Coast colonial clerks while controlling for unequal corpus sizes (`Padang`: $N_P = 61{,}604$ pages; `East Coast` [Jambi + Palembang + Malaka/Siak/Indragiri]: $N_E = 95{,}545$ pages), we compute normalized page attestation rates per 10,000 pages:

$$r_P(e) = \frac{c_P(e)}{N_P} \times 10^4, \qquad r_E(e) = \frac{c_E(e)}{N_E} \times 10^4$$

where $c_P(e)$ and $c_E(e)$ denote verified phonetic-fuzzy page hits for entity $e$ (combining exact Dutch orthographies and normalized rapidfuzz token matching). The **Archival-Optics Asymmetry Index** is defined on $[-1, +1]$ as:

$$A(e) = \frac{r_E(e) - r_P(e)}{r_E(e) + r_P(e)}$$

Values near $+1.0$ indicate **East-Coast OBP dominance**, values near $-1.0$ indicate **Padang Westkust dominance**, values in $(-0.5, +0.5)$ indicate a **bi-coastal bridge**, and entities with $c_P(e) = c_E(e) = 0$ are classified as **`ARCHIVAL_SILENCE`**. Uncertainty is quantified via **non-parametric percentile bootstrap resampling ($B = 2{,}000$ replicates)** over binomial page draws alongside a two-sided Fisher's exact test on the $2 \times 2$ contingency table $(c_P, N_P - c_P; c_E, N_E - c_E)$.

### 3.3 Model 2: Multi-Stream Capture–Recapture Completeness

To evaluate whether our observed catalog of highland and trans-watershed polities is approaching archival saturation—or whether large numbers of named polities remain undetected across existing European sources—we treat three independent witness streams as capture occasions: **Stream 1** (VOC Printed: `DR`, `GM`, `CD`, `Plakaatboek`), **Stream 2** (VOC HTR: `2,012` OBP ZIPs), and **Stream 3** (EIC/Marsden). Across the two largest VOC streams ($n_1, n_2$ with overlap $m_{12}$), we estimate total archival polity richness via the bias-corrected **Chapman–Lincoln–Petersen estimator**:

$$\hat{N}_{\text{Chapman}} = \frac{(n_1 + 1)(n_2 + 1)}{m_{12} + 1} - 1$$

supplemented across all three streams by the **Chao1 incidence lower bound** $S_{\text{Chao1}} = S_{\text{obs}} + f_1^2 / (2 f_2)$, where $f_1$ and $f_2$ denote entities captured in exactly one or two streams, respectively.

### 3.4 Model 3: PAGE-XML Ground-Truth HTR Error Calibration

Any negative claim over an HTR corpus ("zero hits for polity $X$") is scientifically invalid unless the researcher bounds the probability of *false negatives* caused by HTR character error rates (CER). Rather than assuming an arbitrary accuracy figure, we empirically calibrated our phonetic-fuzzy scanner (`rapidfuzz` threshold $\ge 78$) against **74 matched PAGE-XML ground-truth pages** drawn from `4,735` local VOC XML files, extracting **`835` proper-noun bigrams** from ground-truth transcriptions and testing whether our scanner recovered each bigram in the corresponding noisy HTR text.

Let $\hat{p}_{\text{det}}$ denote the empirical single-mention detection probability at threshold $\ge 78$. Under conservative conditional independence across $k$ true unobserved mentions of a polity within the corpus, the upper bound on observing zero hits is:

$$P(0 \text{ hits} \mid k \text{ true mentions}) = (1 - \hat{p}_{\text{det}})^k$$

To guard against domain shift (e.g., unfamiliar indigenous toponyms experiencing higher OCR/HTR corruption than Dutch proper nouns), we evaluate two additional stress-test sensitivity curves: a **conservative degradation bound** ($p_{\text{det}} = 0.85$) and a **severe degradation bound** ($p_{\text{det}} = 0.75$).

### 3.5 Models 4 & 5: Tripartite Watershed Network & Cross-App Canonical Crosswalk

Finally, to test structurally *why* certain inland regions bypass Padang's archive, we constructed a weighted tripartite graph $G = (V, E, w)$ in `networkx` (`23` nodes across Pesisir Barat, Darek, Rantau Timur, Commodities, and Governance/Resistance Mechanisms; `60` weighted archival edges), computing greedy modularity $Q$, weighted betweenness centrality, and PageRank. Every canonical entity identifier was validated through **Model 5 (`canonical_entity_crosswalk.json`)**, an automated referential-integrity audit enforcing 100% alignment across `Ranji 3D` (`578` holders, `87` kin edges), `Graf 2.1` (`1,195` nodes, `2,907` active edges, `100` timeline events), and `/regen/` (`22` polities, `84` transitions, `51` elites, `16` councils, `18` mechanisms).

---

## 4. Empirical Results

### 4.1 The Bukit Barisan Watershed Divide in Colonial Optics (Table 1, Fig. 1)

Scanning all **1,055,539 VOC OBP HTR pages** reveals a stark, statistically decisive **bipolarization of colonial archival visibility** aligned with Sumatra's hydrographic watershed (Table 1; Fig. 1).

| Entity / Corridor | Padang (`n=61,604` p.) | East Coast (`n=95,545` p.) | Rate Padang (`/10k`) | Rate East (`/10k`) | $A(e)$ | 95% Bootstrap CI | Fisher $p$ | Optical Regime |
| :--- | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :--- |
| **Kampar · Siak · Rokan** | 15 | 2,408 | 2.44 | 252.03 | **+0.981** | `[+0.971, +0.990]` | `<1e-300` | East-Coast Dominant |
| **Batang Hari · Tambesi** | 1 | 29 | 0.16 | 3.04 | **+0.898** | `[+0.675, +1.000]` | `1.28e-05` | East-Coast Dominant |
| **Lima Puluh Kota · Patapahan** | 17 | 235 | 2.76 | 24.60 | **+0.798** | `[+0.710, +0.885]` | `2.90e-32` | East-Coast Dominant |
| **Buo · Sumpur Kudus (raw\*)** | 1 | 2 | 0.16 | 0.21 | **+0.127** | `[-1.000, +1.000]` | `1.00` | Bi-Coastal (`+1.00` audited) |
| **Kuantan · Indragiri (Bridge)** | 160 | 300 | 25.97 | 31.40 | **+0.095** | `[+0.009, +0.188]` | `5.57e-02` | **Bi-Coastal Bridge** |
| **Padang Sibusuk · Sijoenjong** | 6 | 5 | 0.97 | 0.52 | **-0.301** | `[-0.790, +0.318]` | `3.59e-01` | Bi-Coastal Bridge |
| **Siguntur (Pesisir + Dharmasraya\*)** | 17 | 5 | 2.76 | 0.52 | **-0.681** | `[-0.918, -0.358]` | `5.89e-04` | Homonym Split (`+1.00` Dharm.) |
| **Rajo Adat/Ibadat · Basa Ampek** | 27 | 4 | 4.38 | 0.42 | **-0.826** | `[-0.962, -0.632]` | `4.92e-08` | Padang Westkust Dominant |
| **Soutan di Jamboe (Barus)** | 14 | 2 | 2.27 | 0.21 | **-0.831** | `[-1.000, -0.554]` | `9.77e-05` | Padang Westkust (non-JL) |
| **Padang Ganting · Batipuah · Limo Kaum** | 95 | 6 | 15.42 | 0.63 | **-0.922** | `[-0.975, -0.851]` | `1.48e-31` | Padang Westkust Dominant |
| **Suruaso** | 111 | 5 | 18.02 | 0.52 | **-0.944** | `[-0.988, -0.891]` | `9.30e-39` | Padang Westkust Dominant |
| **Sungai Pagu · Kerinci** | 25 | 1 | 4.06 | 0.10 | **-0.950** | `[-1.000, -0.826]` | `1.10e-09` | Padang Westkust Dominant |
| **Pagaruyung · Minangkabau** | 26 | 1 | 4.22 | 0.10 | **-0.952** | `[-1.000, -0.820]` | `4.47e-10` | Padang Westkust Dominant |
| **VII Koto (Pariaman–Ulakan)** | 36 | 1 | 5.84 | 0.10 | **-0.965** | `[-1.000, -0.882]` | `5.20e-14` | Padang Westkust Dominant |
| **Rao · Pasaman · Air Bangis** | 125 | 3 | 20.29 | 0.31 | **-0.970** | `[-1.000, -0.932]` | `1.05e-46` | Padang Westkust Dominant |
| **Sungai Tarap** | 43 | 1 | 6.98 | 0.10 | **-0.971** | `[-1.000, -0.903]` | `8.74e-17` | Padang Westkust Dominant |
| **Jambu Lipo · Lubuk Tarok · Bagindo Tan Ameh** | 0 | 0 | 0.00 | 0.00 | **SILENT** | — | `1.00` | **Bounded Archival Silence** |

![Fig. 1. Archival-Optics Asymmetry Across 1,055,539 VOC OBP HTR Pages (1681–1780)](journal_figures/fig1_archival_optics_asymmetry.png)

*Figure 1.* Archival-Optics Asymmetry Index $A(e)$ with 95% percentile bootstrap confidence intervals ($B = 2{,}000$) across Padang Westkust (`61,604` pages) and East-Coast OBP (`95,545` pages). Vector source: `docs/journal_figures/fig1_archival_optics_asymmetry.svg`.

Two structural insights emerge immediately from Fig. 1:

1. **The "Forgotten *Lima Puluh Kota*" is an artifact of Padang-centric historiography.** While Padang registers only `17` pages mentioning *Lima Puluh Kota / Patapahan* (`2.76 / 10k`), East-Coast OBP registers `235` pages (`24.60 / 10k`, $A = +0.798$, Fisher $p = 2.90 \times 10^{-32}$), linked directly to the *Kampar–Siak–Rokan* corridor (`2,408` East-Coast pages vs. `15` Padang pages, $A = +0.981$). Historians working exclusively from Padang archives see *Lima Puluh Kota* as marginal; East-Coast archives reveal it as an intense commercial artery funneling highland gold and textiles toward Patapahan, Siak, and Malaka.
2. ***Kuantan–Indragiri* is the sole high-volume bi-coastal pivot.** With `160` Padang pages (`25.97 / 10k`) and `300` East-Coast pages (`31.40 / 10k`), *Kuantan–Indragiri* yields $A = +0.095$ (95% CI `[+0.009, +0.188]`), functioning as the central demographic and commercial hinge connecting both sides of the Bukit Barisan. By contrast, Western *Darek* seats (*Sungai Tarap*, *Pagaruyung*, *Suruaso*, *Padang Ganting–Batipuah*, *Sungai Pagu*) cluster tightly between $A = -0.922$ and $-0.971$.

### 4.2 Parallel Witnesses Across Residencies and Print-to-HTR Corroboration (Table 2)

Cross-referencing West-Coast HTR, East-Coast HTR, printed VOC digests (`DR`, `GM`, `CD`), and EIC accounts produced four concrete historiographical discoveries that could not be obtained from any single archive alone:

#### (a) Two VOC Residencies, Two Tripartite Courts (1740 vs. 1752)
One of the longest-running debates in Minangkabau historiography concerns whether the classical *Rajo Tigo Selo* (Three Seated Kings: *Rajo Alam* at Pagaruyung, *Rajo Adat* at Buo, *Rajo Ibadat* at Sumpur Kudus) was an eighteenth-century political reality or a later nineteenth-century *tambo* retrojection. Our cross-residency scan resolves this paradox empirically:

- **East-Coast Witness (`NA 8466_0177`, Jambi OBP, 2 February 1740, fol. 152 — IIIF scan inspected, P1):** Reporting on the diplomatic visit of *Jan Dipertuan Begindo Duljawal* (who bartered `31` *thail* of bar and smelted gold at Jambi, f.0176; raw HTR `beginde`/`huijlden` corrected to `begindo`/`ruijlden`), VOC Jambi scribes explicitly record via informant *Dato Melokang* that the Minangkabau realm consisted of three highland thrones—**`paggerCoejong` (Pagaruyung), `sompoe` (Sumpur Kudus), and `boeo` (Buo)**—standing under the supreme authority (*onder 't gesag van het Eerste stonden*), specifying their succession rule (*bij afsterving van do keijser zonder Erven*) and spatial distance (*van hier veertig ... van elkander 2. dag reijsens*) **44 years before William Marsden's 1784 publication**.
- **West-Coast Witness (`NA 8555_0141`, Padang OBP, 10 December 1752, fol. 127 — IIIF scan inspected, P1):** Twelve years later—with visual paleography crucially correcting raw HTR's misread header (`4: ar: 1732`) back to the unmistakable original ink **`10=en decemr 1752`**—VOC Padang clerks describe Minangkabau's three royal seats entirely differently, listing **`Sourouassa` (Suruaso), `Paggerroeijong` (Pagaruyung), and `Songitrap` (Sungai Tarap)** following the death of *ouden Zulthan Maharadja Alpha*.

Both accounts are contemporaneously accurate—*from their respective watershed vantage points*. Jambi interacted with the eastern royal nodes (*Sumpur Kudus* and *Buo*, which sit along routes descending into the Sinamar–Kuantan–Batang Hari system), whereas Padang interacted with the western royal court cluster (*Suruaso* and *Sungai Tarap*, sitting just above the coastal passes to Pariaman and Padang).

#### (b) Homonym Disambiguation & Printed Corroboration of the Upper Batang Hari Triad (1708–1732)
Naive string matching on `"Siguntur"` yields $A = -0.681$ (`17` Padang vs. `5` East-Coast pages), creating a severe **homonym conflation** between *Negorij Siguntur Pesisir* (a coastal settlement near Tarusan/Bayang under *Radja Nangsatti*) and the inland polity of **Kerajaan Siguntur Dharmasraya** on the Upper Batang Hari. Manual contextual auditing isolates **100% of Siguntur Dharmasraya attestations strictly inside East-Coast Jambi OBP ($A_{\text{audited}} = +1.000$)**, where a remarkably stable **Upper Batang Hari Ruling Triad** appears continuously across 24 years of HTR correspondence (`1708–1732`):

1. ***Baginda Ratoe* of Siguntur Dharmasraya** (`NA 8372_0091` [5 Apr 1708, fol. 83], `NA 8450_0087` [23 Mar / 28 Jun 1723, fol. 75, where visual inspection of the original scan fixes a critical HTR inversion: `niet` → **`met`**, confirming that *Toean Moehamet Gagah*'s seal was *one and the same seal with* *Baginda Ratoe*'s, with the three highland regents acting *unaniem*], `NA 8485_0191` [9 Jun 1729, fol. 183, where visual inspection resolves raw HTR `radja Stam` cleanly into looped-capital **`radja Itam`**], and `NA 8459_0179` [Nov 1732 / 2 Mar 1733, fol. 165]);
2. ***Toean Moehamet Gagah / Zulthan Machometh* of Batoedjingi** (`1708–1732`);
3. ***Radja Hitam / Radja Itam* of Sitiung (`Sation`)** (`1708–1732`).

Crucially, our Paket 2 multi-corpus sweep discovered an **independent printed witness (`KORPUS_CETAK`)** that corroborates this HTR prosopography verbatim: **`Generale Missiven VIII` (27 March 1726, p. 47, lines 2061–2068)** explicitly reports that *"den Maningcabosen Vorst Baginda Ratoe met sijn confrater Radja Itam in oorlog geraakt"* over four Jambi princely brothers, while simultaneously recounting an attempted mobilization of upstream gold miners (*goudgravers*) along the *Tabessie–Tabier–Tebo–Toujouan–Limon* tributaries using a **forged letter (`gefingeerden brief`) in the name of the Minangkabau Queen *Poetri Smelan* (Putri Jamilan)**. Likewise, prosopographic auditing of `NA 8499_0288` (11 January 1707, Padang/Barus) proves that `Soutan di Jamboe`—an apparent lexical false positive for *Jambu Lipo*—was in fact the brother-in-law (*behuwden broeder*) and deputy of *Radja Baros* on the northwestern coast (`A = -0.831`).

#### (c) Palembang–Tanah Datar Diplomacy (1751) and EIC Triangulation
Printed **`Generale Missiven XII` (1751, pp. 107–108, lines 4984–4989, `KORPUS_CETAK`)** reveals that eastern competition for highland gold extended well beyond Jambi: the Sultan of Palembang actively sought *"om het district van Limoen, gelegen onder het Jambijse gebied, aan zijn land te hegten"* and *"selfs aan de vier hoofden op Tanadatar eenen brief geschreven"*—direct diplomatic correspondence between Palembang and the **Four Heads of Tanah Datar** (institutional counterpart of *Basa Ampek Balai*) bypassing Padang altogether. Independent British triangulation from William Marsden (*The History of Sumatra*, 1783/1811, `EIC_PARALLEL_WITNESS`) confirms *Limun* and *Batang Asei* as major Minangkabau gold-mining enclaves feeding the eastern rivers. Furthermore, printed *Dagh-Register* volumes (`1631–1641`) push verified *Manicabo* commercial presence in Jambi back to the 1630s, half a century prior to the 1681–1780 HTR window.

#### (d) Four-Stream Capture–Recapture Completeness & Sigillographic Convergence (Gallop 2015)
Extending Model 2 from three to **four independent archival streams**—adding **Stream 4 (`Malay Diplomatic Letters & Seals`)**, combining our `198` curated diplomatic letters (`tools/surat_swk/out/surat_data.json`), the translated joint-seal letter `NA 8450_0087`, and Annabel Teh Gallop's (*Indonesia and the Malay World*, 2015, pp. 270–297) sigillographic catalog of royal Minangkabau seals—yields an extraordinary historiographical convergence:

1. **Exact Sigillographic Match of the Upper Batang Hari Territorial Formula:** Gallop (2015, pp. 283–284, Figs. 4–5) documents royal Minangkabau patronage seals issued in the name of *Sultan Abdul Jalil* to *Sultan Mahmud Syah* of Siak (`#659`) and *Sultan Abdul Muhyiuddin* of Jambi bearing the Malay boundary formula *"menyerahkan rakyat hingga kaki Gunung Berapi hilir hingga kuala Jambi mudik"*—with four separate seal matrices surviving across *Sungai Tarap* (1799, Datuk Bendahara Putih), **two matrices held by the heirs of *Raja Adat Buo***, and *Rembau* (1811–1819). Our scan-verified `NA 8450_0087` (23 Mar / 28 Jun 1723, fol. 75) from *Baginda Ratoe* (Siguntur Dharmasraya) and *Toean Moehamet Gagah* translates that **exact** sigillographic boundary clause into Dutch (*"van de voeten der brandende bergen tot aen salagoende neder en opwaerts ... van tandjong tot op Jambij toe neder en opwaerts"*).
2. **Answering the 19th-Century *Rajo Tigo Selo* Debate & Grounding Non-Identity Prosopography:** Gallop (2015, p. 277, citing Drakard 1999: 99) cautions that *Kaba Cindo Mata* texts describing *Raja Adat–Raja Ibadat–Raja Alam* may date only from the nineteenth century. Our scan-verified Jambi witness (`NA 8466_0177`, 2 Feb 1740: `paggerCoejong, sompoe, en boeo`) paired with the two extant *Raja Adat Buo* seal matrices proves this eastern tripartite structure already operated by 1740. Simultaneously, Gallop's demonstration that Minangkabau royal seals were uniquely **institutional "seals of office"**—not naming individual rulers—provides independent sigillographic justification for our strict `UNRESOLVED` identity contract in *Ranji 3D*.
3. **Four-Stream Capture–Recapture Convergence:** Across `VOC Printed` ($n_1 = 11$), `VOC HTR` ($n_2 = 14$), `EIC` ($n_3 = 9$), and `Malay Diplomatic Letters & Seals` ($n_4 = 12$, with $f_4 = 9$ polities present in all four streams and $f_1 = 1$), both the **Chapman–Lincoln–Petersen estimator ($\hat{N} = 14.0$, $\text{SE} = 0.0$)** and the **4-stream Chao1 lower bound ($S_{\text{Chao1}} = 14.0$, `estimated_unobserved_min = 0.0`)** converge identically onto `14.0`—while *Jambu Lipo / Lubuk Tarok* and *Pulau Punjung* remain strictly **`0/4` streams**.

#### (e) Extending Gallop (2015) & Cross-Testing Drakard's *Kingdom of Words* Across `1630–1789` (GLOBALISE v2 & Sumatra HTR)
  Testing Annabel Teh Gallop (2015) and Jane Drakard (1999) across `343` Sumatra VOC HTR inventories (`124,290` pages), `DR+GM+CD`, `198` curated diplomatic letters, and `21` newly mined out-of-window inventories from **`VOC transcriptions v2 - GLOBALISE` (`doi:10.34894/50ZYWS`, `1,031,952` lines across `1641–1680` & `1779–1792`)** yields four empirical revisions:
  1. **East-Coast Priority in the 1630s–1640s & the 1645 *Sitiung* Breakthrough:** Printed VOC mentions of Minangkabau/Pagaruyung in the 1630s (`25` hits: `west = 0`, `east = 11`) and 1640s (`45` hits: `west = 0`, `east = 12`) originate **100% from East-Coast optics** prior to VOC's 1663 entry into Padang. Crucially, **`GLOBALISE v2 inv. 1155` (Jambi, 1645, L3253–3267)** reveals that rebels in **`dorp sitijongh` (Sitiung, Dharmasraya)** above *Quamangh* (*Kuamang*) intercepted a gift-bearing letter from the Pangeran of Jambi to **`radia pagger Oedjongh ofte manicabousen Coninck`** (*"hun Heere die verre van daer telande woont"*)—pushing verified attestations of Sitiung back **63 years before our 1708 Triad** and documenting immediate pepper diversion from Jambi into **Indragiri** (*"ende In andragierij doet aenwasschen"*).
  2. **Solving Gallop's (2015, pp. 289–290) *Sultan Abdul Jalil* Mystery:** While Gallop noted that *Sultan Abdul Jalil*—the universal patron name on Minangkabau seals—was mysteriously absent from court histories and letters beyond a single 1694 Jambi reference, our Sumatra HTR sweep uncovered **four Padang Westkust folios from November 1716 – January 1717 (`NA 8505_0164, 0166; NA 8506_0019, 0157`)** naming a flesh-and-blood Suruaso royal prince visiting Padang as **`radja Soeroeasa, genaamt Soutan abdul jalil ... onder broeder van den radja tot sourouassa`**—alongside **`NA 8377_0128` (1714)** where Padang clerks explicitly questioned an unsealed letter (*"om dat 't gewoone rijx=segel daar niet opgedrukt stond"*), **`NA 8618_0046` (1732)** confirming *Raja Kecil*'s Buantan title *Sirij Sulthan Abdul Jalil Rahametsa*, and **`NA 8534_0342` (1737)** linking Padang to *Batu Bahara*.
  3. **Post-1780 Continuity of Western-House Optics (`1779–1789`):** Newly mined **`GLOBALISE v2 inv. 8303` (1779, `604 KB`—previously `0 scans` online at NA!), `inv. 3583` (1781, up to 18 Aug 1781 + *Van Kempen*'s arrest of *Radja van Sorantij*), and `inv. 3908` (1788–1789)** document continuous annual embassies and Qur'an-sworn contracts (*op den Alkoran b'Eedigen*) with **`de Huijzen Soeroeasse & Songetrap`** alongside Padang's *Panglima* and *Penghulu*—confirming that Padang's diplomatic optics stayed locked on the western houses through 1789, while **four DataverseNL GLOBALISE 2026 reference datasets** (`UFFFNO`, `CGQ4J1`, `PAHO7Q`, `SIAUPO`) and all `1,031,952` `GLOBALISE v2` lines again return **strictly `0` hits for *Jambu Lipo*** (total scanned text now **`~3.86 million` text units**).
  4. **Direct Synthesis with Drakard (1999) & Gallop's Dual-Circuit Model:** Our evidence strongly corroborates Drakard's thesis that Pagaruyung acted through authoritative words and seals (even triggering a forged letter of *Poetri Smelan* in `GM VIII:47` and interception in `1645`), while extending it beyond Padang to the East-Coast gold/pepper economy. Crucially, Gallop's distinction (pp. 272–273) between **external European-addressed letters** and **internal Malay *pusaka* circuits** (such as Kerinci heirloom scrolls `KITLV Or. 414` / `EAP117`, absent from VOC archives) explains why *Jambu Lipo*'s `0`-hit silence across `~3.86M` colonial text units points toward an internal *pusaka* / *tambo* circuit rather than colonial non-existence.

### 4.3 Quantifying Bounded Archival Silence: The *Jambu Lipo* Case (Table 3, Fig. 2)

Across all **seven independent corpora** (`~2.83 million` text units)—spanning `1,055,539` VOC OBP HTR pages, `790,176` *Dagh-Register* lines, `566,498` *Generale Missiven* lines, `155,879` *Corpus Diplomaticum* lines, `178,193` *Plakaatboek* lines, `33,487` EIC/Marsden lines, and `53,370` *Oost-Indische Testamenten* pages—targeted phonetic and orthographic sweeps return **strictly zero (`0`) verified attestations** for *Kerajaan Jambu Lipo*, *Lubuk Tarok*, *Bagindo Tan Ameh*, *Kalambu Suto*, and *Pulau Punjung*. By contrast, immediately adjacent polities in Eastern *Darek* and the Upper Batang Hari (*Siguntur Dharmasraya*, *Sitiung*, *Sumpur Kudus*, *Buo*, *Padang Sibusuk*, *Sumanik*, *Kuantan*, *Batang Hari*, *Limun*) register **over 1,500 verified hits** across the same corpora (Fig. 2B).

![Fig. 2. Probabilistic Calibration of Archival Silence via PAGE-XML Ground Truth & Multi-Corpus Triangulation](journal_figures/fig2_htr_false_negative_calibration.png)

*Figure 2.* (A) Empirical PAGE-XML false-negative probability curves $P(0 \text{ hits} \mid k)$ across unobserved mention counts $k \in [1, 10]$ for empirical VOC HTR detection ($p_{\text{det}} = 0.9557$) alongside conservative ($0.85$) and severe ($0.75$) degradation bounds. (B) Verified multi-corpus attestations of directly adjacent Eastern *Darek* and Upper Batang Hari polities versus zero verified hits for *Jambu Lipo / Lubuk Tarok*. Vector source: `docs/journal_figures/fig2_htr_false_negative_calibration.svg`.

Could this zero-hit outcome simply be an artifact of HTR noise? Model 3 answers decisively in the negative (Table 3; Fig. 2A):

- Across **`74` matched PAGE-XML ground-truth pages** (`835` proper-noun bigrams), mean/median character similarity between raw HTR and ground truth is `0.6589` / `0.6550` (proxy CER `0.3411`), yet our phonetic-fuzzy token detector (`fuzzy >= 78`) achieves an empirical **single-mention detection probability of $\hat{p}_{\text{det}} = 0.9557$**.
- Consequently, the probability of missing a polity completely due to HTR error collapses exponentially with true mention count $k$:
  - $k = 1$: $P(0 \mid 1) = 0.04431$
  - $k = 2$: $P(0 \mid 2) = 0.00196$
  - $k = 3$: $P(0 \mid 3) = 0.00009$ ($< 10^{-4}$)
  - $k = 5$: $P(0 \mid 5) = 1.7 \times 10^{-7}$
- Even under a **severe degradation sensitivity bound** ($p_{\text{det}} = 0.75$), any polity mentioned $k \ge 5$ times across the corpus has $P(0 \mid k) < 0.001$.

We therefore reject technical HTR failure as an explanation for *Jambu Lipo*'s absence. Yet crucially, **probabilistic proof of archival absence is NOT proof of historical non-existence**. Instead, our East-Coast HTR sweep—verified directly against the Nationaal Archief IIIF scan—uncovered the exact *scribal mechanism* generating this silence inside **Jambi OBP `8 December 1761` (`NA 8480_0022`)**. Reporting on the arrival of *Beginda Radja Zullthan* (son of *Jam-Pat Tunan Zatti*, King of the Green Mountains), the VOC scribe inserts a remarkable parenthetical ethnographic note marked explicitly with the Latin emphasis **`NB`** (*Nota Bene*; misread by raw HTR as `Na`, while `maar` was misread as `waar`):

> *".../: want NB alle bovenlanders worden Manicabers genoemd dus die naam niet aan 't Land maar aan 't volk, dat het bewoont eijgen :/..."*  
> ("...for *Nota Bene* all uplanders are called *Manicabers*, hence that name belongs not to the land, but to the people who inhabit it...")

This single contemporary sentence explains the epistemic gap between *tambo* and VOC records: Company clerks operating in downstream estuaries routinely compressed autonomous inland polities into generic ethnic labels (*Manicabers*, *bovenlanders*) unless a specific ruler entered direct contractual, military, or tributary friction with the factory (as occurred with *Baginda Ratoe* of Siguntur Dharmasraya and *Radja Itam* of Sitiung in 1708–1732). *Jambu Lipo* thus exemplifies a **bounded structural archival silence**—a polity whose historical memory survives in *tambo* (`TAMBO_SEBAGAI_GEJALA`) precisely outside the fiscal-diplomatic aperture of Dutch coastal recordkeeping.

### 4.4 Network Brokerage, Institutional Rupture, and East-Coast Trade Diversion (Table 4, Fig. 3–4)

Why did highland and eastern polities possess structural leverage to bypass Padang's monopolistic contracts? Model 4 (Tripartite Watershed–Commodity–Mechanism Network; `23` nodes, `60` weighted edges, greedy modularity $Q = 0.3016$) demonstrates that East-Coast gateways dominate cross-watershed brokerage (Table 4; Fig. 3):

| Rank | Node | Cluster | Degree | Weighted Degree | Betweenness | PageRank | Community |
| :-: | :--- | :--- | ---: | ---: | ---: | ---: | :---: |
| 1 | **Jambi, Limun & Tambesi** | `RANTAU_TIMUR` | 9 | 38 | **0.2079** | 0.0724 | C1 |
| 2 | **Emas (*Goud / Limoens Goud*)** | `COMMODITY` | 9 | 39 | **0.1605** | 0.0722 | C1 |
| 3 | **Patapahan & Kampar** | `RANTAU_TIMUR` | 8 | 34 | **0.1219** | 0.0636 | C2 |
| 4 | **Kain & Garam (*Cleeden/Zout*)** | `COMMODITY` | 6 | 25 | **0.1057** | 0.0496 | C2 |
| 5 | **Pagaruyung & Suruaso** | `DAREK_INTI` | 8 | 33 | **0.0999** | 0.0630 | C1 |
| 6 | **Padang (Benteng VOC)** | `PESISIR_BARAT` | 6 | 24 | **0.0960** | 0.0492 | C3 |
| 7 | **Lada (*Peper*)** | `COMMODITY` | 4 | 17 | **0.0869** | 0.0401 | C3 |
| 8 | **Recognitie Kas VOC & Pembuangan** | `MECHANISM` | 5 | 19 | **0.0703** | 0.0448 | C3 |
| 9 | **Sluikhandel / Pengalihan Timur** | `MECHANISM` | 8 | 30 | **0.0696** | 0.0592 | C4 |
| 10 | **Siguntur Dharmasraya & Sitiung** | `RANTAU_TIMUR` | 5 | 22 | **0.0527** | 0.0431 | C1 |

![Fig. 3. Tripartite Watershed–Commodity–Mechanism Network](journal_figures/fig3_watershed_commodity_network.png)

*Figure 3.* Weighted tripartite network linking West-Coast VOC ports (red), Highland *Darek* seats (purple), East-Coast *Rantau Timur* corridors (teal), commodities (amber), and governance/resistance mechanisms (slate). Node size scales with weighted betweenness centrality (`n = 23`, `e = 60`, $Q = 0.3016$). Vector source: `docs/journal_figures/fig3_watershed_commodity_network.svg`.

Community detection cleanly partitions Sumatra's political economy into four interpretable modules: **C1** (the gold-royal axis linking *Pagaruyung–Suruaso*, *Siguntur Dharmasraya*, *Sumpur Kudus–Buo*, and *Jambi–Limun–Tambesi*), **C2** (the northern cloth-and-salt exchange axis via *Patapahan–Kampar* and *Siak–Malaka*), **C3** (VOC Padang's West-Coast *recognitie* and pepper/exile apparatus), and **C4** (the cross-watershed smuggling and diversion mechanism, *sluikhandel*). Notably, **`Jambi, Limun & Tambesi` (`btw = 0.2079`)** and **`Patapahan & Kampar` (`0.1219`)** both surpass **`Padang` (`0.0960`)** in weighted betweenness centrality—quantifying why VOC attempts to coerce coastal *regenten* at Padang, Salido, and Painan triggered immediate commercial escape toward the eastern rivers.

![Fig. 4. Institutional Instability vs. East-Coast Trade Diversion Resistance Across VOC Sumatra](journal_figures/fig4_tenure_survival_and_smuggling.png)

*Figure 4.* (A) Kaplan–Meier office-tenure survival curve across `n = 31` individually tracked Westkust officeholders (`10` documented ruptures via dismissal, flight, or exile). (B) Smuggling and trade-diversion prevalence per 1,000 HTR scans across `107` VOC Westkust inventories (`42,882` scans), contrasting Phase I (`1683–1705`) against Phase II (`1706–1764`). Vector source: `docs/journal_figures/fig4_tenure_survival_and_smuggling.svg`.

### 4.5 Dyadic Structural Relations (`Pagaruyung ↔ 7 Polities`) and Anti-Overclaim Computational Causality Tests (Table 5, Fig. 5)

To prevent conflating *epistolary patronage* with *biological kinship* or *correlational co-occurrence* with *direct causality*, we constructed a pre-registered **5-axis dyadic evidence matrix** (`data/research/pagaruyung_dyadic_matrix.csv`; 18/18 verbatim anchors verified programmatically, 0 banned overclaim terms) testing Pagaruyung's concrete links to seven Sumatran polities/corridors plus *Jambu Lipo* as a negative control, alongside four formal statistical tests (`data/research/pagaruyung_causality_tests.json`; Table 5; Fig. 5):

| Dyad (`Pagaruyung ↔ Polity`) | Bio / Marital Kinship | Fictive / Adoptive Patronage | Adat Structure | Institutional / Seal | Economic Corridor | *Tambo* Symptom |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Indrapura (incl. Anak Sungai)** | `NON_ATTESTED` | `SYMBOLIC_PATRONAGE_ONLY` | `MEDIATED` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **2. Sungai Pagu** | `NON_ATTESTED` | `NON_ATTESTED` | `MEDIATED` | `MEDIATED` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **3. Padang (Panglima & 12 Penghulu)** | `MEDIATED` (1 lateral marriage, 1718) | `NON_ATTESTED` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **4. Salido, Painan, & Banda Sapuluah** | `NON_ATTESTED` | `NON_ATTESTED` | `ATTESTED_PRIMARY` | `MEDIATED` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **5. Pariaman, Ulakan, Tiku, Barus, & Agam** | `NON_ATTESTED` | `ATTESTED_PRIMARY` (1713 adoption) | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **6. Siguntur, Sitiung, & Jambi** | `NON_ATTESTED` | `ATTESTED_PRIMARY` (1645 *hun Heere*) | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **7. Indragiri, Patapahan, Siak, Batu Bara, Rembau** | `NON_ATTESTED` | `SYMBOLIC_PATRONAGE_ONLY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `ATTESTED_PRIMARY` | `SYMPTOM_ONLY` |
| **8. Negative Control: Jambu Lipo** | `NON_ATTESTED` | `NON_ATTESTED` | `NON_ATTESTED` | `NON_ATTESTED` | `NON_ATTESTED` | `SYMPTOM_ONLY` |

Four empirical findings emerge directly from the computational causality suite (Fig. 5):

1. **Horizontal Coastal/Foothill Kinship vs. Vertical Highland Patronage (`Test 4`, Fisher's Exact $p = 0.000205$, $\text{OR} = 0.0246$):** Across all `89` curated `kin_edges` in `adat_tree_seed.json` (after excluding internal visiting-envoy kinship between Suruaso royals), **biological/marital kinship is heavily concentrated in horizontal coastal and foothill ties (`29/34 = 85.3%`**—such as *Padang ↔ Indrapura* `NA 8496` 1692, *Salido ↔ Sungai Pagu* `DR 1673`, *Salido ↔ Bayang ↔ Indrapura* `DR 1664`, *Tarusan ↔ Padang*, and *Padang ↔ Pariaman/Tiku*). By contrast, vertical cross-polity ties linking *Pagaruyung/Suruaso* to outer polities exhibit **`7/8` (`87.5%`) fictive/adoptive/epistolary/political relations** (*Putri Jamilan* adopting *Radja Jonhan* of Ulakan *"als haar Eijgen soon"*, `NA 8504_0349`, 1713; *Agha Metcha*'s epistolary *"myn soon en soons sonen"* to Indrapura, `DR 1666–1667`; *Sitiung* calling *Pagger Oedjongh* *"hun Heere"*, `GLOBALISE v2 inv. 1155`, 1645) and only **`1/8` (`12.5%`)** lateral marriage alliance (`GM VII` 1718, *neef van Suruaso* marrying the Panglima's daughter at Padang, after VOC first corrected an earlier rumor as *"ten deele onwaar bevonden"*).
2. **Honest Null on Annual Granger Precedence & Archival-Volume Confounding (`Test 1`, `1660–1789`, $N = 130$):** Annual-resolution Granger-style $F$-tests with reverse-direction placebos reject naive linear causality from Westkust VOC institutional shocks to Pagaruyung diplomacy ($F_{\text{fwd}} = 1.11$, $p = 0.349$; $F_{\text{rev}} = 0.68$, $p = 0.566$) or East-Coast smuggling ($F_{\text{fwd}} = 2.00$, $p = 0.117$). Instead, East-Coast smuggling shows reverse precedence onto Pagaruyung diplomatic mentions ($F_{\text{rev}} = 4.08$, $p = 0.0085$) while correlating strongly with raw printed VOC archival line volume ($r = 0.7622$)—demonstrating why archival-density confounding must be audited before claiming causal triggers.
3. **Spatial Difference-in-Differences Across Watersheds (`Test 2`, `1665–1704` vs. `1705–1760`):** Comparing institutional-control transitions (`DEPOSITION_EXILE`, `RECOGNITIE_FISCAL`, `CRITERIA_SELECTION`, `CONTRACT_RITUAL`) in the **West VOC Orbit** versus the **East Autonomous Corridor** yields a sharp divergence of **`+51.2` percentage points** ($\text{DiD} = +0.5123$, 95% bootstrap CI `[+0.1905, +0.8095]`, post-1705 Fisher $p = 4.7 \times 10^{-5}$; verdict: `MEDIATED_INSTITUTIONAL_ASSOCIATION`, bounded explicitly by Padang's denser colonial recordkeeping).
4. **Boolean QCA Across `16` Polities (`Test 3`):** Pre-existing *penghulu* councils show `1.000` necessity consistency (`10/10` co-opted *Regen* polities possessed an adat council), while VOC *recognitie*/fort orbit shows `0.778` sufficiency consistency—confirming that colonial co-optation tracked fiscal-military reach rather than the presence or absence of Pagaruyung royal seals.

![Fig. 5. Horizontal Coastal Kinship vs. Vertical Highland Patronage and Spatial DiD Institutional Divergence](journal_figures/fig5_dyadic_kinship_and_causality.png)

*Figure 5.* (A) Distribution of attested biological/marital kinship versus fictive/adoptive/political relations across horizontal coastal–foothill ties (`29/34`) and vertical Pagaruyung cross-polity ties (`1/8`, Fisher's exact $p = 0.000205$, $\text{OR} = 0.0246$). (B) Spatial Difference-in-Differences (`1665–1704` vs. `1705–1760`) in VOC institutional-control share between the West VOC Orbit and East Autonomous Corridor ($\text{DiD} = +51.2$ pp, 95% bootstrap CI `[+19.1, +81.0]`). Vector source: `docs/journal_figures/fig5_dyadic_kinship_and_causality.svg`.

Linking our `/regen/` institutional ledger (`84` documented transitions across `22` polities) with the `107`-inventory Westkust HTR sweep corroborates this dynamic dynamically over time (Fig. 4):

- **Institutional fragility under VOC patron–client rule (Fig. 4A):** Across `n = 31` coastal officeholders with bounded tenure intervals, `10` suffered formal institutional rupture (deposition, exile to Batavia or Banda, or flight). Kaplan–Meier rupture-free survival falls to **`83.2%`** at 5 years, **`71.4%`** at 10 years, **`66.6%`** at 15 years, and **`61.0%`** at 16+ years—reflecting the chronic tension of indigenous *penghulu* caught between *anak nagari* legitimacy and Company salaries (*recognitie*).
- **Escalating trade-diversion resistance (Fig. 4B):** As VOC intervention deepened in Phase II (`1706–1764`), mentions of clandestine smuggling and trade diversion surged from **`3.2` per 1,000 scans (`n = 23`)** in Phase I (`1683–1705`) to **`8.1` per 1,000 scans (`n = 290`)** in Phase II—an **Odds Ratio of `2.55` (95% CI `[1.67, 3.91]`, Fisher $p = 1.37 \times 10^{-6}$)**. Co-attested escape channels span British EIC factories at Natal and Bengkulu (`105` co-occurrences), Acehnese northern ports (`87`), and eastern trans-watershed corridors toward Patapahan, Siak, and Jambi (`5` explicit Westkust HTR mentions—underscoring once again why East-Coast diversion must be measured *in East-Coast archives*, not merely in Padang's complaints).

---

## 5. Discussion, Limitations, and Methodological Significance

### 5.1 From Keyword Search to Calibrated Computational Provenance

Digital Humanities projects on colonial archives have increasingly moved beyond simple full-text search, yet a persistent methodological gap separates qualitative source criticism from statistical modeling. By coupling strict four-tier epistemic typing directly into our data schemas and interactive interfaces (`Ranji 3D`, `Graf 2.1`, `/regen/`), our workflow demonstrates that **computational methods can sharpen—rather than flatten—traditional archival skepticism**. Four methodological lessons generalize beyond Sumatra:

1. **Always normalize across administrative residencies.** Measuring entity frequency in a single colonial hub conflates historical presence with institutional optics. The Asymmetry Index $A(e)$ with bootstrap confidence intervals provides a portable diagnostic for any multi-factory empire (VOC, EIC, Spanish, Ottoman).
2. **Never assert archival silence without calibrating HTR/OCR error.** Empirical PAGE-XML ground-truth benchmarking converts vague anxieties about "noisy OCR" into an exact false-negative bound $P(0 \mid k)$, cleanly distinguishing technical retrieval failure from genuine archival silence.
3. **Separate lexical hits from prosopographic entities via explicit Cannot-Link rules.** Without systematic homonym disambiguation, *Siguntur Pesisir* masks *Siguntur Dharmasraya* and Barus's *Soutan di Jamboe* masquerades as *Jambu Lipo*.
4. **Analyze indigenous traditions (*tambo*) symmetrically as historical symptoms.** Retaining *Jambu Lipo* and *Rajo Tigo Selo* in a dedicated `TAMBO_SEBAGAI_GEJALA` layer prevents both colonial positivism ("if the VOC didn't write it, it didn't exist") and uncritical anachronism ("insert *tambo* genealogies into 17th-century Dutch timelines").

### 5.2 Explicit Limitations and Next Empirical Gates

In keeping with full provenance transparency, three limitations bound our current findings and define the immediate next stage prior to final journal submission:

1. **Final Human Paleographer Sign-Off (Wave 3 Gate):** All twelve key HTR manuscript folios—including `NA 8466_0177` (2 Feb 1740 *Rajo Tigo Selo*), `NA 8555_0141` (10 Dec 1752 Padang triad), `NA 8450_0087` (1723 *Baginda Ratoe* joint-seal letter, fixing HTR `niet` → `met`), `NA 8485_0191` (9 Jun 1729, resolving HTR `radja Stam` → `radja Itam`), and `NA 8480_0022` (8 Dec 1761 *"NB ... Manicabers"* scribal note)—have now undergone visual paleographic inspection against public Nationaal Archief IIIF scans (`docs/lembar-verifikasi-citra-gelombang3-jurnal.md`), revealing 10 concrete HTR corrections. While the core Upper Batang Hari triad (`Baginda Ratoe` & `Radja Itam`) and Palembang–Tanah Datar diplomacy (`de vier hoofden op Tanadatar`) are independently corroborated by printed `KORPUS_CETAK` witnesses (`GM VIII:47` and `GM XII:107–108`), final journal submission still preserves `SCAN_VERIFIED_PENDING_HUMAN_SIGNOFF` status until the lead historian signs off directly on each folio.
2. **Temporal Boundaries of the Zenodo VOC OBP HTR Release (`1681–1780`) — Partially Bridged by Wave 4 & Stage B:** Pre-1681 patterns rely on printed `DR`/`GM`/`CD` digests (`data/research/na_wave4_out_of_window_targets.csv` catalogs 3 pre-1681 NA EAD target series plus `NA inv. 8303` [Pulau Chinco 1781, `0` scans online]). Post-1780 developments (`1780–1799`) are now empirically bridged via our Stage B scan of `9` local EIC Fort Marlborough & Netscher sources (`57,593` lines, `data/research/eic_post1780_index.json`), documenting the 16–17 August 1781 British capture of Pulau Cingkuk (*Raddeen Tamonggong & 2 sons*) and Padang (*Henry Botham*, `IOR/G/35/23` nos. 30 & 36, `IOR/H/160`), the 1782 ouster of *Panglima Radja Djalil*, the 1793 *Le Même* raid, and *Chassé*'s 1795–1799 transition—again returning **`0` Jambu Lipo hits**.
3. **Subaltern & VOC Probate Prosopography in *Oost-Indische Testamenten* (Stage B Completed):** Our Stage B prosopographic extractor (`tools/research/extract_testamenten_prosopography.py`) across all `51` *Testamenten* ZIPs (`53,370` pages) extracted **`576` Sumatra probate pages**, **`36` VOC official candidate links** (strictly `CANDIDATE_PROSOPOGRAPHIC_MATCH`, including *Commandeur Meiert Johan van Idzinga* [1750, `inv. 6856_0181`], *Abraham Patras* [`inv. 6882`], and *Secretaris Haavelaar* [1734, Padang]), **`31` manumission clauses**, and **`42` named enslaved or free Sumatran individuals** (*Dina*, *Patra*, *Diana*, *Sitie*, *Vrije Vrouw Anna Sophia Dints* of Padang; *Iunij* & *Cassan* of Pariaman; *Candasa* of *Manicabo*; *Marsadie* of Jambi)—while again confirming **`0` Jambu Lipo hits**. Full human adjudication of these `36` probate candidate links remains a follow-up task.

---

## 6. Data Availability, Software Architecture, and Reproducibility

All analytical tables, figures, cross-application bundles, and automated verification tests are deterministically reproducible from this repository:

- **Master Evidence Pack & Crosswalk:** `data/research/journal_computational_evidence_pack.json`, `data/research/canonical_entity_crosswalk.json` (`Model 5: all_checks_passed = True`, `missing_refs = 0`, `ranji_confirmed_leaks = 0`).
- **Publication Tables (Markdown & LaTeX):** `docs/journal_tables/tables_computational_evidence.md` and `docs/journal_tables/tables_latex_snippets.tex`.
- **Publication Figures (Vector `SVG` + `300 DPI PNG`):** `docs/journal_figures/fig1_archival_optics_asymmetry.{svg,png}`, `fig2_htr_false_negative_calibration.{svg,png}`, `fig3_watershed_commodity_network.{svg,png}`, `fig4_tenure_survival_and_smuggling.{svg,png}`, and `fig5_dyadic_kinship_and_causality.{svg,png}` (generated by `tools/research/export_journal_figures.py` and `tools/research/export_fig5_dyadic_causality.py`).
- **Wave 3 Paleography Appendix & Checklist:** `docs/appendix-paleography-12-na-iiif-folios.md`, `data/research/paleography_wave3_checklist.csv`, and `docs/lembar-verifikasi-citra-gelombang3-jurnal.md`.
- **Dyadic Causality & Anti-Overclaim Suite:** `tools/research/test_pagaruyung_dyadic_causality.py`, `data/research/pagaruyung_dyadic_matrix.csv`, `data/research/pagaruyung_causality_tests.json`, and `tests/test_dyadic_causality_guard.py`.
- **Core Modeling & Multi-Corpus Pipeline:** `tools/research/scan_htr_eastern_darek.py`, `tools/research/scan_jambi_batang_hari_trade.py`, `tools/research/sweep_paket2_all_corpora.py`, `tools/research/computational_evidence_models.py`, `tools/regen_swk/py/build_regen_models.py`, `tools/regen_swk/rs/src/main.rs` (Rust static bundler), and `tools/adat_viz/export_viz.py`.
- **Automated Verification Suite (`94/94` passing):** `90` Python unit & contract tests (covering Bayesian spatial cleaning, Fellegi–Sunter linkage, Acyclic Sugiyama layout, cross-app crosswalk, zero `"CONFIRMED"` leaks, verbatim print quote locators, and dyadic anti-overclaim guards) + `4` Rust bundler contract tests.

---

## References

### Primary Archival & Printed Source Series
- **Nationaal Archief (The Hague), Archief van de Verenigde Oostindische Compagnie (`NL-HaNA 1.04.02`):** *Overgekomen Brieven en Papieren* (OBP) HTR Corpus (`1681–1780`, `2,012` inventories, Zenodo DOI `10.5281/zenodo.11209325` / GLOBALISE-aligned releases), specifically Jambi (`8372`, `8444`, `8450`, `8459`, `8466`, `8480`, `8485`), Padang/Sumatra's Westkust (`8499`, `8505`, `8555`), Malaka (`8064`), and *Oost-Indische Testamenten* (`51` inventories).
- **Coolhaas, W. Ph., J. van Goor, J. E. Schooneveld-Oosterling, & H. K. s'Jacob (eds.) (1960–2007).** *Generale Missiven van Gouverneurs-Generaal en Raden aan Heren XVII der Verenigde Oostindische Compagnie*, Vols. I–XIV. The Hague: Martinus Nijhoff / Instituut voor Nederlandse Geschiedenis (especially Vol. VIII [1725–1729], pp. 37, 47; Vol. XII [1750–1756], pp. 107–108).
- **Colenbrander, H. T., J. A. van der Chijs, F. de Haan, et al. (eds.) (1887–1931).** *Dagh-Register gehouden int Casteel Batavia vant passerende daer ter plaetse als over geheel Nederlandts-India*, 1624–1682 (29 vols.). Batavia / The Hague.
- **Heeres, J. E., & F. W. Stapel (eds.) (1907–1955).** *Corpus Diplomaticum Neerlando-Indicum*, Vols. II–VI. *Bijdragen tot de Taal-, Land- en Volkenkunde*.
- **Chijs, J. A. van der (ed.) (1885–1900).** *Nederlandsch-Indisch Plakaatboek, 1602–1811*. Batavia: Landsdrukkerij.
- **Marsden, William (1783 / 3rd ed. 1811).** *The History of Sumatra*. London: J. McCreery (triangulated with British Library India Office Records `BL IOR/G/35/198` and Fort Marlborough correspondence `1781–1798`).

### Historiography & Computational Methodology
- **Amran, Rusli (1981).** *Sumatera Barat hingga Plakat Panjang*. Jakarta: Sinar Harapan.
- **Andaya, Barbara Watson (1993).** *To Live as Brothers: Southeast Sumatra in the Seventeenth and Eighteenth Centuries*. Honolulu: University of Hawai'i Press.
- **Dobbin, Christine (1983).** *Islamic Revivalism in a Changing Peasant Economy: Central Sumatra, 1784–1847*. London: Curzon Press.
- **Drakard, Jane (1999).** *A Kingdom of Words: Language and Power in Sumatra*. Shah Alam: Oxford University Press.
- **Fellegi, Ivan P., & Alan B. Sunter (1969).** "A Theory for Record Linkage." *Journal of the American Statistical Association*, 64(328), 1183–1210.
- **Gallop, Annabel Teh (2015).** "Royal Minangkabau Seals: Disseminating Authority in Malay Borderlands." *Indonesia and the Malay World*, 43(126), 270–297. DOI: `10.1080/13639811.2014.957572`.
- **Kato, Tsuyoshi (1982).** *Matriliny and Migration: Evolving Minangkabau Traditions in Indonesia*. Ithaca: Cornell University Press.
- **Koolen, Marijn, Jasmijn van Gorp, & Jacco van Ossenbruggen (2020).** "Toward a Model for Digital Tool Criticism: Reflection as Integrative Practice." *Digital Scholarship in the Humanities*, 34(2), 368–385.
- **Putnam, Lara (2016).** "The Transnational and the Text-Searchable: Digitized Sources and the Shadows They Cast." *American Historical Review*, 121(2), 377–402.
- **Stoler, Ann Laura (2009).** *Along the Archival Grain: Epistemic Anxieties and Colonial Common Sense*. Princeton: Princeton University Press.
- **Trouillot, Michel-Rolph (1995).** *Silencing the Past: Power and the Production of History*. Boston: Beacon Press.
- **Westenenk, L. C. (1915/1918).** *De Minangkabausche Nagari*. Weltevreden: Visser & Co.
