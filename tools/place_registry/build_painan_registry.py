"""One-time builder for the Painan registry records (Pass G2C Track A).
Reads the immutable namespace config; refuses to overwrite existing records.
Content comes from artefacts 77, 83, 84, 98-101 and the read-only checks recorded in artefak 106."""
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from place_registry import registry as R  # noqa: E402

D = R.DATA_DIR
REG_KEY = "PAINAN-REGISTRY-000001"
BATCH = "G2C-BATCH-0001"
now = datetime.now(timezone.utc).isoformat()


def main():
    out = [D / n for n in ("painan_registry_record.json", "painan_variant_and_legacy_map.json", "edge_evidence_locators.json", "place_registry_schema.json")]
    if any(p.exists() for p in out):
        raise FileExistsError("registry records already exist")
    cfg = R.load_config()
    ns = uuid.UUID(cfg["place_registry_uuid_namespace"])
    pid = R.compute_place_id(ns, cfg["seed_prefix"] + REG_KEY)
    place = {
        "place_id": pid, "registry_record_key": REG_KEY, "canonical_label": "Painan", "canonical_label_normalized": "painan",
        "preferred_slug": "painan", "entity_status": "CANDIDATE", "entity_type": None, "identity_decision_status": "OWNER_CONFIRMED",
        "identity_decision_authority": "keputusan pemilik (Pass E1F §3): Paijnang = varian ejaan Painan, SAME_PLACE",
        "identity_decision_date": None, "confidence": "UNKNOWN", "geographic_scope": None, "latitude": None, "longitude": None,
        "coordinate_source": None, "coordinate_precision": None, "registry_schema_version": cfg["registry_schema_version"],
        "created_at": now, "created_by_process": "tools/place_registry/build_painan_registry.py",
        "notes": "entity_status CANDIDATE: keputusan pemilik menyangkut identitas varian ejaan, bukan tipe atau koordinat; tipe, koordinat, dan tanggal keputusan tidak diasumsikan",
    }
    variants = [{
        "variant_id": "PLACE-VARIANT:" + str(uuid.uuid5(ns, "place-variant-record:PAINAN-VARIANT-000001")),
        "place_id": pid, "source_form": "Paijnang", "source_form_normalized": "paijnang", "variant_type": "SPELLING_VARIANT",
        "language_or_orthography": "ejaan Belanda abad ke-17", "identity_decision": "SAME_PLACE",
        "identity_authority": "keputusan pemilik (Pass E1F §3); registri varian v2_2 mencatat VARIAN_EJAAN", "confidence": "HIGH",
        "is_search_alias": True, "preserve_in_source_display": True, "first_known_source_id": None, "source_occurrence_count": 2,
        "notes": "hitungan 2 = registri varian v2_2 (CD2 L11818, L11936); tiga sisi graf dijelaskan terpisah (artefak 85 §2, 99)",
    }]
    legacy = [
        {"legacy_node_id": "TOPONYM:TP-XE2F421651F78A2", "legacy_label": "Painan", "place_id": pid, "mapping_type": "CANONICAL_NODE",
         "mapping_status": "READY", "source_occurrence_count": 21, "legacy_edge_count": 2, "migration_batch_id": BATCH,
         "mapping_evidence": "artefak 83 NODE-MIG-002; person_place_graph_source.json nodes; 21 = hitungan bentuk 'Painan' pada registri v2_2"},
        {"legacy_node_id": "TOPONYM:TP-X7A44F2364CF036", "legacy_label": "Paijnang", "place_id": pid, "mapping_type": "VARIANT_NODE",
         "mapping_status": "READY", "source_occurrence_count": 2, "legacy_edge_count": 3, "migration_batch_id": BATCH,
         "mapping_evidence": "artefak 83 NODE-MIG-001; person_place_graph_source.json nodes"},
    ]
    relations = [{"relation_id": "PLACE-LEXREL:" + str(uuid.uuid5(ns, "place-lexical-relation:PAINAN-LEXREL-000001")), "variant_id": variants[0]["variant_id"],
                  "place_id": pid, "relation_type": "LEXICAL_VARIANT_OF", "exclude_from_metrics": True}]
    PARALLEL = "docs/CD2.md:L11782-L11945 (n° CCLXXV, printed pp.251-255)"
    BASIS = ("CD2 n° CCLXXV memuat catatan sumber 'Uit het Contractboek. - Ook in Dagh-Register 1663, bldz. 349 v.v.' (L11791), "
             "mengutip verbatim entri DR 6 Juli 1663 (L11800-L11806), dan judul, pihak, pasal pertama, serta formula penutup akta yang sama dengan DR1663 L17704-L17800; "
             "varian klausul pihak: DR hanya 'Indrapoura', CD2 'Indrapoura, Paijnang, Padang en Tico' (L11818, L11936)")
    ev = [
        {"edge_id": "PP-000017", "source_entity_id": "ACT-CAND-000022", "source_locator": "DR166:6992-7020", "source_passage_id": "ACTOR-PASSAGE:ADJ-07:1",
         "source_document_id": "DOC:DR-DR166", "source_record_id": "DR166:6992-7020", "source_record_id_basis": "DERIVED_FROM_SOURCE_LOCATOR(volume:fragment)",
         "evidence_locator": None, "place_form_locator": "docs/DR166.md:L7006; docs/DR166.md:L7016", "parallel_document_locator": None, "document_equivalence_basis": None,
         "assignment_basis": "bentuk 'Painan' tertulis literal pada passage (L7006 'in 't land van Painan'; L7016 'Sillida ende Painan'); inventory/edge EDGE:LINK-0064",
         "literal_place_form": "Painan", "literal_form_in_source_passage": True, "adjudication_disposition": "VALID_EDGE_LITERAL_IN_SOURCE_PASSAGE",
         "adjudication_confidence": "HIGH", "source_locator_known_misplaced": False, "migration_status": "KEEP_MAPPED", "note": "diverifikasi baca-saja pada G2C"},
        {"edge_id": "PP-000044", "source_entity_id": "ACT-CAND-000039", "source_locator": "DR1663:17698-17795",
         "source_passage_id": "PASS:bc4daf2a6844d54c9d1468a62ce73f6464fe097ee9a69564e7bb981b957f878f", "source_document_id": "DOC:DR-DR1663",
         "source_record_id": "DR1663:17698-17795", "source_record_id_basis": "DERIVED_FROM_SOURCE_LOCATOR(volume:fragment)",
         "evidence_locator": "docs/CD2.md:L11800-L11819", "place_form_locator": "docs/CD2.md:L11818", "parallel_document_locator": PARALLEL,
         "document_equivalence_basis": BASIS,
         "assignment_basis": "tag loci peristiwa EV-008 ('Atchijn;Indrapoura;Painan;Batavia;Westkust') -> EDGE:TM-5CB962C3C05D39 -> mention AM-000086; alasan tag tidak tercatat; dukungan teks berasal dari saksi paralel CD2 (bentuk 'Paijnang')",
         "literal_place_form": "Paijnang", "literal_form_in_source_passage": False, "adjudication_disposition": "VALID_EDGE_CORRECT_LOCATOR_REQUIRED",
         "adjudication_confidence": "MEDIUM", "source_locator_known_misplaced": False, "migration_status": "RETARGET",
         "note": "passage DR tidak boleh menyorot literal Painan/Paijnang; artefak 98/99"},
        {"edge_id": "PP-000066", "source_entity_id": "ACT-CAND-000049", "source_locator": "DR1663:17698-17714", "source_passage_id": "ACTOR-PASSAGE:ADJ-34:1",
         "source_document_id": "DOC:DR-DR1663", "source_record_id": "DR1663:17698-17714", "source_record_id_basis": "DERIVED_FROM_SOURCE_LOCATOR(volume:fragment)",
         "evidence_locator": "docs/CD2.md:L11800-L11819", "place_form_locator": "docs/CD2.md:L11818", "parallel_document_locator": PARALLEL,
         "document_equivalence_basis": BASIS,
         "assignment_basis": "tag locus 'Paijnang' (inventory RAW-3CA4933F3FC0B5, passage WP-CD2-CCLXXV; WP-1663-06JUL-27JUL) -> EDGE:LINK-0300 (EVIDENCE-0057) -> mention AM-000065; aktor didefinisikan lintas saksi",
         "literal_place_form": "Paijnang", "literal_form_in_source_passage": False, "adjudication_disposition": "VALID_EDGE_WITH_PARALLEL_TEXT_EVIDENCE",
         "adjudication_confidence": "HIGH", "source_locator_known_misplaced": False, "migration_status": "RETARGET",
         "note": "passage DR tidak boleh menyorot Painan/Paijnang; artefak 98/99"},
        {"edge_id": "PP-000008", "source_entity_id": "ACT-CAND-000015", "source_locator": "CD2:11787-11790", "source_passage_id": "ACTOR-PASSAGE:ACP-ALT-15:1",
         "source_document_id": "DOC:CD-CD2", "source_record_id": "CD2:11787-11790", "source_record_id_basis": "DERIVED_FROM_SOURCE_LOCATOR(volume:fragment)",
         "evidence_locator": "docs/CD2.md:L11817-L11819", "place_form_locator": "docs/CD2.md:L11818", "parallel_document_locator": None, "document_equivalence_basis": None,
         "assignment_basis": "aktor 'Landheeren and grooten' berlabel dossier 'Collective formal counterpart in CCLXXV'; teks CCLXXV L11817-L11819 menyebut 'lantsheeren en Grooten van 't lant van Indrapoura, Paijnang, Padang en Tico'; tag locus 'Paijnang'",
         "literal_place_form": "Paijnang", "literal_form_in_source_passage": False, "adjudication_disposition": "VALID_EDGE_CORRECT_LOCATOR_REQUIRED",
         "adjudication_confidence": "MEDIUM", "source_locator_known_misplaced": True, "migration_status": "RETARGET",
         "note": "lokator tersimpan CD2 L11787-L11790 adalah catatan kaki x) n° CCLXXIV (perjanjian Cananoor/Malabar), bukan bukti Painan; tidak boleh ditampilkan sebagai bukti tempat"},
        {"edge_id": "PP-000062", "source_entity_id": "ACT-CAND-000048", "source_locator": "CD2:11787-11790", "source_passage_id": "ACTOR-PASSAGE:ADJ-33:1",
         "source_document_id": "DOC:CD-CD2", "source_record_id": "CD2:11787-11790", "source_record_id_basis": "DERIVED_FROM_SOURCE_LOCATOR(volume:fragment)",
         "evidence_locator": None, "place_form_locator": None, "parallel_document_locator": None, "document_equivalence_basis": None,
         "assignment_basis": "dossier melabeli aktor 'formal-signature representatives in CCLXXV', tetapi 'Colastry' hanya muncul pada CD2 L11788 (catatan kaki x) n° CCLXXIV, perjanjian Cananoor 26 Maret 1663, prins Ramnestry); tidak ada penyebutan aktor di teks CCLXXV; tidak ditemukan Colastry/Ramnestry pada DR1663",
         "literal_place_form": None, "literal_form_in_source_passage": False, "adjudication_disposition": "UNSUPPORTED_EDGE_REMOVE",
         "adjudication_confidence": "MEDIUM", "source_locator_known_misplaced": True, "migration_status": "HELD_UNSUPPORTED",
         "note": "sisi dipertahankan di data (tidak dihapus, tidak diarahkan ulang); penghapusan memerlukan otorisasi terpisah"},
    ]
    schema = {
        "registry_schema_version": "1.0",
        "enums": {
            "entity_status": ["CANDIDATE", "ADJUDICATED", "CONFIRMED", "DEPRECATED"],
            "entity_type": ["SETTLEMENT", "PORT", "REGION", "POLITY", "LANDMARK", "UNKNOWN_PLACE", None],
            "identity_decision_status": ["OWNER_CONFIRMED", "SOURCE_CONFIRMED", "PROVISIONAL", "UNRESOLVED"],
            "confidence": ["HIGH", "MEDIUM", "LOW", "UNKNOWN"],
            "variant_type": ["SPELLING_VARIANT", "TRANSLITERATION_VARIANT", "ABBREVIATION", "TRANSLATION", "SOURCE_ERROR", "OCR_OR_TRANSCRIPTION_CANDIDATE", "UNRESOLVED_FORM"],
            "identity_decision": ["SAME_PLACE", "DIFFERENT_PLACE", "UNRESOLVED"],
            "mapping_type": ["CANONICAL_NODE", "VARIANT_NODE", "DUPLICATE_NODE", "UNRESOLVED_NODE"],
            "mapping_status": ["READY", "BLOCKED", "MIGRATED", "ROLLED_BACK"],
            "adjudication_disposition": ["VALID_EDGE_WITH_PARALLEL_TEXT_EVIDENCE", "VALID_EDGE_WITH_BROADER_CONTEXT", "VALID_EDGE_CORRECT_LOCATOR_REQUIRED",
                                         "VALID_EDGE_LITERAL_IN_SOURCE_PASSAGE", "UNSUPPORTED_EDGE_REMOVE", "REQUIRES_FURTHER_SOURCE_CHECK"],
            "adjudication_confidence": ["HIGH", "MEDIUM", "LOW"],
            "migration_status": ["RETARGET", "KEEP_MAPPED", "HELD_UNSUPPORTED"],
        },
        "note": "VALID_EDGE_LITERAL_IN_SOURCE_PASSAGE ditambahkan pada skema G2C untuk PP-000017 (bentuk literal ada pada passage); domain lain dari G2A.1",
        "composite_edge_key": ["source_entity_id", "target_place_id", "relationship_type", "source_record_id", "source_passage_id"],
    }
    D.mkdir(parents=True, exist_ok=True)
    w = lambda p, o: p.write_text(json.dumps(o, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    w(out[0], place)
    w(out[1], {"variants": variants, "legacy_node_map": legacy, "lexical_relations": relations})
    w(out[2], {"edges": ev})
    w(out[3], schema)
    print("place_id", pid)


if __name__ == "__main__":
    main()
