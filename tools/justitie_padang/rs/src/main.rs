use std::fs;
use std::path::{Path, PathBuf};

const BANNED_OVERCLAIMS: &[&str] = &[
    "terbukti",
    "dikonfirmasi",
    "terkonfirmasi",
    "mengonfirmasi",
    "membuktikan",
    "mutlak",
];

fn validate_bundle_str(raw: &str) -> Result<(), String> {
    let low = raw.to_lowercase();
    for word in BANNED_OVERCLAIMS {
        if low.contains(word) {
            return Err(format!("Banned overclaim token found: {}", word));
        }
    }
    for required in &[
        "\"novelty_thesis\"",
        "\"RVJ-1717-LEMANIRE\"",
        "\"RUJUKAN_BUKU_SEKUNDER\"",
        "\"RVJ-1757-SILAMEH\"",
        "\"HTR_DIVERIFIKASI_PENELITI\"",
        "\"RVJ-PENAL-MOLLA-TIMOR\"",
        "NA 7620_0151",
        "16 Juli 1753",
        "\"glossary\"",
        "\"institutions\"",
        "\"execution_sites\"",
        "\"sunburst_tree\"",
        "\"morality_lifecycle\"",
    ] {
        if !raw.contains(required) {
            return Err(format!("Missing required contract marker: {}", required));
        }
    }
    Ok(())
}

fn default_bundle_path() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../out/justitie_bundle.json")
}

fn main() {
    let path = default_bundle_path();
    let raw = fs::read_to_string(&path)
        .unwrap_or_else(|e| panic!("Failed to read {}: {}", path.display(), e));
    match validate_bundle_str(&raw) {
        Ok(()) => println!("OK: justitie_bundle.json validated ({} bytes, 0 overclaims)", raw.len()),
        Err(err) => {
            eprintln!("VALIDATION FAILED: {}", err);
            std::process::exit(1);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validates_repo_justitie_bundle() {
        let path = default_bundle_path();
        let raw = fs::read_to_string(&path).expect("justitie_bundle.json must exist");
        validate_bundle_str(&raw).expect("justitie_bundle.json must pass integrity & epistemic checks");
    }

    #[test]
    fn rejects_overclaim_tokens() {
        let bad = r#"{"summary": "Ini terbukti mutlak benar"}"#;
        assert!(validate_bundle_str(bad).is_err());
    }
}
