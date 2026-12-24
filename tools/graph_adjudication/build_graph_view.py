"""Adjudication-aware graph view emitter (decision-independent foundation, G5/G6 contracts 182-183).

Reads (read-only): tracked person-place projection, place registry (R1), edge-status overlay (R2),
and the adjudication state files. Emits one view dictionary for the UI. It never writes into the repo.
Identity status and relation status are separate fields. Researcher decisions (RESEARCHER_DECISIONS_G6.csv)
are the only thing that may change them; they are applied only when decisions_csv is passed (opt-in), and the model never fills reviewed_by.
"""
import copy
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0, str(ROOT / "tools"))
from place_registry import registry as R, edge_status as ES  # noqa: E402

ADJ = ROOT / "data/research/graph/adjudication"
PROJ = ROOT / "data/research/graph/person_place_graph_projection.json"
MAX_UNFOCUSED = 40
RELATION_STATES = {"RELATION_SUPPORTED", "RELATION_PARTIALLY_SUPPORTED", "RELATION_UNSUPPORTED", "RELATION_NOT_TESTABLE", "RELATION_NOT_REVIEWED"}
ID_STYLE = {"CONFIRMED_IDENTITY": "border-solid", "STRONG_CANDIDATE": "marker-amber", "WEAK_CANDIDATE": "marker-violet-muted", "DEFERRED_UNRESOLVED": "marker-gray", "SPLIT_RESULT": "marker-split", "REJECTED_NO_EDGE": "marker-red-audit"}
REL_STYLE = {"RELATION_SUPPORTED": "line-solid", "RELATION_PARTIALLY_SUPPORTED": "line-dashdot", "RELATION_UNSUPPORTED": "line-red-audit", "RELATION_NOT_TESTABLE": "line-dotted-gray", "RELATION_NOT_REVIEWED": "line-dashed-light"}
PROJ_STATUS = {"STRONG_CANDIDATE": "STRONG_CANDIDATE", "WEAK_CANDIDATE": "WEAK_CANDIDATE", "DEFERRED_UNRESOLVED": "UNRESOLVED", "SPLIT_RESULT": "SPLIT_COMPLETED"}
LAYER_DEF = [
    ("CONFIRMED_AND_REVIEWED", "Disahkan dan ditinjau", None, "Identitas terkonfirmasi peneliti dan hubungan yang ditinjau peneliti."),
    ("STRONG_CANDIDATES", "Kandidat kuat", "STRONG_CANDIDATE", "Hipotesis identitas dengan bukti paling lengkap; bukan identitas terkonfirmasi."),
    ("WEAK_CANDIDATES", "Kandidat lemah", "WEAK_CANDIDATE", "Hipotesis identitas dengan bukti terbatas atau bertentangan."),
    ("UNRESOLVED_QUEUE", "Antrean belum terselesaikan", "DEFERRED_UNRESOLVED", "Kandidat ditangguhkan; setiap baris punya alasan penghambat dan tindakan bukti berikutnya."),
    ("SPLIT_IDENTITIES", "Hasil pemisahan identitas", "SPLIT_RESULT", "Dua identitas hasil pemisahan, dipertahankan terpisah."),
    ("REJECTED_AUDIT_ONLY", "Ditolak (hanya audit)", "REJECTED_NO_EDGE", "Pasangan ditolak dan sisi yang ditolak; tidak membentuk sisi historis."),
]
EMPTY_MESSAGE = ("Belum ada identitas dan hubungan historis yang telah disahkan untuk tampilan ini. "
                 "Gunakan lapisan kandidat untuk meninjau bukti, bukan sebagai representasi jaringan historis final.")
CANDIDATE_WARNING = ("Mode kandidat menampilkan hipotesis identitas dan hubungan yang belum disahkan. "
                     "Garis pada mode ini tidak boleh dibaca sebagai jaringan historis final.")


def _load(name):
    return json.loads((ADJ / name).read_text(encoding="utf-8"))


GRAPH_DOMAINS = {"GRAPH_IDENTITY", "GRAPH_SPLIT_MERGE"}
RELATION_DECISIONS = {"RELATION_SUPPORTED", "RELATION_PARTIALLY_SUPPORTED", "RELATION_UNSUPPORTED", "RELATION_NOT_TESTABLE", "DEFER"}
EXPLICIT = "EXPLICIT_RESEARCHER_DECISION"


def load_relation_decisions(path):
    """Return ({edge_id: row}, ignored_counts) for explicit GRAPH_RELATION decisions."""
    applied, ignored = {}, {}
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r.get("decision_domain") != "GRAPH_RELATION":
                continue
            dec = (r.get("researcher_decision") or "").strip()
            if not dec:
                continue
            if r.get("authority_status") != EXPLICIT:
                ignored["NOT_EXPLICIT"] = ignored.get("NOT_EXPLICIT", 0) + 1
            elif dec not in RELATION_DECISIONS:
                ignored["UNSUPPORTED_RELATION_DECISION"] = ignored.get("UNSUPPORTED_RELATION_DECISION", 0) + 1
            else:
                applied[r["target_id"]] = r
    return applied, ignored


def load_decisions(path):
    """Return ({target_id: row}, ignored_counts). Only explicit researcher decisions on identity/split rows with ACCEPT/MODIFY apply."""
    applied, ignored = {}, {}
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if not (r.get("researcher_decision") or "").strip():
                continue
            if r.get("authority_status") != EXPLICIT:
                reason = "NOT_EXPLICIT"
            elif r["decision_domain"].startswith("PB10"):
                reason = "NOT_GRAPH_SCOPE"
            elif r["decision_domain"] not in GRAPH_DOMAINS:
                reason = "UNSUPPORTED_DOMAIN"
            elif r["researcher_decision"] not in ("ACCEPT", "MODIFY"):
                reason = "UNSUPPORTED_DECISION"
            else:
                applied[r["target_id"]] = r
                continue
            ignored[reason] = ignored.get(reason, 0) + 1
    return applied, ignored


def build_view(decisions_csv=None, apply_relations=False):
    proj = json.loads(PROJ.read_text(encoding="utf-8"))
    ident = copy.deepcopy(_load("identity_state.json"))
    decisions, ignored = load_decisions(decisions_csv) if decisions_csv else ({}, {})
    rel_decisions, rel_ignored = (load_relation_decisions(decisions_csv) if (decisions_csv and apply_relations) else ({}, {}))
    effects = _load("decision_effects.json")["modify"]
    flags = {}  # candidate_id -> extra node fields from decisions
    for cid, r in decisions.items():
        if cid not in ident:
            continue
        prop, dec = ident[cid]["model_proposal"], r["researcher_decision"]
        f = flags.setdefault(cid, {})
        if dec == "ACCEPT" and prop == "PROMOTE_TO_STRONG":
            ident[cid]["identity_status"] = "STRONG_CANDIDATE"
        elif dec == "ACCEPT" and prop in ("PROPOSE_SPLIT", "SPLIT"):
            f["split_decision"] = "ACCEPTED_NOT_YET_APPLIED"
        elif dec == "MODIFY" and cid in effects:
            other = effects[cid]["same_person_candidate_of"]
            f["same_person_candidate_of"] = other
            flags.setdefault(other, {})["same_person_candidate_of"] = cid
    relst = _load("relation_state.json")
    locs = _load("locator_corrections.json")
    reg = R.load_registry()
    ov = ES.load_overlay()
    pid = reg.place["place_id"]
    legacy = {m["legacy_node_id"] for m in reg.legacy}
    inactive = {r["edge_id"]: r for r in ov["records"] if not r["active_in_historical_graph"]}
    labels = proj["status_labels_id"]

    nodes = []
    placed = False
    for n in copy.deepcopy(proj["layer_b_nodes"]):
        n.update(default_visibility=False, reviewed_by=None, reviewed_at=None)
        if n["kind"] == "ACTOR":
            st = ident[n["key"]]["identity_status"] if n["key"] in ident else None
            if st is None:  # deprecated split parents: lineage only
                n.update(identity_status="SPLIT_PARENT_DEPRECATED", evidence_status="SPLIT_LINEAGE_ONLY")
            else:
                i = ident[n["key"]]
                n.update(identity_status=st, evidence_status=i["evidence_status"], blocking_reason=i["blocking_reason"], next_evidence_action=i["next_evidence_action"],
                         projection_status=PROJ_STATUS[st], status_label=labels[PROJ_STATUS[st]])
        else:
            if n["key"] in legacy:
                if placed:
                    continue
                placed = True
                n.update(key=pid, label=reg.place["canonical_label"], identity_status="CANONICAL_PLACE", evidence_status="REGISTERED", projection_status="CANONICAL_PLACE",
                         status_label="Tempat kanonik (terdaftar)", unresolved=False, source_variants=[v["source_form"] for v in reg.variants], legacy_nodes=sorted(legacy))
            else:
                n.update(identity_status="UNRESOLVED_PLACE_CANDIDATE", evidence_status="REGISTRY_ROW_PENDING", status_label="Tempat belum terdaftar", source_variants=[])
                if n["key"] == "TOPONYM:TP-X9ED3CE91AF07DA":
                    n["evidence_status"] = "REQUIRES_SEPARATE_ADJUDICATION"
        nodes.append(n)

    glosses = _load("researcher_glosses.json")["glosses"]
    for n in nodes:
        for g in glosses:
            if n["kind"] == g.get("applies_to_kind", "ACTOR") and g["applies_to_label_contains"] in n["label"] and (not g.get("applies_to_label_prefixes") or n["label"].startswith(tuple(g["applies_to_label_prefixes"]))):
                n["researcher_gloss"] = dict(gloss=g["gloss"], source_forms=g["source_forms"], researcher_stated_variants=g["researcher_stated_variants"],
                                             authority=g["authority"], effect=g["effect"], identity_confirmed=g["identity_confirmed"], gloss_kind=g.get("gloss_kind"))

    tl = _load("title_lines.json")
    member_of = {cid: t for t in tl["title_lines"] for cid in t["member_candidates"]}
    for n in nodes:
        if n["key"] in member_of:
            t = member_of[n["key"]]
            n["title_line_id"] = t["title_line_id"]
            n["title_line_summary"] = {k: t[k] for k in ("label", "attestation_count", "first_year", "last_year", "roles_by_period", "alias_statements", "succession_hints", "location_status") if k in t}
            if "exonym_origin" in t:
                n["title_line_summary"]["exonym_origin"] = t["exonym_origin"]
    for n in nodes:
        r = decisions.get(n["key"])
        if r:
            n["researcher_decision"] = dict(decision_id=r["decision_id"], decision=r["researcher_decision"], decided_at=r["researcher_decision_date"],
                                            identifier=r["researcher_identifier"], note=r["researcher_note"], basis=r["researcher_evidence_locator"])
            n.update(reviewed_by=r["researcher_identifier"], reviewed_at=r["researcher_decision_date"])
        n.update(flags.get(n["key"], {}))

    edges, audit = [], []
    for e in copy.deepcopy(proj["layer_b_edges"]):
        r = relst.get(e["edge_id"])
        lc = locs.get(e["edge_id"])
        co = r["co_occurrence_only"] if r else (e["edge_kind"] == "PERSON_PLACE_CANDIDATE")
        e.update(relation_status="RELATION_NOT_REVIEWED", model_proposed_relation_status=r["model_proposed_relation_status"] if r else "RELATION_NOT_REVIEWED",
                 co_occurrence_only=co, relation_basis=r["model_basis"] if r else None, corrected_locator=lc["verified_locator"] if lc else None,
                 locator_correction_id=lc["correction_id"] if lc else None, reviewed_by=None, reviewed_at=None, default_visibility=False,
                 evidence_status="LOCATOR_CORRECTED" if lc else ("MISSING_SOURCE" if e["edge_id"] == "PP-000097" else ("CO_OCCURRENCE_ONLY" if co else "LOCATOR_AS_RECORDED")),
                 evidence_class="MODEL_INFERENCE", edge_active=True, edge_status=e["projection_status"])
        rd = rel_decisions.get(e["edge_id"])
        if rd:
            rdec = rd["researcher_decision"].strip()
            e["reviewed_by"] = rd["researcher_identifier"]
            e["reviewed_at"] = rd["researcher_decision_date"]
            e["researcher_relation_decision_id"] = rd["decision_id"]
            e["researcher_relation_note"] = rd["researcher_note"]
            if rdec == "DEFER":
                e["relation_deferred"] = True
            else:
                e["relation_status"] = rdec
            if rdec == "RELATION_UNSUPPORTED":
                e.update(edge_active=False, edge_status="REJECTED_UNSUPPORTED", adjudication_disposition="RELATION_UNSUPPORTED",
                         rejection_reason=rd.get("researcher_note") or "Ditolak pada tinjauan relasi G6")
                audit.append(e)
                continue
        if e["edge_id"] in inactive:
            e.update(edge_active=False, edge_status=inactive[e["edge_id"]]["edge_status"], adjudication_disposition=inactive[e["edge_id"]]["adjudication_disposition"],
                     rejection_reason=inactive[e["edge_id"]]["rejection_reason"])
            audit.append(e)
            continue
        if e["target"] in legacy:
            e["target"] = pid
        edges.append(e)

    audit_nodes = []
    seen_keys = {n["key"] for n in nodes}
    for e in audit:
        for k in (e["source"], e["target"]):
            if k not in seen_keys:
                src = next(x for x in proj["layer_b_nodes"] if x["key"] == k)
                audit_nodes.append(dict(copy.deepcopy(src), identity_status="LEGACY_VARIANT_NODE", evidence_status="AUDIT_ONLY", projection_status="CANDIDATE_PLACE_MENTION",
                                        status_label="Simpul lama (varian sumber), hanya audit", default_visibility=False, reviewed_by=None, reviewed_at=None))
                seen_keys.add(k)
    inv = []
    for cid, i in sorted(ident.items()):
        inv.append(dict(candidate_id=cid, display_label=i["display_label"], identity_status=i["identity_status"], evidence_status=i["evidence_status"], blocking_reason=i["blocking_reason"],
                        next_evidence_action=i["next_evidence_action"], model_proposal=i["model_proposal"], researcher_decision=None, reviewed_by=None, reviewed_at=None, default_visibility=False))
        r = decisions.get(cid)
        if r:
            inv[-1].update(researcher_decision=dict(decision_id=r["decision_id"], decision=r["researcher_decision"], decided_at=r["researcher_decision_date"]),
                           reviewed_by=r["researcher_identifier"], reviewed_at=r["researcher_decision_date"], **flags.get(cid, {}))
    by_status = {}
    for r in inv:
        by_status.setdefault(r["identity_status"], set()).add(r["candidate_id"])

    layers = []
    for lid, label, st, definition in LAYER_DEF:
        core = by_status.get(st, set()) if st else set()
        if lid == "REJECTED_AUDIT_ONLY":
            es = [e for e in audit]
        elif lid == "SPLIT_IDENTITIES":
            es = [e for e in edges if e["edge_kind"] == "SPLIT_LINEAGE" and e["target"] in core]
        elif st:
            es = [e for e in edges if e["edge_kind"] != "SPLIT_LINEAGE" and (e["source"] in core or e["target"] in core)]
        else:
            es = []
        for e in es:
            e.setdefault("layer_ids", []).append(lid)
        layers.append(dict(id=lid, label=label, definition=definition, node_count=len(core), denominator=60, edge_count=len(es), requires_focus=len(es) > MAX_UNFOCUSED,
                           candidate_mode=lid != "CONFIRMED_AND_REVIEWED", edge_ids=[e["edge_id"] for e in es]))
    if apply_relations:
        rev_edges = [e for e in edges if e["relation_status"] in ("RELATION_SUPPORTED", "RELATION_PARTIALLY_SUPPORTED")]
        for e in rev_edges:
            e.setdefault("layer_ids", []).append("REVIEWED_RELATIONS")
        layers.append(dict(id="REVIEWED_RELATIONS", label="Relasi ditinjau peneliti (G6)",
                           definition="Sisi relasi yang diputuskan RELATION_SUPPORTED atau RELATION_PARTIALLY_SUPPORTED pada RESEARCHER_DECISIONS_G6.csv; status identitas ujung tetap terpisah.",
                           node_count=len({k for e in rev_edges for k in (e["source"], e["target"])}),
                           denominator=len(edges), edge_count=len(rev_edges), requires_focus=len(rev_edges) > MAX_UNFOCUSED,
                           candidate_mode=False, edge_ids=[e["edge_id"] for e in rev_edges]))
    for e in edges:
        e.setdefault("layer_ids", [])
        e["layer_id"] = e["layer_ids"][0] if e["layer_ids"] else "UNRESOLVED_QUEUE"
        if not e["layer_ids"]:
            e["layer_ids"] = [e["layer_id"]]
    for e in audit:
        e["layer_id"] = "REJECTED_AUDIT_ONLY"
    rejected = [r for r in inv if r["identity_status"] == "REJECTED_NO_EDGE"]
    n_def = len(by_status.get("DEFERRED_UNRESOLVED", ()))
    defs = dict(D=60, S=len(by_status.get("STRONG_CANDIDATE", ())), W=len(by_status.get("WEAK_CANDIDATE", ())), U=n_def + len(by_status.get("SPLIT_RESULT", ())), X=len(by_status.get("SPLIT_RESULT", ())),
                R=len(rejected), A=0, H=0, P_total=len(edges), P_valid=len(edges), candidate_filter_count=len(by_status.get("STRONG_CANDIDATE", ())) + len(by_status.get("WEAK_CANDIDATE", ())), deferred_excluding_split=n_def)
    out = dict(proj)
    out.update(layer_b_nodes=nodes, layer_b_edges=edges, definitions=defs, audit_edges=audit, audit_nodes=audit_nodes, rejected_audit=[dict(r) for r in rejected], candidate_inventory=inv, layers=layers,
               default_layer="CONFIRMED_AND_REVIEWED", empty_state_message=EMPTY_MESSAGE, candidate_warning=CANDIDATE_WARNING, max_unfocused_visible_edges=MAX_UNFOCUSED,
               title_lines=tl["title_lines"], title_lines_note=tl["note"], researcher_decisions_applied=len(decisions), researcher_decisions_ignored=ignored,
               researcher_relation_decisions_applied=len(rel_decisions), researcher_relation_decisions_ignored=rel_ignored,
               identity_styles=ID_STYLE, relation_styles=REL_STYLE,
               adjudication_notice=("Status identitas dan relasi dipisah. Semua keputusan peneliti masih kosong; usulan model tidak berstatus disahkan." if not decisions else
                                    f"Status identitas dan relasi dipisah. {len(decisions)} keputusan peneliti pada identitas/pemisahan diterapkan; identitas tetap kandidat sampai peneliti mengonfirmasinya, dan usulan model tidak berstatus disahkan."))
    out["status_labels_id"] = dict(labels, CANONICAL_PLACE="Tempat kanonik (terdaftar)")
    return out


if __name__ == "__main__":
    import sys as _s
    dest = Path(_s.argv[1])
    dest.write_text(json.dumps(build_view(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", dest)
