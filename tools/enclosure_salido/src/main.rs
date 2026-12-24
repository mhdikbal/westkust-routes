mod csv_json;
mod model;
mod server;

use model::{build_export_json, load_dataset, resolve_repo_root, validate_dataset};
use std::env;
use std::fs;
use std::path::PathBuf;
use std::process;

fn print_usage() {
    eprintln!(
        "Usage:\n  enclosure_salido validate [--root <path>]\n  enclosure_salido export [--root <path>] [--out <path>]\n  enclosure_salido serve [--bind 127.0.0.1:8092] [--root <path>]"
    );
}

fn parse_flag<'a>(args: &'a [String], flag: &str) -> Option<&'a str> {
    args.windows(2)
        .find(|w| w[0] == flag)
        .map(|w| w[1].as_str())
}

fn run() -> Result<(), String> {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 {
        print_usage();
        return Err("Missing subcommand".to_string());
    }
    let cmd = args[1].as_str();
    let root_arg = parse_flag(&args[2..], "--root").map(PathBuf::from);
    let root = resolve_repo_root(root_arg.as_deref())?;

    let ds = load_dataset(&root)?;
    if let Err(errs) = validate_dataset(&ds, &root) {
        return Err(format!("Validation failed ({} issues):\n- {}", errs.len(), errs.join("\n- ")));
    }

    match cmd {
        "validate" => {
            println!(
                "VALID OK: {} evidence rows across 6 layers, {} ship manifests, {} Hagerdal claims, {} 4-layer settlement cases, {} Raad verdicts, {} VOC misconduct cases, {} payroll ledger rows, {} HTR/GT packets, {} NA inventories, {} mine economics rows.",
                ds.evidence.len(),
                ds.ship_manifests.len(),
                ds.claims.len(),
                ds.settlement_cases.len(),
                ds.raad_verdicts.len(),
                ds.voc_misconduct.len(),
                ds.payroll_ledgers.len(),
                ds.htr_packets.len(),
                ds.inventory_matrix.len(),
                ds.mine_economics.len()
            );
            Ok(())
        }
        "export" => {
            let out_path = parse_flag(&args[2..], "--out")
                .map(PathBuf::from)
                .unwrap_or_else(|| root.join("tools/enclosure_salido/web/data/enclosure_data.json"));
            if let Some(parent) = out_path.parent() {
                fs::create_dir_all(parent).map_err(|e| e.to_string())?;
            }
            let payload = build_export_json(&ds).to_pretty_string();
            fs::write(&out_path, payload).map_err(|e| format!("Failed writing {}: {}", out_path.display(), e))?;
            let glossary_src = root.join("data/research/enclosure_salido/wnt_salido_glossary.json");
            let glossary_dst = root.join("tools/enclosure_salido/web/data/wnt_salido_glossary.json");
            if glossary_src.exists() {
                fs::copy(&glossary_src, &glossary_dst)
                    .map_err(|e| format!("Failed copying glossary: {}", e))?;
            }
            println!("Wrote {} (+ wnt_salido_glossary.json)", out_path.display());
            Ok(())
        }
        "serve" => {
            let bind_addr = parse_flag(&args[2..], "--bind").unwrap_or("127.0.0.1:8092");
            let web_dir = root.join("tools/enclosure_salido/web");
            let payload = build_export_json(&ds).to_pretty_string();
            let glossary_payload = fs::read_to_string(
                root.join("data/research/enclosure_salido/wnt_salido_glossary.json"),
            )
            .unwrap_or_else(|_| r#"{"dutch_wnt_entries":[],"non_wnt_german_and_technical_terms":[]}"#.to_string());
            server::serve(bind_addr, web_dir, payload, glossary_payload)
        }
        _ => {
            print_usage();
            Err(format!("Unknown subcommand: {}", cmd))
        }
    }
}

fn main() {
    if let Err(e) = run() {
        eprintln!("Error: {}", e);
        process::exit(1);
    }
}
