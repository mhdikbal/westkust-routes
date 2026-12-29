use std::collections::HashSet;
use std::fs;
use std::path::{Path, PathBuf};

fn parse_csv_line(line: &str) -> Vec<String> {
    let mut fields = Vec::new();
    let mut cur = String::new();
    let mut in_quotes = false;
    let chars: Vec<char> = line.chars().collect();
    let mut i = 0;
    while i < chars.len() {
        let c = chars[i];
        if in_quotes {
            if c == '"' {
                if i + 1 < chars.len() && chars[i + 1] == '"' {
                    cur.push('"');
                    i += 2;
                    continue;
                }
                in_quotes = false;
            } else {
                cur.push(c);
            }
        } else if c == '"' {
            in_quotes = true;
        } else if c == ',' {
            fields.push(cur.trim().to_string());
            cur.clear();
        } else {
            cur.push(c);
        }
        i += 1;
    }
    fields.push(cur.trim().to_string());
    fields
}

fn read_csv_rows(path: &Path, expected_cols: usize) -> Result<Vec<Vec<String>>, String> {
    let content = fs::read_to_string(path)
        .map_err(|e| format!("Failed reading {}: {}", path.display(), e))?;
    let mut rows = Vec::new();
    for (idx, raw) in content.lines().enumerate() {
        let trimmed = raw.trim();
        if trimmed.is_empty() {
            continue;
        }
        let cols = parse_csv_line(trimmed);
        if cols.len() != expected_cols {
            return Err(format!(
                "{} line {} has {} columns (expected {})",
                path.display(),
                idx + 1,
                cols.len(),
                expected_cols
            ));
        }
        if idx > 0 {
            rows.push(cols);
        }
    }
    Ok(rows)
}

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 8);
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push(' '),
            c => out.push(c),
        }
    }
    out
}

fn js(s: &str) -> String {
    format!("\"{}\"", json_escape(s))
}

const BANNED_OVERCLAIM: &[&str] = &[
    "terbukti",
    "dikonfirmasi",
    "terkonfirmasi",
    "mengonfirmasi",
    "membuktikan",
    "identik",
    "mutlak",
    "tuntas",
];

fn contains_banned_overclaim(text: &str) -> Option<&'static str> {
    let low = text.to_lowercase();
    for word in BANNED_OVERCLAIM {
        if low
            .split(|c: char| !c.is_alphanumeric())
            .any(|tok| tok == *word)
        {
            return Some(*word);
        }
    }
    None
}

fn repo_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../..")
        .canonicalize()
        .expect("Cannot resolve repo root")
}

fn build_bundle(root: &Path) -> Result<(String, String, usize, usize, usize, usize, usize), String> {
    let data_dir = root.join("data/research/regen_swk");
    let nodes = read_csv_rows(&data_dir.join("polity_nodes.csv"), 7)?;
    let transitions = read_csv_rows(&data_dir.join("office_transitions.csv"), 10)?;
    let elites = read_csv_rows(&data_dir.join("prosopography_elites.csv"), 10)?;
    let councils = read_csv_rows(&data_dir.join("council_structures.csv"), 9)?;
    let mechanisms = read_csv_rows(&data_dir.join("recognitie_and_mechanisms.csv"), 8)?;

    let node_ids: HashSet<String> = nodes.iter().map(|r| r[0].clone()).collect();
    for r in &transitions {
        if !node_ids.contains(&r[3]) {
            return Err(format!("Unknown node_id '{}' in office_transitions.csv", r[3]));
        }
        if let Some(bad) = contains_banned_overclaim(&format!("{} {}", r[6], r[7])) {
            return Err(format!(
                "Overclaim word '{}' found in office_transitions.csv ({})",
                bad, r[0]
            ));
        }
    }
    for r in &elites {
        if !node_ids.contains(&r[3]) {
            return Err(format!("Unknown node_id '{}' in prosopography_elites.csv", r[3]));
        }
    }
    for r in &councils {
        if !node_ids.contains(&r[2]) {
            return Err(format!("Unknown node_id '{}' in council_structures.csv", r[2]));
        }
    }
    for r in &mechanisms {
        if !node_ids.contains(&r[4]) {
            return Err(format!("Unknown node_id '{}' in recognitie_and_mechanisms.csv", r[4]));
        }
    }

    let glossary_raw = fs::read_to_string(data_dir.join("regen_glossary_wnt.json"))
        .map_err(|e| format!("Failed reading regen_glossary_wnt.json: {}", e))?;
    let trans_raw = fs::read_to_string(data_dir.join("regen_transcriptions.json"))
        .map_err(|e| format!("Failed reading regen_transcriptions.json: {}", e))?;
    let sweep_raw = fs::read_to_string(data_dir.join("regen_htr_sweep.json"))
        .map_err(|e| format!("Failed reading regen_htr_sweep.json: {}", e))?;
    let east_raw = fs::read_to_string(data_dir.join("east_coast_htr_extracts.json"))
        .map_err(|e| format!("Failed reading east_coast_htr_extracts.json: {}", e))?;
    let models_raw = fs::read_to_string(data_dir.join("regen_models.json"))
        .map_err(|e| format!("Failed reading regen_models.json: {}", e))?;

    let mut nodes_json = Vec::new();
    let mut features_json = Vec::new();
    for r in &nodes {
        let id = &r[0];
        let tr_cnt = transitions.iter().filter(|t| &t[3] == id).count();
        let el_cnt = elites.iter().filter(|e| &e[3] == id).count();
        let mech_cnt = mechanisms.iter().filter(|m| &m[4] == id).count();
        let lat: f64 = r[3].parse().map_err(|_| format!("Invalid lat for {}", id))?;
        let lon: f64 = r[4].parse().map_err(|_| format!("Invalid lon for {}", id))?;

        nodes_json.push(format!(
            "{{\"id\":{},\"name\":{},\"region_group\":{},\"lat\":{},\"lon\":{},\"council_model\":{},\"historical_note\":{},\"transitions_count\":{},\"elites_count\":{},\"mechanisms_count\":{}}}",
            js(id), js(&r[1]), js(&r[2]), lat, lon, js(&r[5]), js(&r[6]), tr_cnt, el_cnt, mech_cnt
        ));
        features_json.push(format!(
            "{{\"type\":\"Feature\",\"geometry\":{{\"type\":\"Point\",\"coordinates\":[{},{}]}},\"properties\":{{\"id\":{},\"name\":{},\"region_group\":{},\"council_model\":{},\"historical_note\":{},\"transitions_count\":{},\"elites_count\":{},\"mechanisms_count\":{}}}}}",
            lon, lat, js(id), js(&r[1]), js(&r[2]), js(&r[5]), js(&r[6]), tr_cnt, el_cnt, mech_cnt
        ));
    }

    let transitions_json: Vec<String> = transitions
        .iter()
        .map(|r| {
            format!(
                "{{\"event_id\":{},\"year\":{},\"date_label\":{},\"node_id\":{},\"polity_zone\":{},\"category\":{},\"title\":{},\"summary\":{},\"source_tier\":{},\"locator\":{}}}",
                js(&r[0]), js(&r[1]), js(&r[2]), js(&r[3]), js(&r[4]), js(&r[5]), js(&r[6]), js(&r[7]), js(&r[8]), js(&r[9])
            )
        })
        .collect();

    let elites_json: Vec<String> = elites
        .iter()
        .map(|r| {
            format!(
                "{{\"elite_id\":{},\"display_name\":{},\"title_or_role\":{},\"node_id\":{},\"polity_zone\":{},\"lineage_or_suku\":{},\"period_label\":{},\"source_tier\":{},\"locator\":{},\"note\":{}}}",
                js(&r[0]), js(&r[1]), js(&r[2]), js(&r[3]), js(&r[4]), js(&r[5]), js(&r[6]), js(&r[7]), js(&r[8]), js(&r[9])
            )
        })
        .collect();

    let councils_json: Vec<String> = councils
        .iter()
        .map(|r| {
            format!(
                "{{\"polity_id\":{},\"polity_name\":{},\"node_id\":{},\"leader_title_pre_voc\":{},\"leader_title_voc\":{},\"council_size\":{},\"council_composition\":{},\"voc_oversight_mechanism\":{},\"locator\":{}}}",
                js(&r[0]), js(&r[1]), js(&r[2]), js(&r[3]), js(&r[4]), js(&r[5]), js(&r[6]), js(&r[7]), js(&r[8])
            )
        })
        .collect();

    let mechanisms_json: Vec<String> = mechanisms
        .iter()
        .map(|r| {
            format!(
                "{{\"mech_id\":{},\"mechanism_type\":{},\"polity_zone\":{},\"year_label\":{},\"node_id\":{},\"title\":{},\"detail\":{},\"locator\":{}}}",
                js(&r[0]), js(&r[1]), js(&r[2]), js(&r[3]), js(&r[4]), js(&r[5]), js(&r[6]), js(&r[7])
            )
        })
        .collect();

    let central_south_nodes = nodes
        .iter()
        .filter(|r| matches!(r[2].as_str(), "PASISIA" | "DAREK_RANTAU" | "JAWA" | "MALUKU") && r[0] != "AGAM")
        .count();
    let north_swk_nodes = nodes
        .iter()
        .filter(|r| r[2] == "PASISIA_UTARA" || r[0] == "AGAM")
        .count();
    let east_rantau_nodes = nodes.iter().filter(|r| r[2] == "RANTAU_TIMUR").count();

    let bundle = format!(
        "{{\n  \"summary\": {{\"nodes_count\": {}, \"transitions_count\": {}, \"elites_count\": {}, \"councils_count\": {}, \"mechanisms_count\": {}, \"corridor_summary\": {{\"central_south\": {}, \"north_swk\": {}, \"east_rantau\": {}}}}},\n  \"nodes\": [{}],\n  \"transitions\": [{}],\n  \"elites\": [{}],\n  \"councils\": [{}],\n  \"mechanisms\": [{}],\n  \"glossary\": {},\n  \"transcriptions\": {},\n  \"sweep\": {},\n  \"east_coast_extracts\": {},\n  \"models\": {}\n}}\n",
        nodes.len(),
        transitions.len(),
        elites.len(),
        councils.len(),
        mechanisms.len(),
        central_south_nodes,
        north_swk_nodes,
        east_rantau_nodes,
        nodes_json.join(","),
        transitions_json.join(","),
        elites_json.join(","),
        councils_json.join(","),
        mechanisms_json.join(","),
        glossary_raw.trim(),
        trans_raw.trim(),
        sweep_raw.trim(),
        east_raw.trim(),
        models_raw.trim(),
    );

    if bundle.contains("HTR_UNCHECKED") {
        return Err("HTR_UNCHECKED leaked into regen_bundle.json".to_string());
    }

    let geojson = format!(
        "{{\"type\":\"FeatureCollection\",\"features\":[{}]}}\n",
        features_json.join(",")
    );

    Ok((
        bundle,
        geojson,
        nodes.len(),
        transitions.len(),
        elites.len(),
        councils.len(),
        mechanisms.len(),
    ))
}

fn main() {
    let root = repo_root();
    let (bundle, geojson, n, t, e, c, m) = match build_bundle(&root) {
        Ok(v) => v,
        Err(err) => {
            eprintln!("REGEN_BUNDLER ERROR: {}", err);
            std::process::exit(1);
        }
    };

    let out_dir = root.join("tools/regen_swk/out");
    let pub_dir = root.join("tools/regen_swk/web/public/data");
    fs::create_dir_all(&out_dir).unwrap();
    fs::create_dir_all(&pub_dir).unwrap();

    fs::write(out_dir.join("regen_bundle.json"), &bundle).unwrap();
    fs::write(out_dir.join("regen_map.geojson"), &geojson).unwrap();
    fs::write(pub_dir.join("regen_bundle.json"), &bundle).unwrap();
    fs::write(pub_dir.join("regen_map.geojson"), &geojson).unwrap();

    println!(
        "REGEN_BUNDLER OK: nodes={} transitions={} elites={} councils={} mechanisms={}",
        n, t, e, c, m
    );
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_csv_quoted_commas() {
        let cols = parse_csv_line(r#"A,"B, C",D"#);
        assert_eq!(cols, vec!["A", "B, C", "D"]);
    }

    #[test]
    fn test_json_escape_basic() {
        assert_eq!(json_escape("a\"b\\c\nd"), "a\\\"b\\\\c\\nd");
    }

    #[test]
    fn test_overclaim_guard_catches_banned_words() {
        assert_eq!(contains_banned_overclaim("Hal ini terbukti jelas"), Some("terbukti"));
        assert_eq!(contains_banned_overclaim("Laporan Kompeni mencatat"), None);
    }

    #[test]
    fn test_bundle_builds_cleanly() {
        let root = repo_root();
        let res = build_bundle(&root);
        assert!(res.is_ok(), "build_bundle failed: {:?}", res.err());
        let (_, _, n, t, e, c, m) = res.unwrap();
        assert_eq!(n, 18);
        assert_eq!(t, 49);
        assert_eq!(e, 25);
        assert_eq!(c, 11);
        assert_eq!(m, 15);
    }
}
