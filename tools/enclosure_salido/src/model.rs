use crate::csv_json::{parse_csv, Json};
use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::path::{Path, PathBuf};

pub const REQUIRED_LAYERS: &[&str] = &[
    "CD_CETAK",
    "DR_CETAK",
    "GM_CETAK",
    "CD_CETAK",
    "PB_CETAK",
    "VOC_7964_DOCX",
    "HTR_UNCHECKED",
];

pub const ALLOWED_EVIDENCE_SOURCE_LAYERS: &[&str] = &[
    "CD_CETAK",
    "DR_CETAK",
    "GM_CETAK",
    "CD_CETAK",
    "PB_CETAK",
    "VOC_7964_DOCX",
    "TRANSKRIPSI_PENELITI_DOCX",
    "HTR_UNCHECKED",
    "HTR_VERIFIED",
];

pub const REQUIRED_ORIGINS: &[&str] = &[
    "NIAS",
    "MADAGASCAR",
    "MALABAR",
    "MULTI_ORIGIN_TAXONOMY",
    "WESTKUST_ENCLOSURE_REGIME",
];

pub const ALLOWED_DATE_TYPES: &[&str] = &["DOCUMENT_DATE", "ACT_DATE", "REPORTED_EVENT_DATE"];

pub const ALLOWED_VERDICTS: &[&str] = &[
    "TERDUKUNG_CD_DR",
    "DILENGKAPI_DR_GM_PB",
    "TIDAK_TERCAKUP_HAGERDAL",
    "PERLU_KEPUTUSAN_PENELITI",
];

pub const ALLOWED_MANIFEST_CATEGORIES: &[&str] = &[
    "SLAVE_IN_CARGO",
    "SLAVE_PROCUREMENT_CARGO",
    "WESTKUST_EXTRACTION_CARGO",
];

pub const ALLOWED_SETTLEMENT_SOURCE_LAYERS: &[&str] = &[
    "CD_CETAK",
    "DR_CETAK",
    "GM_CETAK",
    "CD_CETAK",
    "PB_CETAK",
    "VOC_7964_DOCX",
    "TRANSKRIPSI_PENELITI_DOCX",
    "HTR_UNCHECKED",
    "HTR_VERIFIED",
    "VOGEL_CETAK",
    "WESTENENK_CETAK",
];

pub const ALLOWED_SETTLEMENT_PATHWAYS: &[&str] = &[
    "INTERNAL_ENKLAVE",
    "PENEBUSAN_DIRI_TUNAI",
    "KAMPUNG_NIAS_VRIJE_NIASSERS",
    "RELOKASI_PASCA_TUTUP",
    "EMANSIPASI_TESTAMENTARIA",
    "MAROONAGE_SALIDO",
    "BATAS_STRUKTURAL_NAGARI",
];

pub const ALLOWED_PUNISHMENT_CATEGORIES: &[&str] = &[
    "BAKAR_HIDUP_HIDUP",
    "TANG_MEMBARA_RODA",
    "CAMBUK_CAP_PANAS_RANTAI",
    "RANTAI_TAMBANG_SALIDO",
    "GANTUNG_DAN_PEMBANDING",
];

pub const ALLOWED_MISCONDUCT_CATEGORIES: &[&str] = &[
    "KOLUSI_DAN_SELEKSI_BUDAK",
    "PEMERASAN_DAN_EKSPLOITASI",
    "MORSHANDEL_DAN_KORUPSI_KAS",
    "MANIPULASI_TAKARAN_DAN_KADAR",
    "PELAMPAUAN_WEWENANG_HUKUM_POLITIK",
];

pub const ALLOWED_MISCONDUCT_SOURCE_LAYERS: &[&str] = &[
    "PB_CETAK",
    "DR_CETAK",
    "GM_CETAK",
    "HTR_VERIFIED",
    "HTR_UNCHECKED",
    "GT_PAGEXML_NA",
    "TRANSKRIPSI_PENELITI_DOCX",
];

pub const ALLOWED_PAYROLL_PERIOD_GROUPS: &[&str] = &[
    "SALIDO_FASE_1_1680_1687",
    "SALIDO_FASE_2_1688_1735",
    "SALIDO_LIKUIDASI_1736_1738",
    "PADANG_BENCHMARK_1791_1792",
];

pub const ALLOWED_PAYROLL_ACCOUNT_LAYERS: &[&str] = &[
    "MAANDGELD_SOLDIJ",
    "KOSTPENNINGEN_RANDSOEN",
    "PROVISIE_NATURA",
    "MIJNS_CONSUMPTIE_AUDIT",
    "ONKOSTEN_HUIJSHUUR_ESSAI",
];

pub const ALLOWED_PAYROLL_SOURCE_LAYERS: &[&str] = &[
    "HTR_UNCHECKED",
    "HTR_VERIFIED",
    "GT_PAGEXML_NA",
    "TRANSKRIPSI_PENELITI_DOCX",
    "DR_CETAK",
    "GM_CETAK",
    "CD_CETAK",
    "PB_CETAK",
];

pub const ALLOWED_HTR_READING_STATUSES: &[&str] = &[
    "GT_PAGEXML_NA",
    "HTR_DIVERIFIKASI_PENELITI",
    "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI",
];

pub const OUTSIDE_BATCH_INVENTORIES: &[&str] = &["2287", "11255", "11257", "4858", "4862"];

const BANNED_OVERCLAIM_TERMS: &[&str] = &[
    "terbukti",
    "dikonfirmasi",
    "terkonfirmasi",
    "mengonfirmasi",
    "membuktikan",
    "identik",
    "pasti",
    "mutlak",
    "tuntas",
];

#[derive(Clone, Debug)]
pub struct EvidenceRecord {
    pub evidence_id: String,
    pub source_layer: String,
    pub verification_status: String,
    pub origin_group: String,
    pub year: i64,
    pub date_label: String,
    pub date_type: String,
    pub source_citation: String,
    pub file_path: String,
    pub line_start: usize,
    pub line_end: usize,
    pub place_context: String,
    pub headcount_note: String,
    pub analytical_summary: String,
    pub verbatim_quote: String,
}

#[derive(Clone, Debug)]
pub struct ShipManifest {
    pub manifest_id: String,
    pub source_layer: String,
    pub verification_status: String,
    pub manifest_category: String,
    pub origin_group: String,
    pub year: i64,
    pub date_label: String,
    pub ship_type: String,
    pub ship_name: String,
    pub route_from: String,
    pub route_to: String,
    pub cargo_value_raw: String,
    pub cargo_guilders_approx: i64,
    pub cargo_items_summary: String,
    pub enslaved_in_cargo_count: i64,
    pub enslaved_in_cargo_note: String,
    pub source_citation: String,
    pub file_path: String,
    pub line_start: usize,
    pub line_end: usize,
    pub verbatim_quote: String,
}

#[derive(Clone, Debug)]
pub struct HagerdalClaim {
    pub claim_id: String,
    pub hagerdal_theme: String,
    pub hagerdal_claim: String,
    pub hagerdal_locator: String,
    pub verdict: String,
    pub corpus_test_summary: String,
    pub supporting_evidence_ids: Vec<String>,
}

#[derive(Clone, Debug)]
pub struct SalidoHumanGroup {
    pub group_id: String,
    pub source_category: String,
    pub count: i64,
    pub status_category: String,
    pub growth_category: String,
    pub sex_category: String,
    pub location_id: String,
    pub evidence_status: String,
}

#[derive(Clone, Debug)]
pub struct SalidoLocation {
    pub location_id: String,
    pub label: String,
    pub location_type: String,
}

#[derive(Clone, Debug)]
pub struct SettlementCase {
    pub case_id: String,
    pub layer_num: i64,
    pub layer_code: String,
    pub epistemic_status: String,
    pub settlement_pathway: String,
    pub source_layer: String,
    pub verification_status: String,
    pub year: i64,
    pub date_label: String,
    pub place_context: String,
    pub actors_summary: String,
    pub analytical_summary: String,
    pub source_citation: String,
    pub file_path: String,
    pub line_start: usize,
    pub line_end: usize,
    pub verbatim_quote: String,
}

#[derive(Clone, Debug)]
pub struct RaadJustitieVerdict {
    pub verdict_id: String,
    pub punishment_category: String,
    pub court_forum: String,
    pub defendant_group: String,
    pub year: i64,
    pub date_label: String,
    pub place_context: String,
    pub accused_and_actors: String,
    pub offense_summary: String,
    pub sentence_summary: String,
    pub causal_cross_test_note: String,
    pub source_layer: String,
    pub verification_status: String,
    pub source_citation: String,
    pub file_path: String,
    pub line_start: usize,
    pub line_end: usize,
    pub verbatim_quote: String,
}

#[derive(Clone, Debug)]
pub struct HtrPacketRecord {
    pub packet_id: String,
    pub phase: String,
    pub date_label: String,
    pub bab4_subchapter: String,
    pub ce_dimension: String,
    pub inventory: String,
    pub scan: String,
    pub extract_file: String,
    pub line_start: usize,
    pub line_end: usize,
    pub source_layer: String,
    pub reading_status: String,
    pub verbatim_quote: String,
    pub translation_id: String,
    pub printed_cross_refs: String,
    pub critical_accounting_note: String,
    pub numeric_or_reading_flag: String,
}

#[derive(Clone, Debug)]
pub struct InventoryMatrixRecord {
    pub inventory: String,
    pub archive_series: String,
    pub priority_bab4: String,
    pub local_status: String,
    pub year_range: String,
    pub phase: String,
    pub total_scans: i64,
    pub gt_pagexml_scans: i64,
    pub salido_scans: i64,
    pub mine_enclave_scans: i64,
    pub salido_mine_cooccur: i64,
    pub salido_slave_scans: i64,
    pub activity_status: String,
    pub sample_key_scans: String,
    pub local_bridge_or_notes: String,
}

#[derive(Clone, Debug)]
pub struct MineEconomicsRecord {
    pub year_fiscal: String,
    pub scope: String,
    pub period: String,
    pub metric_type: String,
    pub revenue_raw: String,
    pub cost_raw: String,
    pub net_raw: String,
    pub ore_qty_raw: String,
    pub source_document: String,
    pub source_ref: String,
    pub confidence_note: String,
}

#[derive(Clone, Debug)]
pub struct VocMisconductCase {
    pub misconduct_id: String,
    pub category: String,
    pub year: i64,
    pub date_label: String,
    pub place_context: String,
    pub officials_and_actors: String,
    pub modus_operandi: String,
    pub batavia_or_audit_response: String,
    pub source_layer: String,
    pub verification_status: String,
    pub source_citation: String,
    pub file_path: String,
    pub line_start: usize,
    pub line_end: usize,
    pub verbatim_quote: String,
}

#[derive(Clone, Debug)]
pub struct PayrollLedgerRow {
    pub ledger_id: String,
    pub period_group: String,
    pub year: i64,
    pub date_label: String,
    pub site_scope: String,
    pub account_layer: String,
    pub source_layer: String,
    pub verification_status: String,
    pub source_citation: String,
    pub file_path: String,
    pub line_start: usize,
    pub line_end: usize,
    pub ranks_or_actors: String,
    pub currency_unit: String,
    pub recorded_amount_raw: String,
    pub accounting_mechanism: String,
    pub critical_accounting_note: String,
    pub verbatim_quote: String,
}

#[derive(Clone, Debug)]
pub struct VisumAfschrijvingRecord {
    pub visum_id: String,
    pub act_date: String,
    pub death_date_recorded: String,
    pub subjects_named: String,
    pub subject_count: i64,
    pub origin_recorded: String,
    pub surgeon_name: String,
    pub secretary_name: String,
    pub commander_requester: String,
    pub recorded_cause: String,
    pub accounting_function: String,
    pub source_layer: String,
    pub file_path: String,
    pub line_start: usize,
    pub line_end: usize,
    pub verbatim_excerpt: String,
}

#[derive(Clone, Debug)]
pub struct EliteDebtContractRecord {
    pub debt_id: String,
    pub year: i64,
    pub date_label: String,
    pub local_counterparty: String,
    pub site_scope: String,
    pub contract_type: String,
    pub amount_raw: String,
    pub accounting_mechanism: String,
    pub political_effect_note: String,
    pub source_layer: String,
    pub verification_status: String,
    pub source_citation: String,
}

#[derive(Clone, Debug)]
pub struct AssetConsumptieRecord {
    pub asset_id: String,
    pub year: i64,
    pub date_label: String,
    pub category: String,
    pub item_name: String,
    pub site_scope: String,
    pub quantity_or_value_raw: String,
    pub accounting_treatment: String,
    pub source_layer: String,
    pub verification_status: String,
    pub source_citation: String,
}

#[derive(Clone, Debug)]
pub struct EnclosureDataset {
    pub evidence: Vec<EvidenceRecord>,
    pub ship_manifests: Vec<ShipManifest>,
    pub claims: Vec<HagerdalClaim>,
    pub human_groups_1682: Vec<SalidoHumanGroup>,
    pub locations_1682: Vec<SalidoLocation>,
    pub settlement_cases: Vec<SettlementCase>,
    pub raad_verdicts: Vec<RaadJustitieVerdict>,
    pub htr_packets: Vec<HtrPacketRecord>,
    pub inventory_matrix: Vec<InventoryMatrixRecord>,
    pub mine_economics: Vec<MineEconomicsRecord>,
    pub voc_misconduct: Vec<VocMisconductCase>,
    pub payroll_ledgers: Vec<PayrollLedgerRow>,
    pub visum_afschrijving: Vec<VisumAfschrijvingRecord>,
    pub local_elite_debts: Vec<EliteDebtContractRecord>,
    pub assets_consumptie: Vec<AssetConsumptieRecord>,
    pub assay_currency_standards: Json,
}

pub fn normalize_for_quote_match(s: &str) -> String {
    s.chars()
        .filter(|c| !c.is_whitespace() && *c != '\u{00AD}')
        .flat_map(|c| c.to_lowercase())
        .collect()
}

fn strip_htr_prefix(line: &str) -> &str {
    if let Some(rest) = line.strip_prefix('L') {
        if let Some(tab_pos) = rest.find('\t') {
            if !rest[..tab_pos].is_empty() && rest[..tab_pos].chars().all(|c| c.is_ascii_digit()) {
                return &rest[tab_pos + 1..];
            }
        }
    }
    line
}

pub fn resolve_repo_root(explicit: Option<&Path>) -> Result<PathBuf, String> {
    if let Some(p) = explicit {
        return Ok(p.to_path_buf());
    }
    let mut cur = std::env::current_dir().map_err(|e| e.to_string())?;
    loop {
        if cur
            .join("data/research/enclosure_salido/salido_slave_circuits_corpus.csv")
            .exists()
        {
            return Ok(cur);
        }
        if !cur.pop() {
            break;
        }
    }
    let fallback = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .and_then(|p| p.parent())
        .map(|p| p.to_path_buf())
        .ok_or_else(|| "Cannot resolve repository root".to_string())?;
    if fallback
        .join("data/research/enclosure_salido/salido_slave_circuits_corpus.csv")
        .exists()
    {
        return Ok(fallback);
    }
    Err("Could not locate repository root containing data/research/enclosure_salido".to_string())
}

fn req<'a>(row: &'a BTreeMap<String, String>, key: &str) -> Result<&'a str, String> {
    row.get(key)
        .map(|s| s.as_str())
        .ok_or_else(|| format!("Missing column '{}'", key))
}

pub fn load_dataset(root: &Path) -> Result<EnclosureDataset, String> {
    let corpus_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/salido_slave_circuits_corpus.csv"),
    )
    .map_err(|e| format!("Failed to read corpus CSV: {}", e))?;
    let manifests_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/salido_dr_ship_cargoes.csv"),
    )
    .map_err(|e| format!("Failed to read ship cargoes CSV: {}", e))?;
    let claims_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/hagerdal_claims_cross_test.csv"),
    )
    .map_err(|e| format!("Failed to read claims CSV: {}", e))?;
    let groups_raw = fs::read_to_string(
        root.join("docs/enclave/salido_hdt_model_v0_4_1/06_human_groups.csv"),
    )
    .map_err(|e| format!("Failed to read 06_human_groups.csv: {}", e))?;
    let locs_raw = fs::read_to_string(
        root.join("docs/enclave/salido_hdt_model_v0_4_1/05_locations.csv"),
    )
    .map_err(|e| format!("Failed to read 05_locations.csv: {}", e))?;
    let settlement_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/salido_settlement_intermarriage_4layers.csv"),
    )
    .map_err(|e| format!("Failed to read salido_settlement_intermarriage_4layers.csv: {}", e))?;
    let raad_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/salido_raad_justitie_verdicts.csv"),
    )
    .map_err(|e| format!("Failed to read salido_raad_justitie_verdicts.csv: {}", e))?;
    let packets_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/htr_salido_1670_1738_evidence_packets.csv"),
    )
    .map_err(|e| format!("Failed to read htr_salido_1670_1738_evidence_packets.csv: {}", e))?;
    let matrix_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/htr_salido_1670_1738_inventory_matrix.csv"),
    )
    .map_err(|e| format!("Failed to read htr_salido_1670_1738_inventory_matrix.csv: {}", e))?;
    let econ_raw = fs::read_to_string(
        root.join("docs/thesis/GM/salido_mine_economics_extraction.csv"),
    )
    .map_err(|e| format!("Failed to read salido_mine_economics_extraction.csv: {}", e))?;
    let misconduct_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/salido_voc_misconduct_corpus.csv"),
    )
    .map_err(|e| format!("Failed to read salido_voc_misconduct_corpus.csv: {}", e))?;
    let payroll_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/salido_payroll_expense_ledgers.csv"),
    )
    .map_err(|e| format!("Failed to read salido_payroll_expense_ledgers.csv: {}", e))?;
    let visum_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/salido_visum_afschrijving_1736_1737.csv"),
    )
    .map_err(|e| format!("Failed to read salido_visum_afschrijving_1736_1737.csv: {}", e))?;
    let debts_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/salido_local_elite_debts_contracts.csv"),
    )
    .map_err(|e| format!("Failed to read salido_local_elite_debts_contracts.csv: {}", e))?;
    let assets_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/salido_assets_consumptie_liquidation.csv"),
    )
    .map_err(|e| format!("Failed to read salido_assets_consumptie_liquidation.csv: {}", e))?;
    let assay_raw = fs::read_to_string(
        root.join("data/research/enclosure_salido/salido_assay_currency_standards.json"),
    )
    .map_err(|e| format!("Failed to read salido_assay_currency_standards.json: {}", e))?;
    let assay_currency_standards = crate::csv_json::parse_json(&assay_raw)
        .map_err(|e| format!("Invalid salido_assay_currency_standards.json: {}", e))?;

    let mut evidence = Vec::new();
    for r in parse_csv(&corpus_raw)? {
        let year = req(&r, "year")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid year: {}", e))?;
        let line_start = req(&r, "line_start")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid line_start: {}", e))?;
        let line_end = req(&r, "line_end")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid line_end: {}", e))?;
        evidence.push(EvidenceRecord {
            evidence_id: req(&r, "evidence_id")?.to_string(),
            source_layer: req(&r, "source_layer")?.to_string(),
            verification_status: req(&r, "verification_status")?.to_string(),
            origin_group: req(&r, "origin_group")?.to_string(),
            year,
            date_label: req(&r, "date_label")?.to_string(),
            date_type: req(&r, "date_type")?.to_string(),
            source_citation: req(&r, "source_citation")?.to_string(),
            file_path: req(&r, "file_path")?.to_string(),
            line_start,
            line_end,
            place_context: req(&r, "place_context")?.to_string(),
            headcount_note: req(&r, "headcount_note")?.to_string(),
            analytical_summary: req(&r, "analytical_summary")?.to_string(),
            verbatim_quote: req(&r, "verbatim_quote")?.to_string(),
        });
    }

    let mut ship_manifests = Vec::new();
    for r in parse_csv(&manifests_raw)? {
        let year = req(&r, "year")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid manifest year: {}", e))?;
        let cargo_guilders_approx = req(&r, "cargo_guilders_approx")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid cargo_guilders_approx: {}", e))?;
        let enslaved_in_cargo_count = req(&r, "enslaved_in_cargo_count")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid enslaved_in_cargo_count: {}", e))?;
        let line_start = req(&r, "line_start")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid manifest line_start: {}", e))?;
        let line_end = req(&r, "line_end")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid manifest line_end: {}", e))?;
        ship_manifests.push(ShipManifest {
            manifest_id: req(&r, "manifest_id")?.to_string(),
            source_layer: req(&r, "source_layer")?.to_string(),
            verification_status: req(&r, "verification_status")?.to_string(),
            manifest_category: req(&r, "manifest_category")?.to_string(),
            origin_group: req(&r, "origin_group")?.to_string(),
            year,
            date_label: req(&r, "date_label")?.to_string(),
            ship_type: req(&r, "ship_type")?.to_string(),
            ship_name: req(&r, "ship_name")?.to_string(),
            route_from: req(&r, "route_from")?.to_string(),
            route_to: req(&r, "route_to")?.to_string(),
            cargo_value_raw: req(&r, "cargo_value_raw")?.to_string(),
            cargo_guilders_approx,
            cargo_items_summary: req(&r, "cargo_items_summary")?.to_string(),
            enslaved_in_cargo_count,
            enslaved_in_cargo_note: req(&r, "enslaved_in_cargo_note")?.to_string(),
            source_citation: req(&r, "source_citation")?.to_string(),
            file_path: req(&r, "file_path")?.to_string(),
            line_start,
            line_end,
            verbatim_quote: req(&r, "verbatim_quote")?.to_string(),
        });
    }

    let mut claims = Vec::new();
    for r in parse_csv(&claims_raw)? {
        let refs = req(&r, "supporting_evidence_ids")?
            .split(';')
            .map(|x| x.trim().to_string())
            .filter(|x| !x.is_empty())
            .collect();
        claims.push(HagerdalClaim {
            claim_id: req(&r, "claim_id")?.to_string(),
            hagerdal_theme: req(&r, "hagerdal_theme")?.to_string(),
            hagerdal_claim: req(&r, "hagerdal_claim")?.to_string(),
            hagerdal_locator: req(&r, "hagerdal_locator")?.to_string(),
            verdict: req(&r, "verdict")?.to_string(),
            corpus_test_summary: req(&r, "corpus_test_summary")?.to_string(),
            supporting_evidence_ids: refs,
        });
    }

    let mut human_groups_1682 = Vec::new();
    for r in parse_csv(&groups_raw)? {
        let count = req(&r, "count")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid count in 06_human_groups: {}", e))?;
        human_groups_1682.push(SalidoHumanGroup {
            group_id: req(&r, "group_id")?.to_string(),
            source_category: req(&r, "source_category_original")?.to_string(),
            count,
            status_category: req(&r, "status_category")?.to_string(),
            growth_category: req(&r, "growth_category_original")?.to_string(),
            sex_category: req(&r, "sex_category_original")?.to_string(),
            location_id: req(&r, "location_id")?.to_string(),
            evidence_status: req(&r, "evidence_status")?.to_string(),
        });
    }

    let mut locations_1682 = Vec::new();
    for r in parse_csv(&locs_raw)? {
        let loc_id = r.get("location_id").cloned().unwrap_or_default();
        let label = r
            .get("name_source")
            .filter(|s| !s.is_empty())
            .or_else(|| r.get("name_normalized"))
            .cloned()
            .unwrap_or_else(|| loc_id.clone());
        let ltype = r.get("location_type").cloned().unwrap_or_default();
        locations_1682.push(SalidoLocation {
            location_id: loc_id,
            label,
            location_type: ltype,
        });
    }

    let mut settlement_cases = Vec::new();
    for r in parse_csv(&settlement_raw)? {
        let layer_num = req(&r, "layer_num")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid settlement layer_num: {}", e))?;
        let year = req(&r, "year")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid settlement year: {}", e))?;
        let line_start = req(&r, "line_start")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid settlement line_start: {}", e))?;
        let line_end = req(&r, "line_end")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid settlement line_end: {}", e))?;
        settlement_cases.push(SettlementCase {
            case_id: req(&r, "case_id")?.to_string(),
            layer_num,
            layer_code: req(&r, "layer_code")?.to_string(),
            epistemic_status: req(&r, "epistemic_status")?.to_string(),
            settlement_pathway: req(&r, "settlement_pathway")?.to_string(),
            source_layer: req(&r, "source_layer")?.to_string(),
            verification_status: req(&r, "verification_status")?.to_string(),
            year,
            date_label: req(&r, "date_label")?.to_string(),
            place_context: req(&r, "place_context")?.to_string(),
            actors_summary: req(&r, "actors_summary")?.to_string(),
            analytical_summary: req(&r, "analytical_summary")?.to_string(),
            source_citation: req(&r, "source_citation")?.to_string(),
            file_path: req(&r, "file_path")?.to_string(),
            line_start,
            line_end,
            verbatim_quote: req(&r, "verbatim_quote")?.to_string(),
        });
    }

    let mut raad_verdicts = Vec::new();
    for r in parse_csv(&raad_raw)? {
        let year = req(&r, "year")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid raad year: {}", e))?;
        let line_start = req(&r, "line_start")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid raad line_start: {}", e))?;
        let line_end = req(&r, "line_end")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid raad line_end: {}", e))?;
        raad_verdicts.push(RaadJustitieVerdict {
            verdict_id: req(&r, "verdict_id")?.to_string(),
            punishment_category: req(&r, "punishment_category")?.to_string(),
            court_forum: req(&r, "court_forum")?.to_string(),
            defendant_group: req(&r, "defendant_group")?.to_string(),
            year,
            date_label: req(&r, "date_label")?.to_string(),
            place_context: req(&r, "place_context")?.to_string(),
            accused_and_actors: req(&r, "accused_and_actors")?.to_string(),
            offense_summary: req(&r, "offense_summary")?.to_string(),
            sentence_summary: req(&r, "sentence_summary")?.to_string(),
            causal_cross_test_note: req(&r, "causal_cross_test_note")?.to_string(),
            source_layer: req(&r, "source_layer")?.to_string(),
            verification_status: req(&r, "verification_status")?.to_string(),
            source_citation: req(&r, "source_citation")?.to_string(),
            file_path: req(&r, "file_path")?.to_string(),
            line_start,
            line_end,
            verbatim_quote: req(&r, "verbatim_quote")?.to_string(),
        });
    }

    let mut htr_packets = Vec::new();
    for r in parse_csv(&packets_raw)? {
        let line_start = req(&r, "line_start")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid packet line_start: {}", e))?;
        let line_end = req(&r, "line_end")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid packet line_end: {}", e))?;
        htr_packets.push(HtrPacketRecord {
            packet_id: req(&r, "packet_id")?.to_string(),
            phase: req(&r, "phase")?.to_string(),
            date_label: req(&r, "date_label")?.to_string(),
            bab4_subchapter: req(&r, "bab4_subchapter")?.to_string(),
            ce_dimension: req(&r, "ce_dimension")?.to_string(),
            inventory: req(&r, "inventory")?.to_string(),
            scan: req(&r, "scan")?.to_string(),
            extract_file: req(&r, "extract_file")?.to_string(),
            line_start,
            line_end,
            source_layer: req(&r, "source_layer")?.to_string(),
            reading_status: req(&r, "reading_status")?.to_string(),
            verbatim_quote: req(&r, "verbatim_quote")?.to_string(),
            translation_id: req(&r, "translation_id")?.to_string(),
            printed_cross_refs: req(&r, "printed_cross_refs")?.to_string(),
            critical_accounting_note: req(&r, "critical_accounting_note")?.to_string(),
            numeric_or_reading_flag: req(&r, "numeric_or_reading_flag")?.to_string(),
        });
    }

    let mut inventory_matrix = Vec::new();
    for r in parse_csv(&matrix_raw)? {
        inventory_matrix.push(InventoryMatrixRecord {
            inventory: req(&r, "inventory")?.to_string(),
            archive_series: req(&r, "archive_series")?.to_string(),
            priority_bab4: req(&r, "priority_bab4")?.to_string(),
            local_status: req(&r, "local_status")?.to_string(),
            year_range: req(&r, "year_range")?.to_string(),
            phase: req(&r, "phase")?.to_string(),
            total_scans: req(&r, "total_scans")?
                .parse::<i64>()
                .map_err(|e| format!("Invalid total_scans: {}", e))?,
            gt_pagexml_scans: req(&r, "gt_pagexml_scans")?
                .parse::<i64>()
                .map_err(|e| format!("Invalid gt_pagexml_scans: {}", e))?,
            salido_scans: req(&r, "salido_scans")?
                .parse::<i64>()
                .map_err(|e| format!("Invalid salido_scans: {}", e))?,
            mine_enclave_scans: req(&r, "mine_enclave_scans")?
                .parse::<i64>()
                .map_err(|e| format!("Invalid mine_enclave_scans: {}", e))?,
            salido_mine_cooccur: req(&r, "salido_mine_cooccur")?
                .parse::<i64>()
                .map_err(|e| format!("Invalid salido_mine_cooccur: {}", e))?,
            salido_slave_scans: req(&r, "salido_slave_scans")?
                .parse::<i64>()
                .map_err(|e| format!("Invalid salido_slave_scans: {}", e))?,
            activity_status: req(&r, "activity_status")?.to_string(),
            sample_key_scans: req(&r, "sample_key_scans")?.to_string(),
            local_bridge_or_notes: req(&r, "local_bridge_or_notes")?.to_string(),
        });
    }

    let mut mine_economics = Vec::new();
    for r in parse_csv(&econ_raw)? {
        mine_economics.push(MineEconomicsRecord {
            year_fiscal: req(&r, "year_fiscal")?.to_string(),
            scope: req(&r, "scope")?.to_string(),
            period: req(&r, "period")?.to_string(),
            metric_type: req(&r, "metric_type")?.to_string(),
            revenue_raw: req(&r, "revenue_raw")?.to_string(),
            cost_raw: req(&r, "cost_raw")?.to_string(),
            net_raw: req(&r, "net_raw")?.to_string(),
            ore_qty_raw: req(&r, "ore_qty_raw")?.to_string(),
            source_document: req(&r, "source_document")?.to_string(),
            source_ref: req(&r, "source_ref")?.to_string(),
            confidence_note: req(&r, "confidence_note")?.to_string(),
        });
    }

    let mut voc_misconduct = Vec::new();
    for r in parse_csv(&misconduct_raw)? {
        let year = req(&r, "year")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid misconduct year: {}", e))?;
        let line_start = req(&r, "line_start")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid misconduct line_start: {}", e))?;
        let line_end = req(&r, "line_end")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid misconduct line_end: {}", e))?;
        voc_misconduct.push(VocMisconductCase {
            misconduct_id: req(&r, "misconduct_id")?.to_string(),
            category: req(&r, "category")?.to_string(),
            year,
            date_label: req(&r, "date_label")?.to_string(),
            place_context: req(&r, "place_context")?.to_string(),
            officials_and_actors: req(&r, "officials_and_actors")?.to_string(),
            modus_operandi: req(&r, "modus_operandi")?.to_string(),
            batavia_or_audit_response: req(&r, "batavia_or_audit_response")?.to_string(),
            source_layer: req(&r, "source_layer")?.to_string(),
            verification_status: req(&r, "verification_status")?.to_string(),
            source_citation: req(&r, "source_citation")?.to_string(),
            file_path: req(&r, "file_path")?.to_string(),
            line_start,
            line_end,
            verbatim_quote: req(&r, "verbatim_quote")?.to_string(),
        });
    }

    let mut payroll_ledgers = Vec::new();
    for r in parse_csv(&payroll_raw)? {
        let year = req(&r, "year")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid payroll year: {}", e))?;
        let line_start = req(&r, "line_start")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid payroll line_start: {}", e))?;
        let line_end = req(&r, "line_end")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid payroll line_end: {}", e))?;
        payroll_ledgers.push(PayrollLedgerRow {
            ledger_id: req(&r, "ledger_id")?.to_string(),
            period_group: req(&r, "period_group")?.to_string(),
            year,
            date_label: req(&r, "date_label")?.to_string(),
            site_scope: req(&r, "site_scope")?.to_string(),
            account_layer: req(&r, "account_layer")?.to_string(),
            source_layer: req(&r, "source_layer")?.to_string(),
            verification_status: req(&r, "verification_status")?.to_string(),
            source_citation: req(&r, "source_citation")?.to_string(),
            file_path: req(&r, "file_path")?.to_string(),
            line_start,
            line_end,
            ranks_or_actors: req(&r, "ranks_or_actors")?.to_string(),
            currency_unit: req(&r, "currency_unit")?.to_string(),
            recorded_amount_raw: req(&r, "recorded_amount_raw")?.to_string(),
            accounting_mechanism: req(&r, "accounting_mechanism")?.to_string(),
            critical_accounting_note: req(&r, "critical_accounting_note")?.to_string(),
            verbatim_quote: req(&r, "verbatim_quote")?.to_string(),
        });
    }

    let mut visum_afschrijving = Vec::new();
    for r in parse_csv(&visum_raw)? {
        let subject_count = req(&r, "subject_count")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid visum subject_count: {}", e))?;
        let line_start = req(&r, "line_start")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid visum line_start: {}", e))?;
        let line_end = req(&r, "line_end")?
            .parse::<usize>()
            .map_err(|e| format!("Invalid visum line_end: {}", e))?;
        visum_afschrijving.push(VisumAfschrijvingRecord {
            visum_id: req(&r, "visum_id")?.to_string(),
            act_date: req(&r, "act_date")?.to_string(),
            death_date_recorded: req(&r, "death_date_recorded")?.to_string(),
            subjects_named: req(&r, "subjects_named")?.to_string(),
            subject_count,
            origin_recorded: req(&r, "origin_recorded")?.to_string(),
            surgeon_name: req(&r, "surgeon_name")?.to_string(),
            secretary_name: req(&r, "secretary_name")?.to_string(),
            commander_requester: req(&r, "commander_requester")?.to_string(),
            recorded_cause: req(&r, "recorded_cause")?.to_string(),
            accounting_function: req(&r, "accounting_function")?.to_string(),
            source_layer: req(&r, "source_layer")?.to_string(),
            file_path: req(&r, "file_path")?.to_string(),
            line_start,
            line_end,
            verbatim_excerpt: req(&r, "verbatim_excerpt")?.to_string(),
        });
    }

    let mut local_elite_debts = Vec::new();
    for r in parse_csv(&debts_raw)? {
        let year = req(&r, "year")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid debt year: {}", e))?;
        local_elite_debts.push(EliteDebtContractRecord {
            debt_id: req(&r, "debt_id")?.to_string(),
            year,
            date_label: req(&r, "date_label")?.to_string(),
            local_counterparty: req(&r, "local_counterparty")?.to_string(),
            site_scope: req(&r, "site_scope")?.to_string(),
            contract_type: req(&r, "contract_type")?.to_string(),
            amount_raw: req(&r, "amount_raw")?.to_string(),
            accounting_mechanism: req(&r, "accounting_mechanism")?.to_string(),
            political_effect_note: req(&r, "political_effect_note")?.to_string(),
            source_layer: req(&r, "source_layer")?.to_string(),
            verification_status: req(&r, "verification_status")?.to_string(),
            source_citation: req(&r, "source_citation")?.to_string(),
        });
    }

    let mut assets_consumptie = Vec::new();
    for r in parse_csv(&assets_raw)? {
        let year = req(&r, "year")?
            .parse::<i64>()
            .map_err(|e| format!("Invalid asset year: {}", e))?;
        assets_consumptie.push(AssetConsumptieRecord {
            asset_id: req(&r, "asset_id")?.to_string(),
            year,
            date_label: req(&r, "date_label")?.to_string(),
            category: req(&r, "category")?.to_string(),
            item_name: req(&r, "item_name")?.to_string(),
            site_scope: req(&r, "site_scope")?.to_string(),
            quantity_or_value_raw: req(&r, "quantity_or_value_raw")?.to_string(),
            accounting_treatment: req(&r, "accounting_treatment")?.to_string(),
            source_layer: req(&r, "source_layer")?.to_string(),
            verification_status: req(&r, "verification_status")?.to_string(),
            source_citation: req(&r, "source_citation")?.to_string(),
        });
    }

    Ok(EnclosureDataset {
        evidence,
        ship_manifests,
        claims,
        human_groups_1682,
        locations_1682,
        settlement_cases,
        raad_verdicts,
        htr_packets,
        inventory_matrix,
        mine_economics,
        voc_misconduct,
        payroll_ledgers,
        visum_afschrijving,
        local_elite_debts,
        assets_consumptie,
        assay_currency_standards,
    })
}

/// Split text using Python `str.splitlines()` boundaries (including `\f`, `\r`, Unicode LS/PS).
fn python_splitlines(s: &str) -> Vec<String> {
    if s.is_empty() {
        return Vec::new();
    }
    let mut lines = Vec::new();
    let mut start = 0;
    let mut chars = s.char_indices().peekable();
    while let Some((idx, ch)) = chars.next() {
        let is_break = matches!(
            ch,
            '\n'
                | '\r'
                | '\x0b'
                | '\x0c'
                | '\x1c'
                | '\x1d'
                | '\x1e'
                | '\u{0085}'
                | '\u{2028}'
                | '\u{2029}'
        );
        if is_break {
            lines.push(s[start..idx].to_string());
            if ch == '\r' {
                if let Some(&(_, '\n')) = chars.peek() {
                    let _ = chars.next();
                    start = idx + 2;
                    continue;
                }
            }
            start = idx + ch.len_utf8();
        }
    }
    if start < s.len() {
        lines.push(s[start..].to_string());
    }
    lines
}

fn find_banned_overclaim(text: &str) -> Option<&'static str> {
    let lower = text.to_lowercase();
    if lower.contains("orang yang sama") {
        return Some("orang yang sama");
    }
    let bytes = lower.as_bytes();
    for &term in BANNED_OVERCLAIM_TERMS {
        let tbytes = term.as_bytes();
        let mut idx = 0;
        while let Some(rel) = lower[idx..].find(term) {
            let start = idx + rel;
            let end = start + tbytes.len();
            let left_ok = start == 0 || !bytes[start - 1].is_ascii_alphanumeric();
            let right_ok = end == bytes.len() || !bytes[end].is_ascii_alphanumeric();
            if left_ok && right_ok {
                return Some(term);
            }
            idx = start + 1;
        }
    }
    None
}

#[allow(clippy::too_many_arguments)]
fn validate_source_and_quote(
    row_id: &str,
    source_layer: &str,
    allowed_source_layers: &[&str],
    verification_status: &str,
    analytical_text: &str,
    file_path: &str,
    line_start: usize,
    line_end: usize,
    verbatim_quote: &str,
    root: &Path,
    file_cache: &mut BTreeMap<PathBuf, Vec<String>>,
    errs: &mut Vec<String>,
) {
    if !allowed_source_layers.contains(&source_layer) {
        errs.push(format!("{}: invalid source_layer {}", row_id, source_layer));
    }

    match source_layer {
        "HTR_UNCHECKED" => {
            if verification_status != "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI" {
                errs.push(format!(
                    "{}: HTR row must have status HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI",
                    row_id
                ));
            }
        }
        "HTR_VERIFIED" => {
            if verification_status != "DIVERIFIKASI_PENELITI" {
                errs.push(format!(
                    "{}: verified HTR row must have status DIVERIFIKASI_PENELITI",
                    row_id
                ));
            }
        }
        "GT_PAGEXML_NA" => {
            if verification_status != "GT_PAGEXML_NA" {
                errs.push(format!(
                    "{}: GT PageXML row must have status GT_PAGEXML_NA",
                    row_id
                ));
            }
        }
        "VOC_7964_DOCX" => {
            if verification_status != "DOCX_TIDAK_DIPERIKSA" {
                errs.push(format!(
                    "{}: VOC 7964 row must have status DOCX_TIDAK_DIPERIKSA",
                    row_id
                ));
            }
        }
        "TRANSKRIPSI_PENELITI_DOCX" => {
            if verification_status != "TRANSKRIPSI_MANUAL_PENELITI" {
                errs.push(format!(
                    "{}: manual DOCX transcript row must have status TRANSKRIPSI_MANUAL_PENELITI",
                    row_id
                ));
            }
        }
        _ => {
            if verification_status != "KORPUS_CETAK" {
                errs.push(format!("{}: printed row must have status KORPUS_CETAK", row_id));
            }
            if analytical_text.contains("HTR_UNCHECKED") || verbatim_quote.contains("HTR_UNCHECKED")
            {
                errs.push(format!("{}: printed row must not contain HTR_UNCHECKED", row_id));
            }
        }
    }

    if let Some(term) = find_banned_overclaim(analytical_text) {
        errs.push(format!("{}: banned overclaim term '{}'", row_id, term));
    }

    let fp = root.join(file_path);
    if !file_cache.contains_key(&fp) {
        match fs::read_to_string(&fp) {
            Ok(txt) => {
                file_cache.insert(fp.clone(), python_splitlines(&txt));
            }
            Err(e) => {
                errs.push(format!("{}: cannot read {}: {}", row_id, fp.display(), e));
                return;
            }
        }
    }
    let lines = &file_cache[&fp];
    if line_start == 0 || line_start > line_end || line_end > lines.len() {
        errs.push(format!(
            "{}: invalid line span {}-{} (total lines {})",
            row_id,
            line_start,
            line_end,
            lines.len()
        ));
        return;
    }
    let mut raw_seg = String::new();
    for ln in &lines[line_start - 1..line_end] {
        if source_layer == "HTR_UNCHECKED"
            || source_layer == "HTR_VERIFIED"
            || source_layer == "GT_PAGEXML_NA"
        {
            raw_seg.push_str(strip_htr_prefix(ln));
        } else {
            raw_seg.push_str(ln);
        }
    }
    let seg_norm = normalize_for_quote_match(&raw_seg);
    for frag in verbatim_quote.split(" ... ") {
        let fn_norm = normalize_for_quote_match(frag);
        if !seg_norm.contains(&fn_norm) {
            errs.push(format!(
                "{}: quote fragment not found at {}:{}-{} -> {}",
                row_id, file_path, line_start, line_end, frag
            ));
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn validate_epistemic_and_quote(
    row_id: &str,
    source_layer: &str,
    verification_status: &str,
    origin_group: &str,
    analytical_text: &str,
    file_path: &str,
    line_start: usize,
    line_end: usize,
    verbatim_quote: &str,
    root: &Path,
    file_cache: &mut BTreeMap<PathBuf, Vec<String>>,
    errs: &mut Vec<String>,
) {
    if !REQUIRED_ORIGINS.contains(&origin_group) {
        errs.push(format!("{}: invalid origin_group {}", row_id, origin_group));
    }
    validate_source_and_quote(
        row_id,
        source_layer,
        ALLOWED_EVIDENCE_SOURCE_LAYERS,
        verification_status,
        analytical_text,
        file_path,
        line_start,
        line_end,
        verbatim_quote,
        root,
        file_cache,
        errs,
    );
}

pub fn validate_dataset(ds: &EnclosureDataset, root: &Path) -> Result<(), Vec<String>> {
    let mut errs = Vec::new();
    let mut ids = BTreeSet::new();
    let mut seen_layers = BTreeSet::new();
    let mut seen_origins = BTreeSet::new();
    let mut file_cache: BTreeMap<PathBuf, Vec<String>> = BTreeMap::new();

    for ev in &ds.evidence {
        if !ids.insert(ev.evidence_id.clone()) {
            errs.push(format!("Duplicate evidence_id: {}", ev.evidence_id));
        }
        if REQUIRED_LAYERS.contains(&ev.source_layer.as_str()) {
            seen_layers.insert(ev.source_layer.clone());
        }
        if REQUIRED_ORIGINS.contains(&ev.origin_group.as_str()) {
            seen_origins.insert(ev.origin_group.clone());
        }
        if !ALLOWED_DATE_TYPES.contains(&ev.date_type.as_str()) {
            errs.push(format!("{}: invalid date_type {}", ev.evidence_id, ev.date_type));
        }
        let analytical = format!("{} {}", ev.headcount_note, ev.analytical_summary);
        validate_epistemic_and_quote(
            &ev.evidence_id,
            &ev.source_layer,
            &ev.verification_status,
            &ev.origin_group,
            &analytical,
            &ev.file_path,
            ev.line_start,
            ev.line_end,
            &ev.verbatim_quote,
            root,
            &mut file_cache,
            &mut errs,
        );
    }

    for &layer in REQUIRED_LAYERS {
        if !seen_layers.contains(layer) {
            errs.push(format!("Missing required source_layer: {}", layer));
        }
    }
    for &orig in REQUIRED_ORIGINS {
        if !seen_origins.contains(orig) {
            errs.push(format!("Missing required origin_group: {}", orig));
        }
    }

    let mut manifest_ids = BTreeSet::new();
    for sm in &ds.ship_manifests {
        if !manifest_ids.insert(sm.manifest_id.clone()) {
            errs.push(format!("Duplicate manifest_id: {}", sm.manifest_id));
        }
        if !ALLOWED_MANIFEST_CATEGORIES.contains(&sm.manifest_category.as_str()) {
            errs.push(format!(
                "{}: invalid manifest_category {}",
                sm.manifest_id, sm.manifest_category
            ));
        }
        if sm.ship_name.trim().is_empty() || sm.cargo_value_raw.trim().is_empty() {
            errs.push(format!("{}: ship_name and cargo_value_raw required", sm.manifest_id));
        }
        let analytical = format!("{} {}", sm.cargo_items_summary, sm.enslaved_in_cargo_note);
        validate_epistemic_and_quote(
            &sm.manifest_id,
            &sm.source_layer,
            &sm.verification_status,
            &sm.origin_group,
            &analytical,
            &sm.file_path,
            sm.line_start,
            sm.line_end,
            &sm.verbatim_quote,
            root,
            &mut file_cache,
            &mut errs,
        );
    }
    if ds.ship_manifests.is_empty() {
        errs.push("No ship_manifests rows loaded".to_string());
    }

    let mut claim_ids = BTreeSet::new();
    for cl in &ds.claims {
        if !claim_ids.insert(cl.claim_id.clone()) {
            errs.push(format!("Duplicate claim_id: {}", cl.claim_id));
        }
        if !ALLOWED_VERDICTS.contains(&cl.verdict.as_str()) {
            errs.push(format!("{}: invalid verdict {}", cl.claim_id, cl.verdict));
        }
        if cl.supporting_evidence_ids.is_empty() {
            errs.push(format!("{}: empty supporting_evidence_ids", cl.claim_id));
        }
        for eid in &cl.supporting_evidence_ids {
            if !ids.contains(eid) {
                errs.push(format!("{}: unknown evidence_id {}", cl.claim_id, eid));
            }
        }
        let ctext = format!("{} {} {}", cl.hagerdal_theme, cl.hagerdal_claim, cl.corpus_test_summary);
        if let Some(term) = find_banned_overclaim(&ctext) {
            errs.push(format!("{}: banned overclaim term '{}'", cl.claim_id, term));
        }
    }

    let mut case_ids = BTreeSet::new();
    let mut seen_settlement_layers = BTreeSet::new();
    for sc in &ds.settlement_cases {
        if !case_ids.insert(sc.case_id.clone()) {
            errs.push(format!("Duplicate settlement case_id: {}", sc.case_id));
        }
        let expected_pair = match sc.layer_num {
            1 => Some(("LAPIS_1_ANTAR_BUDAK", "TERDOKUMENTASI_LANGSUNG")),
            2 => Some(("LAPIS_2_RUMAH_TANGGA_CAMPURAN", "TERDOKUMENTASI_LANGSUNG")),
            3 => Some(("LAPIS_3_AKULTURASI_DOMESTIK", "INDIKASI_TIDAK_LANGSUNG")),
            4 => Some(("LAPIS_4_BATAS_BUKTI_ADAT", "BELUM_ADA_BUKTI_LANGSUNG")),
            _ => None,
        };
        match expected_pair {
            Some((exp_code, exp_epi)) => {
                seen_settlement_layers.insert(sc.layer_num);
                if sc.layer_code != exp_code || sc.epistemic_status != exp_epi {
                    errs.push(format!(
                        "{}: layer_num {} requires ({}, {}), got ({}, {})",
                        sc.case_id, sc.layer_num, exp_code, exp_epi, sc.layer_code, sc.epistemic_status
                    ));
                }
            }
            None => errs.push(format!("{}: invalid settlement layer_num {}", sc.case_id, sc.layer_num)),
        }
        if !ALLOWED_SETTLEMENT_PATHWAYS.contains(&sc.settlement_pathway.as_str()) {
            errs.push(format!("{}: invalid settlement_pathway {}", sc.case_id, sc.settlement_pathway));
        }
        let cabo_check = format!("{} {} {}", sc.file_path, sc.source_citation, sc.analytical_summary);
        if cabo_check.contains("8584_0062") || cabo_check.contains("8584_0149") {
            errs.push(format!("{}: Cabo de goede Hoop scan must be excluded", sc.case_id));
        }
        let analytical = format!("{} {} {}", sc.place_context, sc.actors_summary, sc.analytical_summary);
        validate_source_and_quote(
            &sc.case_id,
            &sc.source_layer,
            ALLOWED_SETTLEMENT_SOURCE_LAYERS,
            &sc.verification_status,
            &analytical,
            &sc.file_path,
            sc.line_start,
            sc.line_end,
            &sc.verbatim_quote,
            root,
            &mut file_cache,
            &mut errs,
        );
    }
    for req_layer in 1..=4 {
        if !seen_settlement_layers.contains(&req_layer) {
            errs.push(format!("Missing required settlement layer_num {}", req_layer));
        }
    }

    let mut verdict_ids = BTreeSet::new();
    let mut seen_punish_cats = BTreeSet::new();
    for rv in &ds.raad_verdicts {
        if !verdict_ids.insert(rv.verdict_id.clone()) {
            errs.push(format!("Duplicate verdict_id: {}", rv.verdict_id));
        }
        if !ALLOWED_PUNISHMENT_CATEGORIES.contains(&rv.punishment_category.as_str()) {
            errs.push(format!(
                "{}: invalid punishment_category {}",
                rv.verdict_id, rv.punishment_category
            ));
        } else {
            seen_punish_cats.insert(rv.punishment_category.clone());
        }
        let region_check = format!(
            "{} {} {} {}",
            rv.file_path, rv.source_citation, rv.place_context, rv.causal_cross_test_note
        );
        if region_check.contains("8584_0062")
            || region_check.contains("8584_0149")
            || region_check.contains("Calicoilan")
            || region_check.contains("Tolintok")
        {
            errs.push(format!(
                "{}: out-of-region source must be excluded",
                rv.verdict_id
            ));
        }
        let analytical = format!(
            "{} {} {} {} {} {}",
            rv.place_context,
            rv.accused_and_actors,
            rv.offense_summary,
            rv.sentence_summary,
            rv.causal_cross_test_note,
            rv.defendant_group
        );
        validate_source_and_quote(
            &rv.verdict_id,
            &rv.source_layer,
            ALLOWED_SETTLEMENT_SOURCE_LAYERS,
            &rv.verification_status,
            &analytical,
            &rv.file_path,
            rv.line_start,
            rv.line_end,
            &rv.verbatim_quote,
            root,
            &mut file_cache,
            &mut errs,
        );
    }
    for &cat in ALLOWED_PUNISHMENT_CATEGORIES {
        if !seen_punish_cats.contains(cat) {
            errs.push(format!("Missing required punishment_category {}", cat));
        }
    }

    if ds.htr_packets.len() < 230 {
        errs.push(format!(
            "Expected at least 230 htr_packets rows, found {}",
            ds.htr_packets.len()
        ));
    }
    let mut packet_ids = BTreeSet::new();
    for p in &ds.htr_packets {
        if !packet_ids.insert(p.packet_id.clone()) {
            errs.push(format!("Duplicate packet_id: {}", p.packet_id));
        }
        if !ALLOWED_HTR_READING_STATUSES.contains(&p.reading_status.as_str()) {
            errs.push(format!(
                "{}: invalid reading_status {}",
                p.packet_id, p.reading_status
            ));
        }
        if p.line_start == 0 || p.line_start > p.line_end {
            errs.push(format!(
                "{}: invalid packet line span {}-{}",
                p.packet_id, p.line_start, p.line_end
            ));
        }
        if p.verbatim_quote.trim().is_empty() {
            errs.push(format!("{}: verbatim_quote cannot be empty", p.packet_id));
        }
        let fp = root.join(&p.extract_file);
        if !fp.is_file() {
            errs.push(format!(
                "{}: missing extract_file {}",
                p.packet_id,
                fp.display()
            ));
        }
        let analytical = format!("{} {}", p.translation_id, p.critical_accounting_note);
        if let Some(term) = find_banned_overclaim(&analytical) {
            errs.push(format!("{}: banned overclaim term '{}'", p.packet_id, term));
        }
    }

    if ds.inventory_matrix.len() < 240 {
        errs.push(format!(
            "Expected at least 240 inventory_matrix rows, found {}",
            ds.inventory_matrix.len()
        ));
    }
    let mut inv_ids = BTreeSet::new();
    let mut inv_status_map: BTreeMap<String, String> = BTreeMap::new();
    for inv in &ds.inventory_matrix {
        if !inv_ids.insert(inv.inventory.clone()) {
            errs.push(format!("Duplicate inventory in matrix: {}", inv.inventory));
        }
        if inv.local_status != "TERSEDIA_LOKAL" && inv.local_status != "TIDAK_TERSEDIA_LOKAL" {
            errs.push(format!(
                "inv {}: invalid local_status {}",
                inv.inventory, inv.local_status
            ));
        }
        inv_status_map.insert(inv.inventory.clone(), inv.local_status.clone());
    }
    for &out_inv in OUTSIDE_BATCH_INVENTORIES {
        match inv_status_map.get(out_inv) {
            Some(st) if st == "TIDAK_TERSEDIA_LOKAL" => {}
            Some(other) => errs.push(format!(
                "Outside-batch inventory {} must be TIDAK_TERSEDIA_LOKAL, got {}",
                out_inv, other
            )),
            None => errs.push(format!(
                "Missing expected outside-batch inventory {} in matrix",
                out_inv
            )),
        }
    }

    if ds.mine_economics.len() < 20 {
        errs.push(format!(
            "Expected at least 20 mine_economics rows, found {}",
            ds.mine_economics.len()
        ));
    }
    for (idx, me) in ds.mine_economics.iter().enumerate() {
        if me.year_fiscal.trim().is_empty() || me.source_document.trim().is_empty() {
            errs.push(format!(
                "mine_economics row {}: year_fiscal and source_document required",
                idx + 1
            ));
        }
        if let Some(term) = find_banned_overclaim(&me.confidence_note) {
            errs.push(format!(
                "mine_economics row {}: banned overclaim term '{}'",
                idx + 1,
                term
            ));
        }
    }

    if ds.voc_misconduct.len() < 23 {
        errs.push(format!(
            "Expected at least 23 voc_misconduct rows, found {}",
            ds.voc_misconduct.len()
        ));
    }
    let mut mc_ids = BTreeSet::new();
    let mut seen_mc_cats = BTreeSet::new();
    for mc in &ds.voc_misconduct {
        if !mc_ids.insert(mc.misconduct_id.clone()) {
            errs.push(format!("Duplicate misconduct_id: {}", mc.misconduct_id));
        }
        if !ALLOWED_MISCONDUCT_CATEGORIES.contains(&mc.category.as_str()) {
            errs.push(format!(
                "{}: invalid misconduct category {}",
                mc.misconduct_id, mc.category
            ));
        } else {
            seen_mc_cats.insert(mc.category.clone());
        }
        let analytical = format!(
            "{} {} {} {} {}",
            mc.date_label,
            mc.place_context,
            mc.officials_and_actors,
            mc.modus_operandi,
            mc.batavia_or_audit_response
        );
        validate_source_and_quote(
            &mc.misconduct_id,
            &mc.source_layer,
            ALLOWED_MISCONDUCT_SOURCE_LAYERS,
            &mc.verification_status,
            &analytical,
            &mc.file_path,
            mc.line_start,
            mc.line_end,
            &mc.verbatim_quote,
            root,
            &mut file_cache,
            &mut errs,
        );
    }
    for &cat in ALLOWED_MISCONDUCT_CATEGORIES {
        if !seen_mc_cats.contains(cat) {
            errs.push(format!("Missing required misconduct category {}", cat));
        }
    }

    if ds.payroll_ledgers.len() < 23 {
        errs.push(format!(
            "Expected at least 23 payroll_ledgers rows, found {}",
            ds.payroll_ledgers.len()
        ));
    }
    let mut pay_ids = BTreeSet::new();
    let mut seen_pay_periods = BTreeSet::new();
    let mut seen_pay_layers = BTreeSet::new();
    for pl in &ds.payroll_ledgers {
        if !pay_ids.insert(pl.ledger_id.clone()) {
            errs.push(format!("Duplicate ledger_id: {}", pl.ledger_id));
        }
        if !ALLOWED_PAYROLL_PERIOD_GROUPS.contains(&pl.period_group.as_str()) {
            errs.push(format!(
                "{}: invalid payroll period_group {}",
                pl.ledger_id, pl.period_group
            ));
        } else {
            seen_pay_periods.insert(pl.period_group.clone());
        }
        if !ALLOWED_PAYROLL_ACCOUNT_LAYERS.contains(&pl.account_layer.as_str()) {
            errs.push(format!(
                "{}: invalid payroll account_layer {}",
                pl.ledger_id, pl.account_layer
            ));
        } else {
            seen_pay_layers.insert(pl.account_layer.clone());
        }
        let analytical = format!(
            "{} {} {} {} {} {}",
            pl.date_label,
            pl.site_scope,
            pl.ranks_or_actors,
            pl.recorded_amount_raw,
            pl.accounting_mechanism,
            pl.critical_accounting_note
        );
        validate_source_and_quote(
            &pl.ledger_id,
            &pl.source_layer,
            ALLOWED_PAYROLL_SOURCE_LAYERS,
            &pl.verification_status,
            &analytical,
            &pl.file_path,
            pl.line_start,
            pl.line_end,
            &pl.verbatim_quote,
            root,
            &mut file_cache,
            &mut errs,
        );
    }
    for &pg in ALLOWED_PAYROLL_PERIOD_GROUPS {
        if !seen_pay_periods.contains(pg) {
            errs.push(format!("Missing required payroll period_group {}", pg));
        }
    }
    for &al in ALLOWED_PAYROLL_ACCOUNT_LAYERS {
        if !seen_pay_layers.contains(al) {
            errs.push(format!("Missing required payroll account_layer {}", al));
        }
    }

    if ds.visum_afschrijving.len() != 20 {
        errs.push(format!(
            "Expected exactly 20 visum_afschrijving rows, found {}",
            ds.visum_afschrijving.len()
        ));
    }
    let mut vis_ids = BTreeSet::new();
    for v in &ds.visum_afschrijving {
        if !vis_ids.insert(v.visum_id.clone()) {
            errs.push(format!("Duplicate visum_id: {}", v.visum_id));
        }
        let analytical = format!(
            "{} {} {} {} {} {}",
            v.act_date, v.subjects_named, v.origin_recorded, v.surgeon_name, v.recorded_cause, v.accounting_function
        );
        validate_source_and_quote(
            &v.visum_id,
            &v.source_layer,
            ALLOWED_PAYROLL_SOURCE_LAYERS,
            "TRANSKRIPSI_MANUAL_PENELITI",
            &analytical,
            &v.file_path,
            v.line_start,
            v.line_end,
            &v.verbatim_excerpt,
            root,
            &mut file_cache,
            &mut errs,
        );
    }

    if ds.local_elite_debts.len() < 8 {
        errs.push(format!(
            "Expected at least 8 local_elite_debts rows, found {}",
            ds.local_elite_debts.len()
        ));
    }
    let mut debt_ids = BTreeSet::new();
    for d in &ds.local_elite_debts {
        if !debt_ids.insert(d.debt_id.clone()) {
            errs.push(format!("Duplicate debt_id: {}", d.debt_id));
        }
        if !ALLOWED_PAYROLL_SOURCE_LAYERS.contains(&d.source_layer.as_str()) {
            errs.push(format!("{}: invalid source_layer {}", d.debt_id, d.source_layer));
        }
        let analytical = format!(
            "{} {} {} {} {}",
            d.local_counterparty, d.contract_type, d.amount_raw, d.accounting_mechanism, d.political_effect_note
        );
        if let Some(term) = find_banned_overclaim(&analytical) {
            errs.push(format!("{}: banned overclaim term '{}'", d.debt_id, term));
        }
    }

    if ds.assets_consumptie.len() < 10 {
        errs.push(format!(
            "Expected at least 10 assets_consumptie rows, found {}",
            ds.assets_consumptie.len()
        ));
    }
    let mut ast_ids = BTreeSet::new();
    for a in &ds.assets_consumptie {
        if !ast_ids.insert(a.asset_id.clone()) {
            errs.push(format!("Duplicate asset_id: {}", a.asset_id));
        }
        if !ALLOWED_PAYROLL_SOURCE_LAYERS.contains(&a.source_layer.as_str()) {
            errs.push(format!("{}: invalid source_layer {}", a.asset_id, a.source_layer));
        }
        let analytical = format!(
            "{} {} {} {} {}",
            a.category, a.item_name, a.quantity_or_value_raw, a.accounting_treatment, a.source_citation
        );
        if let Some(term) = find_banned_overclaim(&analytical) {
            errs.push(format!("{}: banned overclaim term '{}'", a.asset_id, term));
        }
    }

    if let Json::Obj(map) = &ds.assay_currency_standards {
        if !map.contains_key("monetary_conversions") || !map.contains_key("assay_weights_standards") {
            errs.push("assay_currency_standards missing monetary_conversions or assay_weights_standards".to_string());
        }
    } else {
        errs.push("assay_currency_standards must be a JSON object".to_string());
    }
    if let Some(term) = find_banned_overclaim(&ds.assay_currency_standards.to_compact_string()) {
        errs.push(format!("assay_currency_standards: banned overclaim term '{}'", term));
    }

    if errs.is_empty() {
        Ok(())
    } else {
        Err(errs)
    }
}

pub fn build_export_json(ds: &EnclosureDataset) -> Json {
    let mut layer_counts: BTreeMap<String, i64> = BTreeMap::new();
    let mut origin_counts: BTreeMap<String, i64> = BTreeMap::new();
    for ev in &ds.evidence {
        *layer_counts.entry(ev.source_layer.clone()).or_insert(0) += 1;
        *origin_counts.entry(ev.origin_group.clone()).or_insert(0) += 1;
    }

    let mut verdict_counts: BTreeMap<String, i64> = BTreeMap::new();
    for cl in &ds.claims {
        *verdict_counts.entry(cl.verdict.clone()).or_insert(0) += 1;
    }

    let mut manifest_cat_counts: BTreeMap<String, i64> = BTreeMap::new();
    for sm in &ds.ship_manifests {
        *manifest_cat_counts
            .entry(sm.manifest_category.clone())
            .or_insert(0) += 1;
    }

    // Separate VOC 7964 (1682) headcounts: base (non-MADA) vs. Feb 1682 Madagascar arrival
    let mada_subcohorts: Vec<Json> = ds
        .human_groups_1682
        .iter()
        .filter(|g| g.group_id.starts_with("G-MADA-") && g.group_id != "G-MADA-64")
        .map(|g| {
            Json::obj(vec![
                ("group_id", Json::s(&g.group_id)),
                ("label", Json::s(&g.source_category)),
                ("count", Json::Int(g.count)),
                ("growth_category", Json::s(&g.growth_category)),
                ("sex_category", Json::s(&g.sex_category)),
            ])
        })
        .collect();

    let mada_64_total = ds
        .human_groups_1682
        .iter()
        .find(|g| g.group_id == "G-MADA-64")
        .map(|g| g.count)
        .unwrap_or(0);

    // Base groups Jan 1682 excluding the MADA arrival rows and non-double-counted grasjongens check:
    // Sum explicit base enslaved + condemned groups at Beneden-Pagger & Sillida (excluding G-MADA-*)
    let base_groups: Vec<Json> = ds
        .human_groups_1682
        .iter()
        .filter(|g| !g.group_id.starts_with("G-MADA-"))
        .map(|g| {
            Json::obj(vec![
                ("group_id", Json::s(&g.group_id)),
                ("label", Json::s(&g.source_category)),
                ("count", Json::Int(g.count)),
                ("status_category", Json::s(&g.status_category)),
                ("location_id", Json::s(&g.location_id)),
                ("evidence_status", Json::s(&g.evidence_status)),
            ])
        })
        .collect();

    let base_sum_1682: i64 = ds
        .human_groups_1682
        .iter()
        .filter(|g| !g.group_id.starts_with("G-MADA-"))
        .map(|g| g.count)
        .sum();

    let mut ev_sorted = ds.evidence.clone();
    ev_sorted.sort_by(|a, b| a.year.cmp(&b.year).then_with(|| a.evidence_id.cmp(&b.evidence_id)));

    let evidence_json: Vec<Json> = ev_sorted
        .iter()
        .map(|ev| {
            Json::obj(vec![
                ("evidence_id", Json::s(&ev.evidence_id)),
                ("source_layer", Json::s(&ev.source_layer)),
                ("verification_status", Json::s(&ev.verification_status)),
                ("origin_group", Json::s(&ev.origin_group)),
                ("year", Json::Int(ev.year)),
                ("date_label", Json::s(&ev.date_label)),
                ("date_type", Json::s(&ev.date_type)),
                ("source_citation", Json::s(&ev.source_citation)),
                ("file_path", Json::s(&ev.file_path)),
                ("line_start", Json::Int(ev.line_start as i64)),
                ("line_end", Json::Int(ev.line_end as i64)),
                ("place_context", Json::s(&ev.place_context)),
                ("headcount_note", Json::s(&ev.headcount_note)),
                ("analytical_summary", Json::s(&ev.analytical_summary)),
                ("verbatim_quote", Json::s(&ev.verbatim_quote)),
            ])
        })
        .collect();

    let claims_json: Vec<Json> = ds
        .claims
        .iter()
        .map(|cl| {
            Json::obj(vec![
                ("claim_id", Json::s(&cl.claim_id)),
                ("hagerdal_theme", Json::s(&cl.hagerdal_theme)),
                ("hagerdal_claim", Json::s(&cl.hagerdal_claim)),
                ("hagerdal_locator", Json::s(&cl.hagerdal_locator)),
                ("verdict", Json::s(&cl.verdict)),
                ("corpus_test_summary", Json::s(&cl.corpus_test_summary)),
                (
                    "supporting_evidence_ids",
                    Json::Arr(cl.supporting_evidence_ids.iter().map(|s| Json::s(s)).collect()),
                ),
            ])
        })
        .collect();

    let locs_json: Vec<Json> = ds
        .locations_1682
        .iter()
        .map(|l| {
            Json::obj(vec![
                ("location_id", Json::s(&l.location_id)),
                ("label", Json::s(&l.label)),
                ("location_type", Json::s(&l.location_type)),
            ])
        })
        .collect();

    let mut sm_sorted = ds.ship_manifests.clone();
    sm_sorted.sort_by(|a, b| a.year.cmp(&b.year).then_with(|| a.manifest_id.cmp(&b.manifest_id)));

    let manifests_json: Vec<Json> = sm_sorted
        .iter()
        .map(|sm| {
            Json::obj(vec![
                ("manifest_id", Json::s(&sm.manifest_id)),
                ("source_layer", Json::s(&sm.source_layer)),
                ("verification_status", Json::s(&sm.verification_status)),
                ("manifest_category", Json::s(&sm.manifest_category)),
                ("origin_group", Json::s(&sm.origin_group)),
                ("year", Json::Int(sm.year)),
                ("date_label", Json::s(&sm.date_label)),
                ("ship_type", Json::s(&sm.ship_type)),
                ("ship_name", Json::s(&sm.ship_name)),
                ("route_from", Json::s(&sm.route_from)),
                ("route_to", Json::s(&sm.route_to)),
                ("cargo_value_raw", Json::s(&sm.cargo_value_raw)),
                ("cargo_guilders_approx", Json::Int(sm.cargo_guilders_approx)),
                ("cargo_items_summary", Json::s(&sm.cargo_items_summary)),
                ("enslaved_in_cargo_count", Json::Int(sm.enslaved_in_cargo_count)),
                ("enslaved_in_cargo_note", Json::s(&sm.enslaved_in_cargo_note)),
                ("source_citation", Json::s(&sm.source_citation)),
                ("file_path", Json::s(&sm.file_path)),
                ("line_start", Json::Int(sm.line_start as i64)),
                ("line_end", Json::Int(sm.line_end as i64)),
                ("verbatim_quote", Json::s(&sm.verbatim_quote)),
            ])
        })
        .collect();

    let mc_obj = Json::Obj(
        manifest_cat_counts
            .into_iter()
            .map(|(k, v)| (k, Json::Int(v)))
            .collect(),
    );

    let mut settlement_sorted = ds.settlement_cases.clone();
    settlement_sorted.sort_by(|a, b| {
        a.layer_num
            .cmp(&b.layer_num)
            .then_with(|| a.year.cmp(&b.year))
            .then_with(|| a.case_id.cmp(&b.case_id))
    });

    let mut layer_case_counts: BTreeMap<i64, i64> = BTreeMap::new();
    let mut pathway_case_counts: BTreeMap<String, i64> = BTreeMap::new();
    for sc in &settlement_sorted {
        *layer_case_counts.entry(sc.layer_num).or_insert(0) += 1;
        *pathway_case_counts.entry(sc.settlement_pathway.clone()).or_insert(0) += 1;
    }

    let layers_meta = vec![
        Json::obj(vec![
            ("layer_num", Json::Int(1)),
            ("layer_code", Json::s("LAPIS_1_ANTAR_BUDAK")),
            ("title", Json::s("Lapis 1 · Perkawinan & Keluarga Antar-Budak di Enklave")),
            ("epistemic_status", Json::s("TERDOKUMENTASI_LANGSUNG")),
            ("summary", Json::s("Nikah monogami disahkan Kepala Tambang + Mandoors/Mandoresse (Vogel 1682), bayi di barak Salido (8360, 8536_0068), tebus diri 17 jiwa keluarga Rote (4 Agt 1690), hingga pengapalan istri + 3 anak ke Padang (1738).")),
            ("case_count", Json::Int(*layer_case_counts.get(&1).unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("layer_num", Json::Int(2)),
            ("layer_code", Json::s("LAPIS_2_RUMAH_TANGGA_CAMPURAN")),
            ("title", Json::s("Lapis 2 · Rumah Tangga Campuran & Konkubinasi Pegawai/Mardijker–Perempuan Nias/Melayu")),
            ("epistemic_status", Json::s("TERDOKUMENTASI_LANGSUNG")),
            ("summary", Json::s("Mardijker Koromandel Jochem Claesz beranak 2 dari eks-budak Nias menetap di Padang (1682), konkubinasi Bergmeester Mettenius & chirurgijn di Salido (1728), dan emansipasi testamentaria ibu-anak di Padang (1710–1750).")),
            ("case_count", Json::Int(*layer_case_counts.get(&2).unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("layer_num", Json::Int(3)),
            ("layer_code", Json::s("LAPIS_3_AKULTURASI_DOMESTIK")),
            ("title", Json::s("Lapis 3 · Komunitas Permanen Vrije Niassers, Akulturasi Melayu-Islam, & Verpanding")),
            ("epistemic_status", Json::s("INDIKASI_TIDAK_LANGSUNG")),
            ("summary", Json::s("Kampung Nias ('t Niasse quartier) di timur benteng Padang (1726–1765), perwakilan resmi Ponghoulou der vrije Niassers, pengangkatan Intje Amat (1736), dan praktik menggadaikan diri (verpanding) ke rumah tangga Eropa maupun pribumi.")),
            ("case_count", Json::Int(*layer_case_counts.get(&3).unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("layer_num", Json::Int(4)),
            ("layer_code", Json::s("LAPIS_4_BATAS_BUKTI_ADAT")),
            ("title", Json::s("Lapis 4 · Nikah Formal Eks-Budak Tambang ke Suku Minangkabau di Nagari Salido")),
            ("epistemic_status", Json::s("BELUM_ADA_BUKTI_LANGSUNG")),
            ("summary", Json::s("Dalam 52 jilid SWK (8488–8539), seri 7964/8360, dan Testamenten Padang belum ditemukan akta nikah formal eks-budak tambang ke dalam suku Minangkabau Nagari Salido; kendala struktural dipaparkan terbuka.")),
            ("case_count", Json::Int(*layer_case_counts.get(&4).unwrap_or(&0))),
        ]),
    ];

    let pathways_meta = vec![
        Json::obj(vec![
            ("pathway_code", Json::s("PENEBUSAN_DIRI_TUNAI")),
            ("title", Json::s("1. Penebusan Diri Tunai & Substitusi")),
            ("period", Json::s("1685–1731")),
            ("location", Json::s("Salido & Pulo Chinco")),
            ("summary", Json::s("11 budak Rote + 6 anak (= 17 jiwa) patungan menebus diri 40–50 rd/jiwa (4 Agt 1690); 8 Nias tua (1685), 46 tua (1688), 79 tua (1691).")),
            ("case_count", Json::Int(*pathway_case_counts.get("PENEBUSAN_DIRI_TUNAI").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("pathway_code", Json::s("KAMPUNG_NIAS_VRIJE_NIASSERS")),
            ("title", Json::s("2. Kampung Nias & Vrije Niassers")),
            ("period", Json::s("1715–1765")),
            ("location", Json::s("Padang (timur benteng)")),
            ("summary", Json::s("Het Niasse quartier (1726–1765), Ponghoulou resmi termasuk Intje Amat (1736), kerja gilir Houtbaaij, & verpanding domestik.")),
            ("case_count", Json::Int(*pathway_case_counts.get("KAMPUNG_NIAS_VRIJE_NIASSERS").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("pathway_code", Json::s("RELOKASI_PASCA_TUTUP")),
            ("title", Json::s("3. Relokasi Telok Biton & Kantor Padang")),
            ("period", Json::s("1696–1697 & 1738")),
            ("location", Json::s("Telok Biton & Padang")),
            ("summary", Json::s("37 budak tambang dipindah Boudens ke Telok Biton (1697) dan 67 budak (termasuk istri & 3 anak) ditinggalkan di Padang (1738).")),
            ("case_count", Json::Int(*pathway_case_counts.get("RELOKASI_PASCA_TUTUP").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("pathway_code", Json::s("EMANSIPASI_TESTAMENTARIA")),
            ("title", Json::s("4. Emansipasi Testamentaria Padang")),
            ("period", Json::s("1682–1765")),
            ("location", Json::s("Padang")),
            ("summary", Json::s("Pembebasan ibu & anak lewat wasiat sekretariat/notaris sesuai syarat mandiri 6 tahun Plakaatboek 1682/1686.")),
            ("case_count", Json::Int(*pathway_case_counts.get("EMANSIPASI_TESTAMENTARIA").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("pathway_code", Json::s("MAROONAGE_SALIDO")),
            ("title", Json::s("5. Permukiman Maroon 7 Rumah (Gagal)")),
            ("period", Json::s("1684")),
            ("location", Json::s("Lembah belakang Guna Cambiengh")),
            ("summary", Json::s("7 rumah + pos jaga + ladang tebu/ubi/padi 23 pelarian bersama perempuan & anak, dibakar ekspedisi gabungan Jun 1684.")),
            ("case_count", Json::Int(*pathway_case_counts.get("MAROONAGE_SALIDO").unwrap_or(&0))),
        ]),
    ];

    let structural_gaps = vec![
        Json::s("Segregasi fisik berpagar (bepaggering) serta premi tangkap 3–4 rd bagi penghulu Muaro Tambang/Salido memosisikan otoritas adat sebagai penangkap pelarian alih-alih pengintegrasi nikah."),
        Json::s("Pemisahan yurisdiksi hukum-sosial: vrije Niassers, Mardijkers, dan orang terbebaskan tunduk di bawah hukum VOC & kerja gilir Houtbaaij, terpisah dari struktur suku matrilineal adat kamanakan (Westenenk, 1918)."),
        Json::s("Bias pencatatan arsip VOC 1670–1738 yang hanya merekam nikah gerejawi Kristen, akta notaris wasiat Padang, dan pembukuan pos kolonial."),
        Json::s("Dua scan pada bundel campuran 8584 mengenai nikah-emansipasi ber-header Van Cabo de goede Hoop (Tanjung Harapan) serta akta wasiat Testamenten 6849_0421 (Batavia: Nias van Nias & Braka van Ternate) sengaja disisihkan dari korpus Sumatra's Westkust."),
    ];

    let settlement_cases_json: Vec<Json> = settlement_sorted
        .iter()
        .map(|sc| {
            Json::obj(vec![
                ("case_id", Json::s(&sc.case_id)),
                ("layer_num", Json::Int(sc.layer_num)),
                ("layer_code", Json::s(&sc.layer_code)),
                ("epistemic_status", Json::s(&sc.epistemic_status)),
                ("settlement_pathway", Json::s(&sc.settlement_pathway)),
                ("source_layer", Json::s(&sc.source_layer)),
                ("verification_status", Json::s(&sc.verification_status)),
                ("year", Json::Int(sc.year)),
                ("date_label", Json::s(&sc.date_label)),
                ("place_context", Json::s(&sc.place_context)),
                ("actors_summary", Json::s(&sc.actors_summary)),
                ("analytical_summary", Json::s(&sc.analytical_summary)),
                ("source_citation", Json::s(&sc.source_citation)),
                ("file_path", Json::s(&sc.file_path)),
                ("line_start", Json::Int(sc.line_start as i64)),
                ("line_end", Json::Int(sc.line_end as i64)),
                ("verbatim_quote", Json::s(&sc.verbatim_quote)),
            ])
        })
        .collect();

    let voyage_attrition = vec![
        Json::obj(vec![
            ("id", Json::s("VA-DR1661-MALABAR")),
            ("label", Json::s("DR 1661 (hlm. 149) · Malabar -> Banda")),
            ("purchased", Json::Int(70)),
            ("survived_arrival", Json::Int(38)),
            ("died_in_transit", Json::Int(32)),
            ("death_rate_label", Json::s("45,7% wafat (32/70)")),
            ("verification_status", Json::s("KORPUS_CETAK")),
            ("source_ref", Json::s("docs/DR/DR166.md:7457-7458")),
        ]),
        Json::obj(vec![
            ("id", Json::s("VA-DR1679-ELISABET")),
            ("label", Json::s("DR 1679 (hlm. 301-302) · d'Elisabet (Madagaskar -> Padang)")),
            ("purchased", Json::Int(114)),
            ("survived_arrival", Json::Int(65)),
            ("died_in_transit", Json::Int(49)),
            ("death_rate_label", Json::s("43,0% wafat di laut (49/114)")),
            ("verification_status", Json::s("KORPUS_CETAK")),
            ("source_ref", Json::s("docs/DR/DR1679.md:16846-16848")),
        ]),
        Json::obj(vec![
            ("id", Json::s("VA-HTR8488-SILLIDA")),
            ("label", Json::s("HTR 8488_0403 (9 Jul 1682) · Sillida (Madagaskar -> Padang -> Salido)")),
            ("purchased", Json::Int(236)),
            ("survived_arrival", Json::Int(139)),
            ("died_in_transit", Json::Int(97)),
            ("death_rate_label", Json::s("41,1% wafat di laut (97/236); ~50% wafat pascatiba; 64 ke Salido")),
            ("verification_status", Json::s("HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI")),
            ("source_ref", Json::s("data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8488_0403.txt:5-19")),
        ]),
    ];

    let lc_obj = Json::Obj(
        layer_counts
            .into_iter()
            .map(|(k, v)| (k, Json::Int(v)))
            .collect(),
    );
    let oc_obj = Json::Obj(
        origin_counts
            .into_iter()
            .map(|(k, v)| (k, Json::Int(v)))
            .collect(),
    );
    let vc_obj = Json::Obj(
        verdict_counts
            .into_iter()
            .map(|(k, v)| (k, Json::Int(v)))
            .collect(),
    );

    let mut rv_sorted = ds.raad_verdicts.clone();
    rv_sorted.sort_by(|a, b| a.year.cmp(&b.year).then_with(|| a.verdict_id.cmp(&b.verdict_id)));
    let mut rv_cat_counts: BTreeMap<String, i64> = BTreeMap::new();
    for rv in &rv_sorted {
        *rv_cat_counts.entry(rv.punishment_category.clone()).or_insert(0) += 1;
    }
    let rv_categories_meta = vec![
        Json::obj(vec![
            ("category_code", Json::s("BAKAR_HIDUP_HIDUP")),
            ("title", Json::s("Dibakar Hidup-Hidup & Digantung (Salido 1733–1734)")),
            ("epistemic_note", Json::s("Terhukum: 2 buruh upahan Melayu (Soetan Radja Odaro/Canoen & Radja Gumojang); budak VOC dipakai sebagai algojo karena tiada scherpregter.")),
            ("verdict_count", Json::Int(*rv_cat_counts.get("BAKAR_HIDUP_HIDUP").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("category_code", Json::s("TANG_MEMBARA_RODA")),
            ("title", Json::s("Tang Membara + Roda / Salib (Padang 1731–1757)")),
            ("epistemic_note", Json::s("Terhukum: 4 budak Nias 1733–1734 (Silen, Tintinde, Silaride, Stannako), Jura Meda (1731), serta budak Nias Silameh (8582_0034/0039, 1757, DIVERIFIKASI_PENELITI).")),
            ("verdict_count", Json::Int(*rv_cat_counts.get("TANG_MEMBARA_RODA").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("category_code", Json::s("CAMBUK_CAP_PANAS_RANTAI")),
            ("title", Json::s("Dicambuk & Dicap Besi Panas (Gegeesseld & Gebrandmerkt)")),
            ("epistemic_note", Json::s("Terhukum: bebas Nias Kaijba (1740), Oeijlo (1736), serta berkas 8582 terverifikasi 1757: budak Nias Simieij & Aron (25 thn rantai) dan Simaloua & Gisouw (15 thn).")),
            ("verdict_count", Json::Int(*rv_cat_counts.get("CAMBUK_CAP_PANAS_RANTAI").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("category_code", Json::s("RANTAI_TAMBANG_SALIDO")),
            ("title", Json::s("Kerja Rantai di Tambang Emas Salido (Kettingboef)")),
            ("epistemic_note", Json::s("Terhukum: orang Nias Tioedjoe/Sioedjoe divonis 5 tahun dirantai di tambang Salido atas percobaan pencurian budak (8521_0133 & 0233).")),
            ("verdict_count", Json::Int(*rv_cat_counts.get("RANTAI_TAMBANG_SALIDO").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("category_code", Json::s("GANTUNG_DAN_PEMBANDING")),
            ("title", Json::s("Digantung (Pulau Pisang) & Pembanding Yurisdiksi")),
            ("epistemic_note", Json::s("Budak Malim Southan (1734), Simadang pembunuh 3 budak Nias (8582_0143, 1757, DIVERIFIKASI_PENELITI), EIC Bengkulu (1716), & teguran Batavia PB-4 (1738).")),
            ("verdict_count", Json::Int(*rv_cat_counts.get("GANTUNG_DAN_PEMBANDING").unwrap_or(&0))),
        ]),
    ];
    let rv_verdicts_json: Vec<Json> = rv_sorted
        .iter()
        .map(|rv| {
            Json::obj(vec![
                ("verdict_id", Json::s(&rv.verdict_id)),
                ("punishment_category", Json::s(&rv.punishment_category)),
                ("court_forum", Json::s(&rv.court_forum)),
                ("defendant_group", Json::s(&rv.defendant_group)),
                ("year", Json::Int(rv.year)),
                ("date_label", Json::s(&rv.date_label)),
                ("place_context", Json::s(&rv.place_context)),
                ("accused_and_actors", Json::s(&rv.accused_and_actors)),
                ("offense_summary", Json::s(&rv.offense_summary)),
                ("sentence_summary", Json::s(&rv.sentence_summary)),
                ("causal_cross_test_note", Json::s(&rv.causal_cross_test_note)),
                ("source_layer", Json::s(&rv.source_layer)),
                ("verification_status", Json::s(&rv.verification_status)),
                ("source_citation", Json::s(&rv.source_citation)),
                ("file_path", Json::s(&rv.file_path)),
                ("line_start", Json::Int(rv.line_start as i64)),
                ("line_end", Json::Int(rv.line_end as i64)),
                ("verbatim_quote", Json::s(&rv.verbatim_quote)),
            ])
        })
        .collect();

    let mut mc_cat_counts: BTreeMap<String, i64> = BTreeMap::new();
    for mc in &ds.voc_misconduct {
        *mc_cat_counts.entry(mc.category.clone()).or_insert(0) += 1;
    }
    let mut mc_sorted = ds.voc_misconduct.clone();
    mc_sorted.sort_by(|a, b| {
        a.year
            .cmp(&b.year)
            .then_with(|| a.misconduct_id.cmp(&b.misconduct_id))
    });
    let mc_categories_meta = vec![
        Json::obj(vec![
            ("category_code", Json::s("KOLUSI_DAN_SELEKSI_BUDAK")),
            ("title", Json::s("Kolusi & Seleksi Budak Nias/Salido serta 'Kerajaan Pribadi'")),
            ("epistemic_note", Json::s("Teguran Batavia PB IV (10 Mei 1732, hlm. 309-310) soal pemilahan budak Nias terbaik di Padang, seleksi 40 budak terkuat Salido 1738 (8536_0320_GT), & >100 eks-budak Boudens di Teluk Buton (1697).")),
            ("case_count", Json::Int(*mc_cat_counts.get("KOLUSI_DAN_SELEKSI_BUDAK").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("category_code", Json::s("PEMERASAN_DAN_EKSPLOITASI")),
            ("title", Json::s("Pemerasan Penambang, Pengalihan Budak/Aset, & Lintah Darat")),
            ("epistemic_note", Json::s("Pemerasan Berghopman Müller 1689 (146.000 pond slam & ancaman generale muyterije), pengalihan budak/tukang/kapal Boudens 1697 (defisit f. 100.503), lintah darat Mettenius 1728 (8 stuivers/rd/bln), & Hofman 1692.")),
            ("case_count", Json::Int(*mc_cat_counts.get("PEMERASAN_DAN_EKSPLOITASI").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("category_code", Json::s("MORSHANDEL_DAN_KORUPSI_KAS")),
            ("title", Json::s("Morshandel, Pencurian, & Korupsi Kas Pejabat Puncak")),
            ("epistemic_note", Json::s("Dari koopman SWK (c.1635), Hurdt (1680), pencopotan De Graeff (1681), skorsing Ds. de Pape (1683), Valentijn (1696), morshandel 1706 & laporan Schepmoes 1708 (f. 90.957 vs f. 45.042), hingga skandal kas 1717–1718 (total tekor f. 123.983 & 400 pak tekstil tak laku).")),
            ("case_count", Json::Int(*mc_cat_counts.get("MORSHANDEL_DAN_KORUPSI_KAS").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("category_code", Json::s("MANIPULASI_TAKARAN_DAN_KADAR")),
            ("title", Json::s("Manipulasi Kadar Emas & Takaran Komoditas Rakyat")),
            ("epistemic_note", Json::s("Rugi emas Koromandel f. 15.572 (1685–1686, denda 1.000 rd), susut kadar 17–17½ karat & rugi kamper-kemenyan f. 22.299 (1691), takaran Tiku/Air Bangis (1693), rugi Cingkuk/Baros f. 3.044/f. 671/f. 744 (1721), & garam Baros kurang 1½ kan (1738).")),
            ("case_count", Json::Int(*mc_cat_counts.get("MANIPULASI_TAKARAN_DAN_KADAR").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("category_code", Json::s("PELAMPAUAN_WEWENANG_HUKUM_POLITIK")),
            ("title", Json::s("Pelampauan Wewenang Politik & Rekayasa Aturan Pidana")),
            ("epistemic_note", Json::s("Larangan pengangkatan sementara Regenten oleh pegawai VOC Westkust (PB IV 2 Mei 1715, hlm. 66) serta pembatalan vonis desersi Eropa atas rekrut Moor Padang yang aturannya tak pernah dibacakan (PB IV 21 Feb 1738, hlm. 426).")),
            ("case_count", Json::Int(*mc_cat_counts.get("PELAMPAUAN_WEWENANG_HUKUM_POLITIK").unwrap_or(&0))),
        ]),
    ];
    let mc_cases_json: Vec<Json> = mc_sorted
        .iter()
        .map(|mc| {
            Json::obj(vec![
                ("misconduct_id", Json::s(&mc.misconduct_id)),
                ("category", Json::s(&mc.category)),
                ("year", Json::Int(mc.year)),
                ("date_label", Json::s(&mc.date_label)),
                ("place_context", Json::s(&mc.place_context)),
                ("officials_and_actors", Json::s(&mc.officials_and_actors)),
                ("modus_operandi", Json::s(&mc.modus_operandi)),
                ("batavia_or_audit_response", Json::s(&mc.batavia_or_audit_response)),
                ("source_layer", Json::s(&mc.source_layer)),
                ("verification_status", Json::s(&mc.verification_status)),
                ("source_citation", Json::s(&mc.source_citation)),
                ("file_path", Json::s(&mc.file_path)),
                ("line_start", Json::Int(mc.line_start as i64)),
                ("line_end", Json::Int(mc.line_end as i64)),
                ("verbatim_quote", Json::s(&mc.verbatim_quote)),
            ])
        })
        .collect();

    let mut pay_period_counts: BTreeMap<String, i64> = BTreeMap::new();
    let mut pay_layer_counts: BTreeMap<String, i64> = BTreeMap::new();
    for pl in &ds.payroll_ledgers {
        *pay_period_counts.entry(pl.period_group.clone()).or_insert(0) += 1;
        *pay_layer_counts.entry(pl.account_layer.clone()).or_insert(0) += 1;
    }
    let mut pay_sorted = ds.payroll_ledgers.clone();
    pay_sorted.sort_by(|a, b| a.year.cmp(&b.year).then_with(|| a.ledger_id.cmp(&b.ledger_id)));
    let pay_periods_meta = vec![
        Json::obj(vec![
            ("code", Json::s("SALIDO_FASE_1_1680_1687")),
            ("title", Json::s("Fase 1 Pembentukan & Pemisahan Pusat Biaya (1680–1687)")),
            ("epistemic_note", Json::s("Aturan audit soldij -> negotieboek (1681), potongan costgelt Padang vs Pulau Cingkuk (6½ rx vs 3½ rx), Consumptie boeckje 1682 (f 2.867:16:13), dan pemisahan mijn boecken vs poulo chincqse boecken (1687).")),
            ("row_count", Json::Int(*pay_period_counts.get("SALIDO_FASE_1_1680_1687").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("code", Json::s("SALIDO_FASE_2_1688_1735")),
            ("title", Json::s("Fase 2 Disiplin Kalori, Paijement & Konflik Buku Tambang (1688–1735)")),
            ("epistemic_note", Json::s("Plafon 40 lb beras -> makan tanah liat gunung (1691), selisih 36 tong buspoeder (1689/1691), gaji f 16–18/bln, skandal kostgeld rolle 4 budak Nias Mettenius (1728), dan krisis paijement 8.000 rd (1735).")),
            ("row_count", Json::Int(*pay_period_counts.get("SALIDO_FASE_2_1688_1735").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("code", Json::s("SALIDO_LIKUIDASI_1736_1738")),
            ("title", Json::s("Fase 3 Likuidasi Rekening Gaji & Kalkulus Biopolitik (1736–1738)")),
            ("epistemic_note", Json::s("Pemisahan Europeesz soldijboek vs Inlands soldij boek (Air Haji 1737), tambahan +5 lb rijst eksklusif untuk manslaven galian (1738), dan penutupan mijns quitantie boekje (400 rd Contant).")),
            ("row_count", Json::Int(*pay_period_counts.get("SALIDO_LIKUIDASI_1736_1738").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("code", Json::s("PADANG_BENCHMARK_1791_1792")),
            ("title", Json::s("Pembanding Struktural Akhir VOC: Padang (1791–1792, VOC 3985)")),
            ("epistemic_note", Json::s("Daftar penuh kas kostpenningen (74 koppen Eropa = 175 9/16 rd:s), huijshuur & lab Essaijeur Pieter Oland (55 rd:s perak + arang), konsolidasi natura 47 koppen (f 345:18:8), & maandgelden per individu.")),
            ("row_count", Json::Int(*pay_period_counts.get("PADANG_BENCHMARK_1791_1792").unwrap_or(&0))),
        ]),
    ];
    let pay_layers_meta = vec![
        Json::obj(vec![
            ("code", Json::s("MAANDGELD_SOLDIJ")),
            ("title", Json::s("Maandgeld & Soldijboek (Upah Pokok & Rekening Gaji)")),
            ("epistemic_note", Json::s("Rekening upah individu bernama (Eropa & Inlands), mutasi ke negotieboek, truck wage kain, serta afsluiting saat pensiun/wafat/penutupan tambang.")),
            ("row_count", Json::Int(*pay_layer_counts.get("MAANDGELD_SOLDIJ").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("code", Json::s("KOSTPENNINGEN_RANDSOEN")),
            ("title", Json::s("Kostpenningen & Kostgeld Rolle (Uang Makan & Beban Harian)")),
            ("epistemic_note", Json::s("Tunjangan uang makan bulanan bertingkat (Gezaghebber s/d matroos), pinjaman badai ke soldij reekening, dan tarif harian budak pada kostgeld rolle.")),
            ("row_count", Json::Int(*pay_layer_counts.get("KOSTPENNINGEN_RANDSOEN").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("code", Json::s("PROVISIE_NATURA")),
            ("title", Json::s("Provisie Maguazijn & Randsoen Natura (Beras, Lada, Cuka)")),
            ("epistemic_note", Json::s("Catuan fisik beras budak tambang (40 lb; krisis +5 lb khusus manslaven) berbanding konversi natura bulanan lada & cuka pegawai Eropa.")),
            ("row_count", Json::Int(*pay_layer_counts.get("PROVISIE_NATURA").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("code", Json::s("MIJNS_CONSUMPTIE_AUDIT")),
            ("title", Json::s("Mijns Consumptie Boeckjes (Audit Bahan Peledak & Provisi)")),
            ("epistemic_note", Json::s("Buku konsumsi caturwulanan tambang & gudang provisi dispensier untuk mengaudit pemakaian mesiu (buspoeder) dan selisih persediaan.")),
            ("row_count", Json::Int(*pay_layer_counts.get("MIJNS_CONSUMPTIE_AUDIT").unwrap_or(&0))),
        ]),
        Json::obj(vec![
            ("code", Json::s("ONKOSTEN_HUIJSHUUR_ESSAI")),
            ("title", Json::s("Onkosten Ordinair, Huijshuur & Essai (Kas Rutin & Uji Kadar)")),
            ("epistemic_note", Json::s("Sewa rumah pejabat, pensiun militer, biaya rumah sakit, perak murni + arang untuk Essaijeur, & restitusi penyalahgunaan tenaga tukang VOC.")),
            ("row_count", Json::Int(*pay_layer_counts.get("ONKOSTEN_HUIJSHUUR_ESSAI").unwrap_or(&0))),
        ]),
    ];
    let pay_rows_json: Vec<Json> = pay_sorted
        .iter()
        .map(|pl| {
            Json::obj(vec![
                ("ledger_id", Json::s(&pl.ledger_id)),
                ("period_group", Json::s(&pl.period_group)),
                ("year", Json::Int(pl.year)),
                ("date_label", Json::s(&pl.date_label)),
                ("site_scope", Json::s(&pl.site_scope)),
                ("account_layer", Json::s(&pl.account_layer)),
                ("source_layer", Json::s(&pl.source_layer)),
                ("verification_status", Json::s(&pl.verification_status)),
                ("source_citation", Json::s(&pl.source_citation)),
                ("file_path", Json::s(&pl.file_path)),
                ("line_start", Json::Int(pl.line_start as i64)),
                ("line_end", Json::Int(pl.line_end as i64)),
                ("ranks_or_actors", Json::s(&pl.ranks_or_actors)),
                ("currency_unit", Json::s(&pl.currency_unit)),
                ("recorded_amount_raw", Json::s(&pl.recorded_amount_raw)),
                ("accounting_mechanism", Json::s(&pl.accounting_mechanism)),
                ("critical_accounting_note", Json::s(&pl.critical_accounting_note)),
                ("verbatim_quote", Json::s(&pl.verbatim_quote)),
            ])
        })
        .collect();

    Json::obj(vec![
        ("schema_version", Json::s("enclosure_salido/1")),
        (
            "epistemic_guard",
            Json::s(
                "Potret angka lintas tahun (DR1681: 214; VOC 7964 Jan 1682: 244 + Feb 1682: 64 Madagaskar; GM5 Des 1687: 510 + 90 + 70) dipisahkan dan TIDAK dijumlahkan menjadi satu agregat. Bahan HTR_UNCHECKED wajib diverifikasi pada citra scan asli.",
            ),
        ),
        (
            "fair_care_metadata",
            Json::obj(vec![
                ("dataset_version", Json::s("1.1.0")),
                ("license", Json::s("CC-BY-4.0")),
                (
                    "persistent_project_url",
                    Json::s("https://silida.org/atlas/riset/enclosure/"),
                ),
                (
                    "citation",
                    Json::s(
                        "Ikbal, M. (2026). Calculative Enclosure Tambang Emas Salido (1682-1738). Modul Riset Silida.org.",
                    ),
                ),
                (
                    "care_notice",
                    Json::s(
                        "Anti-death-work: potret cacah pekerja yang diperbudak tidak dijumlahkan lintas tahun; nama individu pada care_named_individuals dijaga terpisah sebagai subjek historis bermartabat.",
                    ),
                ),
                (
                    "htr_verification_note",
                    Json::s(
                        "20/20 paket Tier 1 NA diverifikasi pada citra pindaian asli; berkas HTR_UNCHECKED tetap dipisahkan hingga cek citra Tier 2 selesai.",
                    ),
                ),
            ]),
        ),
        ("raad_justitie", Json::obj(vec![
            ("categories", Json::Arr(rv_categories_meta)),
            ("verdicts", Json::Arr(rv_verdicts_json)),
        ])),
        ("voc_misconduct", Json::obj(vec![
            ("categories", Json::Arr(mc_categories_meta)),
            ("cases", Json::Arr(mc_cases_json)),
        ])),
        ("payroll_ledgers", Json::obj(vec![
            ("period_groups", Json::Arr(pay_periods_meta)),
            ("account_layers", Json::Arr(pay_layers_meta)),
            ("rows", Json::Arr(pay_rows_json)),
        ])),
        ("visum_afschrijving", Json::Arr(ds.visum_afschrijving.iter().map(|v| {
            Json::obj(vec![
                ("visum_id", Json::s(&v.visum_id)),
                ("act_date", Json::s(&v.act_date)),
                ("death_date_recorded", Json::s(&v.death_date_recorded)),
                ("subjects_named", Json::s(&v.subjects_named)),
                ("subject_count", Json::Int(v.subject_count)),
                ("origin_recorded", Json::s(&v.origin_recorded)),
                ("surgeon_name", Json::s(&v.surgeon_name)),
                ("secretary_name", Json::s(&v.secretary_name)),
                ("commander_requester", Json::s(&v.commander_requester)),
                ("recorded_cause", Json::s(&v.recorded_cause)),
                ("accounting_function", Json::s(&v.accounting_function)),
                ("source_layer", Json::s(&v.source_layer)),
                ("file_path", Json::s(&v.file_path)),
                ("line_start", Json::Int(v.line_start as i64)),
                ("line_end", Json::Int(v.line_end as i64)),
                ("verbatim_excerpt", Json::s(&v.verbatim_excerpt)),
            ])
        }).collect())),
        ("local_elite_debts", Json::Arr(ds.local_elite_debts.iter().map(|d| {
            Json::obj(vec![
                ("debt_id", Json::s(&d.debt_id)),
                ("year", Json::Int(d.year)),
                ("date_label", Json::s(&d.date_label)),
                ("local_counterparty", Json::s(&d.local_counterparty)),
                ("site_scope", Json::s(&d.site_scope)),
                ("contract_type", Json::s(&d.contract_type)),
                ("amount_raw", Json::s(&d.amount_raw)),
                ("accounting_mechanism", Json::s(&d.accounting_mechanism)),
                ("political_effect_note", Json::s(&d.political_effect_note)),
                ("source_layer", Json::s(&d.source_layer)),
                ("verification_status", Json::s(&d.verification_status)),
                ("source_citation", Json::s(&d.source_citation)),
            ])
        }).collect())),
        ("assets_consumptie", Json::Arr(ds.assets_consumptie.iter().map(|a| {
            Json::obj(vec![
                ("asset_id", Json::s(&a.asset_id)),
                ("year", Json::Int(a.year)),
                ("date_label", Json::s(&a.date_label)),
                ("category", Json::s(&a.category)),
                ("item_name", Json::s(&a.item_name)),
                ("site_scope", Json::s(&a.site_scope)),
                ("quantity_or_value_raw", Json::s(&a.quantity_or_value_raw)),
                ("accounting_treatment", Json::s(&a.accounting_treatment)),
                ("source_layer", Json::s(&a.source_layer)),
                ("verification_status", Json::s(&a.verification_status)),
                ("source_citation", Json::s(&a.source_citation)),
            ])
        }).collect())),
        ("assay_currency_standards", ds.assay_currency_standards.clone()),
        ("summary", {
            let mut htr_status_counts: BTreeMap<String, i64> = BTreeMap::new();
            for p in &ds.htr_packets {
                *htr_status_counts.entry(p.reading_status.clone()).or_insert(0) += 1;
            }
            let inv_outside = ds
                .inventory_matrix
                .iter()
                .filter(|m| m.local_status == "TIDAK_TERSEDIA_LOKAL")
                .count() as i64;
            let inv_local = (ds.inventory_matrix.len() as i64) - inv_outside;
            let opsi_a_gt = ds
                .htr_packets
                .iter()
                .filter(|p| p.reading_status == "GT_PAGEXML_NA")
                .count() as i64;
            let opsi_a_obp = ds
                .htr_packets
                .iter()
                .filter(|p| p.packet_id.starts_with("HTR-OBP-"))
                .count() as i64;
            let opsi_b_transkribus = ds
                .htr_packets
                .iter()
                .filter(|p| p.packet_id.starts_with("HTR-BGT-"))
                .count() as i64;
            let opsi_b_cross_refs = ds
                .htr_packets
                .iter()
                .filter(|p| !p.printed_cross_refs.trim().is_empty())
                .count() as i64;
            let opsi_b_slave_htr = ds
                .evidence
                .iter()
                .filter(|e| e.source_layer == "HTR_UNCHECKED")
                .count() as i64;
            let opsi_b_cargo_htr = ds
                .ship_manifests
                .iter()
                .filter(|m| m.source_layer == "HTR_UNCHECKED")
                .count() as i64;
            let opsi_c_tst = ds
                .htr_packets
                .iter()
                .filter(|p| p.packet_id.starts_with("HTR-TST-"))
                .count() as i64;
            let opsi_c_invs = ds
                .inventory_matrix
                .iter()
                .filter(|m| m.priority_bab4 == "Testamenten")
                .count() as i64;
            let htr_status_obj = Json::Obj(
                htr_status_counts
                    .into_iter()
                    .map(|(k, v)| (k, Json::Int(v)))
                    .collect(),
            );
            Json::obj(vec![
                ("total_evidence", Json::Int(ds.evidence.len() as i64)),
                ("total_ship_manifests", Json::Int(ds.ship_manifests.len() as i64)),
                ("total_claims", Json::Int(ds.claims.len() as i64)),
                ("total_settlement_cases", Json::Int(ds.settlement_cases.len() as i64)),
                ("total_raad_verdicts", Json::Int(ds.raad_verdicts.len() as i64)),
                ("total_htr_packets", Json::Int(ds.htr_packets.len() as i64)),
                ("htr_by_reading_status", htr_status_obj),
                ("total_inventories", Json::Int(ds.inventory_matrix.len() as i64)),
                ("inventories_local", Json::Int(inv_local)),
                ("inventories_outside_batch", Json::Int(inv_outside)),
                ("total_mine_economics", Json::Int(ds.mine_economics.len() as i64)),
                ("total_voc_misconduct", Json::Int(ds.voc_misconduct.len() as i64)),
                ("total_payroll_ledgers", Json::Int(ds.payroll_ledgers.len() as i64)),
                ("total_visum_afschrijving", Json::Int(ds.visum_afschrijving.len() as i64)),
                ("total_local_elite_debts", Json::Int(ds.local_elite_debts.len() as i64)),
                ("total_assets_consumptie", Json::Int(ds.assets_consumptie.len() as i64)),
                ("opsi_coverage", Json::obj(vec![
                    ("opsi_a_gt_packets", Json::Int(opsi_a_gt)),
                    ("opsi_a_obp_packets", Json::Int(opsi_a_obp)),
                    ("opsi_b_transkribus_packets", Json::Int(opsi_b_transkribus)),
                    ("opsi_b_mine_economics_rows", Json::Int(ds.mine_economics.len() as i64)),
                    ("opsi_b_packets_with_cross_refs", Json::Int(opsi_b_cross_refs)),
                    ("opsi_b_slave_circuits_htr", Json::Int(opsi_b_slave_htr)),
                    ("opsi_b_ship_cargo_htr", Json::Int(opsi_b_cargo_htr)),
                    ("opsi_c_testamenten_packets", Json::Int(opsi_c_tst)),
                    ("opsi_c_testamenten_inventories", Json::Int(opsi_c_invs)),
                ])),
                ("by_layer", lc_obj),
                ("by_origin", oc_obj),
                ("by_verdict", vc_obj),
                ("by_manifest_category", mc_obj),
            ])
        }),
        ("voyage_attrition", Json::Arr(voyage_attrition)),
        (
            "snapshots",
            Json::obj(vec![
                (
                    "dr_1681",
                    Json::obj(vec![
                        ("year", Json::Int(1681)),
                        ("europeans_and_guards", Json::Int(96)),
                        ("enslaved_total", Json::Int(214)),
                        ("projected_target_grim", Json::Int(10000)),
                    ]),
                ),
                (
                    "salido_1682",
                    Json::obj(vec![
                        ("year", Json::Int(1682)),
                        ("total_base_jan_1682", Json::Int(base_sum_1682)),
                        ("madagascar_feb_1682", Json::Int(mada_64_total)),
                        ("base_groups", Json::Arr(base_groups)),
                        ("madagascar_cohorts", Json::Arr(mada_subcohorts)),
                        ("locations", Json::Arr(locs_json)),
                    ]),
                ),
                (
                    "gm5_1687",
                    Json::obj(vec![
                        ("year", Json::Int(1687)),
                        ("europeans_non_mil", Json::Int(40)),
                        ("working_slaves", Json::Int(510)),
                        ("impotent_or_sick", Json::Int(90)),
                        ("children", Json::Int(70)),
                        ("djambi_madagascar_total", Json::Int(245)),
                        ("nias_purchased", Json::Int(31)),
                    ]),
                ),
                (
                    "liquidation_1738",
                    Json::obj(vec![
                        ("year", Json::Int(1738)),
                        ("stop_date", Json::s("27 Sep 1737")),
                        ("raze_pagger_date", Json::s("16 Jan 1738")),
                        ("padang_reallocated", Json::Int(67)),
                        ("padang_breakdown", Json::s("40 laki-laki + 24 perempuan + 3 anak (8536_0012 & 8536_0160)")),
                        ("de_boot_batavia", Json::Int(172)),
                        ("de_boot_breakdown", Json::s("147 laki-laki + 25 perempuan/anak + 4 bandieten (8536_0014_GT)")),
                        ("afschrijving_count", Json::Int(36)),
                        ("lastpost_gross", Json::s("f 40.635:1")),
                        ("lastpost_net", Json::s("f 38.013:1")),
                        ("lease_annual_rd", Json::Int(160)),
                        ("lease_lessees", Json::s("Radja Nangsatti & Malim Soetan (5 tahun, 1738–1742)")),
                        ("shrinkage_rule", Json::s("niet boven de 3 p=r C=to haalden (1735→1736→1738)")),
                    ]),
                ),
            ]),
        ),
        (
            "numeric_anomalies",
            Json::Arr(vec![
                Json::obj(vec![
                    ("anomaly_id", Json::s("AN-005")),
                    ("packet_id", Json::s("HTR-P1-01")),
                    ("source_ref", Json::s("7964_0055 (Jan 1682)")),
                    ("reading_status", Json::s("HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI")),
                    ("title", Json::s("Sub-total budak perempuan & anak Salido Jan 1682")),
                    ("archival_value", Json::s("94 Coppen")),
                    ("recalculated_value", Json::s("3 + 68 + 4 + 9 = 84 Coppen")),
                    ("delta_note", Json::s("Selisih 10 jiwa (9 vs 19 anak pada salinan paralel)")),
                    ("audit_rule", Json::s("Kedua angka ditampilkan berdampingan; angka asli tidak ditimpa (Kuter dkk., 2026).")),
                ]),
                Json::obj(vec![
                    ("anomaly_id", Json::s("AN-012")),
                    ("packet_id", Json::s("HTR-P1-15")),
                    ("source_ref", Json::s("7964_0128_GT (Sampel No. 2)")),
                    ("reading_status", Json::s("GT_PAGEXML_NA")),
                    ("title", Json::s("Hasil uji perak + emas Sampel No. 2")),
                    ("archival_value", Json::s("14 lt (te samen)")),
                    ("recalculated_value", Json::s("13 lt silver + 2 lt gout = 15 lt")),
                    ("delta_note", Json::s("Selisih 1 lt pada penjumlahan juru tulis")),
                    ("audit_rule", Json::s("Ground Truth PAGE XML NA menjaga salah hitung bawaan naskah apa adanya.")),
                ]),
                Json::obj(vec![
                    ("anomaly_id", Json::s("AN-022")),
                    ("packet_id", Json::s("HTR-P1-22")),
                    ("source_ref", Json::s("8492_0275 (25 Jul 1687)")),
                    ("reading_status", Json::s("HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI")),
                    ("title", Json::s("Total tunggakan Dato Siri Nara, Radja Carbouw & Sillidase geregtigheijt")),
                    ("archival_value", Json::s("f 4675:2:1")),
                    ("recalculated_value", Json::s("3074:5:1 + 708:15:0 + 892:2:3 = f 4675:2:4")),
                    ("delta_note", Json::s("Selisih 3 penningen pada jumlah tiga pos rekening")),
                    ("audit_rule", Json::s("Basis 1 gulden = 20 stuivers = 320 penningen; selisih dicatat di kolom audit.")),
                ]),
                Json::obj(vec![
                    ("anomaly_id", Json::s("AN-SILLIDA")),
                    ("packet_id", Json::s("HTR-P1-05")),
                    ("source_ref", Json::s("8488_0403 (Jul 1682) vs 8584_0085 (Jul 1683)")),
                    ("reading_status", Json::s("HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI")),
                    ("title", Json::s("Dua varian pelaporan muatan budak kapal Sillida")),
                    ("archival_value", Json::s("236 dibeli -> 139 hidup (8488_0403)")),
                    ("recalculated_value", Json::s("244 dibeli -> 144 hidup (8584_0085)")),
                    ("delta_note", Json::s("Selisih 8 dibeli / 5 tiba antar laporan Padang 1682 vs Kaap 1683")),
                    ("audit_rule", Json::s("Kedua angka dipelihara terpisah tanpa pemaksaan rekonsiliasi.")),
                ]),
                Json::obj(vec![
                    ("anomaly_id", Json::s("AN-002")),
                    ("packet_id", Json::s("HTR-P1-07")),
                    ("source_ref", Json::s("7964_0039 vs 7964_0056 (Mar 1682)")),
                    ("reading_status", Json::s("HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI")),
                    ("title", Json::s("Total berat bijih minggu 9–14 Maret 1682")),
                    ("archival_value", Json::s("Somma 1017 lb (7964_0039)")),
                    ("recalculated_value", Json::s("556 + 531 = 1087 lb (7964_0056)")),
                    ("delta_note", Json::s("Selisih 70 lb akibat penyalinan antar-laporan dalam bundel 7964")),
                    ("audit_rule", Json::s("Salinan asli dan salinan uji kadar Hoffman tetap dipisahkan per scan.")),
                ]),
            ]),
        ),
        (
            "care_named_individuals",
            Json::Arr(vec![
                Json::obj(vec![
                    ("person_id", Json::s("CARE-01")),
                    ("name", Json::s("Simalaradja")),
                    ("origin_or_group", Json::s("van Madagascar")),
                    ("year_label", Json::s("1737")),
                    ("packet_id", Json::s("HTR-P3-18")),
                    ("reading_status", Json::s("HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI")),
                    ("colonial_term", Json::s("mansslaven / lijfijgene")),
                    ("agency_or_event_note", Json::s("Wafat demam tinggi (brandende koorts) di barak budak Salido; akta medis ahli bedah Thomas Wildschut (8536_0044) untuk afschrijving.")),
                ]),
                Json::obj(vec![
                    ("person_id", Json::s("CARE-02")),
                    ("name", Json::s("Lijnspossen")),
                    ("origin_or_group", Json::s("van Madagascar")),
                    ("year_label", Json::s("25 Feb 1737")),
                    ("packet_id", Json::s("HTR-ST-22")),
                    ("reading_status", Json::s("HTR_DIVERIFIKASI_PENELITI")),
                    ("colonial_term", Json::s("’S Comp:s slaven / lyfijgene")),
                    ("agency_or_event_note", Json::s("Wafat swaare brandende koortse di barak Salido; akta Thomas Wildschut (8536_0048) terpulihkan di luar statistik 36 stux.")),
                ]),
                Json::obj(vec![
                    ("person_id", Json::s("CARE-03")),
                    ("name", Json::s("Kelli")),
                    ("origin_or_group", Json::s("van geboorte van Madagascar")),
                    ("year_label", Json::s("6 Nov 1736")),
                    ("packet_id", Json::s("HTR-P3-19")),
                    ("reading_status", Json::s("HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI")),
                    ("colonial_term", Json::s("mans slaav / Affugatie")),
                    ("agency_or_event_note", Json::s("Melarikan diri saat penghitungan pagi mandor Lourens Ysenkrout van Flensburg; pencarian gagal menemukannya kembali (8536_0062).")),
                ]),
                Json::obj(vec![
                    ("person_id", Json::s("CARE-04")),
                    ("name", Json::s("Bera")),
                    ("origin_or_group", Json::s("van Madagascar")),
                    ("year_label", Json::s("17 Jul 1736")),
                    ("packet_id", Json::s("HTR-P3-03")),
                    ("reading_status", Json::s("HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI")),
                    ("colonial_term", Json::s("mans slaeff")),
                    ("agency_or_event_note", Json::s("Wafat disentri (dissenterie) di slaven quartier Salido; akta ahli bedah ketiga Christiaan August Muller (8585_0074).")),
                ]),
                Json::obj(vec![
                    ("person_id", Json::s("CARE-05")),
                    ("name", Json::s("11 Budak Rote + 6 Anak (17 jiwa)")),
                    ("origin_or_group", Json::s("Rottineese lyffeijgenen")),
                    ("year_label", Json::s("4 Agt 1690")),
                    ("packet_id", Json::s("HTR-ST-07")),
                    ("reading_status", Json::s("HTR_DIVERIFIKASI_PENELITI")),
                    ("colonial_term", Json::s("rottineese lyffeijgenen / vrij gekogt")),
                    ("agency_or_event_note", Json::s("Agensi kolektif lintas generasi: 11 dewasa Rote dan 6 anak kecil menebus diri secara tunai @ 40–50 Rx=s (8494_0344 & 8494_0184).")),
                ]),
                Json::obj(vec![
                    ("person_id", Json::s("CARE-06")),
                    ("name", Json::s("Silen ofte Badjiloe")),
                    ("origin_or_group", Json::s("Budak Nias di Baros")),
                    ("year_label", Json::s("Des 1733")),
                    ("packet_id", Json::s("HTR-RVJ-06")),
                    ("reading_status", Json::s("HTR_DIVERIFIKASI_PENELITI")),
                    ("colonial_term", Json::s("E: comp:s slaven")),
                    ("agency_or_event_note", Json::s("Pelarian ke Nias dalam krisis 30 budak Baros (12 kabur, 14 mati); eksekusi roda gerabraakt (8528_0028) menghentikan kirim budak ke Baros.")),
                ]),
                Json::obj(vec![
                    ("person_id", Json::s("CARE-07")),
                    ("name", Json::s("Silameh van Nias")),
                    ("origin_or_group", Json::s("Budak Nias di Padang")),
                    ("year_label", Json::s("25 Mei 1757")),
                    ("packet_id", Json::s("HTR-RVJ-19")),
                    ("reading_status", Json::s("HTR_DIVERIFIKASI_PENELITI")),
                    ("colonial_term", Json::s("slaav")),
                    ("agency_or_event_note", Json::s("Vonis Raad van Justitie Padang diikat di kayu salib, dihancurkan tulangnya hidup-hidup, lalu digantung di Pulau Pisang (8582_0034/0039).")),
                ]),
                Json::obj(vec![
                    ("person_id", Json::s("CARE-08")),
                    ("name", Json::s("Simieij & Aron van Nias")),
                    ("origin_or_group", Json::s("Budak Nias di Padang")),
                    ("year_label", Json::s("1757")),
                    ("packet_id", Json::s("HTR-RVJ-24")),
                    ("reading_status", Json::s("HTR_DIVERIFIKASI_PENELITI")),
                    ("colonial_term", Json::s("slaven")),
                    ("agency_or_event_note", Json::s("Perkara pencurian 5 pikul baja: dicambuk, dicap besi panas (gebrandmerkt), dan hukuman 25 tahun kerja rantai (8582_0209/0210).")),
                ]),
            ]),
        ),
        (
            "htr_packets",
            Json::Arr(
                ds.htr_packets
                    .iter()
                    .map(|p| {
                        Json::obj(vec![
                            ("packet_id", Json::s(&p.packet_id)),
                            ("phase", Json::s(&p.phase)),
                            ("date_label", Json::s(&p.date_label)),
                            ("bab4_subchapter", Json::s(&p.bab4_subchapter)),
                            ("ce_dimension", Json::s(&p.ce_dimension)),
                            ("inventory", Json::s(&p.inventory)),
                            ("scan", Json::s(&p.scan)),
                            ("extract_file", Json::s(&p.extract_file)),
                            ("line_start", Json::Int(p.line_start as i64)),
                            ("line_end", Json::Int(p.line_end as i64)),
                            ("source_layer", Json::s(&p.source_layer)),
                            ("reading_status", Json::s(&p.reading_status)),
                            ("verbatim_quote", Json::s(&p.verbatim_quote)),
                            ("translation_id", Json::s(&p.translation_id)),
                            ("printed_cross_refs", Json::s(&p.printed_cross_refs)),
                            ("critical_accounting_note", Json::s(&p.critical_accounting_note)),
                            ("numeric_or_reading_flag", Json::s(&p.numeric_or_reading_flag)),
                        ])
                    })
                    .collect(),
            ),
        ),
        (
            "inventory_matrix",
            Json::Arr(
                ds.inventory_matrix
                    .iter()
                    .map(|m| {
                        Json::obj(vec![
                            ("inventory", Json::s(&m.inventory)),
                            ("archive_series", Json::s(&m.archive_series)),
                            ("priority_bab4", Json::s(&m.priority_bab4)),
                            ("local_status", Json::s(&m.local_status)),
                            ("year_range", Json::s(&m.year_range)),
                            ("phase", Json::s(&m.phase)),
                            ("total_scans", Json::Int(m.total_scans)),
                            ("gt_pagexml_scans", Json::Int(m.gt_pagexml_scans)),
                            ("salido_scans", Json::Int(m.salido_scans)),
                            ("mine_enclave_scans", Json::Int(m.mine_enclave_scans)),
                            ("salido_mine_cooccur", Json::Int(m.salido_mine_cooccur)),
                            ("salido_slave_scans", Json::Int(m.salido_slave_scans)),
                            ("activity_status", Json::s(&m.activity_status)),
                            ("sample_key_scans", Json::s(&m.sample_key_scans)),
                            ("local_bridge_or_notes", Json::s(&m.local_bridge_or_notes)),
                        ])
                    })
                    .collect(),
            ),
        ),
        (
            "mine_economics",
            Json::Arr(
                ds.mine_economics
                    .iter()
                    .map(|me| {
                        Json::obj(vec![
                            ("year_fiscal", Json::s(&me.year_fiscal)),
                            ("scope", Json::s(&me.scope)),
                            ("period", Json::s(&me.period)),
                            ("metric_type", Json::s(&me.metric_type)),
                            ("revenue_raw", Json::s(&me.revenue_raw)),
                            ("cost_raw", Json::s(&me.cost_raw)),
                            ("net_raw", Json::s(&me.net_raw)),
                            ("ore_qty_raw", Json::s(&me.ore_qty_raw)),
                            ("source_document", Json::s(&me.source_document)),
                            ("source_ref", Json::s(&me.source_ref)),
                            ("confidence_note", Json::s(&me.confidence_note)),
                        ])
                    })
                    .collect(),
            ),
        ),
        ("claims", Json::Arr(claims_json)),
        ("settlement_4layers", Json::obj(vec![
            ("layers", Json::Arr(layers_meta)),
            ("pathways", Json::Arr(pathways_meta)),
            ("structural_gaps", Json::Arr(structural_gaps)),
            ("cases", Json::Arr(settlement_cases_json)),
        ])),
        ("ship_manifests", Json::Arr(manifests_json)),
        ("evidence", Json::Arr(evidence_json)),
    ])
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn repo_corpus_validates_and_builds_expected_counts() {
        let root = resolve_repo_root(None).expect("repo root");
        let ds = load_dataset(&root).expect("load dataset");
        validate_dataset(&ds, &root).expect("dataset valid");

        let exported = build_export_json(&ds);
        let Json::Obj(map) = exported else {
            panic!("expected root object");
        };
        assert_eq!(map["schema_version"], Json::s("enclosure_salido/1"));
        assert!(map.contains_key("fair_care_metadata"));
        if let Json::Arr(manifests) = &map["ship_manifests"] {
            assert_eq!(manifests.len(), 18);
        } else {
            panic!("missing ship_manifests array");
        }
        if let Json::Arr(va) = &map["voyage_attrition"] {
            assert_eq!(va.len(), 3);
        } else {
            panic!("missing voyage_attrition array");
        }
        if let Json::Obj(snaps) = &map["snapshots"] {
            if let Json::Obj(s82) = &snaps["salido_1682"] {
                assert_eq!(s82["madagascar_feb_1682"], Json::Int(64));
                assert_eq!(s82["total_base_jan_1682"], Json::Int(244));
            } else {
                panic!("missing salido_1682");
            }
        }
        if let Json::Obj(s4) = &map["settlement_4layers"] {
            if let Json::Arr(layers) = &s4["layers"] {
                assert_eq!(layers.len(), 4);
            } else {
                panic!("missing settlement_4layers.layers");
            }
            if let Json::Arr(pways) = &s4["pathways"] {
                assert_eq!(pways.len(), 5);
            } else {
                panic!("missing settlement_4layers.pathways");
            }
            if let Json::Arr(cases) = &s4["cases"] {
                assert!(cases.len() >= 39);
            } else {
                panic!("missing settlement_4layers.cases");
            }
        } else {
            panic!("missing settlement_4layers");
        }
        if let Json::Obj(rvj) = &map["raad_justitie"] {
            if let Json::Arr(cats) = &rvj["categories"] {
                assert_eq!(cats.len(), 5);
            } else {
                panic!("missing raad_justitie.categories");
            }
            if let Json::Arr(verdicts) = &rvj["verdicts"] {
                assert!(verdicts.len() >= 24);
            } else {
                panic!("missing raad_justitie.verdicts");
            }
        } else {
            panic!("missing raad_justitie");
        }
        if let Json::Arr(pkts) = &map["htr_packets"] {
            assert!(pkts.len() >= 230);
        } else {
            panic!("missing htr_packets");
        }
        if let Json::Arr(mat) = &map["inventory_matrix"] {
            assert!(mat.len() >= 240);
        } else {
            panic!("missing inventory_matrix");
        }
        if let Json::Arr(me) = &map["mine_economics"] {
            assert!(me.len() >= 20);
        } else {
            panic!("missing mine_economics");
        }
        if let Json::Arr(anoms) = &map["numeric_anomalies"] {
            assert_eq!(anoms.len(), 5);
        } else {
            panic!("missing numeric_anomalies");
        }
        if let Json::Arr(care) = &map["care_named_individuals"] {
            assert_eq!(care.len(), 8);
        } else {
            panic!("missing care_named_individuals");
        }
        if let Json::Obj(vmc) = &map["voc_misconduct"] {
            if let Json::Arr(cats) = &vmc["categories"] {
                assert_eq!(cats.len(), 5);
            } else {
                panic!("missing voc_misconduct.categories");
            }
            if let Json::Arr(cases) = &vmc["cases"] {
                assert!(cases.len() >= 23);
            } else {
                panic!("missing voc_misconduct.cases");
            }
        } else {
            panic!("missing voc_misconduct");
        }
        if let Json::Obj(pay) = &map["payroll_ledgers"] {
            if let Json::Arr(pgs) = &pay["period_groups"] {
                assert_eq!(pgs.len(), 4);
            } else {
                panic!("missing payroll_ledgers.period_groups");
            }
            if let Json::Arr(als) = &pay["account_layers"] {
                assert_eq!(als.len(), 5);
            } else {
                panic!("missing payroll_ledgers.account_layers");
            }
            if let Json::Arr(rows) = &pay["rows"] {
                assert!(rows.len() >= 23);
            } else {
                panic!("missing payroll_ledgers.rows");
            }
        } else {
            panic!("missing payroll_ledgers");
        }
        if let Json::Obj(sum) = &map["summary"] {
            assert_eq!(sum["inventories_outside_batch"], Json::Int(5));
            assert_eq!(sum["total_mine_economics"], Json::Int(20));
            assert_eq!(sum["total_voc_misconduct"], Json::Int(23));
            assert_eq!(sum["total_payroll_ledgers"], Json::Int(23));
            assert_eq!(sum["total_visum_afschrijving"], Json::Int(20));
            assert_eq!(sum["total_local_elite_debts"], Json::Int(8));
            assert_eq!(sum["total_assets_consumptie"], Json::Int(10));
            if let Json::Obj(opsi) = &sum["opsi_coverage"] {
                assert_eq!(opsi["opsi_a_gt_packets"], Json::Int(17));
                assert_eq!(opsi["opsi_a_obp_packets"], Json::Int(28));
                assert_eq!(opsi["opsi_b_transkribus_packets"], Json::Int(2));
                assert_eq!(opsi["opsi_b_mine_economics_rows"], Json::Int(20));
                assert_eq!(opsi["opsi_c_testamenten_packets"], Json::Int(14));
                assert_eq!(opsi["opsi_c_testamenten_inventories"], Json::Int(39));
            } else {
                panic!("missing summary.opsi_coverage");
            }
        } else {
            panic!("missing summary");
        }
    }

    #[test]
    fn rejects_raad_out_of_region_and_tampered_quote() {
        let root = resolve_repo_root(None).expect("repo root");
        let mut ds = load_dataset(&root).expect("load dataset");
        ds.raad_verdicts[0].verbatim_quote = "FAKE_RAAD_QUOTE_XYZ".to_string();
        ds.raad_verdicts[1].place_context = "Calicoilan".to_string();
        ds.raad_verdicts[2].causal_cross_test_note = "Hal ini terbukti pasti".to_string();
        ds.raad_verdicts[18].verification_status = "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI".to_string();
        let errs = validate_dataset(&ds, &root).unwrap_err();
        assert!(errs.iter().any(|e| e.contains("quote fragment not found")));
        assert!(errs.iter().any(|e| e.contains("out-of-region source must be excluded")));
        assert!(errs.iter().any(|e| e.contains("banned overclaim term")));
        assert!(errs.iter().any(|e| e.contains("verified HTR row must have status DIVERIFIKASI_PENELITI")));
    }

    #[test]
    fn rejects_settlement_cabo_leak_and_layer_mismatch() {
        let root = resolve_repo_root(None).expect("repo root");
        let mut ds = load_dataset(&root).expect("load dataset");
        ds.settlement_cases[0].file_path = "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8584_0062.txt".to_string();
        ds.settlement_cases[1].epistemic_status = "BELUM_ADA_BUKTI_LANGSUNG".to_string();
        let errs = validate_dataset(&ds, &root).unwrap_err();
        assert!(errs.iter().any(|e| e.contains("Cabo de goede Hoop scan must be excluded")));
        assert!(errs.iter().any(|e| e.contains("requires (LAPIS_1_ANTAR_BUDAK, TERDOKUMENTASI_LANGSUNG)")));
    }

    #[test]
    fn rejects_tampered_quote_and_unchecked_flag_on_printed_layer() {
        let root = resolve_repo_root(None).expect("repo root");
        let mut ds = load_dataset(&root).expect("load dataset");
        ds.evidence[0].verbatim_quote = "DEFINITELY_NOT_IN_SOURCE_TEXT_XYZ".to_string();
        ds.evidence[0].analytical_summary = "contains HTR_UNCHECKED illegally".to_string();
        let errs = validate_dataset(&ds, &root).unwrap_err();
        assert!(errs.iter().any(|e| e.contains("quote fragment not found")));
        assert!(errs.iter().any(|e| e.contains("must not contain HTR_UNCHECKED")));
    }

    #[test]
    fn rejects_banned_overclaim_and_invalid_manifest_status() {
        let root = resolve_repo_root(None).expect("repo root");
        let mut ds = load_dataset(&root).expect("load dataset");
        ds.claims[0].corpus_test_summary = "Hal ini terbukti secara mutlak".to_string();
        ds.ship_manifests[0].cargo_items_summary = "identik dengan orang yang sama".to_string();
        ds.ship_manifests[0].verification_status = "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI".to_string();
        let errs = validate_dataset(&ds, &root).unwrap_err();
        assert!(errs.iter().any(|e| e.contains("banned overclaim term 'terbukti'")));
        assert!(errs.iter().any(|e| e.contains("banned overclaim term 'orang yang sama'")));
        assert!(errs.iter().any(|e| e.contains("printed row must have status KORPUS_CETAK")));
    }

    #[test]
    fn rejects_misconduct_tampered_quote_and_gt_mismatch() {
        let root = resolve_repo_root(None).expect("repo root");
        let mut ds = load_dataset(&root).expect("load dataset");
        ds.voc_misconduct[0].verbatim_quote = "FAKE_MISCONDUCT_QUOTE_XYZ".to_string();
        ds.voc_misconduct[1].verification_status = "KORPUS_CETAK".to_string();
        ds.voc_misconduct[2].modus_operandi = "Hal ini terbukti secara mutlak".to_string();
        let errs = validate_dataset(&ds, &root).unwrap_err();
        assert!(errs.iter().any(|e| e.contains("quote fragment not found")));
        assert!(errs.iter().any(|e| e.contains("GT PageXML row must have status GT_PAGEXML_NA")));
        assert!(errs.iter().any(|e| e.contains("banned overclaim term")));
    }

    #[test]
    fn rejects_payroll_tampered_quote_and_overclaim() {
        let root = resolve_repo_root(None).expect("repo root");
        let mut ds = load_dataset(&root).expect("load dataset");
        ds.payroll_ledgers[0].verbatim_quote = "FAKE_PAYROLL_QUOTE_XYZ".to_string();
        ds.payroll_ledgers[1].verification_status = "KORPUS_CETAK".to_string();
        ds.payroll_ledgers[2].accounting_mechanism = "Hal ini terbukti mutlak".to_string();
        let errs = validate_dataset(&ds, &root).unwrap_err();
        assert!(errs.iter().any(|e| e.contains("quote fragment not found")));
        assert!(errs.iter().any(|e| e.contains("HTR row must have status HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI")));
        assert!(errs.iter().any(|e| e.contains("banned overclaim term")));
    }

    #[test]
    fn python_splitlines_handles_form_feed_and_crlf() {
        assert_eq!(python_splitlines(""), Vec::<String>::new());
        assert_eq!(python_splitlines("a\x0C\nb\r\nc\r\n"), vec!["a", "", "b", "c"]);
        assert_eq!(python_splitlines("\x0c"), vec![""]);
    }
}
