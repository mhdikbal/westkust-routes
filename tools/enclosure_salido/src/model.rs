use crate::csv_json::{parse_csv, Json};
use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::path::{Path, PathBuf};

pub const REQUIRED_LAYERS: &[&str] = &[
    "CD_CETAK",
    "DR_CETAK",
    "GM_CETAK",
    "PB_CETAK",
    "VOC_7964_DOCX",
    "HTR_UNCHECKED",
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
pub struct EnclosureDataset {
    pub evidence: Vec<EvidenceRecord>,
    pub ship_manifests: Vec<ShipManifest>,
    pub claims: Vec<HagerdalClaim>,
    pub human_groups_1682: Vec<SalidoHumanGroup>,
    pub locations_1682: Vec<SalidoLocation>,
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

    Ok(EnclosureDataset {
        evidence,
        ship_manifests,
        claims,
        human_groups_1682,
        locations_1682,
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
    if !REQUIRED_LAYERS.contains(&source_layer) {
        errs.push(format!("{}: invalid source_layer {}", row_id, source_layer));
    }
    if !REQUIRED_ORIGINS.contains(&origin_group) {
        errs.push(format!("{}: invalid origin_group {}", row_id, origin_group));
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
        "VOC_7964_DOCX" => {
            if verification_status != "DOCX_TIDAK_DIPERIKSA" {
                errs.push(format!(
                    "{}: VOC 7964 row must have status DOCX_TIDAK_DIPERIKSA",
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
        if source_layer == "HTR_UNCHECKED" {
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

    Json::obj(vec![
        ("schema_version", Json::s("enclosure_salido/1")),
        (
            "epistemic_guard",
            Json::s(
                "Potret angka lintas tahun (DR1681: 214; VOC 7964 Jan 1682: 244 + Feb 1682: 64 Madagaskar; GM5 Des 1687: 510 + 90 + 70) dipisahkan dan TIDAK dijumlahkan menjadi satu agregat. Bahan HTR_UNCHECKED wajib diverifikasi pada citra scan asli.",
            ),
        ),
        (
            "summary",
            Json::obj(vec![
                ("total_evidence", Json::Int(ds.evidence.len() as i64)),
                ("total_ship_manifests", Json::Int(ds.ship_manifests.len() as i64)),
                ("total_claims", Json::Int(ds.claims.len() as i64)),
                ("by_layer", lc_obj),
                ("by_origin", oc_obj),
                ("by_verdict", vc_obj),
                ("by_manifest_category", mc_obj),
            ]),
        ),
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
            ]),
        ),
        ("claims", Json::Arr(claims_json)),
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
        if let Json::Arr(manifests) = &map["ship_manifests"] {
            assert_eq!(manifests.len(), 17);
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
    fn python_splitlines_handles_form_feed_and_crlf() {
        assert_eq!(python_splitlines(""), Vec::<String>::new());
        assert_eq!(python_splitlines("a\x0C\nb\r\nc\r\n"), vec!["a", "", "b", "c"]);
        assert_eq!(python_splitlines("\x0c"), vec![""]);
    }
}
