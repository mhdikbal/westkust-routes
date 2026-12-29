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
    "HTR_UNCHECKED",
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
    let raw = fs::read_to_string(path).map_err(|e| format!("Gagal baca {}: {}", path.display(), e))?;
    let rows = parse_csv(&raw)?;
    if rows.is_empty() {
        return Err(format!("CSV kosong: {}", path.display()));
    }
    let headers = &rows[0];
    let mut out = Vec::new();
    for (idx, r) in rows.iter().enumerate().skip(1) {
        if r.len() != headers.len() {
            return Err(format!(
                "{} baris {}: jumlah kolom {} != {}",
                path.display(),
                idx + 1,
                r.len(),
                headers.len()
            ));
        }
        let mut map = BTreeMap::new();
        for (h, v) in headers.iter().zip(r.iter()) {
            map.insert(h.clone(), v.trim().to_string());
        }
        out.push(map);
    }
    Ok(out)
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
        .map(|(k, v)| format!("{}:{}", json_escape(k), json_escape(v)))
        .collect();
    format!("{{{}}}", parts.join(","))
}

fn validate_tier(label: &str, tier: &str) -> Result<(), String> {
    if !ALLOWED_SOURCE_TIERS.contains(&tier) {
        return Err(format!("source_tier tidak valid '{}' pada {}", tier, label));
    }
    Ok(())
}

fn validate_records(
    nodes: &[BTreeMap<String, String>],
    persons: &[BTreeMap<String, String>],
    voyages: &[BTreeMap<String, String>],
    ledger: &[BTreeMap<String, String>],
) -> Result<BTreeMap<String, (f64, f64, String)>, String> {
    let mut node_coords: BTreeMap<String, (f64, f64, String)> = BTreeMap::new();
    for n in nodes {
        let id = n.get("id").ok_or("nodes: missing id")?;
        let name = n.get("name").ok_or("nodes: missing name")?;
        let lat: f64 = n
            .get("lat")
            .and_then(|v| v.parse().ok())
            .ok_or_else(|| format!("nodes {}: lat tidak valid", id))?;
        let lon: f64 = n
            .get("lon")
            .and_then(|v| v.parse().ok())
            .ok_or_else(|| format!("nodes {}: lon tidak valid", id))?;
        check_no_overclaim(&format!("node {}", id), n.get("historical_note").map(String::as_str).unwrap_or(""))?;
        if node_coords.insert(id.clone(), (lat, lon, name.clone())).is_some() {
            return Err(format!("Duplikat node id: {}", id));
        }
    }

    let mut person_ids: BTreeSet<String> = BTreeSet::new();
    for p in persons {
        let pid = p.get("person_id").ok_or("persons: missing person_id")?;
        let orig = p.get("origin_node_id").ok_or("persons: missing origin_node_id")?;
        let dest = p.get("destination_node_id").ok_or("persons: missing destination_node_id")?;
        if !node_coords.contains_key(orig) {
            return Err(format!("person {} merujuk origin_node_id tak dikenal '{}'", pid, orig));
        }
        if !node_coords.contains_key(dest) {
            return Err(format!("person {} merujuk destination_node_id tak dikenal '{}'", pid, dest));
        }
        validate_tier(&format!("person {}", pid), p.get("source_tier").map(String::as_str).unwrap_or(""))?;
        if p.get("primary_locators").map(String::is_empty).unwrap_or(true) {
            return Err(format!("person {} wajib punya primary_locators", pid));
        }
        check_no_overclaim(&format!("person {}", pid), p.get("fate_status").map(String::as_str).unwrap_or(""))?;
        check_no_overclaim(&format!("person {}", pid), p.get("disambiguation_note").map(String::as_str).unwrap_or(""))?;
        if !person_ids.insert(pid.clone()) {
            return Err(format!("Duplikat person_id: {}", pid));
        }
    }

    for v in voyages {
        let vid = v.get("voyage_id").ok_or("voyages: missing voyage_id")?;
        let from_id = v.get("from_node_id").ok_or("voyages: missing from_node_id")?;
        let via_id = v.get("via_node_id").map(String::as_str).unwrap_or("");
        let to_id = v.get("to_node_id").ok_or("voyages: missing to_node_id")?;
        if !node_coords.contains_key(from_id) {
            return Err(format!("voyage {} from_node_id '{}' tak dikenal", vid, from_id));
        }
        if !via_id.is_empty() && !node_coords.contains_key(via_id) {
            return Err(format!("voyage {} via_node_id '{}' tak dikenal", vid, via_id));
        }
        if !node_coords.contains_key(to_id) {
            return Err(format!("voyage {} to_node_id '{}' tak dikenal", vid, to_id));
        }
        for pid in v.get("person_ids").map(String::as_str).unwrap_or("").split(';').filter(|s| !s.is_empty()) {
            if !person_ids.contains(pid) {
                return Err(format!("voyage {} merujuk person_id '{}' tak dikenal", vid, pid));
            }
        }
        validate_tier(&format!("voyage {}", vid), v.get("source_tier").map(String::as_str).unwrap_or(""))?;
        if v.get("locator").map(String::is_empty).unwrap_or(true) {
            return Err(format!("voyage {} wajib punya locator", vid));
        }
        check_no_overclaim(&format!("voyage {}", vid), v.get("summary_id").map(String::as_str).unwrap_or(""))?;
    }

    for l in ledger {
        let lid = l.get("ledger_id").ok_or("ledger: missing ledger_id")?;
        let loc_node = l.get("location_node_id").ok_or("ledger: missing location_node_id")?;
        if !node_coords.contains_key(loc_node) {
            return Err(format!("ledger {} location_node_id '{}' tak dikenal", lid, loc_node));
        }
        for pid in l.get("person_ids").map(String::as_str).unwrap_or("").split(';').filter(|s| !s.is_empty()) {
            if !person_ids.contains(pid) {
                return Err(format!("ledger {} merujuk person_id '{}' tak dikenal", lid, pid));
            }
        }
        validate_tier(&format!("ledger {}", lid), l.get("source_tier").map(String::as_str).unwrap_or(""))?;
        if l.get("locator").map(String::is_empty).unwrap_or(true) {
            return Err(format!("ledger {} wajib punya locator", lid));
        }
        check_no_overclaim(&format!("ledger {}", lid), l.get("items_detail").map(String::as_str).unwrap_or(""))?;
        check_no_overclaim(&format!("ledger {}", lid), l.get("note_id").map(String::as_str).unwrap_or(""))?;
    }

    Ok(node_coords)
}

fn build_geojson(
    nodes: &[BTreeMap<String, String>],
    voyages: &[BTreeMap<String, String>],
    node_coords: &BTreeMap<String, (f64, f64, String)>,
) -> String {
    let mut features = Vec::new();
    for n in nodes {
        let id = &n["id"];
        let (lat, lon, _) = node_coords[id];
        features.push(format!(
            "{{\"type\":\"Feature\",\"geometry\":{{\"type\":\"Point\",\"coordinates\":[{},{}]}},\"properties\":{{\"feature_kind\":\"node\",\"id\":{},\"name\":{},\"region_group\":{},\"role_type\":{},\"historical_note\":{}}}}}",
            lon,
            lat,
            json_escape(id),
            json_escape(&n["name"]),
            json_escape(&n["region_group"]),
            json_escape(&n["role_type"]),
            json_escape(&n["historical_note"])
        ));
    }
    for v in voyages {
        let from_id = &v["from_node_id"];
        let via_id = v.get("via_node_id").map(String::as_str).unwrap_or("");
        let to_id = &v["to_node_id"];
        let mut pts = Vec::new();
        let (f_lat, f_lon, _) = node_coords[from_id];
        pts.push(format!("[{},{}]", f_lon, f_lat));
        if !via_id.is_empty() {
            let (v_lat, v_lon, _) = node_coords[via_id];
            pts.push(format!("[{},{}]", v_lon, v_lat));
        }
        let (t_lat, t_lon, _) = node_coords[to_id];
        pts.push(format!("[{},{}]", t_lon, t_lat));

        features.push(format!(
            "{{\"type\":\"Feature\",\"geometry\":{{\"type\":\"LineString\",\"coordinates\":[{}]}},\"properties\":{{\"feature_kind\":\"voyage\",\"voyage_id\":{},\"year\":{},\"stream_type\":{},\"ship_name\":{},\"from_node_id\":{},\"via_node_id\":{},\"to_node_id\":{},\"source_tier\":{},\"locator\":{},\"summary_id\":{}}}}}",
            pts.join(","),
            json_escape(&v["voyage_id"]),
            json_escape(&v["year"]),
            json_escape(&v["stream_type"]),
            json_escape(&v["ship_name"]),
            json_escape(from_id),
            json_escape(via_id),
            json_escape(to_id),
            json_escape(&v["source_tier"]),
            json_escape(&v["locator"]),
            json_escape(&v["summary_id"])
        ));
    }
    format!("{{\"type\":\"FeatureCollection\",\"features\":[{}]}}", features.join(","))
}

fn run_bundle(root: &Path) -> Result<(), String> {
    let data_dir = root.join("data/research/diaspora_minang");
    let nodes = load_csv_records(&data_dir.join("diaspora_nodes.csv"))?;
    let persons = load_csv_records(&data_dir.join("diaspora_persons.csv"))?;
    let voyages = load_csv_records(&data_dir.join("diaspora_voyages.csv"))?;
    let ledger = load_csv_records(&data_dir.join("diaspora_ledger.csv"))?;

    let node_coords = validate_records(&nodes, &persons, &voyages, &ledger)?;

    let glossary_raw = fs::read_to_string(data_dir.join("diaspora_glossary_wnt.json"))
        .map_err(|e| format!("Gagal baca glossary JSON: {}", e))?;
    let trans_raw = fs::read_to_string(data_dir.join("diaspora_transcriptions.json"))
        .map_err(|e| format!("Gagal baca transcriptions JSON: {}", e))?;
    let rantau_raw = fs::read_to_string(data_dir.join("rantau_letters_index.json"))
        .map_err(|e| format!("Gagal baca rantau letters JSON: {}", e))?;

    let nodes_json = nodes.iter().map(record_to_json).collect::<Vec<_>>().join(",");
    let persons_json = persons.iter().map(record_to_json).collect::<Vec<_>>().join(",");
    let voyages_json = voyages.iter().map(record_to_json).collect::<Vec<_>>().join(",");
    let ledger_json = ledger.iter().map(record_to_json).collect::<Vec<_>>().join(",");

    let bundle_json = format!(
        "{{\"schema_version\":\"diaspora_minang_bundle_v1\",\"summary\":{{\"nodes_count\":{},\"persons_count\":{},\"voyages_count\":{},\"ledger_count\":{},\"kaap_archive_gap_note\":{}}},\"nodes\":[{}],\"persons\":[{}],\"voyages\":[{}],\"ledger\":[{}],\"glossary\":{},\"transcriptions\":{},\"rantau_letters\":{}}}\n",
        nodes.len(),
        persons.len(),
        voyages.len(),
        ledger.len(),
        json_escape("Seri arsip Kaap de Goede Hoop (NL-HaNA 1.04.02 inv. 3988-4399) dan TANAP Council of Policy belum tersedia pada bundel zip lokal inv. 7527-9540; disiapkan kait ingest pada build_diaspora_sources.py."),
        nodes_json,
        persons_json,
        voyages_json,
        ledger_json,
        glossary_raw.trim(),
        trans_raw.trim(),
        rantau_raw.trim()
    );

    let geojson = build_geojson(&nodes, &voyages, &node_coords) + "\n";

    let out_dirs = [
        root.join("tools/diaspora_minang/out"),
        root.join("tools/diaspora_minang/web/public/data"),
    ];
    for dir in &out_dirs {
        fs::create_dir_all(dir).map_err(|e| format!("Gagal buat {}: {}", dir.display(), e))?;
        fs::write(dir.join("diaspora_bundle.json"), &bundle_json)
            .map_err(|e| format!("Gagal tulis bundle: {}", e))?;
        fs::write(dir.join("voyages.geojson"), &geojson)
            .map_err(|e| format!("Gagal tulis geojson: {}", e))?;
    }

    println!(
        "DIASPORA_BUNDLER OK: nodes={} persons={} voyages={} ledger={}",
        nodes.len(),
        persons.len(),
        voyages.len(),
        ledger.len()
    );
    Ok(())
}

fn main() {
    let root = repo_root();
    if let Err(err) = run_bundle(&root) {
        eprintln!("ERROR: {}", err);
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_overclaim_guard_rejects_banned_terms() {
        assert!(check_no_overclaim("test", "Catatan arsip mengindikasikan pelayaran ke Banda.").is_ok());
        assert!(check_no_overclaim("test", "Hal ini terbukti secara mutlak.").is_err());
        assert!(check_no_overclaim("test", "Identitas mereka identik.").is_err());
    }

    #[test]
    fn test_csv_parser_handles_quotes_and_commas() {
        let csv_txt = "a,b\n\"satu, dua\",\"tiga \"\"empat\"\"\"\n";
        let rows = parse_csv(csv_txt).unwrap();
        assert_eq!(rows.len(), 2);
        assert_eq!(rows[1][0], "satu, dua");
        assert_eq!(rows[1][1], "tiga \"empat\"");
    }

    #[test]
    fn test_referential_integrity_rejects_unknown_node() {
        let mut node = BTreeMap::new();
        node.insert("id".into(), "PADANG".into());
        node.insert("name".into(), "Padang".into());
        node.insert("lat".into(), "-0.94".into());
        node.insert("lon".into(), "100.41".into());
        node.insert("historical_note".into(), "Pelabuhan".into());

        let mut person = BTreeMap::new();
        person.insert("person_id".into(), "P1".into());
        person.insert("origin_node_id".into(), "PADANG".into());
        person.insert("destination_node_id".into(), "UNKNOWN_ISLAND".into());
        person.insert("source_tier".into(), "HTR_UNCHECKED".into());
        person.insert("primary_locators".into(), "inv. 7623".into());
        person.insert("fate_status".into(), "Wafat".into());
        person.insert("disambiguation_note".into(), "Catatan".into());

        let res = validate_records(&[node], &[person], &[], &[]);
        assert!(res.is_err());
    }
}
