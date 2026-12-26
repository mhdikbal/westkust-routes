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

fn repo_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .ancestors()
        .nth(2)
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
                return Err(format!("Overclaim term '{}' found in {}", term, label));
            }
            start = abs + term.len();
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
                ',' => {
                    row.push(std::mem::take(&mut field));
                }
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
        return Err("Unterminated CSV quote".to_string());
    }
    if !field.is_empty() || !row.is_empty() {
        row.push(field);
        rows.push(row);
    }
    Ok(rows)
}

fn csv_to_objects(raw: &str) -> Result<Vec<Vec<(String, String)>>, String> {
    let rows = parse_csv(raw)?;
    if rows.is_empty() {
        return Ok(Vec::new());
    }
    let headers = &rows[0];
    let mut out = Vec::with_capacity(rows.len().saturating_sub(1));
    for (idx, r) in rows.iter().skip(1).enumerate() {
        if r.len() != headers.len() {
            return Err(format!(
                "CSV column count mismatch at row {}: expected {}, got {}",
                idx + 2,
                headers.len(),
                r.len()
            ));
        }
        let mut obj = Vec::with_capacity(headers.len());
        for (col_idx, h) in headers.iter().enumerate() {
            obj.push((h.clone(), r[col_idx].clone()));
        }
        out.push(obj);
    }
    Ok(out)
}

fn esc_json(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 8);
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

fn objects_to_json_array(rows: &[Vec<(String, String)>]) -> String {
    let mut out = String::from("[\n");
    for (i, obj) in rows.iter().enumerate() {
        out.push_str("    {");
        for (j, (k, v)) in obj.iter().enumerate() {
            if j > 0 {
                out.push_str(", ");
            }
            out.push_str(&esc_json(k));
            out.push_str(": ");
            out.push_str(&esc_json(v));
        }
        out.push('}');
        if i + 1 < rows.len() {
            out.push(',');
        }
        out.push('\n');
    }
    out.push_str("  ]");
    out
}

pub fn build_bundle(root: &Path) -> Result<(String, usize, usize, usize, usize), String> {
    let data_dir = root.join("data/research/etnografi_swk");
    let soekoe_raw = fs::read_to_string(data_dir.join("swk_soekoe_distribution.csv"))
        .map_err(|e| format!("Failed reading swk_soekoe_distribution.csv: {}", e))?;
    let pop_raw = fs::read_to_string(data_dir.join("swk_population_households.csv"))
        .map_err(|e| format!("Failed reading swk_population_households.csv: {}", e))?;
    let cul_raw = fs::read_to_string(data_dir.join("swk_cultural_practices.csv"))
        .map_err(|e| format!("Failed reading swk_cultural_practices.csv: {}", e))?;
    let bg_raw = fs::read_to_string(data_dir.join("swk_bataviaasch_genootschap_catalog.csv"))
        .map_err(|e| format!("Failed reading swk_bataviaasch_genootschap_catalog.csv: {}", e))?;
    let gaps_raw = fs::read_to_string(data_dir.join("swk_ethnography_gaps_and_fieldwork.json"))
        .map_err(|e| format!("Failed reading swk_ethnography_gaps_and_fieldwork.json: {}", e))?;

    check_no_overclaim("swk_soekoe_distribution.csv", &soekoe_raw)?;
    check_no_overclaim("swk_population_households.csv", &pop_raw)?;
    check_no_overclaim("swk_cultural_practices.csv", &cul_raw)?;
    check_no_overclaim("swk_bataviaasch_genootschap_catalog.csv", &bg_raw)?;
    check_no_overclaim("swk_ethnography_gaps_and_fieldwork.json", &gaps_raw)?;

    let soekoe = csv_to_objects(&soekoe_raw)?;
    let pop = csv_to_objects(&pop_raw)?;
    let cul = csv_to_objects(&cul_raw)?;
    let bg = csv_to_objects(&bg_raw)?;

    for row in soekoe.iter().chain(pop.iter()).chain(cul.iter()) {
        for (k, v) in row {
            if k == "verbatim_excerpt" && v.trim_start().starts_with('|') {
                return Err(format!("Broken markdown table fragment in verbatim_excerpt: {}", v));
            }
        }
    }

    for row in &cul {
        let theme = row
            .iter()
            .find(|(k, _)| k == "domain_theme")
            .map(|(_, v)| v.as_str())
            .unwrap_or("");
        if !matches!(
            theme,
            "RITUAL_MEMBANTAI_KERBAU"
                | "MAKANAN_PANGAN_JAMUAN"
                | "ADAT_SUMPAH_HUKUM"
                | "ARSITEKTUR_RUANG_NAGARI"
                | "DAUR_HIDUP_PERHELATAN"
                | "BUSANA_TEKSTIL_SENJATA"
                | "MARITIM_PERTANIAN_NAFKAH"
                | "KESENIAN_PERMAINAN_BUDAYA"
        ) {
            return Err(format!("Invalid domain_theme '{}' in swk_cultural_practices.csv", theme));
        }
    }

    let places_path = root.join("data/research/place_registry/westkust_places_v2.json");
    let places_raw = fs::read_to_string(&places_path)
        .map_err(|e| format!("Failed reading westkust_places_v2.json: {}", e))?;

    let mut seen_pop = std::collections::HashSet::new();
    for row in &pop {
        let get = |key: &str| -> String {
            row.iter().find(|(k, _)| k == key).map(|(_, v)| v.clone()).unwrap_or_default()
        };
        let pclass = get("population_class");
        if pclass != "POPULASI_SIPIL_NAGARI" && pclass != "GARNISUN_MILITER_VOC" {
            return Err(format!("Invalid population_class '{}' in {}", pclass, get("record_id")));
        }
        let dedup_key = (get("place_std"), get("year_or_era"), get("numeric_excerpt"), get("source_citation"));
        if !seen_pop.insert(dedup_key.clone()) {
            return Err(format!("Duplicate population row detected: {:?}", dedup_key));
        }
    }

    let json = format!(
        "{{\n  \"metadata\": {{\n    \"module\": \"/atlas/riset/etnografi/\",\n    \"epistemic_boundary\": \"Terpisah penuh dari tesis S2 akuntansi kritis (Calculative Enclosure Salido); entri HTR etnografi telah ditinjau peneliti (HTR_DIVERIFIKASI_PENELITI); mencakup suku, populasi, ritual membantai kerbau, makanan, hukum adat, arsitektur nagari, daur hidup, busana-senjata, maritim-pertanian, dan kesenian tanpa agregasi lintas abad.\",\n    \"fair_care_metadata\": {{\n      \"dataset_version\": \"2.0.0\",\n      \"license\": \"CC-BY-4.0\",\n      \"persistent_project_url\": \"https://silida.org/atlas/riset/etnografi/\",\n      \"citation\": \"Ikbal, M. (2026). Korpus Etnografi, Budaya, dan Populasi Nagari Pesisir Barat Sumatra (SWK). Modul Riset Silida.org.\",\n      \"care_notice\": \"Nama suku matrilineal, praktik budaya 8 tema, populasi sipil nagari, serta garnisun VOC dipisahkan secara ketat; tidak ada agregasi lintas abad.\"\n    }}\n  }},\n  \"counts\": {{\n    \"soekoe_rows\": {},\n    \"population_rows\": {},\n    \"cultural_practices_rows\": {},\n    \"bg_catalog\": {}\n  }},\n  \"soekoe_rows\": {},\n  \"population_rows\": {},\n  \"cultural_practices_rows\": {},\n  \"bg_catalog\": {},\n  \"gaps_bundle\": {},\n  \"places_registry\": {}\n}}\n",
        soekoe.len(),
        pop.len(),
        cul.len(),
        bg.len(),
        objects_to_json_array(&soekoe),
        objects_to_json_array(&pop),
        objects_to_json_array(&cul),
        objects_to_json_array(&bg),
        gaps_raw.trim(),
        places_raw.trim()
    );

    Ok((json, soekoe.len(), pop.len(), cul.len(), bg.len()))
}

fn main() {
    let root = repo_root();
    let mut out_path = root.join("tools/etnografi_swk/out/etnografi_data.json");
    let mut args = env::args().skip(1);
    while let Some(arg) = args.next() {
        if arg == "--out" {
            if let Some(p) = args.next() {
                out_path = PathBuf::from(p);
            }
        }
    }

    match build_bundle(&root) {
        Ok((json, s_cnt, p_cnt, c_cnt, b_cnt)) => {
            if let Some(parent) = out_path.parent() {
                fs::create_dir_all(parent).expect("create output directory");
            }
            fs::write(&out_path, json).expect("write json");
            println!(
                "Exported {} (soekoe={}, population={}, cultural_practices={}, bg_catalog={})",
                out_path.display(),
                s_cnt,
                p_cnt,
                c_cnt,
                b_cnt
            );
        }
        Err(e) => {
            eprintln!("Validation error: {}", e);
            std::process::exit(1);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_overclaim_terms() {
        assert!(check_no_overclaim("test", "hal ini terbukti benar").is_err());
        assert!(check_no_overclaim("test", "bacaan HTR belum diperiksa").is_ok());
    }

    #[test]
    fn parses_quoted_csv() {
        let rows = parse_csv("a,b\n\"x, y\",\"z \"\"q\"\"\"\n").unwrap();
        assert_eq!(rows.len(), 2);
        assert_eq!(rows[1], vec!["x, y", "z \"q\""]);
    }

    #[test]
    fn rejects_mismatched_csv_columns() {
        let bad = "a,b,c\n1,2,3,4\n";
        assert!(csv_to_objects(bad).is_err());
    }

    #[test]
    fn validates_and_exports_repo_corpus() {
        let root = repo_root();
        let (json, s_cnt, p_cnt, c_cnt, b_cnt) = build_bundle(&root).expect("corpus valid");
        assert!(s_cnt >= 24, "expected >= 24 soekoe rows, got {}", s_cnt);
        assert!(p_cnt >= 14, "expected >= 14 cleansed population rows, got {}", p_cnt);
        assert!(c_cnt >= 60, "expected >= 60 cultural practice rows, got {}", c_cnt);
        assert!(b_cnt >= 8, "expected >= 8 BG catalog rows, got {}", b_cnt);
        assert!(json.contains("\"module\": \"/atlas/riset/etnografi/\""));
        assert!(json.contains("\"fair_care_metadata\""));
        assert!(json.contains("RITUAL_MEMBANTAI_KERBAU"));
        assert!(json.contains("MAKANAN_PANGAN_JAMUAN"));
        assert!(json.contains("ARSITEKTUR_RUANG_NAGARI"));
        assert!(json.contains("DAUR_HIDUP_PERHELATAN"));
        assert!(json.contains("BUSANA_TEKSTIL_SENJATA"));
        assert!(json.contains("MARITIM_PERTANIAN_NAFKAH"));
        assert!(json.contains("KESENIAN_PERMAINAN_BUDAYA"));
        assert!(json.contains("\"places_registry\""));
        assert!(json.contains("CC-BY-4.0"));
        assert!(json.contains("POPULASI_SIPIL_NAGARI"));
        assert!(json.contains("GARNISUN_MILITER_VOC"));
    }
}
