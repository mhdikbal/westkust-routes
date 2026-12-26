"""Add source-located Dagh-register port-arrival tallies to the local DB.

These records are monthly multi-vessel tallies, not named individual voyages.
They are stored in PortArrivalTally and remain confidence_flag='unverified'.
No monetary value is imputed. Re-running is idempotent by source/external_ref.
"""
from __future__ import annotations

import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

DATABASE_SYNC_URL = os.getenv("DATABASE_SYNC_URL") or os.getenv("SYNC_DATABASE_URL")
if not DATABASE_SYNC_URL:
    raise RuntimeError("DATABASE_SYNC_URL or SYNC_DATABASE_URL is required")

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "daghregister_batavia"
SOURCE_SHA256 = {
    "docs/DR166.md": "dfc17e0c6511fc6b58e16187972e7a64cfc365a9d85a2760a07d0bb33ff12ff5",
    "docs/DR1670-1671.md": "eb7c74a63dc4c809df059fdacca825380a77e7b9052a8a7d68a47b3c03421708",
    "docs/DR1677.md": "fa62901c4915d1741d8c667f83812b8196f6c40140f226d9a902ff95af3e639d",
    "docs/DR1681.md": "d8ef59682288d93266f2c775e99bd97d56b6592712b43080ebbef5cf7af57d2f",
}


def _source_hash(path: str) -> str:
    if path in SOURCE_SHA256:
        return SOURCE_SHA256[path]
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def build_records():
    # Preserve the register's original port spelling and quotation. Dates are
    # month-level register periods; individual vessel arrival dates are absent.
    return [
        {
            "ref": "drmd:DR166:1661-02-PRIAMAN-L2463",
            "volume": "DR166 (1661)", "date": "Februari 1661 (rekap bulanan)",
            "port": "Priaman", "normalized_port": "Pariaman", "ships": 1, "persons": 10,
            "quote": "1 van Priaman, met 10 man, ½ last rys, 6 picol benjuin, 12 potten olie, 100 fyne Javaense matjes;",
            "md_path": "docs/DR166.md", "md_lines": "2463-2464", "pdf_page": "not resolved",
        },
        {
            "ref": "drmd:DR166:1661-03-TICCO-L3456",
            "volume": "DR166 (1661)", "date": "Maret 1661 (rekap bulanan)",
            "port": "Ticco", "normalized_port": "Tiku", "ships": 1, "persons": 15,
            "quote": "1 van Ticco, met 15 man, 77 picol, 80 catty peper, 40 matjes, 4 potten olie, 20 picol benjuin;",
            "md_path": "docs/DR166.md", "md_lines": "3456-3457", "pdf_page": "not resolved",
        },
        {
            "ref": "drmd:DR166:1661-03-PRIAMAN-L3459",
            "volume": "DR166 (1661)", "date": "Maret 1661 (rekap bulanan)",
            "port": "Priaman", "normalized_port": "Pariaman", "ships": 5, "persons": 34,
            "quote": "5 van Priaman, met 34 man, 1 last rys, 50 potten olie, 159 picol, 65 catty peper, 5 picol benjuin, 150 duysent oude pinang, 20 matjes, partye kleeden;",
            "md_path": "docs/DR166.md", "md_lines": "3459-3460", "pdf_page": "not resolved",
        },
        {
            "ref": "drmd:DR166:1661-06-PRIAMAN-L10290",
            "volume": "DR166 (1661)", "date": "Juni 1661 (rekap bulanan)",
            "port": "Priaman", "normalized_port": "Pariaman", "ships": 2, "persons": 26,
            "quote": "2 van Priaman met 26 man, 176 picol, 65 catty peper, 1000 oude clappussen, 20 potten olie, 7 slaven en 2 lasten rys;",
            "md_path": "docs/DR166.md", "md_lines": "10290-10291", "pdf_page": "not resolved",
        },
        {
            "ref": "drmd:DR166:1661-07-PRIAMAN-L12249",
            "volume": "DR166 (1661)", "date": "Juli 1661 (rekap bulanan)",
            "port": "Priaman", "normalized_port": "Pariaman", "ships": 1, "persons": 12,
            "quote": "1 van Priaman met 12 man, 91 picol peper, 60 duyzent oude pinang en 6 slaven;",
            "md_path": "docs/DR166.md", "md_lines": "12249", "pdf_page": "not resolved",
        },
        {
            "ref": "drmd:DR1671:1671-02-BAROS-L31896",
            "volume": "DR1670-1671 (1671)", "date": "28 Februari 1671 (rekap bulanan)",
            "port": "Baros", "normalized_port": "Barus", "ships": 1, "persons": 13,
            "quote": "1 van Baros met 13 mannen, 60 picols benjuwyn, 20 picols cayo lacka, 8 picols aluyn, 1 kist goudtdraet, 15 nesten ysere pannen, 400 picols blauwe baftas, 25000 Tonquynse copjens.",
            "md_path": "docs/DR1670-1671.md", "md_lines": "31896-31898", "pdf_page": "0607 (printed p. 69)",
        },
        {
            "ref": "drmd:DR1677:1677-12-BAROS-L25459",
            "volume": "DR1677", "date": "31 December 1677 (rekap bulanan)",
            "port": "Baros", "normalized_port": "Barus", "ships": 1, "persons": 4,
            "quote": "Baros met 4 mannen, 2 lasten rys en 400 bossen padie;",
            "md_path": "docs/DR1677.md", "md_lines": "25459", "pdf_page": "0471 (printed p. 467)",
        },
        {
            "ref": "drmd:DR1681:1681-03-BAROS-L11010",
            "volume": "DR1681", "date": "Maret 1681 (rekap bulanan; row under 31 Maert)",
            "port": "Baros", "normalized_port": "Barus", "ships": 1, "persons": None,
            "quote": "1 stux van Baros met $ man en 1, lasten rys en 800 stux diverse zuycker;",
            "md_path": "docs/DR1681.md", "md_lines": "11008-11011", "pdf_page": "0214 (printed p. 205)",
            "note": "OCR ambiguity: crew count ('$') and rice-load quantity ('1,') are unresolved. Preserve as unverified; do not normalize either quantity.",
        },
    ]


def main():
    from models import Fort, PortArrivalTally, StagingExtraction

    engine = create_engine(DATABASE_SYNC_URL, future=True)
    added, skipped = 0, 0
    by_port: dict[str, int] = {}
    with Session(engine) as session:
        for row in build_records():
            existing = session.execute(
                select(StagingExtraction).where(
                    StagingExtraction.source == SOURCE,
                    StagingExtraction.external_ref == row["ref"],
                )
            ).scalar_one_or_none()

            # Correct the first local import's line-based identity if present.
            if existing is None and row["ref"] == "drmd:DR1681:1681-03-BAROS-L11010":
                existing = session.execute(
                    select(StagingExtraction).where(
                        StagingExtraction.source == SOURCE,
                        StagingExtraction.external_ref == "drmd:DR1681:1681-03-BAROS-L11223",
                    )
                ).scalar_one_or_none()
                if existing is not None:
                    existing.external_ref = row["ref"]
                    corrected_metadata = dict(existing.metadata_json or {})
                    corrected_metadata["evidence_id"] = row["ref"]
                    corrected_metadata["markdown_locator"] = row["md_lines"]
                    existing.metadata_json = corrected_metadata
                    session.flush()

            if existing is None:
                quote = row["quote"]
                source_hash = _source_hash(row["md_path"])
                metadata = {
                    "record_type": "port_tally_aggregate",
                    "evidence_id": row["ref"],
                    "volume": row["volume"],
                    "date_text": row["date"],
                    "date_role": "monthly register tally; not an individual vessel arrival date",
                    "source_document": row["md_path"],
                    "source_sha256": source_hash,
                    "markdown_locator": row["md_lines"],
                    "pdf_locator": row["pdf_page"],
                    "exact_quote": quote,
                    "value_status": "NOT_REPORTED_IN_THIS_SOURCE_ENTRY",
                    "interpretation_boundary": (
                        "Arrival tally and cargo quantities are port-attributed; no gulden value, "
                        "individual ship identity, or individual arrival day is inferred."
                    ),
                    "ocr_note": row.get("note"),
                }
                existing = StagingExtraction(
                    source=SOURCE,
                    external_ref=row["ref"],
                    batch_id="dgh-cargo-local-20261021",
                    text_indonesia=(
                        f"Rekap bulanan Dagh-register: {row['ships']} kapal dari {row['normalized_port']} "
                        f"pada {row['date']}; jumlah orang dan muatan disalin dari teks sumber."
                    ),
                    text_asli=quote,
                    metadata_json=metadata,
                    confidence_flag="unverified",
                    created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                )
                session.add(existing)
                session.flush()

            tally = session.execute(
                select(PortArrivalTally.id).where(
                    PortArrivalTally.staging_extraction_id == existing.id,
                    PortArrivalTally.origin_port_raw == row["port"],
                )
            ).scalar_one_or_none()
            if tally is None:
                fort = session.execute(
                    select(Fort).where(Fort.name == row["normalized_port"])
                ).scalar_one_or_none()
                session.add(PortArrivalTally(
                    staging_extraction_id=existing.id,
                    volume=row["volume"],
                    tanggal_perkiraan=row["date"],
                    origin_port_raw=row["port"],
                    origin_fort_id=fort.id if fort else None,
                    ship_count=row["ships"],
                    person_count=row["persons"],
                    cargo_text=row["quote"],
                    cargo_items_json=None,
                    confidence_flag="unverified",
                    created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ))
                added += 1
                by_port[row["normalized_port"]] = by_port.get(row["normalized_port"], 0) + 1
            else:
                skipped += 1
        session.commit()

    print(f"TALLY_ROWS_ADDED={added}")
    print(f"TALLY_ROWS_ALREADY_PRESENT={skipped}")
    print(f"TALLY_ADDED_BY_PORT={by_port}")
    print("CONFIDENCE_FLAG=unverified")
    print("GULDEN_VALUES_ADDED=0")

    try:
        from cache import invalidate_prefix_sync
        print(f"VOYAGE_CACHE_INVALIDATED={invalidate_prefix_sync('voc:forts')}")
    except Exception as exc:
        print(f"CACHE_INVALIDATION=not_needed_or_unavailable ({type(exc).__name__})")


if __name__ == "__main__":
    main()
