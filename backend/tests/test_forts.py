"""
Unit tests for /api/forts endpoints.
Uses FastAPI dependency override with mock DB session.
Voyage/Fort mock objects use SimpleNamespace to give Pydantic v2 real attribute access.

Tests updated for:
- port_type field on Fort
- duration_days in VoyageBrief
- New ports (Air Bangis, Barus, Lampung, etc.)
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from httpx import AsyncClient, ASGITransport
from types import SimpleNamespace

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app


# ─── Fixtures — use SimpleNamespace so Pydantic gets real Python scalars ─────

def make_fort(id, name, latitude, longitude, color, description,
              port_type="departure", designasi_voc=None):
    return SimpleNamespace(
        id=id, name=name, latitude=latitude,
        longitude=longitude, color=color, description=description,
        port_type=port_type, designasi_voc=designasi_voc,
    )

def make_voyage(id, fort_id, ship_name, captain, year, total_gulden,
                main_product, all_products, destination, duration_days, source_url,
                direction="outbound", departure_date=None, arrival_date=None, cargo_count=None,
                origin_id=None, destination_id=None, origin_name_raw=None, destination_name_raw=None):
    return SimpleNamespace(
        id=id, fort_id=fort_id, ship_name=ship_name, captain=captain,
        year=year, total_gulden=total_gulden, main_product=main_product,
        all_products=all_products, destination=destination,
        duration_days=duration_days, source_url=source_url,
        direction=direction, departure_date=departure_date,
        arrival_date=arrival_date, cargo_count=cargo_count,
        origin_id=origin_id or fort_id, destination_id=destination_id,
        origin_name_raw=origin_name_raw, destination_name_raw=destination_name_raw,
    )


# ─── Mock data ────────────────────────────────────────────────────────────────

MOCK_FORT_PADANG    = make_fort(1, "Padang",      -0.9655545, 100.3538895,
                                "#c0392b", "Fort Padang desc", port_type="both")
MOCK_FORT_CINGKUAK  = make_fort(2, "Pulau Cingkuak", -1.352837, 100.559995,
                                "#e67e22", "Fort Cingkuak desc", port_type="departure")
MOCK_FORT_AIRHAJI   = make_fort(3, "Air Haji",    -1.933939, 100.866982,
                                "#27ae60", "Fort Air Haji desc", port_type="departure")
MOCK_FORT_AIRBANGIS = make_fort(4, "Air Bangis",   0.197487,  99.375555,
                                "#2980b9", "Air Bangis desc",    port_type="departure")
MOCK_FORT_BARUS     = make_fort(5, "Barus",         2.014457,  98.399320,
                                "#16a085", "Barus desc",         port_type="departure")
MOCK_FORT_BATAVIA   = make_fort(6, "Batavia",     -6.1165019, 106.8165122,
                                "#2c3e50", "Fort Batavia desc",  port_type="arrival")
MOCK_FORT_JAMBI     = make_fort(7, "Jambi",        -1.098448, 104.175718,
                                "#d35400", "Jambi desc",         port_type="arrival")
MOCK_FORT_LAMPUNG   = make_fort(8, "Lampung",      -5.357800, 105.280387,
                                "#7f8c8d", "Lampung desc",       port_type="arrival")

ALL_MOCK_FORTS = [
    MOCK_FORT_PADANG, MOCK_FORT_CINGKUAK, MOCK_FORT_AIRHAJI,
    MOCK_FORT_AIRBANGIS, MOCK_FORT_BARUS, MOCK_FORT_BATAVIA,
    MOCK_FORT_JAMBI, MOCK_FORT_LAMPUNG,
]

MOCK_VOYAGE_1 = make_voyage(1, 1, "Theeboom", "Jan de Vries", 1700, 98358.05,
    "goud", "goud | peper | kamfer", "Batavia", 44,
    "https://resources.huygens.knaw.nl/bgb/voyage/13447")

MOCK_VOYAGE_2 = make_voyage(2, 1, "Wind", None, 1701, 18338.58,
    "peper", "peper | kamfer", "Batavia", 38,
    "https://resources.huygens.knaw.nl/bgb/voyage/13448")

MOCK_VOYAGE_3 = make_voyage(3, 5, "Binnendijk", "Pieter Koot", 1720, 55000.0,
    "kamfer", "kamfer | benzoin", "Batavia", 62,
    "https://resources.huygens.knaw.nl/bgb/voyage/99001")


def make_scalar_result(items):
    mock = MagicMock()
    mock.scalars.return_value.all.return_value = items
    mock.scalar_one_or_none.return_value = items[0] if items else None
    mock.scalar_one.return_value = items[0] if items else None
    total_gulden = sum(getattr(v, "total_gulden", None) or 0 for v in items)
    mock.one.return_value = (len(items), total_gulden, 1700, 1750)
    return mock


# ─── Tests: GET /api/forts/ ──────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_list_forts_returns_list():
    """GET /api/forts/ should return a list of all forts including new ports."""
    async def mock_get_db():
        session = AsyncMock()
        session.execute.side_effect = [
            make_scalar_result(ALL_MOCK_FORTS),
            # Stats per fort (Outbound and Inbound for 8 forts)
            *[MagicMock(one=MagicMock(return_value=(10, 500000.0)))
              for _ in range(len(ALL_MOCK_FORTS) * 2)],
        ]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_list_forts_contains_port_type():
    """GET /api/forts/ should include port_type field for each fort."""
    async def mock_get_db():
        session = AsyncMock()
        session.execute.side_effect = [
            make_scalar_result([MOCK_FORT_PADANG, MOCK_FORT_BATAVIA]),
            MagicMock(one=MagicMock(return_value=(5, 100000.0))), # Outbound Padang
            MagicMock(one=MagicMock(return_value=(1, 10000.0))),  # Inbound Padang
            MagicMock(one=MagicMock(return_value=(2, 50000.0))),  # Outbound Batavia
            MagicMock(one=MagicMock(return_value=(3, 20000.0))),  # Inbound Batavia
        ]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    port_types = {d["name"]: d["port_type"] for d in data}
    assert port_types["Padang"]  == "both"
    assert port_types["Batavia"] == "arrival"


@pytest.mark.asyncio
async def test_list_forts_departure_ports_present():
    """New departure ports (Air Bangis, Barus) should be in the list."""
    async def mock_get_db():
        session = AsyncMock()
        session.execute.side_effect = [
            make_scalar_result(ALL_MOCK_FORTS),
            *[MagicMock(one=MagicMock(return_value=(0, 0.0)))
              for _ in range(len(ALL_MOCK_FORTS) * 2)],
        ]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/")

    app.dependency_overrides.clear()

    names = [d["name"] for d in response.json()]
    assert "Air Bangis" in names
    assert "Barus"      in names
    assert "Lampung"    in names


@pytest.mark.asyncio
async def test_list_forts_is_fortified_distinguishes_voc_post_vs_negeri():
    """GET /api/forts/ should expose is_fortified: True for forts with a VOC/EIC
    designasi_voc (genuine fortified posts), False for local-power negeri
    (traktat/aliansi partners without a physical VOC fort), and True for the
    hardcoded EIC forts (Fort York/Marlborough) even though their designasi_voc
    is still empty pending AMH enrichment."""
    voc_fort = make_fort(1, "Barus", 2.014457, 98.399320, "#16a085", "Barus desc",
                          port_type="departure", designasi_voc="Sumatras Westcust (VOC-gebied)")
    negeri = make_fort(2, "Salido", -1.383333, 100.55, "#c0392b", "Salido desc",
                        port_type="departure", designasi_voc=None)
    eic_fort = make_fort(3, "Fort York", -1.35, 100.56, "#8e44ad", "Fort York desc",
                          port_type="departure", designasi_voc=None)
    mocks = [voc_fort, negeri, eic_fort]

    async def mock_get_db():
        session = AsyncMock()
        session.execute.side_effect = [
            make_scalar_result(mocks),
            *[MagicMock(one=MagicMock(return_value=(0, 0.0)))
              for _ in range(len(mocks) * 2)],
        ]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    fortified = {d["name"]: d["is_fortified"] for d in response.json()}
    assert fortified["Barus"]     is True
    assert fortified["Salido"]    is False
    assert fortified["Fort York"] is True


@pytest.mark.asyncio
async def test_health_endpoint():
    """GET /api/health should return status ok."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "service" in body


@pytest.mark.asyncio
async def test_get_fort_not_found():
    """GET /api/forts/9999 should return 404."""
    async def mock_get_db():
        session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        session.execute.return_value = mock_result
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/9999")

    app.dependency_overrides.clear()

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_get_fort_detail():
    """GET /api/forts/1 should return fort detail with voyages and port_type."""
    async def mock_get_db():
        session = AsyncMock()

        fort_result = MagicMock()
        fort_result.scalar_one_or_none.return_value = MOCK_FORT_PADANG

        voyages_result = MagicMock()
        voyages_result.scalars.return_value.all.return_value = [MOCK_VOYAGE_1, MOCK_VOYAGE_2]

        inbound_voyages_result = MagicMock()
        inbound_voyages_result.scalars.return_value.all.return_value = []

        out_stats_result = MagicMock()
        out_stats_result.one.return_value = (2, 116696.63, 1700, 1701)

        in_stats_result = MagicMock()
        in_stats_result.one.return_value = (0, 0.0, None, None)

        session.execute.side_effect = [
            fort_result, voyages_result, inbound_voyages_result,
            out_stats_result, in_stats_result
        ]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/1")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["name"]      == "Padang"
    assert data["port_type"] == "both"
    assert data["latitude"]  == pytest.approx(-0.9655545, rel=1e-4)
    assert data["longitude"] == pytest.approx(100.3538895, rel=1e-4)
    assert "outbound_voyages" in data
    assert len(data["outbound_voyages"]) == 2


@pytest.mark.asyncio
async def test_voyage_has_duration_days():
    """Voyage in fort detail should expose duration_days field."""
    async def mock_get_db():
        session = AsyncMock()
        fort_result = MagicMock()
        fort_result.scalar_one_or_none.return_value = MOCK_FORT_PADANG
        voyages_result = MagicMock()
        voyages_result.scalars.return_value.all.return_value = [MOCK_VOYAGE_1]
        
        inbound_voyages_result = MagicMock()
        inbound_voyages_result.scalars.return_value.all.return_value = []
        
        out_stats_result = MagicMock()
        out_stats_result.one.return_value = (1, 98358.05, 1700, 1700)
        
        in_stats_result = MagicMock()
        in_stats_result.one.return_value = (0, 0.0, None, None)
        
        session.execute.side_effect = [
            fort_result, voyages_result, inbound_voyages_result,
            out_stats_result, in_stats_result
        ]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/1")

    app.dependency_overrides.clear()

    data = response.json()
    assert "duration_days" in data["outbound_voyages"][0]
    assert data["outbound_voyages"][0]["duration_days"] == 44


@pytest.mark.asyncio
async def test_get_fort_barus_departure():
    """GET /api/forts/5 should return Barus as departure port."""
    async def mock_get_db():
        session = AsyncMock()
        fort_result = MagicMock()
        fort_result.scalar_one_or_none.return_value = MOCK_FORT_BARUS
        voyages_result = MagicMock()
        voyages_result.scalars.return_value.all.return_value = [MOCK_VOYAGE_3]

        inbound_voyages_result = MagicMock()
        inbound_voyages_result.scalars.return_value.all.return_value = []

        out_stats_result = MagicMock()
        out_stats_result.one.return_value = (1, 55000.0, 1720, 1720)

        in_stats_result = MagicMock()
        in_stats_result.one.return_value = (0, 0.0, None, None)

        session.execute.side_effect = [
            fort_result, voyages_result, inbound_voyages_result,
            out_stats_result, in_stats_result
        ]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/5")

    app.dependency_overrides.clear()

    data = response.json()
    assert data["name"]      == "Barus"
    assert data["port_type"] == "departure"
    assert data["outbound_voyages"][0]["duration_days"] == 62


@pytest.mark.asyncio
async def test_list_fort_voyages():
    """GET /api/forts/1/voyages should return voyage list."""
    async def mock_get_db():
        session = AsyncMock()
        fort_result = MagicMock()
        fort_result.scalar_one_or_none.return_value = MOCK_FORT_PADANG
        voyages_result = MagicMock()
        voyages_result.scalars.return_value.all.return_value = [MOCK_VOYAGE_1, MOCK_VOYAGE_2]
        session.execute.side_effect = [fort_result, voyages_result]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/1/voyages")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 2
    ship_names = [v["ship_name"] for v in data]
    assert "Theeboom" in ship_names
    assert "Wind"     in ship_names


@pytest.mark.asyncio
async def test_list_fort_voyages_filter_year():
    """GET /api/forts/1/voyages?year_from=1700&year_to=1700 should filter correctly."""
    async def mock_get_db():
        session = AsyncMock()
        fort_result = MagicMock()
        fort_result.scalar_one_or_none.return_value = MOCK_FORT_PADANG
        voyages_result = MagicMock()
        voyages_result.scalars.return_value.all.return_value = [MOCK_VOYAGE_1]
        session.execute.side_effect = [fort_result, voyages_result]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/1/voyages?year_from=1700&year_to=1700")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["ship_name"] == "Theeboom"
    assert data[0]["year"]      == 1700


# ─── /power-status (docs/prd/prd-atlas-power-model.md §5) ────────────────────

def make_power_row(fort_id, fort_name, dominion_status, event_id, year,
                    event_date_raw, title, text_asli, source_document,
                    source_page="1", book_page=None,
                    cluster=None, p_self_current_status=None, dynamics_series=None, rmse=None):
    return SimpleNamespace(
        fort_id=fort_id, fort_name=fort_name, dominion_status=dominion_status,
        event_id=event_id, year=year, event_date_raw=event_date_raw,
        title=title, text_asli=text_asli, source_document=source_document,
        source_page=source_page, book_page=book_page,
        cluster=cluster, p_self_current_status=p_self_current_status,
        dynamics_series=dynamics_series, rmse=rmse,
    )


def make_rows_result(rows):
    mock = MagicMock()
    mock.all.return_value = rows
    return mock


@pytest.mark.asyncio
async def test_power_status_missing_year_422():
    """GET /api/forts/power-status tanpa ?year= wajib 422, bukan 404/500."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/power-status")

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_power_status_returns_latest_event_per_fort():
    """GET /api/forts/power-status?year=X — satu baris per fort, status event
    TERBARU (year<=X), termasuk as_of_event bersarang lengkap."""
    rows = [
        make_power_row(5, "Barus", "voc_withdrawal", 187, 1775,
                        "23 Januari 1775", "VOC tarik mundur dari loge Barus, kalah saing Inggris Bengkulu",
                        "Sedert een eeuw had de Compagnie een loge op Baros gehad...", "CD6"),
        make_power_row(1, "Pariaman", "relapse_aceh", 88, 1712,
                        "1712", "Priaman dkk kembali ke pangkuan Aceh, lalu ditundukkan ulang",
                        "In de eerste jaren van de 18de eeuw weigerden die van Priaman...", "CD4"),
    ]

    async def mock_get_db():
        session = AsyncMock()
        session.execute.side_effect = [make_rows_result(rows)]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/power-status?year=1780")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    barus = next(d for d in data if d["fort_name"] == "Barus")
    assert barus["fort_id"] == 5
    assert barus["dominion_status"] == "voc_withdrawal"
    assert barus["as_of_event"]["id"] == 187
    assert barus["as_of_event"]["year"] == 1775
    assert barus["as_of_event"]["source_document"] == "CD6"
    assert "loge Barus" in barus["as_of_event"]["title"]


@pytest.mark.asyncio
async def test_public_power_status_summary_omits_research_detail(monkeypatch):
    """Anonymous-map contract must not expose quotations, provenance, or model metrics."""
    rows = [
        make_power_row(
            5, "Barus", "voc_withdrawal", 187, 1775, "23 Januari 1775",
            "VOC tarik mundur dari loge Barus", "PRIVATE SOURCE QUOTE",
            "CD6", cluster="Siklus", p_self_current_status=0.777,
            dynamics_series=[{"year": 1775, "sim_I": 1.0}], rmse=0.634,
        ),
    ]

    async def mock_get_db():
        session = AsyncMock()
        session.execute.side_effect = [make_rows_result(rows)]
        yield session

    from database import get_db
    import routers.forts as forts_router
    monkeypatch.setattr(forts_router, "cache_get", AsyncMock(return_value=None))
    monkeypatch.setattr(forts_router, "cache_set", AsyncMock())
    app.dependency_overrides[get_db] = mock_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/power-status-summary?year=1780")
    app.dependency_overrides.clear()

    assert response.status_code == 200
    item = response.json()[0]
    assert item["fort_name"] == "Barus"
    assert item["as_of_event"]["year"] == 1775
    assert item["as_of_event"]["title"] == "VOC tarik mundur dari loge Barus"
    assert set(item) == {"fort_id", "fort_name", "dominion_status", "as_of_event"}
    assert set(item["as_of_event"]) == {"year", "title"}
    serialized = response.text
    for private_value in ("PRIVATE SOURCE QUOTE", "Siklus", "0.777", "dynamics_series", "provenance"):
        assert private_value not in serialized


@pytest.mark.asyncio
async def test_protected_power_status_detail_route_retains_full_fields(monkeypatch):
    """Protected detail endpoint keeps the existing researcher payload intact."""
    rows = [
        make_power_row(
            5, "Barus", "voc_withdrawal", 187, 1775, "23 Januari 1775",
            "Event title", "SOURCE QUOTE", "CD6", cluster="Siklus",
            p_self_current_status=0.777,
        ),
    ]

    async def mock_get_db():
        session = AsyncMock()
        session.execute.side_effect = [make_rows_result(rows)]
        yield session

    from database import get_db
    import routers.forts as forts_router
    monkeypatch.setattr(forts_router, "cache_get", AsyncMock(return_value=None))
    monkeypatch.setattr(forts_router, "cache_set", AsyncMock())
    app.dependency_overrides[get_db] = mock_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/research/forts/power-status-detail?year=1780")
    app.dependency_overrides.clear()

    assert response.status_code == 200
    item = response.json()[0]
    assert item["as_of_event"]["text_asli"] == "SOURCE QUOTE"
    assert item["cluster"] == "Siklus"
    assert item["p_self_current_status"] == pytest.approx(0.777)


@pytest.mark.asyncio
async def test_openapi_and_interactive_docs_are_disabled():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for url in ("/openapi.json", "/docs", "/redoc"):
            response = await client.get(url)
            assert response.status_code == 404


@pytest.mark.asyncio
async def test_power_status_empty_before_any_event():
    """GET /api/forts/power-status?year=1600 — sebelum event manapun, list kosong
    (bukan fort dgn status netral/default -- PRD §5)."""
    async def mock_get_db():
        session = AsyncMock()
        session.execute.side_effect = [make_rows_result([])]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/power-status?year=1600")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == []


# ─── /power-status provenance join (Atlas Implementation Phase 1) ────────────
# Read-only join against a separate provenance artifact (Phase B audit),
# NOT a linimasa_events column. See routers/forts.py _provenance_for_event /
# _provenance_join_hash and data/provenance/provenance_artifact.json.

import routers.forts as forts_router  # noqa: E402


@pytest.mark.asyncio
async def test_power_status_provenance_populated_when_artifact_matches(monkeypatch):
    """When the join hash matches an artifact entry, `provenance` is populated
    with the five public-facing fields -- never raw research notes."""
    h = forts_router._provenance_join_hash("CD6", "404", "393", "23 Januari 1775",
                                            "VOC tarik mundur dari loge Barus, kalah saing Inggris Bengkulu")
    monkeypatch.setattr(forts_router, "PROVENANCE_ARTIFACT", {
        h: {
            "event_id": "EVT-1775-CD6-404-TEST",
            "source_row_index": 114,
            "provenance_status": "CD_PRIMARY",
            "provenance_label": "Bergantung utama pada Corpus Diplomaticum",
            "provenance_tooltip": "Detail tanggal dan isi peristiwa ini berasal dari Corpus Diplomaticum.",
            "researcher_review_required": True,
            "multi_source_verified": False,
        }
    })

    rows = [
        make_power_row(5, "Barus", "voc_withdrawal", 187, 1775,
                        "23 Januari 1775", "VOC tarik mundur dari loge Barus, kalah saing Inggris Bengkulu",
                        "Sedert een eeuw...", "CD6", source_page="404", book_page="393"),
    ]

    async def mock_get_db():
        session = AsyncMock()
        session.execute.side_effect = [make_rows_result(rows)]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/power-status?year=1780")
    app.dependency_overrides.clear()

    assert response.status_code == 200
    item = response.json()[0]
    assert item["as_of_event"]["provenance"]["status"] == "CD_PRIMARY"
    assert item["as_of_event"]["provenance"]["label"] == "Bergantung utama pada Corpus Diplomaticum"
    assert item["as_of_event"]["provenance"]["researcher_review_required"] is True
    assert item["as_of_event"]["provenance"]["multi_source_verified"] is False


@pytest.mark.asyncio
async def test_power_status_provenance_none_when_artifact_has_no_match():
    """No matching artifact entry -> provenance is null, not an error and not
    a fabricated PROVENANCE_AMBIGUOUS."""
    rows = [
        make_power_row(1, "Pariaman", "relapse_aceh", 88, 1712,
                        "1712", "Priaman dkk kembali ke pangkuan Aceh, lalu ditundukkan ulang",
                        "In de eerste jaren...", "CD4", source_page="999999", book_page=None),
    ]

    async def mock_get_db():
        session = AsyncMock()
        session.execute.side_effect = [make_rows_result(rows)]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/power-status?year=1780")
    app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()[0]["as_of_event"]["provenance"] is None


def test_provenance_join_hash_normalizes_null_book_page():
    """book_page=None (Postgres NULL) must hash identically to book_page=""
    (an empty CSV field) -- this is the exact normalization Phase B's audit
    and the artifact-generation script both depend on."""
    h_none = forts_router._provenance_join_hash("eic-bl-ior-g35", "198", None,
                                                  "18/22 September 1686",
                                                  'Surat York Fort: konsesi "Raja Manacabo" Barus-Silebar dan kehilangan pos Batang Capas')
    h_empty = forts_router._provenance_join_hash("eic-bl-ior-g35", "198", "",
                                                   "18/22 September 1686",
                                                   'Surat York Fort: konsesi "Raja Manacabo" Barus-Silebar dan kehilangan pos Batang Capas')
    assert h_none == h_empty


def test_provenance_artifact_loads_and_covers_141_events():
    """Guards against the artifact silently going empty/stale -- the join
    integrity script (backend/scripts/verify_provenance_join.py) is the
    authoritative 141/141 check against the live DB; this is a cheaper,
    always-on regression guard that the artifact file itself is intact."""
    assert len(forts_router.PROVENANCE_ARTIFACT) == 141


@pytest.mark.asyncio
async def test_power_status_includes_model_metrics(monkeypatch):
    """GET /api/forts/power-status -- fort dgn baris fort_model_metrics (LEFT
    JOIN) py cluster/p_self_current_status/dynamics_series/rmse terisi;
    fort TANPA baris (mis. blm di-seed_fort_model_metrics.py) py semuanya
    None -- endpoint tak boleh 500 gara2 metrik model opsional."""
    rows = [
        make_power_row(18, "Koto Tangah", "voc_alliance", 187, 1755,
                        "1755", "Koto Tangah kontrak lama diperbarui",
                        "Pada tahun 1755...", "buku-padang-1718",
                        cluster="Siklus", p_self_current_status=0.777,
                        dynamics_series=[{"year": 1660, "sim_I": 1.0, "actual_I": 1.0}],
                        rmse=0.634),
        make_power_row(19, "Pauh", "internal_conflict", 88, 1716,
                        "1716", "Paoeh ditundukkan usai berontak dukung Sultan Minangkabau",
                        "In 1713 was de Compagnie...", "CD4"),
    ]

    async def mock_get_db():
        session = AsyncMock()
        session.execute.side_effect = [make_rows_result(rows)]
        yield session

    from database import get_db
    app.dependency_overrides[get_db] = mock_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/forts/power-status?year=1780")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    koto = next(d for d in data if d["fort_name"] == "Koto Tangah")
    assert koto["cluster"] == "Siklus"
    assert koto["p_self_current_status"] == pytest.approx(0.777)
    assert koto["dynamics_series"] == [{"year": 1660, "sim_I": 1.0, "actual_I": 1.0}]
    assert koto["rmse"] == pytest.approx(0.634)

    pauh = next(d for d in data if d["fort_name"] == "Pauh")
    assert pauh["cluster"] is None
    assert pauh["p_self_current_status"] is None
    assert pauh["dynamics_series"] is None
    assert pauh["rmse"] is None
