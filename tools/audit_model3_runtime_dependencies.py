#!/usr/bin/env python3
"""Read-only runtime dependency audit for six Model 3 ledger metadata fields."""
from __future__ import annotations
import argparse, csv, hashlib, json, re, subprocess
from collections import Counter
from pathlib import Path
from datetime import datetime, timezone

FIELDS = ["classification","material_claim","priority","materiality_basis","provenance_gap","next_remediation"]
RUNTIME_EXT = {".py",".r",".R",".ipynb",".js",".ts",".tsx",".jsx",".sh",".bash",".zsh",".yaml",".yml",".toml",".json",".sql"}
DOC_EXT = {".md",".txt",".rst",".csv"}
IGNORE_DIRS = {".git","node_modules",".venv","venv","dist","build","__pycache__",".pytest_cache",".mypy_cache"}
RUNTIME_HINTS = re.compile(r"(src|lib|app|pipeline|loader|runtime|model|hawkes|simulation|likelihood|optimizer|residual|exposure|cli|config|test|notebook)", re.I)
DOC_HINTS = re.compile(r"(docs?|report|audit|manifest|provenance|remediation|adjudication)", re.I)

def sha(path: Path) -> str:
    h=hashlib.sha256(); h.update(path.read_bytes()); return h.hexdigest()

def context(lines, n, radius=2):
    lo=max(0,n-radius); hi=min(len(lines),n+radius+1)
    return "\n".join(f"{i+1}: {lines[i].rstrip()}" for i in range(lo,hi))

def classify(path: Path, text: str, line: str) -> tuple[str,str]:
    p=str(path)
    if path.suffix in DOC_EXT or DOC_HINTS.search(p): return "DOCUMENTATION_ONLY","Path/extension indicates documentation or audit artifact"
    if path.suffix == ".ipynb": return "POTENTIAL_RUNTIME","Notebook reference requires cell-level review"
    if path.suffix in RUNTIME_EXT or RUNTIME_HINTS.search(p):
        if re.search(r"(read_csv|DictReader|pandas|DataFrame|schema|column|field|\[|get\(|select|filter|groupby|merge|join|argparse|config)", line, re.I):
            return "RUNTIME_CONSUMPTION_CANDIDATE","Executable/config context appears to read or transform the field"
        return "POTENTIAL_RUNTIME","Executable file reference requires adjudication"
    return "UNCLASSIFIED","No deterministic path classification"

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--repo",required=True); ap.add_argument("--output-dir",required=True)
    ap.add_argument("--expected-head",default="76fc01db3ccfd35e1881c75093ea458ff917526a")
    args=ap.parse_args(); repo=Path(args.repo).resolve(); out=Path(args.output_dir).resolve(); out.mkdir(parents=True,exist_ok=True)
    head=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()
    dirty=subprocess.check_output(["git","-C",str(repo),"status","--porcelain","--untracked-files=no"],text=True).strip()
    if head != args.expected_head: raise SystemExit("MODEL3_RUNTIME_DEPENDENCY_AUDIT_BLOCKED_HEAD_MISMATCH")
    if dirty: raise SystemExit("MODEL3_RUNTIME_DEPENDENCY_AUDIT_BLOCKED_DIRTY_TRACKED_WORKTREE")
    hits=[]
    for path in repo.rglob("*"):
        if not path.is_file() or any(x in IGNORE_DIRS for x in path.parts): continue
        if path.suffix not in RUNTIME_EXT|DOC_EXT: continue
        try: text=path.read_text(encoding="utf-8",errors="strict")
        except Exception: continue
        lines=text.splitlines()
        for field in FIELDS:
            for m in re.finditer(rf"(?<![A-Za-z0-9_]){re.escape(field)}(?![A-Za-z0-9_])",text):
                n=text.count("\n",0,m.start()); cls,reason=classify(path.relative_to(repo),text,lines[n] if n<len(lines) else "")
                hits.append({"field":field,"path":str(path.relative_to(repo)),"line":n+1,"classification":cls,"reason":reason,"context":context(lines,n),"researcher_decision":"","decision_rationale":"","authorized_action":""})
    counts=Counter(x["classification"] for x in hits)
    runtime=[x for x in hits if x["classification"] in {"RUNTIME_CONSUMPTION_CANDIDATE","POTENTIAL_RUNTIME","UNCLASSIFIED"}]
    field_gate={f:int(not any(x for x in runtime if x["field"]==f)) for f in FIELDS}
    g=1
    for v in field_gate.values(): g*=v
    status="MODEL3_SIX_FIELD_RUNTIME_DEPENDENCY_AUDIT_PASS" if g else "MODEL3_SIX_FIELD_RUNTIME_DEPENDENCY_AUDIT_REQUIRES_ADJUDICATION"
    cols=["field","path","line","classification","reason","context","researcher_decision","decision_rationale","authorized_action"]
    with (out/"MODEL3_SIX_FIELD_RUNTIME_DEPENDENCY_HITS.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(hits)
    with (out/"MODEL3_SIX_FIELD_RUNTIME_ADJUDICATION_LEDGER.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(runtime)
    summary={"generated_utc":datetime.now(timezone.utc).isoformat(),"status":status,"head":head,"hit_counts":dict(counts),"runtime_or_unresolved_hits":len(runtime),"field_gates":field_gate,"G_independence":g,"implementation_entry":"READY_FOR_RESEARCHER_AUTHORIZATION" if g else "NOT_AUTHORIZED"}
    (out/"MODEL3_SIX_FIELD_RUNTIME_DEPENDENCY_SUMMARY.json").write_text(json.dumps(summary,indent=2)+"\n")
    report="# Model 3 Six-Field Runtime Dependency Audit\n\n"+f"**Status:** `{status}`\n\n```text\n"+"\n".join(f"G_{k}={v}" for k,v in field_gate.items())+f"\nG_independence={g}\n```\n\nRuntime or unresolved hits: {len(runtime)}.\n"
    (out/"MODEL3_SIX_FIELD_RUNTIME_DEPENDENCY_REPORT.md").write_text(report)
    manifest={p.name:sha(p) for p in out.iterdir() if p.is_file()}
    (out/"SHA256_MANIFEST.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps(summary,indent=2)); return 0 if g else 10
if __name__=="__main__": raise SystemExit(main())
