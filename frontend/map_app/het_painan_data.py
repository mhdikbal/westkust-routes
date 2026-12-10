"""Read-only page adapter for the frozen Painansch participation package."""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path


PACKAGE_RELATIVE = Path("outputs/painansch-contract-participation-institutional-model-v1/20261023T075117WIB")
EXPECTED_MANIFEST_SHA256 = "9c318e8de094c78a6aa3ae5a2fc0f128fa2f8a103cdc351333852379df9e9d24"
EXPECTED_MANIFEST_ENTRIES = 31
EXPECTED_COUNTS = {
    "evidence_passages": 16,
    "actors": 11,
    "candidate_loci": 19,
    "events": 5,
    "institutional_interests": 5,
    "adjudication_rows": 8,
    "proposal_nodes": 66,
    "proposal_edges": 49,
    "verified_input_packages": 30,
}


class FrozenPackageError(RuntimeError):
    """Raised when the frozen input cannot be used without guessing."""


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _read_csv(package: Path, name: str) -> list[dict[str, str]]:
    with (package / name).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _verify_package(package: Path) -> dict[str, int]:
    manifest = package / "MANIFEST.sha256"
    if not manifest.is_file():
        raise FrozenPackageError("Frozen source manifest is missing")
    actual_manifest_hash = hashlib.sha256(manifest.read_bytes()).hexdigest()
    if actual_manifest_hash != EXPECTED_MANIFEST_SHA256:
        raise FrozenPackageError("Frozen source manifest identity does not match")
    entries = []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            digest, relative = line.split("  ", 1)
        except ValueError as exc:
            raise FrozenPackageError("Frozen source manifest entry is malformed") from exc
        path = package / relative
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise FrozenPackageError("A frozen source package entry failed verification")
        entries.append(relative)
    if len(entries) != EXPECTED_MANIFEST_ENTRIES:
        raise FrozenPackageError("Frozen source manifest entry count does not match")
    status = (package / "TERMINAL_STATUS.md").read_text(encoding="utf-8")
    if "COMPLETED_WITH_DEFERRED_ROWS" not in status:
        raise FrozenPackageError("Frozen source terminal status does not match")
    return {"manifest_entries": len(entries), "verified_input_packages": len(_read_csv(package, "01_INPUT_MANIFEST_VERIFICATION.csv"))}


def load_het_painan_page_data() -> dict:
    """Transform only the verified frozen CSV/Markdown rows into page data."""
    package = _repo_root() / PACKAGE_RELATIVE
    manifest_check = _verify_package(package)
    actors = _read_csv(package, "04_ACTOR_REGISTRY.csv")
    loci = _read_csv(package, "05_LOCUS_REGISTRY.csv")
    passages = _read_csv(package, "03_EVIDENCE_PASSAGES.csv")
    source_objects = _read_csv(package, "02_SOURCE_OBJECTS.csv")
    participation = _read_csv(package, "10_CONTRACT_PARTICIPATION_MATRIX.csv")
    events = _read_csv(package, "08_EVENT_LEDGER.csv")
    interests = _read_csv(package, "09_ACTOR_LOCUS_INTEREST_LEDGER.csv")
    hypotheses = _read_csv(package, "12_RIVAL_HYPOTHESIS_MATRIX.csv")
    deferred = _read_csv(package, "15_UNRESOLVED_AND_DEFERRED.csv")
    queue = _read_csv(package, "16_RESEARCHER_ADJUDICATION_QUEUE.csv")
    nodes = _read_csv(package, "13_EVIDENCE_WEIGHTED_NODES.csv")
    edges = _read_csv(package, "14_EVIDENCE_WEIGHTED_EDGES.csv")
    input_rows = _read_csv(package, "01_INPUT_MANIFEST_VERIFICATION.csv")

    observed = {
        "evidence_passages": len(passages),
        "actors": len(actors),
        "candidate_loci": len(loci),
        "events": len(events),
        "institutional_interests": len(interests),
        "adjudication_rows": len(queue),
        "proposal_nodes": len(nodes),
        "proposal_edges": len(edges),
        "verified_input_packages": sum(row.get("verified", "").upper() == "YES" for row in input_rows),
    }
    if observed != EXPECTED_COUNTS or manifest_check["verified_input_packages"] != 30:
        raise FrozenPackageError("Frozen source row counts do not reconcile")

    passage_by_id = {row["passage_id"]: row for row in passages}
    source_by_id = {row["source_id"]: row for row in source_objects}
    actor_by_id = {row["actor_id"]: row for row in actors}
    locus_by_id = {row["locus_id"]: row for row in loci}
    participation_by_id = {row["locus_id"]: row for row in participation}
    required_formal = {"LOC-INDRAPURA", "LOC-PAINAN", "LOC-PADANG", "LOC-TIKU"}
    formal_ids = {
        row["locus_id"] for row in participation
        if row.get("explicit_party") == "1" and row.get("locus_id") in locus_by_id
    }
    if formal_ids != required_formal:
        raise FrozenPackageError("Four formal textual parties do not reconcile")
    party_passage = passage_by_id.get("P-CCLXXV-PARTIES")
    if not party_passage or not party_passage.get("locator"):
        raise FrozenPackageError("Formal party passage lacks a stable locator")

    party_order = []
    for spelling in party_passage.get("explicit_locus", "").split(";"):
        token = spelling.strip().casefold()
        matched = next((row["locus_id"] for row in loci
                        if token in {part.strip().casefold() for part in row["source_spelling"].split("/")}), None)
        if matched and matched not in party_order:
            party_order.append(matched)
    if set(party_order) != required_formal:
        raise FrozenPackageError("Formal party spellings do not map to the four recorded loci")
    formal_parties = []
    for locus_id in party_order:
        row = locus_by_id[locus_id]
        matrix = participation_by_id[locus_id]
        # source_spelling is the transcription's form; normalized labels remain secondary.
        source_label = row["source_spelling"].split("/")[0].strip()
        formal_parties.append({
            "locus_id": locus_id,
            "source_label": source_label,
            "normalized_label": row["preferred_name"],
            "participation_class": matrix["summary_class"],
            "document_id": "CCLXXV",
            "passage_id": "P-CCLXXV-PARTIES",
            "locator": party_passage["locator"],
            "representative": actor_by_id.get(matrix.get("representative", ""), {}).get("source_name", ""),
            "certainty": matrix["certainty"],
            "limitations": matrix["limitations"],
        })

    unresolved_names = {
        "LOC-BATANG_KAPAS", "LOC-BANDA_SAPULUAH", "LOC-TARUSAN", "LOC-SALIDO",
        "LOC-BARUS", "LOC-NATAL", "LOC-SILLEBAR", "LOC-AJER_HADJI",
        "LOC-SONGIBONGIN", "LOC-NAJUTTE",
    }
    defer_by_id = {row["defer_id"]: row for row in deferred}
    unresolved_loci = []
    reason_by_locus = {
        "LOC-SALIDO": defer_by_id["D2"]["specific_question"],
        "LOC-SILLEBAR": "CCXLI appears in a separate Sillebar/Bantam context; it is not CCXLII.",
        "LOC-NAJUTTE": "Implementation relation remains deferred in the frozen package.",
        "LOC-BANDA_SAPULUAH": "‘Sepuluh bandar’ is not automatically equated with this name.",
    }
    for locus_id in sorted(unresolved_names, key=lambda item: locus_by_id[item]["preferred_name"].casefold()):
        row = locus_by_id[locus_id]
        unresolved_loci.append({
            "locus_id": locus_id,
            "label": row["preferred_name"],
            "source_spelling": row["source_spelling"],
            "reason": reason_by_locus.get(locus_id, "Memerlukan pemeriksaan sumber atau adjudikasi peneliti."),
            "passage_ids": row["evidence_passage_ids"],
            "certainty": row["certainty"],
        })

    matrix_rows = []
    category_labels = {
        "formal": "Pihak formal dalam teks",
        "related": "Diwakili atau terkait perundingan",
        "affected": "Terdampak kepentingannya",
        "mentioned": "Disebut dalam sumber terkait",
        "unresolved": "Belum dapat dipastikan",
    }
    for matrix in participation:
        locus = locus_by_id[matrix["locus_id"]]
        if matrix.get("explicit_party") == "1":
            category = "formal"
        elif matrix.get("negotiation_related") == "1":
            category = "related"
        elif matrix.get("affected") == "1":
            category = "affected"
        elif matrix.get("mentioned") == "1":
            category = "mentioned"
        else:
            category = "unresolved"
        matrix_rows.append({
            "locus_id": matrix["locus_id"],
            "label": locus["preferred_name"],
            "source_spelling": locus["source_spelling"],
            "category": category,
            "category_label": category_labels[category],
            "phase": matrix["phase"],
            "representative": actor_by_id.get(matrix.get("representative", ""), {}).get("source_name", ""),
            "interests": matrix["institutional_interests"],
            # Formal-party classification is supported only by the party-listing
            # passage. Other passage associations stay in their separate relation cards.
            "passage_ids": (["P-CCLXXV-PARTIES"] if category == "formal"
                            else matrix["passage_ids"].split(";") if matrix["passage_ids"] else []),
            "certainty": matrix["certainty"],
            "limitations": matrix["limitations"],
        })
    related_loci = []
    for locus_id, relation, passage_id, summary in [
        ("LOC-TIKU", "Klaim izin perdagangan 1615", "P-ACEH-1615", "Surat memuat klaim perdagangan yang secara khusus menyebut Tiku; ini bukan bukti kontrol efektif."),
        ("LOC-PARIAMAN", "Klaim dalam surat dan instrumen HPT terpisah", "P-ACEH-1615", "Pariaman/Priaman tetap terpisah dari Paijnang/Painan."),
        ("LOC-BATAVIA", "Tempat ratifikasi", "P-CD-27JUL", "Batavia adalah lokasi ratifikasi 27 Juli 1663, bukan pihak pantai barat dalam kelas ini."),
        ("LOC-INDRAPURA", "Laporan 6 Juli; cakupan perwakilan belum selesai", "P-DR-06JUL", "Songy Pangouwers disebut dalam laporan; cakupan wakil lokal belum dipastikan."),
        ("LOC-BAYANG", "Cakupan audit terbatas", "P-DLF-BAYANG", "Paket menandai bukti Bayang sebagai coverage-limited."),
    ]:
        locus = locus_by_id[locus_id]
        passage = passage_by_id[passage_id]
        if locus_id == "LOC-INDRAPURA":
            label = "Songy Pangouwers (dalam laporan terkait)"
        else:
            label = locus["preferred_name"]
        related_loci.append({"label": label, "locus_id": locus_id, "relation": relation,
                             "summary": summary, "passage_id": passage_id,
                             "source_id": passage["source_id"], "locator": passage["locator"],
                             "certainty": locus["certainty"]})

    timeline = []
    for row in sorted(events, key=lambda event: (event.get("event_date_start", ""), event["event_id"])):
        passage = passage_by_id[row["passage_id"]]
        source = source_by_id[passage["source_id"]]
        date = row["event_date_start"]
        date_label = {"1615": "1615", "1660-08-16": "16 augustus 1660", "1663-07-06": "6 juli 1663", "1663-07-27": "27 juli 1663"}.get(date, date)
        if row["event_id"] == "EV-06JUL":
            title = "Laporan tentang tahap 6 Juli"
            explanation = "Tanggal pada rekaman ini berperan sebagai tanggal laporan; tahap ini tetap terpisah dari ratifikasi 27 Juli."
        elif row["event_id"] == "EV-COUNCIL":
            title = "Catatan dewan di Batavia"
            explanation = "Catatan dewan merupakan tahap/rekaman tersendiri dan tidak digabungkan dengan ratifikasi CCLXXV."
        elif row["event_id"] == "EV-27JUL":
            title = "Ratifikasi CCLXXV di Batavia"
            explanation = "Tindakan ratifikasi 27 Juli adalah tahap dokumen tersendiri."
        elif row["event_id"] == "EV-1660":
            title = "CCXLII: ketentuan transfer normatif"
            explanation = "Jadwal dalam kontrak adalah ketentuan normatif; bukti ini tidak menetapkan bahwa transfer selesai dilakukan."
        else:
            title = "Klaim perdagangan Aceh dalam surat"
            explanation = "Klaim izin dagang menyangkut Tiku dan Pariaman; klaim tidak sama dengan kontrol efektif atau penerimaan lokal."
        timeline.append({"event_id": row["event_id"], "title": title, "date": date_label,
                         "machine_date": date,
                         "date_role": row["date_role"], "precision": row["date_precision"],
                         "status": row["occurrence_status"], "explanation": explanation,
                         "passage_id": row["passage_id"], "source_id": passage["source_id"],
                         "source_family": source["source_family"], "locator": row["source_locator"]})

    evidence = []
    for row in passages:
        source = source_by_id.get(row["source_id"], {})
        evidence.append({
            **row,
            "source_family": source.get("source_family", ""),
            "document_title": source.get("document_title", ""),
            "document_date_written": source.get("document_date_written", ""),
            "document_date_received": source.get("document_date_received", ""),
            "document_date_registered": source.get("document_date_registered", ""),
            "document_date_published": source.get("document_date_published", ""),
            "volume": source.get("volume", ""),
            "page_or_folio": source.get("page_or_folio", ""),
            "language": source.get("language", ""),
            "transcription_status": source.get("transcription_status", ""),
            "translation_status": source.get("translation_status", ""),
        })

    # The page adapter exposes a small, deterministic first view. Additional layers are opt-in.
    page_data = {
        "formal_parties": formal_parties,
        "matrix_rows": matrix_rows,
        "related_loci": related_loci,
        "unresolved_loci": unresolved_loci,
        "timeline": timeline,
        "institutional_interests": interests,
        "hypotheses": hypotheses,
        "evidence": evidence,
        "queue": queue,
        "deferred": deferred,
        "network_nodes": nodes,
        "network_edges": edges,
        "default_network_edges": [row for row in edges if row["relation"] == "HAS_PASSAGE"],
        "counts": {**observed, "manifest_entries": manifest_check["manifest_entries"]},
        "source_manifest_sha256": EXPECTED_MANIFEST_SHA256,
        "source_package_timestamp": "20261023T075117WIB",
        "source_status": "COMPLETED_WITH_DEFERRED_ROWS",
        "model_eligibility": (package / "17_MODEL_ELIGIBILITY_REPORT.md").read_text(encoding="utf-8"),
    }
    return page_data
