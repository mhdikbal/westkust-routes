mod epistemic;
mod json_mini;
mod layout3d;

use json_mini::{parse, write_compact, Json};
use layout3d::{year_to_y, CellCounter};
use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};

fn round2(x: f64) -> f64 {
    (x * 100.0).round() / 100.0
}

fn copy_dir_recursive(src: &Path, dst: &Path) -> std::io::Result<()> {
    fs::create_dir_all(dst)?;
    for entry in fs::read_dir(src)? {
        let entry = entry?;
        let sp = entry.path();
        let dp = dst.join(entry.file_name());
        if sp.is_dir() {
            copy_dir_recursive(&sp, &dp)?;
        } else {
            fs::copy(&sp, &dp)?;
        }
    }
    Ok(())
}

fn main() {
    let manifest_dir = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
    let v2_dir = manifest_dir.parent().expect("ranji_3d_v2 dir");
    let root_dir = v2_dir.parent().and_then(|p| p.parent()).expect("repo root");

    let raw_path = v2_dir.join("out/raw_unified.json");
    let raw_str = fs::read_to_string(&raw_path).unwrap_or_else(|e| panic!("cannot read {}: {e}", raw_path.display()));
    let root = parse(&raw_str).unwrap_or_else(|e| panic!("JSON parse error: {e}"));

    if let Err(err) = epistemic::validate_bundle(&root) {
        eprintln!("EPISTEMIC GATE FAILED: {err}");
        std::process::exit(1);
    }

    let polities_in = root.get("polities").and_then(|v| v.as_arr()).expect("polities");
    let mut polity_pos: BTreeMap<String, (f64, f64)> = BTreeMap::new();
    let mut polities_out = Vec::new();
    for p in polities_in {
        let pid = p.get("polity_id").and_then(|v| v.as_str()).unwrap_or("");
        let px = p.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let pz = p.get("z").and_then(|v| v.as_f64()).unwrap_or(0.0);
        polity_pos.insert(pid.to_string(), (px, pz));
        polities_out.push(p.clone());
    }

    let holders_in = root.get("holders").and_then(|v| v.as_arr()).expect("holders");
    let mut cells = CellCounter::new();
    let mut holders_compact = Vec::with_capacity(holders_in.len());

    for h in holders_in {
        let pid = h.get("place_id").and_then(|v| v.as_str()).unwrap_or("PLACE:UMUM");
        let y0 = h.get("y0").and_then(|v| v.as_i64()).unwrap_or(1663) as i32;
        let (px, pz) = polity_pos.get(pid).copied().unwrap_or((0.0, 14.0));
        let (ox, oz) = cells.next_offset(pid, y0);
        let y3d = round2(year_to_y(y0));
        let b = h.get("betweenness_nx").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let s = round2((1.0 + b * 120.0).min(2.6));

        let mut obj = BTreeMap::new();
        obj.insert("id".into(), h.get("holder_id").cloned().unwrap());
        obj.insert("l".into(), h.get("display_label").cloned().unwrap());
        obj.insert("r".into(), h.get("role_class").cloned().unwrap());
        obj.insert("k".into(), h.get("holder_kind").cloned().unwrap());
        obj.insert("e".into(), h.get("epistemic_layer").cloned().unwrap());
        obj.insert("p".into(), Json::Str(pid.to_string()));
        obj.insert("y0".into(), Json::Num(y0 as f64));
        obj.insert("y1".into(), h.get("y1").cloned().unwrap());
        obj.insert("lod".into(), h.get("lod_tier").cloned().unwrap());
        obj.insert("x".into(), Json::Num(round2(px + ox)));
        obj.insert("y".into(), Json::Num(y3d));
        obj.insert("z".into(), Json::Num(round2(pz + oz)));
        obj.insert("s".into(), Json::Num(s));
        obj.insert("b".into(), Json::Num(b));
        if let Some(tl) = h.get("title_line_id") {
            if !matches!(tl, Json::Null) {
                obj.insert("tl".into(), tl.clone());
            }
        }
        holders_compact.push(Json::Obj(obj));
    }

    let era_strata = Json::Arr(vec![
        Json::Obj(BTreeMap::from([("id".into(), Json::Str("I".into())), ("label".into(), Json::Str("I. 1600–1664 · Kuasa Aceh & Awal Pesisir".into())), ("y_min".into(), Json::Num(1600.0)), ("y_max".into(), Json::Num(1664.0)), ("y3d".into(), Json::Num(round2(year_to_y(1664)))), ("color".into(), Json::Str("#94a3b8".into()))])),
        Json::Obj(BTreeMap::from([("id".into(), Json::Str("II".into())), ("label".into(), Json::Str("II. 1665–1704 · Warisan Panglima & Klaim Keyser".into())), ("y_min".into(), Json::Num(1665.0)), ("y_max".into(), Json::Num(1704.0)), ("y3d".into(), Json::Num(round2(year_to_y(1704)))), ("color".into(), Json::Str("#f59e0b".into()))])),
        Json::Obj(BTreeMap::from([("id".into(), Json::Str("III".into())), ("label".into(), Json::Str("III. 1705–1764 · Regen VOC × Dewan Penghulu".into())), ("y_min".into(), Json::Num(1705.0)), ("y_max".into(), Json::Num(1764.0)), ("y3d".into(), Json::Num(round2(year_to_y(1764)))), ("color".into(), Json::Str("#3b82f6".into()))])),
        Json::Obj(BTreeMap::from([("id".into(), Json::Str("IV".into())), ("label".into(), Json::Str("IV. 1765–1799 · Senja VOC & Akhir Abad ke-18".into())), ("y_min".into(), Json::Num(1765.0)), ("y_max".into(), Json::Num(1799.0)), ("y3d".into(), Json::Num(round2(year_to_y(1799)))), ("color".into(), Json::Str("#a855f7".into()))])),
    ]);

    let mut core = BTreeMap::new();
    core.insert("meta".into(), root.get("meta").cloned().unwrap());
    core.insert("era_strata".into(), era_strata);
    core.insert("polities".into(), Json::Arr(polities_out));
    core.insert("holders".into(), Json::Arr(holders_compact));
    core.insert("voc_excluded".into(), root.get("voc_excluded").cloned().unwrap());
    core.insert("edges".into(), root.get("edges").cloned().unwrap());
    core.insert("analytics".into(), root.get("analytics").cloned().unwrap());
    core.insert("tour_chapters".into(), root.get("tour_chapters").cloned().unwrap());

    let mut core_json = String::new();
    write_compact(&Json::Obj(core), &mut core_json);

    let out_core = v2_dir.join("out/scene_core.json");
    let shards_dir = v2_dir.join("out/shards");
    fs::create_dir_all(&shards_dir).unwrap();
    fs::write(&out_core, core_json.as_bytes()).unwrap();

    // Tulis shard per wilayah
    let shards_raw = root.get("shards_raw").and_then(|v| v.as_obj()).expect("shards_raw");
    let mut shard_count = 0usize;
    for (pid, shard_val) in shards_raw {
        let slug = pid.trim_start_matches("PLACE:").to_lowercase();
        let mut s_str = String::new();
        write_compact(shard_val, &mut s_str);
        fs::write(shards_dir.join(format!("{slug}.json")), s_str.as_bytes()).unwrap();
        shard_count += 1;
    }

    // Sinkronkan ke web/public/data/ dan vendor/three/
    let pub_data = v2_dir.join("web/public/data");
    fs::create_dir_all(pub_data.join("shards")).unwrap();
    fs::copy(&out_core, pub_data.join("scene_core.json")).unwrap();
    copy_dir_recursive(&shards_dir, &pub_data.join("shards")).unwrap();

    let vendor_src = root_dir.join("tools/adat_viz/vendor/three");
    let vendor_dst = v2_dir.join("web/public/vendor/three");
    if vendor_src.exists() {
        copy_dir_recursive(&vendor_src, &vendor_dst).unwrap();
    }

    println!(
        "OK: scene_core.json = {} bytes ({:.1} KB), shards = {}",
        core_json.len(),
        (core_json.len() as f64) / 1024.0,
        shard_count
    );
}
