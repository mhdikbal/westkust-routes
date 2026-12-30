//! Gerbang Epistemik compile-time untuk Ranji 3D v2.
use crate::json_mini::Json;

const BANNED_OVERCLAIM: &[&str] = &[
    "terbukti", "dikonfirmasi", "terkonfirmasi", "mengonfirmasi",
    "membuktikan", "mutlak", "tuntas", "htr_unchecked",
];

fn has_overclaim(text: &str) -> Option<&'static str> {
    let lower = text.to_lowercase()
        .replace("belum terbukti", " ")
        .replace("belum membuktikan", " ")
        .replace("tidak membuktikan", " ")
        .replace("bukan penyatuan", " ");
    for &w in BANNED_OVERCLAIM {
        if lower.contains(w) {
            return Some(w);
        }
    }
    None
}

pub fn validate_bundle(root: &Json) -> Result<(), String> {
    let holders = root.get("holders").and_then(|v| v.as_arr()).ok_or("holders missing")?;
    for h in holders {
        let hid = h.get("holder_id").and_then(|v| v.as_str()).unwrap_or("?");
        let kind = h.get("holder_kind").and_then(|v| v.as_str()).unwrap_or("");
        if kind == "EUROPEAN_BESTOWED" {
            return Err(format!("E_EPIS_EURO: {hid} tidak boleh masuk pohon holders"));
        }
        let st = h.get("identity_status").and_then(|v| v.as_str()).unwrap_or("");
        if st != "UNRESOLVED" {
            return Err(format!("E_EPIS_ID: {hid} berstatus {st}, harus UNRESOLVED"));
        }
    }

    let voc_ex = root.get("voc_excluded").and_then(|v| v.as_arr()).ok_or("voc_excluded missing")?;
    if voc_ex.len() != 3 {
        return Err(format!("E_EPIS_VOC: voc_excluded harus 3, ditemukan {}", voc_ex.len()));
    }

    let edges = root.get("edges").and_then(|v| v.as_arr()).ok_or("edges missing")?;
    for e in edges {
        let eid = e.get("edge_id").and_then(|v| v.as_str()).unwrap_or("?");
        let kind = e.get("edge_kind").and_then(|v| v.as_str()).unwrap_or("");
        let caution = e.get("caution").and_then(|v| v.as_str()).unwrap_or("");
        if kind == "TITLE_CHAIN" && !caution.to_lowercase().contains("bukan suksesi") {
            return Err(format!("E_EPIS_CHAIN: {eid} wajib mencantumkan 'bukan suksesi'"));
        }
    }

    let chapters = root.get("tour_chapters").and_then(|v| v.as_arr()).ok_or("tour_chapters missing")?;
    for ch in chapters {
        let title = ch.get("title").and_then(|v| v.as_str()).unwrap_or("");
        let summary = ch.get("summary").and_then(|v| v.as_str()).unwrap_or("");
        if let Some(bad) = has_overclaim(title).or_else(|| has_overclaim(summary)) {
            return Err(format!("E_EPIS_OVERCLAIM: kata terlarang '{bad}' pada tour_chapters"));
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::json_mini::parse;

    #[test]
    fn rejects_overclaim_and_european_bestowed() {
        assert_eq!(has_overclaim("Ini terbukti pasti"), Some("terbukti"));
        assert_eq!(has_overclaim("Kesamaan ejaan belum terbukti"), None);
        let bad = parse(r#"{"holders":[{"holder_id":"H:X","holder_kind":"EUROPEAN_BESTOWED","identity_status":"UNRESOLVED"}],"voc_excluded":[1,2,3],"edges":[],"tour_chapters":[]}"#).unwrap();
        assert!(validate_bundle(&bad).is_err());
    }
}
