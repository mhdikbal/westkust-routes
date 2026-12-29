use std::collections::{BTreeMap, BTreeSet};
use std::env;
use std::fs;
use std::path::{Path, PathBuf};

const BANNED_OVERCLAIM: &[&str] = &[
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

const ALLOWED_SOURCE_TIERS: &[&str] = &[
    "KORPUS_CETAK",
    "HTR_CHECKED",
    "HTR_DIVERIFIKASI_PENELITI",
    "TANAP_TRANSKRIPSI",
];

fn repo_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .ancestors()
        .nth(3)
        .expect("repo root")
        .to_path_buf()
}

fn check_no_overclaim(label: &str, text: &str) -> Result<(), String> {
    let low = text.to_lowercase();
    for term in BANNED_OVERCLAIM {
        let mut start = 0;
        while let Some(idx) = low[start..].find(term) {
            let abs = start + idx;
            let prev_ok = abs == 0
                || !low[..abs]
                    .chars()
                    .next_back()
                    .map(|c| c.is_ascii_alphanumeric())
                    .unwrap_or(false);
            let after = abs + term.len();
            let next_ok = after >= low.len()
                || !low[after..]
                    .chars()
                    .next()
                    .map(|c| c.is_ascii_alphanumeric())
                    .unwrap_or(false);
            if prev_ok && next_ok {
                return Err(format!("Kata overclaim '{}' ditemukan di {}", term, label));
            }
            start = after;
        }
    }
    Ok(())
}

fn parse_csv(raw: &str) -> Result<Vec<Vec<String>>, String> {
    let text = raw.strip_prefix('\u{feff}').unwrap_or(raw);
    let mut rows: Vec<Vec<String>> = Vec::new();
    let mut row: Vec<String> = Vec::new();
    let mut field = String::new();
    let mut in_quotes = false;
    let mut chars = text.chars().peekable();

    while let Some(ch) = chars.next() {
        if in_quotes {
            if ch == '"' {
                if chars.peek() == Some(&'"') {
                    chars.next();
                    field.push('"');
                } else {
                    in_quotes = false;
                }
            } else {
                field.push(ch);
            }
        } else {
            match ch {
                '"' => in_quotes = true,
                ',' => row.push(std::mem::take(&mut field)),
                '\r' => {
                    if chars.peek() == Some(&'\n') {
                        chars.next();
                    }
                    row.push(std::mem::take(&mut field));
                    if !(row.len() == 1 && row[0].is_empty()) {
                        rows.push(std::mem::take(&mut row));
                    } else {
                        row.clear();
                    }
                }
                '\n' => {
                    row.push(std::mem::take(&mut field));
                    if !(row.len() == 1 && row[0].is_empty()) {
                        rows.push(std::mem::take(&mut row));
                    } else {
                        row.clear();
                    }
                }
                _ => field.push(ch),
            }
        }
    }
    if in_quotes {
        return Err("Unclosed CSV quote".to_string());
    }
    if !field.is_empty() || !row.is_empty() {
        row.push(field);
        if !(row.len() == 1 && row[0].is_empty()) {
            rows.push(row);
        }
    }
    Ok(rows)
}

fn load_csv_records(path: &Path) -> Result<Vec<BTreeMap<String, String>>, String> {
    let raw = fs::read_to_string(path)
        .map_err(|e| format!("Gagal membaca {}: {}", path.display(), e))?;
    let rows = parse_csv(&raw)?;
    if rows.is_empty() {
        return Err(format!("CSV kosong: {}", path.display()));
    }
    let headers = &rows[0];
    let mut out = Vec::new();
    for (idx, r) in rows.iter().skip(1).enumerate() {
        if r.len() != headers.len() {
            return Err(format!(
                "Kolom tidak cocok di {} baris {}: expected {}, got {}",
                path.display(),
                idx + 2,
                headers.len(),
                r.len()
            ));
        }
        let mut map = BTreeMap::new();
        for (h, val) in headers.iter().zip(r.iter()) {
            let clean = val.trim().to_string();
            check_no_overclaim(&format!("{}:{}[{}]", path.display(), idx + 2, h), &clean)?;
            map.insert(h.clone(), clean);
        }
        out.push(map);
    }
    Ok(out)
}

fn validate_referential_integrity(
    nodes: &[BTreeMap<String, String>],
    outbreaks: &[BTreeMap<String, String>],
    facilities: &[BTreeMap<String, String>],
    practitioners: &[BTreeMap<String, String>],
    materia_medica: &[BTreeMap<String, String>],
) -> Result<(), String> {
    let mut node_ids = BTreeSet::new();
    for n in nodes {
        let id = n.get("id").ok_or("medical_nodes.csv wajib punya kolom id")?;
        let lat: f64 = n
            .get("lat")
            .and_then(|s| s.parse().ok())
            .ok_or_else(|| format!("lat tidak valid untuk node {}", id))?;
        let lon: f64 = n
            .get("lon")
            .and_then(|s| s.parse().ok())
            .ok_or_else(|| format!("lon tidak valid untuk node {}", id))?;
        if !(-90.0..=90.0).contains(&lat) || !(-180.0..=180.0).contains(&lon) {
            return Err(format!("Koordinat di luar jangkauan untuk {}", id));
        }
        node_ids.insert(id.clone());
    }

    for (label, rows, id_col) in [
        ("outbreaks", outbreaks, "outbreak_id"),
        ("facilities", facilities, "facility_id"),
        ("practitioners", practitioners, "practitioner_id"),
    ] {
        for r in rows {
            let rid = r.get(id_col).map(|s| s.as_str()).unwrap_or("?");
            let nid = r.get("node_id").map(|s| s.as_str()).unwrap_or("");
            if !node_ids.contains(nid) {
                return Err(format!("{} {} merujuk node_id tidak dikenal '{}'", label, rid, nid));
            }
            let tier = r.get("source_tier").map(|s| s.as_str()).unwrap_or("");
            if !ALLOWED_SOURCE_TIERS.contains(&tier) {
                return Err(format!("{} {} memakai source_tier tidak sah '{}'", label, rid, tier));
            }
        }
    }
    for m in materia_medica {
        let mid = m.get("item_id").map(|s| s.as_str()).unwrap_or("?");
        let snid = m.get("source_node_id").map(|s| s.as_str()).unwrap_or("");
        if !node_ids.contains(snid) {
            return Err(format!("materia_medica {} merujuk source_node_id tidak dikenal '{}'", mid, snid));
        }
        let tier = m.get("source_tier").map(|s| s.as_str()).unwrap_or("");
        if !ALLOWED_SOURCE_TIERS.contains(&tier) {
            return Err(format!("materia_medica {} memakai source_tier tidak sah '{}'", mid, tier));
        }
    }
    Ok(())
}

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => {
                out.push_str(&format!("\\u{:04x}", c as u32));
            }
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

fn record_to_json(rec: &BTreeMap<String, String>) -> String {
    let parts: Vec<String> = rec
        .iter()
        .map(|(k, v)| format!("{}: {}", json_escape(k), json_escape(v)))
        .collect();
    format!("{{{}}}", parts.join(", "))
}

fn records_to_json_array(rows: &[BTreeMap<String, String>]) -> String {
    let items: Vec<String> = rows.iter().map(record_to_json).collect();
    format!("[\n    {}\n  ]", items.join(",\n    "))
}

fn build_geojson(
    nodes: &[BTreeMap<String, String>],
    outbreaks: &[BTreeMap<String, String>],
    facilities: &[BTreeMap<String, String>],
    practitioners: &[BTreeMap<String, String>],
) -> String {
    let mut features = Vec::new();
    for n in nodes {
        let id = &n["id"];
        let out_cnt = outbreaks.iter().filter(|r| &r["node_id"] == id).count();
        let fac_cnt = facilities.iter().filter(|r| &r["node_id"] == id).count();
        let doc_cnt = practitioners.iter().filter(|r| &r["node_id"] == id).count();
        let lat: f64 = n["lat"].parse().unwrap();
        let lon: f64 = n["lon"].parse().unwrap();
        let mut props = n.clone();
        props.insert("outbreaks_count".to_string(), out_cnt.to_string());
        props.insert("facilities_count".to_string(), fac_cnt.to_string());
        props.insert("practitioners_count".to_string(), doc_cnt.to_string());
        features.push(format!(
            "{{\"type\": \"Feature\", \"geometry\": {{\"type\": \"Point\", \"coordinates\": [{}, {}]}}, \"properties\": {}}}",
            lon,
            lat,
            record_to_json(&props)
        ));
    }
    format!(
        "{{\"type\": \"FeatureCollection\", \"features\": [\n  {}\n]}}\n",
        features.join(",\n  ")
    )
}

fn main() -> Result<(), String> {
    let root = repo_root();
    let data_dir = root.join("data/research/penyakit_swk");
    let out_dir = root.join("tools/penyakit_swk/out");
    let web_data_dir = root.join("tools/penyakit_swk/web/public/data");

    let nodes = load_csv_records(&data_dir.join("medical_nodes.csv"))?;
    let outbreaks = load_csv_records(&data_dir.join("disease_outbreaks.csv"))?;
    let facilities = load_csv_records(&data_dir.join("medical_facilities.csv"))?;
    let practitioners = load_csv_records(&data_dir.join("medical_practitioners.csv"))?;
    let materia_medica = load_csv_records(&data_dir.join("materia_medica.csv"))?;

    validate_referential_integrity(&nodes, &outbreaks, &facilities, &practitioners, &materia_medica)?;

    let glossary_raw = fs::read_to_string(data_dir.join("medical_glossary_wnt.json"))
        .map_err(|e| format!("Gagal membaca medical_glossary_wnt.json: {}", e))?;
    let trans_raw = fs::read_to_string(data_dir.join("medical_transcriptions.json"))
        .map_err(|e| format!("Gagal membaca medical_transcriptions.json: {}", e))?;
    let sweep_raw = fs::read_to_string(data_dir.join("medical_htr_sweep.json"))
        .map_err(|e| format!("Gagal membaca medical_htr_sweep.json: {}", e))?;

    let bundle = format!(
        "{{\n  \"schema_version\": \"penyakit_swk_bundle_v1\",\n  \"summary\": {{\n    \"nodes_count\": {},\n    \"outbreaks_count\": {},\n    \"facilities_count\": {},\n    \"practitioners_count\": {},\n    \"materia_medica_count\": {}\n  }},\n  \"nodes\": {},\n  \"outbreaks\": {},\n  \"facilities\": {},\n  \"practitioners\": {},\n  \"materia_medica\": {},\n  \"glossary\": {},\n  \"transcriptions\": {},\n  \"sweep\": {}\n}}\n",
        nodes.len(),
        outbreaks.len(),
        facilities.len(),
        practitioners.len(),
        materia_medica.len(),
        records_to_json_array(&nodes),
        records_to_json_array(&outbreaks),
        records_to_json_array(&facilities),
        records_to_json_array(&practitioners),
        records_to_json_array(&materia_medica),
        glossary_raw.trim(),
        trans_raw.trim(),
        sweep_raw.trim()
    );

    let geojson = build_geojson(&nodes, &outbreaks, &facilities, &practitioners);

    fs::create_dir_all(&out_dir).map_err(|e| e.to_string())?;
    fs::create_dir_all(&web_data_dir).map_err(|e| e.to_string())?;

    fs::write(out_dir.join("penyakit_bundle.json"), &bundle).map_err(|e| e.to_string())?;
    fs::write(out_dir.join("penyakit_map.geojson"), &geojson).map_err(|e| e.to_string())?;
    fs::write(web_data_dir.join("penyakit_bundle.json"), &bundle).map_err(|e| e.to_string())?;
    fs::write(web_data_dir.join("penyakit_map.geojson"), &geojson).map_err(|e| e.to_string())?;

    println!(
        "PENYAKIT_BUNDLER OK: nodes={} outbreaks={} facilities={} practitioners={} materia_medica={}",
        nodes.len(),
        outbreaks.len(),
        facilities.len(),
        practitioners.len(),
        materia_medica.len()
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_overclaim_guard_rejects_banned_terms() {
        assert!(check_no_overclaim("test", "Wabah cacar menewaskan Sultan Moeda").is_ok());
        assert!(check_no_overclaim("test", "Hal ini terbukti dari arsip").is_err());
        assert!(check_no_overclaim("test", "Laporan ini mengonfirmasi identik").is_err());
    }

    #[test]
    fn test_csv_parser_handles_quotes_and_commas() {
        let rows = parse_csv("a,b\n1,\"Padang, Salido, Barus\"\n").unwrap();
        assert_eq!(rows.len(), 2);
        assert_eq!(rows[1][1], "Padang, Salido, Barus");
    }

    #[test]
    fn test_referential_integrity_rejects_unknown_node() {
        let mut n = BTreeMap::new();
        n.insert("id".into(), "PADANG_HOSPITAAL".into());
        n.insert("lat".into(), "-0.9471".into());
        n.insert("lon".into(), "100.4172".into());
        let mut o = BTreeMap::new();
        o.insert("outbreak_id".into(), "OUT-1".into());
        o.insert("node_id".into(), "NO_SUCH_NODE".into());
        o.insert("source_tier".into(), "HTR_CHECKED".into());
        let err = validate_referential_integrity(&[n], &[o], &[], &[], &[]).unwrap_err();
        assert!(err.contains("NO_SUCH_NODE"));
    }
}
