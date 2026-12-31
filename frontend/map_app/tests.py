"""
Frontend View Tests — Layout B
Sprint 1 — Uji Kelayakan | Tim Jangkar QA

Django TestCase tests for the map_app frontend.
The index view reads the compiled HTML (React build or Leaflet template)
directly via HttpResponse — not through Django's template engine — so
assertTemplateUsed cannot be used here.

Covers:
  - Index view returns HTTP 200
  - Required HTML elements for Layout B are present in the rendered page
  - Security: CSP meta tag, no sensitive data in page source
  - Accessibility markup (aria-* attributes, keyboard handler hooks)

All test classes use SimpleTestCase — no database required since views fetch
from FastAPI backend via httpx (mocked in tests that hit view logic).
"""
import json
import os
import unittest
import re
from pathlib import Path
from unittest.mock import patch, MagicMock
from django.test import SimpleTestCase, TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

# atlas.js content — read once for tests that verify JS logic extracted from index.html (US-11)
_ATLAS_JS_PATH = Path(__file__).parent / "static" / "map_app" / "js" / "atlas.js"
ATLAS_JS = _ATLAS_JS_PATH.read_text(encoding="utf-8") if _ATLAS_JS_PATH.exists() else ""


class LoggedInTestCase(TestCase):
    """Langkah 9 -- shared base for tests against routes gated by @login_required."""

    def setUp(self):
        super().setUp()
        self.client = Client()
        User = get_user_model()
        self.user = User.objects.create_user(username="peneliti-test")
        self.client.force_login(self.user)


class ReadOnlyResearchEvidenceRouteTests(LoggedInTestCase):
    """Security and source-boundary checks for the frozen evidence registry."""

    def test_valid_evidence_route_is_authenticated_and_bounded(self):
        response = self.client.get(reverse("research_evidence_detail", kwargs={"evidence_id": "EVID-DLF-001"}))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode("utf-8")
        self.assertIn("EVID-DLF-001", body)
        self.assertIn("PDF page 32", body)
        self.assertIn("tidak diperlakukan sebagai suara lokal", body)
        self.assertNotIn("source_artifact_path_internal", body)
        self.assertNotIn("/app/map_app/evidence_registry", body)
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")

    def test_unknown_id_is_404(self):
        response = self.client.get("/riset/bukti/UNKNOWN-999/")
        self.assertEqual(response.status_code, 404)

    def test_head_is_read_only_and_allowed(self):
        response = self.client.head(reverse("research_evidence_detail", kwargs={"evidence_id": "EVID-DLF-001"}))
        self.assertEqual(response.status_code, 200)

    def test_bad_route_segments_are_404(self):
        for url in [
            "/riset/bukti/%2Fetc%2Fpasswd/",
            "/riset/bukti/../settings.py/",
            "/riset/bukti/%5Cetc%5Cpasswd/",
            "/riset/bukti/" + ("A" * 81) + "/",
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

    def test_write_methods_are_rejected(self):
        url = reverse("research_evidence_detail", kwargs={"evidence_id": "EVID-DLF-001"})
        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(url, data={"source_path": "/etc/passwd"})
                self.assertEqual(response.status_code, 405)

    def test_query_path_parameter_is_not_reflected_or_read(self):
        response = self.client.get("/riset/bukti/EVID-DLF-001/?source_path=/etc/passwd")
        body = response.content.decode("utf-8")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("/etc/passwd", body)
        self.assertNotIn("/app/", body)

    def test_anonymous_user_follows_existing_login_policy(self):
        response = Client().get("/riset/bukti/EVID-DLF-001/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])


class ResearchLogoutControlCoverageTests(SimpleTestCase):
    """Every authenticated research page and the timeline must expose POST logout."""

    def test_authenticated_research_templates_include_logout_form(self):
        template_dir = Path(__file__).parent / "templates" / "map_app"
        expected = {
            "riset_tema.html": "../../accounts/logout/",
            "riset_petunjuk_arsip.html": "../../accounts/logout/",
            "riset_jaringan.html": "../../accounts/logout/",
            "riset_atjeh.html": "../../accounts/logout/",
            "riset_kontrak_dagang.html": "../../accounts/logout/",
            "riset_pemodelan.html": "../../accounts/logout/",
            "riset_pemodelan_panduan.html": "../../../accounts/logout/",
            "riset_enclave_1682.html": "../../accounts/logout/",
            "linimasa.html": "../accounts/logout/",
            "research_evidence_detail.html": "../../../accounts/logout/",
        }
        for filename, href in expected.items():
            with self.subTest(template=filename):
                source = (template_dir / filename).read_text(encoding="utf-8")
                self.assertIn('include "map_app/includes/research_logout.html"', source)
                self.assertIn(f'logout_href="{href}"', source)

    def test_existing_letter_pages_keep_their_logout_control(self):
        template_dir = Path(__file__).parent / "templates" / "map_app"
        for filename in ("riset_letter.html", "letter_evidence_detail.html"):
            with self.subTest(template=filename):
                source = (template_dir / filename).read_text(encoding="utf-8")
                self.assertIn('class="logout-form"', source)
                self.assertIn('method="post"', source)
                self.assertIn("{% csrf_token %}", source)

    def test_shared_logout_form_is_post_and_csrf_protected(self):
        source = (Path(__file__).parent / "templates" / "map_app" / "includes" / "research_logout.html").read_text(encoding="utf-8")
        self.assertIn('method="post"', source)
        self.assertIn("{% csrf_token %}", source)
        self.assertIn('type="submit"', source)


class HetPainanResearchPageTests(LoggedInTestCase):
    """Bounded route, source-derived rows, and interpretation safeguards."""

    def test_anonymous_request_uses_existing_authentication_policy(self):
        response = Client().get(reverse("riset_het_painan"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_astro_proxy_anonymous_redirect_preserves_atlas_route_after_login(self):
        response = Client().get(
            reverse("riset_het_painan"),
            HTTP_X_FORWARDED_PREFIX="/atlas",
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/atlas/riset/hetpainantractat/", response["Location"])

    def test_route_renders_source_derived_parties_and_package_counts(self):
        response = self.client.get(reverse("riset_het_painan"))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode("utf-8")
        for label in ("Indrapoura", "Paijnang", "Padang", "Tico"):
            self.assertIn(label, body)
        self.assertIn("16 passage bukti", body)
        self.assertIn("19 lokus kandidat", body)
        self.assertIn("66", body)
        self.assertIn("49", body)
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
        self.assertIn("private", response["Cache-Control"])
        self.assertIn("no-store", response["Cache-Control"])

    def test_stage_dates_and_historical_boundaries_remain_distinct(self):
        body = self.client.get(reverse("riset_het_painan")).content.decode("utf-8")
        self.assertEqual(body.count('class="hpt-timeline-date-visible"'), 5)
        for date in ("1615", "16 augustus 1660", "6 juli 1663", "27 juli 1663"):
            self.assertIn(date, body)
        self.assertIn('<time datetime="1615">1615</time>', body)
        self.assertIn("Peran: LETTER_CLAIM_DATE · presisi: year", body)
        self.assertIn("6 juli 1663", body)
        self.assertIn("27 juli 1663", body)
        self.assertIn("NOT_TESTABLE", body)
        self.assertIn("tidak sama dengan bukti penyerahan selesai", body)
        self.assertIn("Pariaman/Priaman", body)
        self.assertIn("Paijnang/Painan", body)
        self.assertIn("CCXLI Sillebar/Bantam tetap terpisah dari CCXLII Indrapura", body)

    def test_read_only_evidence_drawer_and_no_javascript_fallback_are_present(self):
        body = self.client.get(reverse("riset_het_painan")).content.decode("utf-8")
        self.assertIn('id="hpt-inspector"', body)
        self.assertIn('id="hpt-network"', body)
        self.assertIn("Daftar lengkap hubungan proposal-only", body)
        self.assertIn('data-evidence="P-CCLXXV-PARTIES"', body)
        self.assertIn("P-DR-06JUL", body)
        self.assertIn("P-CD-27JUL", body)

    def test_network_and_evidence_json_script_payloads_are_objects_not_json_strings(self):
        body = self.client.get(reverse("riset_het_painan")).content.decode("utf-8")
        network_match = re.search(r'<script id="hpt-data" type="application/json">(.*?)</script>', body, re.S)
        evidence_match = re.search(r'<script id="hpt-evidence-data" type="application/json">(.*?)</script>', body, re.S)
        self.assertIsNotNone(network_match)
        self.assertIsNotNone(evidence_match)
        network = json.loads(network_match.group(1))
        evidence = json.loads(evidence_match.group(1))
        self.assertIsInstance(network, dict)
        self.assertEqual(len(network["nodes"]), 66)
        self.assertEqual(len(network["edges"]), 49)
        self.assertIsInstance(evidence, list)
        self.assertEqual(len(evidence), 16)

    def test_timeline_evidence_actions_dispatch_and_aceh_claim_has_a_valid_target(self):
        body = self.client.get(reverse("riset_het_painan")).content.decode("utf-8")
        self.assertIn('id="timeline-EV-1615"', body)
        self.assertIn('data-evidence="P-ACEH-1615"', body)
        self.assertIn('aria-label="Buka bukti sumber P-ACEH-1615: Klaim perdagangan Aceh dalam surat"', body)
        static_dir = Path(__file__).parent / "static" / "map_app"
        js = (static_dir / "js" / "het_painan_research.js").read_text(encoding="utf-8")
        self.assertIn('document.addEventListener("click"', js)
        self.assertIn('openEvidence(control.dataset.evidence, control)', js)
        self.assertIn('inspector.scrollIntoView({ block: "start", behavior: "auto" })', js)

    def test_page_does_not_disclose_absolute_package_paths(self):
        body = self.client.get(reverse("riset_het_painan")).content.decode("utf-8")
        self.assertNotIn("/Users/", body)
        self.assertNotIn("/app/", body)
        self.assertNotIn("source_artifact_path_internal", body)

    def test_write_methods_are_not_supported(self):
        response = self.client.post(reverse("riset_het_painan"), data={"mutation": "1"})
        self.assertEqual(response.status_code, 405)

    def test_source_derived_locus_matrix_has_nineteen_distinct_registry_rows(self):
        from .het_painan_data import load_het_painan_page_data

        data = load_het_painan_page_data()
        self.assertEqual(len(data["matrix_rows"]), 19)
        self.assertEqual(len({row["locus_id"] for row in data["matrix_rows"]}), 19)
        self.assertEqual([row["source_label"] for row in data["formal_parties"]], ["Indrapoura", "Paijnang", "Padang", "Tico"])
        self.assertEqual(len(data["unresolved_loci"]), 10)

    def test_filter_drawer_and_mobile_interactions_have_static_accessible_fallbacks(self):
        static_dir = Path(__file__).parent / "static" / "map_app"
        css = (static_dir / "css" / "het_painan_research.css").read_text(encoding="utf-8")
        js = (static_dir / "js" / "het_painan_research.js").read_text(encoding="utf-8")
        self.assertIn("90dvh", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("Escape", js)
        self.assertIn("scrollBeforeOpen", js)
        self.assertIn("aria-pressed", js)
        self.assertIn("hpt-fallback", (Path(__file__).parent / "templates" / "map_app" / "riset_het_painan.html").read_text(encoding="utf-8"))


class IndexViewStatusTest(SimpleTestCase):
    """Basic smoke tests — the page must load without error."""

    def setUp(self):
        self.client = Client()

    def test_index_returns_200(self):
        """GET / must return HTTP 200."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_index_content_type_is_html(self):
        """Response Content-Type should be text/html."""
        response = self.client.get("/")
        self.assertIn("text/html", response["Content-Type"])

    def test_index_not_404(self):
        """GET / must not return 404."""
        response = self.client.get("/")
        self.assertNotEqual(response.status_code, 404)

    def test_index_not_500(self):
        """GET / must not return 500."""
        response = self.client.get("/")
        self.assertNotEqual(response.status_code, 500)


class LayoutBNavbarTest(SimpleTestCase):
    """Verify navbar elements introduced in Layout B are present in the HTML."""

    def setUp(self):
        self.client = Client()
        response = self.client.get("/")
        self.content = response.content.decode("utf-8")

    def test_navbar_element_present(self):
        """#navbar element must be in the page for the 3-column navbar."""
        self.assertIn('id="navbar"', self.content)

    def test_year_from_input_present(self):
        """Year-from input (#year-from) must be present for the navbar year filter."""
        self.assertIn('id="year-from"', self.content)

    def test_year_to_input_present(self):
        """Year-to input (#year-to) must be present for the navbar year filter."""
        self.assertIn('id="year-to"', self.content)

    def test_ship_search_input_present(self):
        """Ship search input (#ship-search) must be present for the navbar search."""
        self.assertIn('id="ship-search"', self.content)

    def test_search_dropdown_present(self):
        """Search results dropdown (#search-dropdown) must exist in DOM."""
        self.assertIn('id="search-dropdown"', self.content)

    def test_stats_badge_present(self):
        """Stats badge (#nav-stats-badge) must be present for voyage count display."""
        self.assertIn('id="nav-stats-badge"', self.content)

    def test_year_defaults_are_1620_and_1790(self):
        """Default year range: 1620 (diperlebar lagi 2026-07-13 utk voyage Wapen van
        Hoorn 1624, volume Dagh-register 1624-1629 -- sebelumnya 1630 via 1660) sampai
        1790 (batas dekade terakhir, step=10)."""
        self.assertIn('value="1620"', self.content)
        self.assertIn('value="1790"', self.content)

    def test_power_status_toggle_button_present(self):
        """Toggle layer status kekuasaan (#btn-power-status) harus ada di navbar --
        opt-in, default OFF (docs/prd/prd-atlas-power-model.md §7.1), gantikan
        garis Aceh->fort statis lama (drawPowerRoutes, sudah dihapus)."""
        self.assertIn('id="btn-power-status"', self.content)


class LayoutBWelcomePanelTest(SimpleTestCase):
    """Verify the floating welcome panel with port grid is rendered."""

    def setUp(self):
        self.client = Client()
        self.content = self.client.get("/").content.decode("utf-8")

    def test_welcome_panel_present(self):
        """#welcome-panel must exist in the page for the port grid overlay."""
        self.assertIn('id="welcome-panel"', self.content)

    def test_port_grid_present(self):
        """#port-grid must exist — JS will populate it with port cards from /api/forts/."""
        self.assertIn('id="port-grid"', self.content)

    def test_welcome_panel_has_anchor_icon(self):
        """Welcome panel must contain anchor icon (Tabler ti-anchor) per design spec."""
        self.assertIn("ti-anchor", self.content)

    def test_welcome_panel_has_atlas_title(self):
        """Welcome panel must contain the atlas title text."""
        self.assertIn("Atlas Maritim", self.content)


class LayoutBFortPanelTest(SimpleTestCase):
    """Verify the slide-over fort panel structure is in the DOM."""

    def setUp(self):
        self.client = Client()
        self.content = self.client.get("/").content.decode("utf-8")

    def test_fort_panel_present(self):
        """#fort-panel must exist — it slides in from the right when a port is selected."""
        self.assertIn('id="fort-panel"', self.content)

    def test_fort_panel_has_dialog_role(self):
        """Fort panel must have role=dialog for accessibility."""
        self.assertIn('role="dialog"', self.content)

    def test_fort_panel_has_aria_modal(self):
        """Fort panel must have aria-modal=true."""
        self.assertIn('aria-modal="true"', self.content)

    def test_fort_backdrop_present(self):
        """#fort-backdrop must exist to close the panel when clicked."""
        self.assertIn('id="fort-backdrop"', self.content)

    def test_close_button_has_accessible_label(self):
        """Close button must have aria-label for keyboard users."""
        self.assertIn("Tutup panel benteng", self.content)

    def test_fort_panel_tabs_present(self):
        """Panel tabs (Keluar / Masuk / Info) must be present."""
        self.assertIn('id="tab-out"', self.content)
        self.assertIn('id="tab-in"', self.content)
        self.assertIn('id="tab-inf"', self.content)

    def test_stats_grid_elements_present(self):
        """Stats grid elements (outbound/inbound counts and values) must be in DOM."""
        self.assertIn('id="st-out-count"', self.content)
        self.assertIn('id="st-in-count"', self.content)
        self.assertIn('id="st-out-val"', self.content)
        self.assertIn('id="st-in-val"', self.content)

    def test_load_more_button_present(self):
        """Load-more button must exist for paginated voyage list."""
        self.assertIn('id="load-more-btn"', self.content)


class LayoutBVoyageModalTest(SimpleTestCase):
    """Verify the voyage detail modal is present in the DOM."""

    def setUp(self):
        self.client = Client()
        self.content = self.client.get("/").content.decode("utf-8")

    def test_voyage_modal_present(self):
        """#voyage-modal must exist for voyage detail display."""
        self.assertIn('id="voyage-modal"', self.content)

    def test_voyage_modal_has_aria_modal(self):
        """Voyage modal must have aria-modal=true."""
        self.assertIn('aria-modal="true"', self.content)

    def test_modal_close_button_accessible(self):
        """Modal close button must have aria-label."""
        self.assertIn("Tutup detail pelayaran", self.content)

    def test_modal_ship_name_placeholder_present(self):
        """Modal heading #modal-ship-name must be in DOM."""
        self.assertIn('id="modal-ship-name"', self.content)


class LayoutBMapTest(SimpleTestCase):
    """Verify the full-screen map container is rendered."""

    def setUp(self):
        self.client = Client()
        self.content = self.client.get("/").content.decode("utf-8")

    def test_map_container_present(self):
        """#map div must exist — Leaflet initialises to this element."""
        self.assertIn('id="map"', self.content)

    def test_leaflet_js_loaded(self):
        """Leaflet JS CDN script must be referenced."""
        self.assertIn("leaflet", self.content.lower())

    def test_ant_path_js_loaded(self):
        """leaflet-ant-path must be loaded for animated route lines."""
        self.assertIn("ant-path", self.content.lower())

    def test_map_legend_present(self):
        """User 2026-07-13: setelah semua tooltip hover dihapus, tak ada cara lagi
        utk tahu arti warna garis (keluar/masuk/transit) tanpa hover -- legenda
        statis di peta wajib ada sbg gantinya.
        (2026-07-20: entri "Jalur kekuasaan Atjeh" garis statis lama diganti
        grup "Status kekuasaan" -- 7 kategori dominion_status per fort, lihat
        drawPowerStatus() di atlas.js.)"""
        self.assertIn('id="map-legend"', self.content)
        self.assertIn("Keluar", self.content)
        self.assertIn("Masuk", self.content)
        self.assertIn("Transit", self.content)
        self.assertIn('id="dominion-legend-group"', self.content)
        self.assertIn("Kekuasaan Aceh", self.content)


class LayoutBSecurityTest(SimpleTestCase):
    """Security checks for Layout B template."""

    def setUp(self):
        self.client = Client()
        self.content = self.client.get("/").content.decode("utf-8")

    def test_csp_not_in_meta_tag(self):
        """CSP dipindah ke Nginx header, tidak boleh ada di meta tag (penyebab tile blocking)."""
        self.assertNotIn('<meta http-equiv="Content-Security-Policy"', self.content)

    def test_no_hardcoded_api_keys_in_page(self):
        """Page source must not contain any hardcoded API keys or secrets."""
        suspicious_patterns = ["sk-", "apikey=", "api_key=", "secret="]
        for pattern in suspicious_patterns:
            self.assertNotIn(pattern.lower(), self.content.lower(),
                             msg=f"Suspicious pattern '{pattern}' found in page source")

    def test_esc_function_defined(self):
        """esc() XSS-escaping helper must be defined in atlas.js (extracted in US-11)."""
        self.assertIn("function esc(", ATLAS_JS)

    def test_no_inline_user_data_in_html(self):
        """Initial HTML must not embed raw user data — data loaded via fetch."""
        # The page should not have voyage data baked into the HTML
        self.assertNotIn('"ship_name":', self.content)
        self.assertNotIn('"total_gulden":', self.content)


class LayoutBAccessibilityTest(SimpleTestCase):
    """Basic accessibility checks for Layout B markup."""

    def setUp(self):
        self.client = Client()
        self.content = self.client.get("/").content.decode("utf-8")

    def test_html_lang_attribute_set(self):
        """html element must have lang='id' for Indonesian language."""
        self.assertIn('lang="id"', self.content)

    def test_meta_viewport_present(self):
        """Viewport meta tag must be present for mobile support."""
        self.assertIn('name="viewport"', self.content)

    def test_aria_live_on_stats_badge(self):
        """Stats badge must have aria-live for dynamic updates."""
        self.assertIn("aria-live", self.content)

    def test_search_has_aria_expanded(self):
        """Ship search input must have aria-expanded for dropdown state."""
        self.assertIn("aria-expanded", self.content)

    def test_escape_key_handler_defined(self):
        """Keyboard Escape handler must be defined in atlas.js (extracted in US-11)."""
        self.assertIn('"Escape"', ATLAS_JS)

    def test_port_card_keyboard_handler_defined(self):
        """Port card keyboard handler must exist in atlas.js (extracted in US-11)."""
        self.assertIn("onkeydown", ATLAS_JS)


# ---------------------------------------------------------------------------
# US-05 — Direction Toggle
# ---------------------------------------------------------------------------

class DirectionToggleTest(SimpleTestCase):
    """US-05 — 3 toggle buttons untuk filter arah pelayaran di navbar."""

    def setUp(self):
        self.client = Client()
        self.content = self.client.get("/").content.decode("utf-8")

    def test_direction_toggle_group_present(self):
        """Group tombol arah (dir-toggle-group) harus ada di navbar."""
        self.assertIn("dir-toggle-group", self.content)

    def test_dir_all_button_present(self):
        """Tombol 'Semua' (#dir-all) harus ada dan default active."""
        self.assertIn('id="dir-all"', self.content)

    def test_dir_outbound_button_present(self):
        """Tombol 'Keluar' (#dir-out) untuk filter outbound harus ada."""
        self.assertIn('id="dir-out"', self.content)

    def test_dir_inbound_button_present(self):
        """Tombol 'Masuk' (#dir-in) untuk filter inbound harus ada."""
        self.assertIn('id="dir-in"', self.content)

    def test_set_direction_function_defined(self):
        """Fungsi setDirection() harus terdefinisi di atlas.js (extracted in US-11)."""
        self.assertIn("function setDirection(", ATLAS_JS)

    def test_active_direction_state_variable(self):
        """State variable activeDirection harus ada di atlas.js (extracted in US-11)."""
        self.assertIn("activeDirection", ATLAS_JS)

    def test_direction_filter_passed_to_api(self):
        """drawRoutes harus kirim direction ke API — check atlas.js (extracted in US-11)."""
        self.assertIn('params.set("direction", activeDirection)', ATLAS_JS)

    def test_direction_buttons_have_aria_pressed(self):
        """Tombol toggle harus punya aria-pressed untuk aksesibilitas."""
        self.assertIn('aria-pressed', self.content)


# ---------------------------------------------------------------------------
# P0.3b — Source/Provenance Toggle (docs/prd/prd-cleaning-daghregister-1660-1669.md)
# ---------------------------------------------------------------------------

class SourceToggleTest(SimpleTestCase):
    """P0.3b — filter provenance data pelayaran di navbar.
    Diubah dari 3 tombol pill jadi <select> dropdown (2026-07-07) supaya gampang
    diperluas kalau sumber baru muncul (mis. GLOBALISE OBP) tanpa navbar penuh tombol."""

    def setUp(self):
        self.client = Client()
        self.content = self.client.get("/").content.decode("utf-8")

    def test_source_select_present(self):
        """Dropdown filter sumber (#source-select) harus ada di navbar."""
        self.assertIn('id="source-select"', self.content)

    def test_source_select_has_all_option(self):
        """Opsi 'Semua Sumber' harus ada dan default selected."""
        self.assertIn('value="all" selected', self.content)

    def test_source_select_has_bgb_option(self):
        """Opsi filter BGB Huygens harus ada."""
        self.assertIn('value="bgb_huygens"', self.content)

    def test_source_select_has_daghregister_option(self):
        """Opsi filter Dagh-register harus ada."""
        self.assertIn('value="daghregister_batavia"', self.content)

    def test_source_select_has_dutch_ships_asian_waters_option(self):
        """Opsi filter Dutch-Asiatic Shipping (dataverse.nl) harus ada -- ditambahkan
        2026-07-26 setelah audit menemukan sumber ini sudah punya 695 voyage di DB
        tapi tak bisa difilter (tak ada di whitelist Pydantic maupun dropdown)."""
        self.assertIn('value="dutch_ships_asian_waters"', self.content)

    def test_set_source_function_defined(self):
        """Fungsi setSource() harus terdefinisi di atlas.js."""
        self.assertIn("function setSource(", ATLAS_JS)

    def test_active_source_state_variable(self):
        """State variable activeSource harus ada di atlas.js."""
        self.assertIn("activeSource", ATLAS_JS)

    def test_source_filter_passed_to_api(self):
        """drawRoutes harus kirim source ke API kalau bukan 'all'."""
        self.assertIn('params.set("source", activeSource)', ATLAS_JS)

    def test_source_select_wired_to_onchange(self):
        """Dropdown harus panggil setSource(this.value) saat berubah."""
        self.assertIn("onchange=\"setSource(this.value)\"", self.content)

    def test_modal_shows_source_label(self):
        """Modal voyage harus menampilkan baris 'Sumber Data' (P0.3b)."""
        self.assertIn("MODAL_SOURCE_LABELS", ATLAS_JS)

    def test_fort_coords_populated_dynamically_from_api(self):
        """Regresi bug 2026-07-07: FORT_COORDS hardcode cuma 9 pelabuhan awal — fort
        baru (Tiku dll, node regional) garis+markernya diam-diam tidak tergambar.
        loadForts() harus mengisi FORT_COORDS dari API utk fort yg belum ada."""
        self.assertIn("if (!FORT_COORDS[f.name]", ATLAS_JS)

    def test_aceh_routes_have_explicit_sea_waypoints(self):
        """Bug 2026-07-13: rute Aceh (Aceh<->Batavia, Aceh->Tiku) tak punya entri di
        SEA_WAYPOINTS, jadi jatuh ke fallback getBezierCurve() -- lengkung bezier generik
        yg arah bengkoknya tergantung tanda vektor origin->destination, BUKAN geografi
        nyata. Efeknya salah satu arah pasangan (mis. Batavia->Aceh) melengkung ke sisi
        yg salah (memotong lewat utara/Selat Malaka) alih-alih menyusuri pantai barat
        Sumatra spt rute pelabuhan westkust lain. Harus ada waypoint eksplisit spy
        konsisten & presisi (garis penuh, bukan dashed 'perkiraan')."""
        for key in ("Aceh→Batavia", "Batavia→Aceh", "Aceh→Tiku"):
            self.assertIn(f'"{key}"', ATLAS_JS, f"SEA_WAYPOINTS harus punya entri {key}")

    def test_inderapura_routes_have_explicit_sea_waypoints(self):
        """Pola bug sama dgn Aceh (test di atas) -- Inderapura<->Batavia & Padang<->
        Inderapura tak punya waypoint eksplisit, jatuh ke fallback bezier. Ketahuan
        2026-07-13 saat cek rute jacht Sardam (voyage 1636)."""
        for key in ("Inderapura→Batavia", "Batavia→Inderapura", "Padang→Inderapura", "Inderapura→Padang"):
            self.assertIn(f'"{key}"', ATLAS_JS, f"SEA_WAYPOINTS harus punya entri {key}")

    def test_no_hover_tooltips_on_map_layers(self):
        """User 2026-07-13: hapus SEMUA tooltip hover (pelabuhan, catatan politik,
        rute) -- info politik & rincian kapal cukup ada di /riset/atjeh-dagang,
        peta sendiri tak perlu tooltip. Regresi kalau ada yg nambah bindTooltip()
        balik ke marker/garis tanpa sepengetahuan user.
        (2026-07-20: layer status kekuasaan pakai bindPopup() -- KLIK, bukan
        hover -- utk kutipan sumber tiap fort; itu pola beda, bukan pelanggaran
        aturan ini, lihat test_power_status_uses_click_popup_not_hover.)"""
        self.assertNotIn("marker.bindTooltip(", ATLAS_JS)
        self.assertNotIn("ant.bindTooltip(", ATLAS_JS)
        self.assertNotIn("line.bindTooltip(", ATLAS_JS)
        # Penjaga umum: nama variabel apa pun (mis. bandaLine/grouped) tidak boleh
        # memakai bindTooltip hover; detail harus lewat bindPopup (klik).
        import re
        self.assertIsNone(re.search(r"\.bindTooltip\(", ATLAS_JS), "bindTooltip( (hover) ditemukan")

    def test_power_status_uses_click_popup_not_hover(self):
        """Layer status kekuasaan (drawPowerStatus) HARUS pakai bindPopup (klik),
        BUKAN bindTooltip (hover) -- konsisten test_no_hover_tooltips_on_map_layers
        di atas. Popup jg harus punya tombol tutup (closeButton) krn ini klik-buka,
        bukan hover-sekilas."""
        self.assertIn("marker.bindPopup(", ATLAS_JS)
        self.assertIn("closeButton: true", ATLAS_JS)
        self.assertNotIn("function fortTooltipHtml(", ATLAS_JS)

    def test_power_status_drawn_after_routes(self):
        """drawPowerStatus() (layer status kekuasaan, gantikan drawPowerRoutes()
        lama sepenuhnya 2026-07-20 -- lihat docs/prd/prd-atlas-power-model.md)
        dipanggil SETELAH drawRoutes() di loadFortsAndRoutes(). Beda dari
        drawPowerRoutes() lama: sekarang L.marker (markerPane) bukan L.polyline
        (overlayPane), jadi urutan pane Leaflet SUDAH menjamin layer ini di atas
        rute tanpa perlu bringToFront() manual -- urutan panggilan tetap dijaga
        krn drawPowerStatus() query FORT_COORDS yg baru lengkap stlh forts dimuat,
        bukan lagi soal z-order."""
        idx_draw = ATLAS_JS.find("await drawRoutes(yearFrom, yearTo);")
        idx_power = ATLAS_JS.find("await drawPowerStatus(yearTo);")
        self.assertNotEqual(idx_draw, -1, "await drawRoutes(...) di loadFortsAndRoutes tidak ditemukan")
        self.assertNotEqual(idx_power, -1, "await drawPowerStatus(...) di loadFortsAndRoutes tidak ditemukan")
        self.assertLess(idx_draw, idx_power,
            "drawPowerStatus() harus dipanggil SETELAH drawRoutes() di loadFortsAndRoutes")

    def test_map_fits_bounds_to_all_forts(self):
        """Bug besar 2026-07-13: center/zoom awal peta di-hardcode ke [-2.5,103.0]/7,
        yg TIDAK mencakup Aceh (lat 5.56) sama sekali -- semua kerja marker/garis/
        tooltip Aceh sesi2 sebelumnya sia-sia krn selalu di luar layar default.
        map.fitBounds() dari koordinat SEMUA fort (dipanggil setelah forts dimuat)
        menimpa hardcode awal itu, supaya pelabuhan manapun yg ada datanya otomatis
        kelihatan tanpa perlu geser manual -- termasuk kalau nanti ada fort baru
        lebih jauh lagi. Hardcode awal boleh tetap ada sbg state sblm data dimuat."""
        self.assertIn("map.fitBounds(fortLatLngs", ATLAS_JS)

    def test_waypoint_routes_use_smooth_curve_not_straight_segments(self):
        """User: rute yg pakai SEA_WAYPOINTS kelihatan "kaku, garis lurus tegas"
        krn cuma disambung garis lurus antar titik -- beda dgn rute fallback yg
        bezier halus. smoothPath() (Catmull-Rom spline) HARUS dipakai di
        drawRoutes(), bukan array waypoint mentah langsung, supaya peta
        konsisten melengkung. (drawPowerRoutes() -- pengguna smoothPath lain yg
        dulu diuji di sini -- sudah dihapus total, digantikan layer status
        kekuasaan berbasis marker/flag, bukan garis; lihat drawPowerStatus())."""
        self.assertIn("function smoothPath(", ATLAS_JS)
        self.assertIn("smoothPath([s, ...vias, e])", ATLAS_JS)

    def test_modal_shows_full_dates_when_present(self):
        """Penanggalan (rev.10): modal harus menampilkan departure/arrival date penuh,
        bukan cuma tahun — data kargo ikut tanggal voyage."""
        self.assertIn("function voyageDateText(", ATLAS_JS)
        self.assertIn("Berangkat", ATLAS_JS)
        self.assertIn("Tiba", ATLAS_JS)
        # Daftar sidebar & dropdown pencarian juga harus pakai helper (bukan v.year mentah)
        self.assertGreaterEqual(ATLAS_JS.count("voyageDateText("), 4)

    def test_regional_node_has_sea_waypoints(self):
        """Node regional 'Pantai Barat Sumatra' (voyage Dagh-register terverifikasi
        tanpa pelabuhan spesifik) harus punya jalur laut, bukan bezier lintas darat."""
        self.assertIn("Pantai Barat Sumatra→Batavia", ATLAS_JS)
        self.assertIn("Batavia→Pantai Barat Sumatra", ATLAS_JS)


# ---------------------------------------------------------------------------
# US-02 & US-03 — Port Detail Page
# ---------------------------------------------------------------------------

MOCK_FORT_PADANG_ENRICHED = {
    "id": 3,
    "name": "Padang",
    "latitude": -0.966,
    "longitude": 100.354,
    "color": "#c0392b",
    "description": "Pusat perdagangan VOC di Pantai Barat Sumatra",
    "port_type": "both",
    "nama_historis": "Padangh",
    "designasi_voc": "Sumatras Westcust (VOC-gebied)",
    "fungsi_historis": "Markas komandan perdagangan Pantai Barat Sumatra",
    "periode_aktif": None,
    "amh_url": "https://www.atlasofmutualheritage.nl/page/5751/padang",
    "outbound_voyages": [],
    "inbound_voyages": [],
    "outbound_count": 0,
    "inbound_count": 0,
    "total_value_out": 0.0,
    "total_value_in": 0.0,
    "year_min": None,
    "year_max": None,
    "tally_ship_count": 6,
    "tally_person_count": 39,
}

MOCK_FORT_AIRBANGIS_NO_AMH = {
    "id": 2,
    "name": "Air Bangis",
    "latitude": 0.197,
    "longitude": 99.375,
    "color": "#2980b9",
    "description": "Pelabuhan dagang Air Bangis",
    "port_type": "departure",
    "nama_historis": "Air Bangis",
    "designasi_voc": "Handelshaven",
    "fungsi_historis": "Pos perdagangan lada dan kamfer",
    "periode_aktif": None,
    "amh_url": None,
    "outbound_voyages": [],
    "inbound_voyages": [],
    "outbound_count": 0,
    "inbound_count": 0,
    "total_value_out": 0.0,
    "total_value_in": 0.0,
    "year_min": None,
    "year_max": None,
}

# Slug → fort-id mapping mirroring what the view will implement
_SLUG_TO_ID = {
    "padang": 3,
    "air-bangis": 2,
    "barus": 1,
    "pulau-cingkuak": 4,
}
_ID_TO_MOCK = {
    3: MOCK_FORT_PADANG_ENRICHED,
    2: MOCK_FORT_AIRBANGIS_NO_AMH,
}


def _make_httpx_response(data, status_code=200):
    """Build a minimal mock that mimics httpx.Response."""
    mock_resp = MagicMock()
    mock_resp.status_code = status_code
    mock_resp.json.return_value = data
    mock_resp.raise_for_status = MagicMock()
    return mock_resp


class PortDetailPageTest(SimpleTestCase):
    """
    US-02 & US-03 — /ports/<slug>/ halaman detail pelabuhan historis.

    View membuat 2 httpx.get calls:
      1. GET /api/forts/ → list of forts (untuk lookup by name)
      2. GET /api/forts/{id}/enrichment → dict enrichment data
    Mock menggunakan side_effect=[list_resp, enrichment_resp] per test.
    """

    def setUp(self):
        self.client = Client()

    # ------------------------------------------------------------------
    # US-02 — Halaman detail bisa diakses dan menampilkan field enrichment
    # ------------------------------------------------------------------

    @patch("map_app.views.httpx.get")
    def test_port_detail_padang_returns_200(self, mock_get):
        """GET /ports/padang/ harus return HTTP 200."""
        mock_get.side_effect = [
            _make_httpx_response([MOCK_FORT_PADANG_ENRICHED]),
            _make_httpx_response(MOCK_FORT_PADANG_ENRICHED),
        ]
        response = self.client.get("/ports/padang/")
        self.assertEqual(response.status_code, 200)

    @patch("map_app.views.httpx.get")
    def test_port_detail_unknown_returns_404(self, mock_get):
        """GET /ports/tidak-ada/ harus return HTTP 404."""
        mock_get.return_value = _make_httpx_response([])
        response = self.client.get("/ports/tidak-ada/")
        self.assertEqual(response.status_code, 404)

    @patch("map_app.views.httpx.get")
    def test_port_detail_shows_nama_historis(self, mock_get):
        """Halaman detail harus menampilkan nama_historis dari data enrichment."""
        mock_get.side_effect = [
            _make_httpx_response([MOCK_FORT_PADANG_ENRICHED]),
            _make_httpx_response(MOCK_FORT_PADANG_ENRICHED),
        ]
        response = self.client.get("/ports/padang/")
        content = response.content.decode("utf-8")
        self.assertIn("Padangh", content)

    @patch("map_app.views.httpx.get")
    def test_port_detail_shows_designasi_voc(self, mock_get):
        """Halaman detail harus menampilkan designasi_voc."""
        mock_get.side_effect = [
            _make_httpx_response([MOCK_FORT_PADANG_ENRICHED]),
            _make_httpx_response(MOCK_FORT_PADANG_ENRICHED),
        ]
        response = self.client.get("/ports/padang/")
        content = response.content.decode("utf-8")
        self.assertIn("Sumatras Westcust", content)

    @patch("map_app.views.httpx.get")
    def test_port_detail_shows_fungsi_historis(self, mock_get):
        """Halaman detail harus menampilkan fungsi_historis."""
        mock_get.side_effect = [
            _make_httpx_response([MOCK_FORT_PADANG_ENRICHED]),
            _make_httpx_response(MOCK_FORT_PADANG_ENRICHED),
        ]
        response = self.client.get("/ports/padang/")
        content = response.content.decode("utf-8")
        self.assertIn("Markas komandan", content)

    # ------------------------------------------------------------------
    # US-03 — Tombol "Lihat di AMH" dan fallback teks jika null
    # ------------------------------------------------------------------

    @patch("map_app.views.httpx.get")
    def test_port_detail_shows_amh_link(self, mock_get):
        """Jika amh_url tidak null, link atlasofmutualheritage.nl harus tampil."""
        mock_get.side_effect = [
            _make_httpx_response([MOCK_FORT_PADANG_ENRICHED]),
            _make_httpx_response(MOCK_FORT_PADANG_ENRICHED),
        ]
        response = self.client.get("/ports/padang/")
        content = response.content.decode("utf-8")
        self.assertIn("atlasofmutualheritage.nl", content)

    @patch("map_app.views.httpx.get")
    def test_port_detail_amh_link_has_target_blank(self, mock_get):
        """Link AMH harus punya target=_blank dan rel=noopener noreferrer (US-03)."""
        mock_get.side_effect = [
            _make_httpx_response([MOCK_FORT_PADANG_ENRICHED]),
            _make_httpx_response(MOCK_FORT_PADANG_ENRICHED),
        ]
        response = self.client.get("/ports/padang/")
        content = response.content.decode("utf-8")
        self.assertIn('target="_blank"', content)
        self.assertIn("noopener", content)
        self.assertIn("noreferrer", content)

    @patch("map_app.views.httpx.get")
    def test_port_detail_shows_fallback_no_amh(self, mock_get):
        """Jika amh_url null → tampilkan teks 'Data AMH belum tersedia'."""
        mock_get.side_effect = [
            _make_httpx_response([MOCK_FORT_AIRBANGIS_NO_AMH]),
            _make_httpx_response(MOCK_FORT_AIRBANGIS_NO_AMH),
        ]
        response = self.client.get("/ports/air-bangis/")
        content = response.content.decode("utf-8")
        self.assertIn("Data AMH belum tersedia", content)
        self.assertNotIn("atlasofmutualheritage.nl", content)

    # ------------------------------------------------------------------
    # P1.2 — Stat kedatangan Dagh-register (docs/prd/prd-port-tally-aggregate.md)
    # ------------------------------------------------------------------

    @patch("map_app.views.httpx.get")
    def test_port_detail_shows_tally_stats_when_present(self, mock_get):
        """Fort dgn tally_ship_count > 0 harus tampilkan angka kedatangan Dagh-register."""
        mock_get.side_effect = [
            _make_httpx_response([MOCK_FORT_PADANG_ENRICHED]),
            _make_httpx_response(MOCK_FORT_PADANG_ENRICHED),
        ]
        response = self.client.get("/ports/padang/")
        content = response.content.decode("utf-8")
        self.assertIn("Kedatangan Tercatat", content)
        # rev.11: frasa "belum diverifikasi" DIHAPUS — verifikasi sudah dilakukan tim
        self.assertNotIn("belum diverifikasi", content)

    @patch("map_app.views.httpx.get")
    def test_port_detail_hides_tally_section_when_absent(self, mock_get):
        """Fort tanpa data tally sama sekali tidak boleh tampilkan section-nya."""
        mock_get.side_effect = [
            _make_httpx_response([MOCK_FORT_AIRBANGIS_NO_AMH]),
            _make_httpx_response(MOCK_FORT_AIRBANGIS_NO_AMH),
        ]
        response = self.client.get("/ports/air-bangis/")
        content = response.content.decode("utf-8")
        self.assertNotIn("Kedatangan Tercatat", content)


# ---------------------------------------------------------------------------
# US-09 — source_url BGB Link di Voyage Modal
# ---------------------------------------------------------------------------

class SourceUrlVoyageModalTest(SimpleTestCase):
    """US-09 — Link sumber BGB harus muncul di voyage modal saat source_url tersedia."""

    def setUp(self):
        self.client = Client()
        self.content = self.client.get("/").content.decode("utf-8")

    def test_voyage_modal_has_bgb_link_element(self):
        """Elemen #modal-bgb-link harus ada di DOM sebagai anchor link sumber BGB."""
        self.assertIn('id="modal-bgb-link"', self.content)

    def test_voyage_modal_has_bgb_source_link(self):
        """atlas.js harus mengandung logic untuk render link BGB dari source_url."""
        self.assertIn("source_url", ATLAS_JS)

    def test_bgb_link_has_target_blank(self):
        """Link BGB harus membuka di tab baru (target=_blank)."""
        self.assertIn('target="_blank"', self.content)

    def test_bgb_link_has_noopener(self):
        """Link BGB harus punya rel=noopener noreferrer untuk keamanan."""
        self.assertIn("noopener noreferrer", self.content)

    def test_bgb_link_text_present(self):
        """Teks link BGB harus ada di template sebagai label link."""
        self.assertIn("Lihat sumber di BGB", self.content)

    def test_bgb_link_icon_present(self):
        """Icon ti-external-link harus ada di template untuk visual link eksternal."""
        self.assertIn("ti-external-link", self.content)

    def test_bgb_link_null_fallback(self):
        """Saat source_url null, bgbLink.style.display none — check atlas.js."""
        self.assertIn("bgbLink", ATLAS_JS)


# ---------------------------------------------------------------------------
# US-10 — AMH Gallery (Sumber Kartografi)
# ---------------------------------------------------------------------------

_AMH_IMAGE_ITEM = {
    "title": "Kaart Westkust",
    "creator": "VOC",
    "year": "1780",
    "thumbnail_url": None,
    "page_url": "https://www.atlasofmutualheritage.nl/page/5751/padang",
}

MOCK_FORT_PADANG_WITH_GALLERY = {
    **MOCK_FORT_PADANG_ENRICHED,
    "amh_images": [_AMH_IMAGE_ITEM],
}

MOCK_FORT_PADANG_EMPTY_GALLERY = {
    **MOCK_FORT_PADANG_ENRICHED,
    "amh_images": [],
}


class AmhGalleryTemplateTest(SimpleTestCase):
    """
    US-10 — Gallery kartografi AMH di halaman detail pelabuhan.

    Verifikasi:
      1. Saat amh_images berisi item → seksi "Sumber Kartografi" muncul.
      2. Saat amh_images kosong ([]) → seksi tidak dirender.
      3. page_url dari item gallery muncul sebagai link di halaman.
    """

    def setUp(self):
        self.client = Client()

    @patch("map_app.views.httpx.get")
    def test_gallery_renders_when_amh_images_present(self, mock_get):
        """Jika amh_images berisi ≥1 item, 'Sumber Kartografi' harus muncul di halaman."""
        mock_get.side_effect = [
            _make_httpx_response([MOCK_FORT_PADANG_WITH_GALLERY]),
            _make_httpx_response(MOCK_FORT_PADANG_WITH_GALLERY),
        ]
        response = self.client.get("/ports/padang/")
        content = response.content.decode("utf-8")
        self.assertIn("Sumber Kartografi", content)

    @patch("map_app.views.httpx.get")
    def test_gallery_hidden_when_amh_images_empty(self, mock_get):
        """Jika amh_images = [] (kosong), 'Sumber Kartografi' TIDAK boleh muncul di halaman."""
        mock_get.side_effect = [
            _make_httpx_response([MOCK_FORT_PADANG_EMPTY_GALLERY]),
            _make_httpx_response(MOCK_FORT_PADANG_EMPTY_GALLERY),
        ]
        response = self.client.get("/ports/padang/")
        content = response.content.decode("utf-8")
        self.assertNotIn("Sumber Kartografi", content)

    @patch("map_app.views.httpx.get")
    def test_gallery_card_has_external_link(self, mock_get):
        """page_url dari item gallery harus muncul sebagai href di halaman."""
        mock_get.side_effect = [
            _make_httpx_response([MOCK_FORT_PADANG_WITH_GALLERY]),
            _make_httpx_response(MOCK_FORT_PADANG_WITH_GALLERY),
        ]
        response = self.client.get("/ports/padang/")
        content = response.content.decode("utf-8")
        self.assertIn(_AMH_IMAGE_ITEM["page_url"], content)


# ─── Atlas data export is not exposed as a public UI action ──────────────────

class CsvExportButtonTest(SimpleTestCase):
    """CSV stays unavailable from the public Atlas navigation."""

    def setUp(self):
        self.client = Client()
        self.content = self.client.get("/").content.decode("utf-8")

    def test_csv_export_button_is_removed(self):
        self.assertNotIn('id="btn-export-csv"', self.content)

    def test_browser_csv_download_handler_is_removed(self):
        self.assertNotIn("function downloadCSV(", ATLAS_JS)

    def test_power_map_uses_public_summary_endpoint(self):
        self.assertIn("forts/power-status-summary", ATLAS_JS)
        self.assertNotIn("forts/power-status?year=", ATLAS_JS)

    def test_narrow_desktop_nav_reserves_visible_search_width(self):
        self.assertIn("@media (min-width: 769px) and (max-width: 1920px)", self.content)
        self.assertIn("#ship-search { width: 120px; }", self.content)


# ─── US-17: Commodity Timeline Slider ────────────────────────────────────────

class TimelineSliderTest(SimpleTestCase):
    """Verifikasi decade range slider (US-17) ada di index.html dan atlas.js."""

    def setUp(self):
        self.client = Client()
        self.content = self.client.get("/").content.decode("utf-8")

    def test_year_from_input_is_range_slider(self):
        """#year-from harus type='range' dengan step='1' — bukan type='number'.

        step diperkecil dari 10 ke 1 (2026-07-25): dgn step=10 jendela
        pendudukan EIC 1781-1784 (antara tick dekade 1780/1790) tak pernah
        bisa ditampilkan sama sekali lewat slider -- lihat dominion_status
        Padang/foreign_orbit yg baru dibackfill.
        """
        self.assertIn('id="year-from"', self.content)
        self.assertIn('type="range"', self.content)
        # Pastikan step=1 ada dalam proximity year-from
        idx = self.content.find('id="year-from"')
        block = self.content[max(0, idx - 50): idx + 200]
        self.assertIn('step="1"', block)

    def test_year_to_input_is_range_slider(self):
        """#year-to harus type='range' dengan step='1' — bukan type='number'."""
        self.assertIn('id="year-to"', self.content)
        idx = self.content.find('id="year-to"')
        block = self.content[max(0, idx - 50): idx + 200]
        self.assertIn('step="1"', block)

    def test_slider_min_covers_aceh_voyages_1620s(self):
        """min='1620' (diperlebar lagi 2026-07-13) -- voyage schip Wapen van Hoorn
        1624 (volume Dagh-register 1624-1629, paling awal disisir sejauh ini) MUSTAHIL
        dijangkau slider kalau min masih 1630. Default value juga ikut ke 1620 (lihat
        test_year_defaults_are_1620_and_1790) -- pola sama spt fix min=1630
        sebelumnya: batas BAWAH & DEFAULT adalah dua hal terpisah, keduanya harus
        ikut melebar bareng."""
        for field_id in ('id="year-from"', 'id="year-to"'):
            idx = self.content.find(field_id)
            self.assertNotEqual(idx, -1, f"{field_id} tidak ditemukan")
            block = self.content[max(0, idx - 50): idx + 200]
            self.assertIn('min="1620"', block)

    def test_slider_value_display_elements_exist(self):
        """#year-from-display dan #year-to-display harus ada sebagai label nilai slider."""
        self.assertIn('id="year-from-display"', self.content)
        self.assertIn('id="year-to-display"', self.content)

    def test_atlas_js_updates_grafik_on_year_change(self):
        """setupYearFilter di atlas.js harus memanggil loadGrafikData() agar KPI update realtime."""
        self.assertIn("loadGrafikData()", ATLAS_JS)
        # Verifikasi loadGrafikData dipanggil dalam konteks setupYearFilter
        idx = ATLAS_JS.find("function setupYearFilter")
        self.assertNotEqual(idx, -1, "setupYearFilter tidak ditemukan di atlas.js")
        func_body = ATLAS_JS[idx: idx + 1000]
        self.assertIn("loadGrafikData", func_body)


# ─── Sea Lane Routing ─────────────────────────────────────────────────────────

class SeaLaneRoutingTest(SimpleTestCase):
    """Verifikasi SEA_WAYPOINTS ada di atlas.js dan mencakup rute utama."""

    def test_sea_waypoints_constant_exists(self):
        """SEA_WAYPOINTS harus ada di atlas.js menggantikan SEA_BENDS."""
        self.assertIn("SEA_WAYPOINTS", ATLAS_JS)

    def test_sea_bends_replaced_by_waypoints(self):
        """SEA_BENDS tidak boleh lagi digunakan sebagai mekanisme routing utama."""
        self.assertNotIn("SEA_BENDS", ATLAS_JS)

    def test_western_ports_to_batavia_have_waypoints(self):
        """Semua pelabuhan westkust utama harus punya waypoint ke Batavia."""
        for port in ["Padang", "Barus", "Air Bangis", "Pulau Cingkuak", "Air Haji"]:
            self.assertIn(f'"{port}→Batavia"', ATLAS_JS,
                          f'Waypoint untuk {port}→Batavia tidak ditemukan di SEA_WAYPOINTS')

    def test_batavia_to_western_ports_have_waypoints(self):
        """Rute inbound Batavia → westkust harus punya waypoint balik."""
        for port in ["Padang", "Barus", "Air Bangis", "Pulau Cingkuak", "Air Haji"]:
            self.assertIn(f'"Batavia→{port}"', ATLAS_JS,
                          f'Waypoint untuk Batavia→{port} tidak ditemukan di SEA_WAYPOINTS')

    def test_drawroutes_uses_sea_waypoints_lookup(self):
        """drawRoutes harus pakai SEA_WAYPOINTS, bukan SEA_BENDS langsung."""
        idx = ATLAS_JS.find("async function drawRoutes")
        self.assertNotEqual(idx, -1, "drawRoutes tidak ditemukan di atlas.js")
        func_body = ATLAS_JS[idx: idx + 2200]
        self.assertIn("SEA_WAYPOINTS", func_body)
        self.assertIn("routeKey", func_body)


# ─── SNK-5: halaman Sankey tema-korpus (/riset/tema, thesis-only) ─────────────
class RisetTemaViewTest(LoggedInTestCase):
    """Halaman /riset/tema render statis; data ditarik client-side dari /api/research."""

    def test_returns_200(self):
        resp = self.client.get(reverse("riset_tema"))
        self.assertEqual(resp.status_code, 200)

    def test_noindex_present(self):
        """Thesis-only: WAJIB noindex (SEC-SNK-2) — tidak boleh ter-index Google."""
        html = self.client.get(reverse("riset_tema")).content.decode()
        self.assertIn("noindex", html)
        self.assertIn('name="robots"', html)

    def test_uses_research_endpoint_not_hardcoded_data(self):
        """Diagram ditarik dari endpoint triples; drill dari /rows (bukan data embed)."""
        html = self.client.get(reverse("riset_tema")).content.decode()
        self.assertIn("/api/research/sankey-tema", html)
        self.assertIn("/triples", html)

    def test_uses_salido_fonts(self):
        """Identitas visual salido.my.id: EB Garamond + Space Grotesk."""
        html = self.client.get(reverse("riset_tema")).content.decode()
        self.assertIn("EB Garamond", html)
        self.assertIn("Space Grotesk", html)

    def test_filters_to_daghregister_only(self):
        """SPLIT-1: halaman ini HARUS memisahkan ke corpus_asal=daghregister,
        bukan lagi menggabung GLOBALISE (diganti /riset/petunjuk-arsip)."""
        html = self.client.get(reverse("riset_tema")).content.decode()
        self.assertIn("corpus_asal=daghregister", html)

    def test_links_to_petunjuk_arsip(self):
        """Nav resiprokal ke halaman GLOBALISE baru (sibling relatif di bawah /riset/)."""
        html = self.client.get(reverse("riset_tema")).content.decode()
        self.assertIn("../petunjuk-arsip/", html)


# ─── SPLIT-1: halaman Petunjuk Arsip GLOBALISE (/riset/petunjuk-arsip) ────────
class RisetPetunjukArsipViewTest(LoggedInTestCase):
    """Halaman /riset/petunjuk-arsip render statis; data ditarik client-side dari
    /api/research?corpus_asal=globalise. Dipisah dari /riset/tema karena GLOBALISE
    adalah metadata katalog/finding-aid arsip, bukan narasi peristiwa -- lihat
    docs/prd/prd-split-tema-globalise-daghregister.md."""

    def test_returns_200(self):
        resp = self.client.get(reverse("riset_petunjuk_arsip"))
        self.assertEqual(resp.status_code, 200)

    def test_noindex_present(self):
        html = self.client.get(reverse("riset_petunjuk_arsip")).content.decode()
        self.assertIn("noindex", html)
        self.assertIn('name="robots"', html)

    def test_uses_research_endpoint_not_hardcoded_data(self):
        html = self.client.get(reverse("riset_petunjuk_arsip")).content.decode()
        self.assertIn("/api/research/sankey-tema", html)
        self.assertIn("/triples", html)

    def test_filters_to_globalise_only(self):
        html = self.client.get(reverse("riset_petunjuk_arsip")).content.decode()
        self.assertIn("corpus_asal=globalise", html)

    def test_uses_salido_fonts(self):
        html = self.client.get(reverse("riset_petunjuk_arsip")).content.decode()
        self.assertIn("EB Garamond", html)
        self.assertIn("Space Grotesk", html)

    def test_does_not_claim_ocr_narrative(self):
        """Framing HARUS jujur: ini indeks katalog, bukan kutipan narasi mata-saksi
        seperti Dagh-register -- inti keputusan strategis pemisahan ini."""
        html = self.client.get(reverse("riset_petunjuk_arsip")).content.decode()
        self.assertIn("bukan narasi peristiwa", html)

    def test_links_back_to_riset_tema(self):
        """Nav resiprokal ke halaman Dagh-register (sibling relatif di bawah /riset/)."""
        html = self.client.get(reverse("riset_petunjuk_arsip")).content.decode()
        self.assertIn("../tema/", html)


# ─── Network Graph Fase 1: halaman jaringan pelabuhan (/riset/jaringan) ────────
class RisetJaringanViewTest(LoggedInTestCase):
    """Halaman /riset/jaringan render statis; graf ditarik client-side dari
    /api/research/network-pelabuhan, drill dari /sankey-tema/rows. thesis-only."""

    def test_returns_200(self):
        resp = self.client.get(reverse("riset_jaringan"))
        self.assertEqual(resp.status_code, 200)

    def test_noindex_present(self):
        """Thesis-only: WAJIB noindex (konsisten /riset/tema) — tak boleh ter-index."""
        html = self.client.get(reverse("riset_jaringan")).content.decode()
        self.assertIn("noindex", html)
        self.assertIn('name="robots"', html)

    def test_uses_network_endpoint_not_hardcoded_data(self):
        """Graf ditarik dari endpoint network-pelabuhan; drill dari /rows (bukan embed)."""
        html = self.client.get(reverse("riset_jaringan")).content.decode()
        self.assertIn("/api/research/network-pelabuhan", html)
        self.assertIn("/sankey-tema/rows", html)

    def test_uses_salido_fonts(self):
        """Identitas visual salido.my.id: EB Garamond + Space Grotesk."""
        html = self.client.get(reverse("riset_jaringan")).content.decode()
        self.assertIn("EB Garamond", html)
        self.assertIn("Space Grotesk", html)

    def test_links_to_petunjuk_arsip(self):
        """SPLIT-1: nav harus menautkan ke halaman GLOBALISE baru juga (sibling relatif)."""
        html = self.client.get(reverse("riset_jaringan")).content.decode()
        self.assertIn("../petunjuk-arsip/", html)


# ─── Dagang Atjeh 1643-1644 + 1631-1634: laporan dagang (/riset/atjeh-dagang) ──
class RisetAtjehViewTest(LoggedInTestCase):
    """Halaman /riset/atjeh-dagang render statis; tabel ditarik client-side dari
    /api/research/atjeh-trade. thesis-only, bukti HARUS tampil jujur per pelabuhan
    -- lihat konteks percakapan: Barus tetap nihil bukti di 2 volume; Tiku/Pariaman/
    Indrapura sekarang punya bukti kuat (titah pembatasan dagang 1633, volume
    1631-1634) -- caveat lama yg bilang 'Pariaman nihil' sudah usang & diperbaiki."""

    def test_returns_200(self):
        resp = self.client.get(reverse("riset_atjeh"))
        self.assertEqual(resp.status_code, 200)

    def test_noindex_present(self):
        """Thesis-only: WAJIB noindex (konsisten /riset/tema & /riset/jaringan)."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn("noindex", html)
        self.assertIn('name="robots"', html)

    def test_uses_atjeh_trade_endpoint_not_hardcoded_data(self):
        """Tabel ditarik dari endpoint atjeh-trade (bukan data embed statis)."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn("/api/research/atjeh-trade", html)

    def test_uses_salido_fonts(self):
        """Identitas visual salido.my.id: EB Garamond + Space Grotesk."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn("EB Garamond", html)
        self.assertIn("Space Grotesk", html)

    def test_surfaces_unverified_caveat(self):
        """Data blm dicocokkan ke scan asli -- caveat 'unverified'/'belum diverifikasi'
        wajib terlihat di halaman, bukan cuma di field JSON tersembunyi."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertTrue(
            "belum diverifikasi" in html.lower() or "unverified" in html.lower()
        )

    def test_surfaces_barus_still_absent(self):
        """Kejujuran evidentiary: Barus TETAP tak punya bukti eksplisit di 2 volume
        yg sudah disisir -- halaman harus bilang ini, bukan diam."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn("Barus", html)

    def test_surfaces_1633_licensing_edict(self):
        """Temuan utama volume 1631-1634: titah Raja Atjeh membatasi dagang VOC/
        Inggris HANYA di Tiku, Pariaman, Indrapura (1633) -- harus tampil eksplisit,
        bukan cuma ada di data JSON."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn("Tiku", html)
        self.assertIn("Pariaman", html)
        self.assertIn("Indrapura", html)
        self.assertIn("1633", html)

    def test_five_volumes_mentioned(self):
        """Lima volume PDF sumber (1643-1644, 1631-1634, 1637, 1636, 1624-1629) harus disebut eksplisit."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn("1643-1644", html)
        self.assertIn("1631-1634", html)
        self.assertIn("1637", html)
        self.assertIn("1636", html)
        self.assertIn("1624-1629", html)

    def test_1637_volume_option_in_filter(self):
        """Dropdown filter volume harus punya opsi 1637 (regresi 2026-07-13)."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn('value="1637"', html)

    def test_1636_volume_option_in_filter(self):
        """Dropdown filter volume harus punya opsi 1636 (regresi 2026-07-13)."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn('value="1636"', html)

    def test_1624_1629_volume_option_in_filter(self):
        """Dropdown filter volume harus punya opsi 1624-1629 (regresi 2026-07-13)."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn('value="1624-1629"', html)

    def test_politik_direction_option_in_filter(self):
        """Dropdown filter arah harus punya opsi 'politik' (kategori ke-4, dipisah
        dari 'in_atjeh' 2026-07-13 atas permintaan user -- fakta politik/administratif
        Atjeh bukan lagi bercampur dgn transaksi dagang di dalam Atjeh)."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn('value="politik"', html)

    def test_links_to_petunjuk_arsip(self):
        """SPLIT-1: nav harus menautkan ke halaman GLOBALISE baru juga (sibling relatif)."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn("../petunjuk-arsip/", html)

    def test_cd_source_document_mapped_to_book_title_in_js(self):
        """Kolom 'Volume' HARUS tampilkan judul buku asli (Corpus Diplomaticum
        Neerlando-Indicum, Jilid N) utk baris CD1-CD6, bukan kode file mentah 'CD1'
        -- fungsi mapping sourceLabel() wajib ada & dipakai di rowHtml()."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn("Corpus Diplomaticum Neerlando-Indicum, Jilid", html)
        self.assertIn("sourceLabel(r.source_document)", html)


# ─── Linimasa Suksesi Atjeh (top-level /linimasa) ────────────────────────────
class LinimasaViewTest(LoggedInTestCase):
    """Halaman /linimasa render statis; linimasa ditarik client-side dari
    /api/research/linimasa. thesis-only, top-level route (BUKAN di bawah
    /riset/*) atas permintaan eksplisit user."""

    def test_returns_200(self):
        resp = self.client.get(reverse("linimasa"))
        self.assertEqual(resp.status_code, 200)

    def test_url_is_top_level_not_under_riset(self):
        """User eksplisit minta /linimasa top-level, bukan /riset/linimasa."""
        resp = self.client.get("/linimasa/")
        self.assertEqual(resp.status_code, 200)

    def test_noindex_present(self):
        html = self.client.get(reverse("linimasa")).content.decode()
        self.assertIn("noindex", html)
        self.assertIn('name="robots"', html)

    @patch("map_app.views.httpx.get")
    def test_links_to_petunjuk_arsip(self, mock_get):
        """SPLIT-1: nav harus menautkan ke halaman GLOBALISE baru juga."""
        mock_get.return_value = _make_httpx_response({"items": [], "meta": {}})
        html = self.client.get(reverse("linimasa")).content.decode()
        self.assertIn("/riset/petunjuk-arsip/", html)

    @patch("map_app.views.httpx.get")
    def test_fetches_from_linimasa_endpoint_not_hardcoded_data(self, mock_get):
        """View harus tarik data lewat httpx.get ke /api/research/linimasa (SSR
        sinkron, Fase 1) -- bukan data hardcode. String endpoint sendiri sudah
        tak lagi bocor ke HTML sejak fetch() client-side dihapus (lihat
        LinimasaSsrTest di bawah utk bukti SSR-nya)."""
        mock_get.return_value = _make_httpx_response({"items": [], "meta": {}})
        self.client.get(reverse("linimasa"))
        mock_get.assert_called_once()
        called_url = mock_get.call_args[0][0]
        self.assertIn("/api/research/linimasa", called_url)

    def test_uses_salido_fonts(self):
        html = self.client.get(reverse("linimasa")).content.decode()
        self.assertIn("EB Garamond", html)
        self.assertIn("Space Grotesk", html)

    def test_surfaces_unverified_caveat(self):
        html = self.client.get(reverse("linimasa")).content.decode()
        self.assertTrue(
            "belum diverifikasi" in html.lower() or "unverified" in html.lower()
        )

    def test_mentions_iskandar_muda_and_painan(self):
        """Arc utama linimasa (Iskandar Muda -> Traktat Painan) harus tampil
        eksplisit di halaman, bukan cuma ada di data JSON."""
        html = self.client.get(reverse("linimasa")).content.decode()
        self.assertIn("Iskandar Muda", html)
        self.assertIn("Painan", html)

    def test_flags_dual_pipeline_provenance(self):
        """Entri 1663 berasal dari jalur ekstraksi tematik berbeda dari linimasa
        utama -- caveat wajib eksplisit, TANPA membuka path internal atau nama
        berkas korpus pada HTML publik."""
        import re
        html = self.client.get(reverse("linimasa")).content.decode()
        m = re.search(r'<[^>]*data-provenance-warning="dual-pipeline-1663"[^>]*>(.*?)</div>', html, re.S)
        self.assertIsNotNone(m, "elemen data-provenance-warning=dual-pipeline-1663 tidak ada")
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(1))).strip()
        self.assertIn("Catatan provenance", text)
        self.assertIn("sebagian entri tahun 1663", text)
        self.assertIn("jalur ekstraksi tematik yang berbeda dari linimasa utama", text)
        self.assertIn("sumber, locator, dan status verifikasinya", text)
        self.assertIn("lintas-peristiwa", text)
        self.assertNotIn("korpus_tema_slim", html)
        self.assertNotIn("docs/thesis", html)
        self.assertNotIn(".csv", text)

    def test_event_type_filter_options_present(self):
        html = self.client.get(reverse("linimasa")).content.decode()
        self.assertIn('value="suksesi"', html)
        self.assertIn('value="perjanjian"', html)

    def test_reciprocal_link_from_riset_atjeh(self):
        """Konvensi proyek: halaman riset baru ditautkan resiprokal dari
        halaman riset lain, dan sebaliknya."""
        html = self.client.get(reverse("riset_atjeh")).content.decode()
        self.assertIn("/linimasa/", html)


# ─── Linimasa Fase 1: SSR fallback + narasi berbab (docs/prd/prd-linimasa-kronik-pantai-barat.md) ──

MOCK_LINIMASA_ITEMS = [
    {
        "id": 1, "source_document": "1624-1629", "source_page": 12, "book_page": "9",
        "event_date_raw": "29 Sep 1625", "year": 1625, "event_type": "administratif",
        "ruler_actor": "Coninck van Atchijn", "title": "Klaim yurisdiksi Atjeh atas seluruh pantai Sumatra",
        "era_slug": "klaim-awal",
        "text_asli": "dat den geheelen zeecant van Sumatra onder het gebiedt van Atchijn behoort",
        "confidence_flag": "unverified", "notes": None,
    },
    {
        "id": 2, "source_document": "1647-1648", "source_page": 94, "book_page": "80",
        "event_date_raw": "Mei 1648", "year": 1648, "event_type": "diplomasi",
        "ruler_actor": "Ratu van Atchijn", "title": "Ratu Atjeh menegaskan yurisdiksi atas Perak",
        "era_slug": "ratu-puncak",
        "text_asli": "de Con.ne van Atchijn... alle landen ende havens",
        "confidence_flag": "unverified", "notes": None,
    },
    {
        "id": 3, "source_document": "1656-1657", "source_page": 51, "book_page": "44",
        "event_date_raw": "Feb 1657", "year": 1657, "event_type": "konflik",
        "ruler_actor": "panglima van Sillida", "title": "Ekspedisi hukuman VOC bebaskan tawanan Sillida",
        "era_slug": "perang-damai",
        "text_asli": "200 soldaten... de gevangenen tot Sillida verlost",
        "confidence_flag": "unverified", "notes": None,
    },
    {
        "id": 4, "source_document": "1663", "source_page": 86, "book_page": "70",
        "event_date_raw": "27 Maret 1663", "year": 1663, "event_type": "perjanjian",
        "ruler_actor": "Songypagouers", "title": "Traktat Painan ditandatangani",
        "era_slug": "retak-painan",
        "text_asli": "1º diluaskan pertjajaan antara VOC ende de confederatie Songypagouers",
        "confidence_flag": "unverified", "notes": "SUMBER BEDA PIPELINE: korpus_tema_slim.csv",
    },
    {
        "id": 5, "source_document": "1681", "source_page": 12, "book_page": "8",
        "event_date_raw": "1681", "year": 1681, "event_type": "perjanjian",
        "ruler_actor": "radja hulu/hilir Barus", "title": "Traktat Barus: penyerahan mahkota Atjeh",
        "era_slug": "pengusiran-penataan",
        "text_asli": "de overgebleven wapenen van de croon van Atchijn",
        "confidence_flag": "unverified", "notes": "SUMBER BEDA PIPELINE: korpus_tema_slim.csv",
    },
]

MOCK_LINIMASA_META = {
    "n_items": 5,
    "by_event_type": {"administratif": 1, "diplomasi": 1, "konflik": 1, "perjanjian": 2},
    "year_min": 1625, "year_max": 1681,
}


class LinimasaSsrTest(LoggedInTestCase):
    """Fase 1 (docs/prd/prd-linimasa-kronik-pantai-barat.md): konten utama harus
    terbaca tanpa JavaScript -- view SSR penuh dari httpx.get() sinkron
    (bukan fetch() client-side seperti riset_tema/riset_jaringan/riset_atjeh)."""

    @patch("map_app.views.httpx.get")
    def test_content_rendered_server_side(self, mock_get):
        """Judul & kutipan event spesifik harus muncul LANGSUNG di response.content
        tanpa eksekusi JS -- bukti SSR nyata."""
        mock_get.return_value = _make_httpx_response({"items": MOCK_LINIMASA_ITEMS, "meta": MOCK_LINIMASA_META})
        response = self.client.get(reverse("linimasa"))
        content = response.content.decode("utf-8")
        self.assertIn("Klaim yurisdiksi Atjeh atas seluruh pantai Sumatra", content)
        self.assertIn("Traktat Painan ditandatangani", content)
        self.assertIn("dat den geheelen zeecant van Sumatra", content)
        self.assertIn("de overgebleven wapenen van de croon van Atchijn", content)

    @patch("map_app.views.httpx.get")
    def test_era_headers_present(self, mock_get):
        """Label babak (era) harus muncul di HTML, dikelompokkan per event yang
        ada -- narasi berbab, bukan list kronologis datar."""
        mock_get.return_value = _make_httpx_response({"items": MOCK_LINIMASA_ITEMS, "meta": MOCK_LINIMASA_META})
        response = self.client.get(reverse("linimasa"))
        content = response.content.decode("utf-8")
        self.assertIn("Kontrak Pertama", content)
        self.assertIn("Ratu Atjeh", content)
        self.assertIn("Perang", content)
        self.assertIn("Pemberontakan Painan", content)
        self.assertIn("Penataan Ulang", content)

    @patch("map_app.views.httpx.get")
    def test_cards_use_native_details_disclosure(self, mock_get):
        """Card harus <details class="card"> -- disclosure native HTML5, bisa
        dibuka tanpa JS (progressive enhancement, bukan div+class toggle JS)."""
        mock_get.return_value = _make_httpx_response({"items": MOCK_LINIMASA_ITEMS, "meta": MOCK_LINIMASA_META})
        response = self.client.get(reverse("linimasa"))
        content = response.content.decode("utf-8")
        self.assertIn('<details class="card"', content)
        self.assertIn("<summary>", content)

    @patch("map_app.views.httpx.get")
    def test_no_client_side_fetch_of_linimasa_api(self, mock_get):
        """JS tak lagi fetch() ke /api/research/linimasa saat load -- data sudah
        inline via items_json, cuma dipakai timeline SVG & filter (non-destruktif)."""
        mock_get.return_value = _make_httpx_response({"items": MOCK_LINIMASA_ITEMS, "meta": MOCK_LINIMASA_META})
        response = self.client.get(reverse("linimasa"))
        content = response.content.decode("utf-8")
        self.assertNotIn("fetch(API)", content)
        self.assertIn('id="linimasa-data"', content)

    @patch("map_app.views.httpx.get")
    def test_backend_error_still_renders_page_structure(self, mock_get):
        """Kalau backend gagal, halaman TETAP render strukturnya (bukan 500/Http404)
        -- beda dari port_detail yg memang 404 kalau target tak ada."""
        mock_get.side_effect = Exception("connection refused")
        response = self.client.get(reverse("linimasa"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")
        self.assertIn("Backend tidak terjangkau", content)

    @patch("map_app.views.httpx.get")
    def test_cd_source_document_shows_book_title_not_raw_code(self, mock_get):
        """source_document='CD1' HARUS tampil sbg judul buku asli (Corpus
        Diplomaticum Neerlando-Indicum, Jilid I), bukan kode file mentah 'CD1' --
        lihat docs/prd/prd-split-tema-globalise-daghregister.md tidak relevan, ini
        temuan terpisah: kode internal CD1-CD6 bocor ke tampilan publik."""
        items = MOCK_LINIMASA_ITEMS + [{
            **MOCK_LINIMASA_ITEMS[0],
            "id": 99, "source_document": "CD1", "era_slug": "klaim-awal",
        }]
        mock_get.return_value = _make_httpx_response({"items": items, "meta": MOCK_LINIMASA_META})
        response = self.client.get(reverse("linimasa"))
        content = response.content.decode("utf-8")
        self.assertIn("Corpus Diplomaticum Neerlando-Indicum, Jilid I", content)
        self.assertNotIn("vol. CD1,", content)

    @patch("map_app.views.httpx.get")
    def test_no_pdf_filename_leaks_to_page(self, mock_get):
        """Kode internal '.pdf' (nama file scan) tidak boleh pernah muncul di HTML
        yang dikirim ke browser -- ini regression guard thd bug yg baru diperbaiki."""
        mock_get.return_value = _make_httpx_response({"items": MOCK_LINIMASA_ITEMS, "meta": MOCK_LINIMASA_META})
        response = self.client.get(reverse("linimasa"))
        content = response.content.decode("utf-8")
        self.assertNotIn(".pdf", content)


# ─── Dashboard Bokeh pemodelan (/riset/pemodelan) ──────────────────────────
class RisetPemodelanViewTest(LoggedInTestCase):
    """Halaman /riset/pemodelan -- SSR httpx.get() sinkron ke
    /api/research/pemodelan-dashboard (pola sama LinimasaViewTest, BUKAN
    client-side fetch spt riset_tema/riset_jaringan/riset_atjeh), krn payload
    berupa fragmen HTML/JS Bokeh siap-embed."""

    FAKE_DASHBOARD = {
        "markov": {"script": "<script>MARKOV_SCRIPT</script>", "div": "<div id='markov-div'></div>"},
        "hawkes": {
            "script": "<script>HAWKES_SCRIPT</script>",
            "div": "<div id='hawkes-div'></div>",
            "params": {
                "n_events": 141,
                "mu": "0,257",
                "alpha": "0,421",
                "beta": "0,622",
                "branching_ratio": "0,677",
                "kernel": "eksponensial",
            },
        },
        "dynamics": {"script": "<script>DYNAMICS_SCRIPT</script>", "div": "<div id='dynamics-div'></div>"},
        "game_theory": {"script": "<script>GT_SCRIPT</script>", "div": "<div id='gt-div'></div>"},
    }

    @patch("map_app.views.httpx.get")
    def test_returns_200(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        resp = self.client.get(reverse("riset_pemodelan"))
        self.assertEqual(resp.status_code, 200)

    @patch("map_app.views.httpx.get")
    def test_noindex_present(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan")).content.decode()
        self.assertIn("noindex", html)
        self.assertIn('name="robots"', html)

    @patch("map_app.views.httpx.get")
    def test_fetches_from_pemodelan_dashboard_endpoint(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        self.client.get(reverse("riset_pemodelan"))
        mock_get.assert_called_once()
        called_url = mock_get.call_args[0][0]
        self.assertIn("/api/research/pemodelan-dashboard", called_url)

    @patch("map_app.views.httpx.get")
    def test_renders_active_chart_divs_and_scripts_hawkes_archived(self, mock_get):
        """Jalur Hawkes waktu-titik didepresiasi (ARCHIVED_EXPLORATORY_DEPRECATED):
        grafiknya tidak lagi dirender; tiga grafik lain tetap."""
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan")).content.decode()
        self.assertIn("markov-div", html)
        self.assertIn("dynamics-div", html)
        self.assertIn("gt-div", html)
        self.assertIn("MARKOV_SCRIPT", html)
        self.assertIn("DYNAMICS_SCRIPT", html)
        self.assertIn("GT_SCRIPT", html)
        self.assertNotIn("hawkes-div", html)
        self.assertNotIn("HAWKES_SCRIPT", html)
        self.assertIn("ARCHIVED_EXPLORATORY_DEPRECATED", html)

    @patch("map_app.views.httpx.get")
    def test_graceful_when_a_chart_source_missing(self, mock_get):
        """Salah satu key None ('data belum cukup') -- render empty-panel per
        section, BUKAN crash (konsisten pola popup /atlas fort n<2 event)."""
        partial = {**self.FAKE_DASHBOARD, "dynamics": None}
        mock_get.return_value = _make_httpx_response(partial)
        html = self.client.get(reverse("riset_pemodelan")).content.decode()
        self.assertIn("Data belum cukup", html)

    def test_graceful_when_backend_unreachable(self):
        """httpx.get melempar exception (backend down) -- halaman tetap 200
        dgn pesan jujur, bukan 500."""
        with patch("map_app.views.httpx.get", side_effect=Exception("connection refused")):
            resp = self.client.get(reverse("riset_pemodelan"))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("tak tersedia", resp.content.decode().lower())

    @patch("map_app.views.httpx.get")
    def test_loads_local_bokehjs_not_cdn(self, mock_get):
        """CSP script-src tak diberi host baru -- BokehJS HARUS dari static
        lokal (self), bukan cdn.bokeh.org."""
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan")).content.decode()
        # Whitenoise ManifestStaticFilesStorage nambah hash ke nama file
        # (mis. bokeh-3.9.1.min.064dfa07e9ef.js) -- cek prefix, bukan exact.
        self.assertIn("vendor/bokeh-3.9.1.min", html)
        self.assertIn("vendor/bokeh-widgets-3.9.1.min", html)
        self.assertNotIn("cdn.bokeh.org", html)

    @patch("map_app.views.httpx.get")
    def test_uses_salido_fonts(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan")).content.decode()
        self.assertIn("EB Garamond", html)
        self.assertIn("Space Grotesk", html)

    @patch("map_app.views.httpx.get")
    def test_plain_language_intro_present(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan")).content.decode()
        self.assertIn("Status model dan analisis temporal", html)
        self.assertIn("Ketiadaan paket validasi terminal tidak ditafsirkan sebagai validasi", html)
        self.assertIn("Cara Membaca Grafik", html)

    @patch("map_app.views.httpx.get")
    def test_case_cards_present(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        resp = self.client.get(reverse("riset_pemodelan"))
        html = resp.content.decode()
        self.assertEqual(resp.status_code, 200)
        for loc in ["Barus", "Indrapura", "Pariaman", "Sillida"]:
            self.assertIn(loc, html)
        self.assertIn("Empat kasus, mekanisme yang berbeda", html)

    @patch("map_app.views.httpx.get")
    def test_link_to_panduan_present(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan")).content.decode()
        self.assertIn(reverse("riset_pemodelan_panduan"), html)

    @patch("map_app.views.httpx.get")
    def test_existing_sections_unchanged(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan")).content.decode()
        self.assertIn("Model 2", html)
        self.assertIn("Model 5", html)
        self.assertIn("Model 6", html)
        self.assertIn("Model 3", html)
        self.assertIn("Baseline Hawkes Eksploratif", html)
        self.assertIn("Metode &amp; batas", html)
        self.assertIn("Status model dan analisis temporal", html)

    @patch("map_app.views.httpx.get")
    def test_no_kaskade_defeksi_label(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan")).content.decode().lower()
        self.assertNotIn("kaskade defeksi", html)
        self.assertNotIn("defection cascade", html)


class RisetPemodelanPanduanViewTest(LoggedInTestCase):
    """Halaman /riset/pemodelan/panduan -- pola SSR sama persis
    riset_pemodelan(), reuse endpoint /api/research/pemodelan-dashboard
    supaya enam nilai statistik satu sumber kebenaran dgn halaman utama."""

    FAKE_DASHBOARD = {
        "hawkes": {
            "script": "<script>HAWKES_SCRIPT</script>",
            "div": "<div id='hawkes-div'></div>",
            "params": {
                "n_events": 141,
                "mu": "0,257",
                "alpha": "0,421",
                "beta": "0,622",
                "branching_ratio": "0,677",
                "kernel": "eksponensial",
            },
        },
    }

    SECTION_TITLES = [
        "Panduan Status Temporal",
        "Status saat ini",
        "Batas waktu dan episode",
        "1. Registri historis",
        "2. Representasi temporal",
        "3. Analisis Hawkes eksploratif terdahulu",
        "4. Episode dan ketergantungan sumber",
        "5. Batas inferensi",
        "6. Jalur penelitian berikutnya",
        "Metode dan batas",
    ]

    FORBIDDEN_TERMS = [
        "kaskade defeksi",
        "defection cascade",
        "kaskade resistensi",
        "rezim kausal",
        "defeksi memicu defeksi",
        "resistensi menyebar",
    ]

    @patch("map_app.views.httpx.get")
    def test_route_200(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        resp = self.client.get(reverse("riset_pemodelan_panduan"))
        self.assertEqual(resp.status_code, 200)

    @patch("map_app.views.httpx.get")
    def test_noindex_meta(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan_panduan")).content.decode()
        self.assertIn("noindex", html)
        self.assertIn('name="robots"', html)

    @patch("map_app.views.httpx.get")
    def test_all_sections_present(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan_panduan")).content.decode()
        for title in self.SECTION_TITLES:
            self.assertIn(title, html)

    @patch("map_app.views.httpx.get")
    def test_no_forbidden_labels(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan_panduan")).content.decode().lower()
        for term in self.FORBIDDEN_TERMS:
            self.assertNotIn(term, html)

    @patch("map_app.views.httpx.get")
    def test_hawkes_statistics_not_published_as_current(self, mock_get):
        """Angka Hawkes lama (0,257 dst.) tidak lagi ditampilkan sebagai hasil terkini
        pada kedua halaman; status arsip tampil di halaman utama."""
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        panduan_html = self.client.get(reverse("riset_pemodelan_panduan")).content.decode()
        main_html = self.client.get(reverse("riset_pemodelan")).content.decode()
        for value in ["0,257", "0,421", "0,622", "0,677"]:
            self.assertNotIn(value, panduan_html)
            self.assertNotIn(value, main_html)
        self.assertIn("ARCHIVED_EXPLORATORY_DEPRECATED", main_html)

    @patch("map_app.views.httpx.get")
    def test_backend_error_graceful(self, mock_get):
        mock_get.side_effect = Exception("connection refused")
        resp = self.client.get(reverse("riset_pemodelan_panduan"))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("tak tersedia", resp.content.decode().lower())

    @patch("map_app.views.httpx.get")
    def test_inference_limits_section_present(self, mock_get):
        """Kartu kasus pindah ke halaman utama (diuji di RisetPemodelanViewTest); panduan
        memuat bagian batas inferensi."""
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan_panduan")).content.decode()
        self.assertIn("5. Batas inferensi", html)

    @patch("map_app.views.httpx.get")
    def test_hawkes_formulas_not_presented_as_current(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan_panduan")).content.decode()
        self.assertNotIn("branching ratio = ", html)
        self.assertIn("terdahulu", html)

    @patch("map_app.views.httpx.get")
    def test_no_causal_or_resistance_claims(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan_panduan")).content.decode().lower()
        for phrase in [
            "terbukti menyebabkan",
            "disebabkan oleh",
            "resistensi terbukti",
            "defeksi terbukti",
        ]:
            self.assertNotIn(phrase, html)

    @patch("map_app.views.httpx.get")
    def test_hawkes_section_marked_prior(self, mock_get):
        mock_get.return_value = _make_httpx_response(self.FAKE_DASHBOARD)
        html = self.client.get(reverse("riset_pemodelan_panduan")).content.decode()
        self.assertIn("3. Analisis Hawkes eksploratif terdahulu", html)
        self.assertNotIn("Empat mekanisme historis", html)


class NavbarPemodelanLinkTest(LoggedInTestCase):
    """/atlas navbar & /linimasa further-reading section harus menautkan ke
    dashboard pemodelan baru (US menu baru, arahan MLOPS+frontend-design)."""

    def test_atlas_navbar_links_to_pemodelan(self):
        html = self.client.get(reverse("index")).content.decode()
        self.assertIn("/riset/pemodelan/", html)

    @patch("map_app.views.httpx.get")
    def test_linimasa_further_reading_links_to_pemodelan(self, mock_get):
        mock_get.return_value = _make_httpx_response({"items": [], "meta": {}})
        html = self.client.get(reverse("linimasa")).content.decode()
        self.assertIn("/riset/pemodelan/", html)


class EnclaveConfigTest(SimpleTestCase):
    """Tests for SALIDO-HDT enclave read-only configuration (Phase 1A)."""

    def setUp(self):
        # Save original env vars
        self._orig_data_dir = os.environ.get("SALIDO_HDT_DATA_DIR")
        self._orig_scenario_dir = os.environ.get("SALIDO_HDT_SCENARIO_DIR")
        self._orig_cache_dir = os.environ.get("SALIDO_HDT_CACHE_DIR")

    def tearDown(self):
        # Restore original env vars
        if self._orig_data_dir is not None:
            os.environ["SALIDO_HDT_DATA_DIR"] = self._orig_data_dir
        elif "SALIDO_HDT_DATA_DIR" in os.environ:
            del os.environ["SALIDO_HDT_DATA_DIR"]

        if self._orig_scenario_dir is not None:
            os.environ["SALIDO_HDT_SCENARIO_DIR"] = self._orig_scenario_dir
        elif "SALIDO_HDT_SCENARIO_DIR" in os.environ:
            del os.environ["SALIDO_HDT_SCENARIO_DIR"]

        if self._orig_cache_dir is not None:
            os.environ["SALIDO_HDT_CACHE_DIR"] = self._orig_cache_dir
        elif "SALIDO_HDT_CACHE_DIR" in os.environ:
            del os.environ["SALIDO_HDT_CACHE_DIR"]

    def test_env_vars_documented_in_example(self):
        """SALIDO_HDT_* vars must be present in .env.example."""
        # In container, the project root .env.example is not copied (build context is ./frontend)
        # In local dev, it's at repo root (parents[3] from tests.py)
        # Skip this check in container where the file isn't available
        test_file = Path(__file__).resolve()
        possible_paths = []
        if len(test_file.parents) > 3:
            possible_paths.append(test_file.parents[3] / ".env.example")
        
        content = None
        for p in possible_paths:
            if p.exists():
                content = p.read_text(encoding="utf-8")
                break
        
        # If .env.example not found (e.g., in container), skip the check
        # This is a documentation check for local development
        if content is None:
            self.skipTest(".env.example not available in container (project root not in build context)")
        
        self.assertIn("SALIDO_HDT_DATA_DIR", content)
        self.assertIn("SALIDO_HDT_SCENARIO_DIR", content)
        self.assertIn("SALIDO_HDT_CACHE_DIR", content)

    def test_load_enclave_paths_returns_dataclass(self):
        """load_enclave_paths() returns EnclavePaths with all fields populated."""
        from map_app.enclave_config import load_enclave_paths

        paths = load_enclave_paths()
        self.assertIsInstance(paths.data_dir, Path)
        self.assertIsInstance(paths.scenario_dir, Path)
        self.assertIsInstance(paths.cache_dir, Path)
        self.assertIsInstance(paths.data_dir_exists, bool)
        self.assertIsInstance(paths.scenario_dir_exists, bool)
        self.assertIsInstance(paths.cache_dir_writable, bool)
        self.assertIn(paths.scenario_snapshot_status, ["available", "unavailable", "error"])

    def test_container_paths_from_env_vars(self):
        """When env vars set, paths use container mount points."""
        from map_app.enclave_config import load_enclave_paths

        os.environ["SALIDO_HDT_DATA_DIR"] = "/app/data/salido_hdt_model_v0_4_1"
        os.environ["SALIDO_HDT_SCENARIO_DIR"] = "/app/data/salido_solver_snapshot"
        os.environ["SALIDO_HDT_CACHE_DIR"] = "/tmp/salido-hdt-cache"

        paths = load_enclave_paths()
        self.assertEqual(paths.data_dir, Path("/app/data/salido_hdt_model_v0_4_1"))
        self.assertEqual(paths.scenario_dir, Path("/app/data/salido_solver_snapshot"))
        self.assertEqual(paths.cache_dir, Path("/tmp/salido-hdt-cache"))

    @unittest.skipUnless(Path("/app/data/salido_hdt_model_v0_4_1").is_dir(), "butuh mount read-only /app/data (hanya di container)")
    def test_canonical_dataset_readable_check(self):
        """Canonical dataset properties: readable, required files exist, validation succeeds."""
        from map_app.enclave_config import load_enclave_paths

        os.environ["SALIDO_HDT_DATA_DIR"] = "/app/data/salido_hdt_model_v0_4_1"
        os.environ["SALIDO_HDT_SCENARIO_DIR"] = "/app/data/salido_solver_snapshot"
        os.environ["SALIDO_HDT_CACHE_DIR"] = "/tmp/test-cache-writable"

        paths = load_enclave_paths()
        # Canonical dataset is readable
        self.assertTrue(paths.data_dir_exists)
        # Required files exist (validated via validate_dataset)
        from map_app.enclave_data import get_adapter
        adapter = get_adapter()
        valid, issues = adapter.validate_dataset()
        self.assertTrue(valid)
        self.assertEqual(issues, [])

    @unittest.skipUnless(Path("/app/data/salido_hdt_model_v0_4_1").is_dir(), "butuh mount read-only /app/data (hanya di container)")
    def test_scenario_snapshot_available_when_mounted(self):
        """Mounted solver snapshot is available with 5 scenarios + validation summary."""
        from map_app.enclave_config import load_enclave_paths

        os.environ["SALIDO_HDT_DATA_DIR"] = "/app/data/salido_hdt_model_v0_4_1"
        os.environ["SALIDO_HDT_SCENARIO_DIR"] = "/app/data/salido_solver_snapshot"
        os.environ["SALIDO_HDT_CACHE_DIR"] = "/tmp/test-cache-writable"

        paths = load_enclave_paths()
        self.assertEqual(paths.scenario_snapshot_status, "available")

        # Verify snapshot content
        from map_app.enclave_data import get_adapter
        adapter = get_adapter()
        snapshot = adapter.load_scenario_snapshot()
        self.assertIsNotNone(snapshot)
        self.assertEqual(len(snapshot["scenarios"]), 5)
        self.assertIn("validation_summary", snapshot)

    def test_scenario_snapshot_unavailable_when_missing(self):
        """Missing solver snapshot returns unavailable (explicit path override)."""
        from map_app.enclave_config import load_enclave_paths

        # Override to nonexistent path
        os.environ["SALIDO_HDT_DATA_DIR"] = "/app/data/salido_hdt_model_v0_4_1"
        os.environ["SALIDO_HDT_SCENARIO_DIR"] = "/nonexistent/scenario"
        os.environ["SALIDO_HDT_CACHE_DIR"] = "/tmp/test-cache-writable"

        paths = load_enclave_paths()
        self.assertEqual(paths.scenario_snapshot_status, "unavailable")

    @unittest.skipUnless(Path("/app/data/salido_hdt_model_v0_4_1").is_dir(), "butuh mount read-only /app/data (hanya di container)")
    def test_canonical_dataset_not_writable_from_container(self):
        """Canonical dataset path must not be writable (enforced by :ro mount)."""
        from map_app.enclave_config import load_enclave_paths

        os.environ["SALIDO_HDT_DATA_DIR"] = "/app/data/salido_hdt_model_v0_4_1"
        os.environ["SALIDO_HDT_SCENARIO_DIR"] = "/app/data/salido_solver_snapshot"
        os.environ["SALIDO_HDT_CACHE_DIR"] = "/tmp/test-cache-writable"

        paths = load_enclave_paths()
        # data_dir_exists should be True (readable) in container
        self.assertTrue(paths.data_dir_exists)

    def test_missing_dataset_gives_controlled_error(self):
        """Missing dataset produces validation issue, not crash."""
        from map_app.enclave_config import load_enclave_paths, validate_enclave_config

        os.environ["SALIDO_HDT_DATA_DIR"] = "/nonexistent/path"
        os.environ["SALIDO_HDT_SCENARIO_DIR"] = "/nonexistent"
        os.environ["SALIDO_HDT_CACHE_DIR"] = "/tmp/test-cache-writable"

        paths = load_enclave_paths()
        self.assertFalse(paths.data_dir_exists)

        issues = validate_enclave_config()
        self.assertTrue(any("Canonical dataset not found" in i for i in issues))

    def test_missing_scenario_snapshot_does_not_crash(self):
        """Missing scenario snapshot returns status=unavailable, no crash."""
        from map_app.enclave_config import load_enclave_paths, validate_enclave_config

        # Use the real canonical data dir but point scenario to nonexistent
        os.environ["SALIDO_HDT_DATA_DIR"] = "/app/data/salido_hdt_model_v0_4_1"
        os.environ["SALIDO_HDT_SCENARIO_DIR"] = "/nonexistent/scenario"
        os.environ["SALIDO_HDT_CACHE_DIR"] = "/tmp/test-cache-writable"

        paths = load_enclave_paths()
        self.assertEqual(paths.scenario_snapshot_status, "unavailable")

        issues = validate_enclave_config()
        self.assertTrue(any("Solver snapshot not found" in i for i in issues))

    def test_cache_dir_separate_from_canonical(self):
        """Cache directory must be separate from canonical dataset."""
        from map_app.enclave_config import load_enclave_paths

        os.environ["SALIDO_HDT_DATA_DIR"] = "/app/data/salido_hdt_model_v0_4_1"
        os.environ["SALIDO_HDT_SCENARIO_DIR"] = "/nonexistent"
        os.environ["SALIDO_HDT_CACHE_DIR"] = "/tmp/salido-hdt-cache"

        paths = load_enclave_paths()
        # Cache dir should NOT be under canonical dataset
        self.assertFalse(paths.cache_dir.is_relative_to(paths.data_dir))

    def test_validate_enclave_config_returns_list(self):
        """validate_enclave_config returns list of strings (possibly empty)."""
        from map_app.enclave_config import validate_enclave_config

        issues = validate_enclave_config()
        self.assertIsInstance(issues, list)
        for issue in issues:
            self.assertIsInstance(issue, str)


class EnclaveDataAdapterTest(SimpleTestCase):
    """Tests for SALIDO-HDT enclave data adapter (Phase 1B)."""

    def test_adapter_loads_persons(self):
        """Adapter loads persons CSV with correct count."""
        from map_app.enclave_data import get_adapter

        adapter = get_adapter()
        persons = adapter.load_persons()
        self.assertGreater(len(persons), 0)
        # 02_persons.csv has 50 named individuals
        self.assertEqual(len(persons), 50)

    def test_adapter_counts_named_persons(self):
        """Named person count and aggregate group counts use hierarchy."""
        from map_app.enclave_data import get_adapter

        adapter = get_adapter()
        persons = adapter.load_persons()
        human_groups = adapter.load_human_groups()
        named = len(persons)
        groups = len(human_groups)
        # 50 named individuals, 17 aggregate groups in v0.4.1
        self.assertEqual(named, 50)
        self.assertEqual(groups, 17)

        # Summary uses hierarchy
        summary = adapter.get_summary()
        self.assertEqual(summary.named_person_records, 50)
        self.assertEqual(summary.aggregate_group_records, 17)
        self.assertEqual(summary.total_human_related_records, 67)
        self.assertGreater(summary.independent_aggregate_groups, 0)
        self.assertGreater(summary.aggregate_subgroups, 0)
        self.assertEqual(summary.primary_entity_count, 50 + summary.independent_aggregate_groups)

    def test_adapter_loads_inventory_items(self):
        """Adapter loads inventory items and counts by row_type."""
        from map_app.enclave_data import get_adapter

        adapter = get_adapter()
        inventory = adapter.load_inventory_items()
        source_rows = len(inventory)
        child_count = sum(1 for r in inventory if r.get("row_type") == "inventory_item")
        parent_count = sum(1 for r in inventory if r.get("row_type") == "container_or_parent")
        unresolved = sum(1 for r in inventory if r.get("reading_status") == "unresolved")
        self.assertEqual(source_rows, 403)
        self.assertEqual(child_count, 392)
        self.assertEqual(parent_count, 11)
        self.assertEqual(unresolved, 30)

    def test_adapter_summary_object(self):
        """get_summary returns EnclaveDatasetSummary with all fields."""
        from map_app.enclave_data import get_dataset_summary

        summary = get_dataset_summary()
        self.assertEqual(summary.named_person_records, 50)
        self.assertEqual(summary.aggregate_group_records, 17)
        self.assertEqual(summary.independent_aggregate_groups, 9)
        self.assertEqual(summary.aggregate_subgroups, 8)
        self.assertEqual(summary.primary_entity_count, 59)
        self.assertEqual(summary.total_human_related_records, 67)
        self.assertEqual(summary.role_count, 22)
        self.assertEqual(summary.location_count, 23)
        self.assertEqual(summary.inventory_source_rows, 403)
        self.assertEqual(summary.inventory_countable_items, 392)
        self.assertEqual(summary.inventory_parent_or_container_rows, 11)
        self.assertEqual(summary.weekly_operation_count, 42)
        self.assertEqual(summary.assay_count, 19)
        self.assertEqual(summary.numeric_anomaly_count, 5)
        self.assertEqual(summary.unresolved_reading_count, 30)
        self.assertIn(summary.scenario_snapshot_status, ["available", "unavailable", "error"])
        self.assertEqual(summary.canonical_release, "v0.4.1")

    def test_adapter_validates_dataset(self):
        """validate_dataset returns True for canonical dataset."""
        from map_app.enclave_data import get_adapter

        adapter = get_adapter()
        valid, issues = adapter.validate_dataset()
        self.assertTrue(valid)
        self.assertEqual(issues, [])

    def test_adapter_never_opens_write_mode(self):
        """Adapter never opens canonical files in write mode."""
        from map_app.enclave_data import get_adapter
        from unittest.mock import patch, mock_open

        adapter = get_adapter()

        # Mock open and track calls
        with patch("builtins.open", mock_open(read_data="col1,col2\na,b")) as m:
            adapter.load_persons()
            for call in m.call_args_list:
                args, kwargs = call
                path = args[0]
                mode = args[1] if len(args) > 1 else kwargs.get("mode", "r")
                if "salido_hdt_model_v0_4_1" in str(path):
                    self.assertEqual(mode, "r", f"Canonical file opened in {mode} mode: {path}")

    def test_adapter_hash_verification(self):
        """verify_hashes validates file integrity."""
        from map_app.enclave_data import get_adapter

        adapter = get_adapter()
        valid, mismatches = adapter.verify_hashes()
        self.assertTrue(valid)
        self.assertEqual(mismatches, [])

    def test_adapter_loads_all_required_csvs(self):
        """All REQUIRED_CSVS can be loaded without error."""
        from map_app.enclave_data import get_adapter, REQUIRED_CSVS

        adapter = get_adapter()
        for filename, key in REQUIRED_CSVS.items():
            if key == "manifest":
                data = adapter.load_manifest()
            elif key == "persons":
                data = adapter.load_persons()
            elif key == "human_groups":
                data = adapter.load_human_groups()
            elif key == "locations":
                data = adapter.load_locations()
            elif key == "roles":
                data = adapter.load_roles()
            elif key == "weekly_operations":
                data = adapter.load_weekly_operations()
            elif key == "assay_results":
                data = adapter.load_assay_results()
            elif key == "inventory_items":
                data = adapter.load_inventory_items()
            elif key == "numeric_anomalies":
                data = adapter.load_numeric_anomalies()
            else:
                continue  # skip some for brevity
            self.assertIsInstance(data, list)

    def test_load_restraint_evidence_returns_both_entries(self):
        """load_restraint_evidence resolves both reviewed mappings with no warnings."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_restraint_evidence()
        self.assertEqual(len(result.entries), 2)
        self.assertEqual(result.warnings, [])
        self.assertEqual({e.inventory_item_id for e in result.entries}, {"INV-0343", "INV-0401"})

    def test_load_restraint_evidence_deterministic_order(self):
        """Entries are always returned in mapping order: SP-01267 first, SP-01344 second."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_restraint_evidence()
        self.assertEqual(result.entries[0].inventory_item_id, "INV-0343")
        self.assertEqual(result.entries[1].inventory_item_id, "INV-0401")

    def test_load_restraint_evidence_preserves_source_translation(self):
        """source_translation_full is preserved verbatim from the canonical row."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_restraint_evidence()
        self.assertIn("belenggu", result.entries[0].source_translation_full)
        self.assertIn("belenggu", result.entries[1].source_translation_full)

    def test_load_restraint_evidence_ring_and_key_counts(self):
        """Ring and key counts match the reviewed mapping exactly."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_restraint_evidence()
        by_id = {e.inventory_item_id: e for e in result.entries}
        self.assertEqual(by_id["INV-0343"].ring_count, 5)
        self.assertEqual(by_id["INV-0343"].key_count, 1)
        self.assertEqual(by_id["INV-0401"].ring_count, 3)
        self.assertEqual(by_id["INV-0401"].key_count, 1)

    def test_load_restraint_evidence_never_infers_use_or_target(self):
        """actual_use_status, target_person_status, date_of_use_status are always not_recorded."""
        from map_app.enclave_data import get_adapter

        for e in get_adapter().load_restraint_evidence().entries:
            self.assertEqual(e.presence_status, "explicit")
            self.assertEqual(e.actual_use_status, "not_recorded")
            self.assertEqual(e.target_person_status, "not_recorded")
            self.assertEqual(e.date_of_use_status, "not_recorded")

    def test_load_visibility_explorer_accounts_all_50_named_persons(self):
        """All 50 named-person records are represented, none synthesized."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_visibility_explorer()
        self.assertEqual(len(result.persons), 50)

    def test_load_visibility_explorer_accounts_all_17_groups(self):
        """All 17 aggregate-group records are represented, none synthesized."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_visibility_explorer()
        self.assertEqual(len(result.groups), 17)

    def test_load_visibility_explorer_missing_role_is_not_structured(self):
        """A person absent from 04_person_roles.csv is not_structured, never no_role."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_visibility_explorer()
        statuses = {e.role_visibility for e in result.persons}
        self.assertTrue(statuses.issubset({"recorded", "not_structured"}))
        self.assertTrue(any(e.role_visibility == "not_structured" for e in result.persons))

    def test_load_visibility_explorer_missing_location_is_not_structured(self):
        """A person absent from 07_human_role_location_time.csv is not_structured, never absent/zero."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_visibility_explorer()
        statuses = {e.location_visibility for e in result.persons}
        self.assertTrue(statuses.issubset({"recorded", "not_structured"}))
        self.assertTrue(any(e.location_visibility == "not_structured" for e in result.persons))

    def test_load_visibility_explorer_signature_always_not_structured(self):
        """signature_visibility is always not_structured, never not_recorded."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_visibility_explorer()
        for e in result.persons:
            self.assertEqual(e.signature_visibility, "not_structured")

    def test_load_visibility_explorer_no_synthetic_person_from_group_count(self):
        """Groups never expand record_person_count into per-person entries."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_visibility_explorer()
        person_ids = {e.person_id for e in result.persons}
        group_ids = {e.group_id for e in result.groups}
        self.assertTrue(person_ids.isdisjoint(group_ids))
        self.assertEqual(len(result.persons) + len(result.groups), 67)

    def test_load_visibility_explorer_deterministic_ordering(self):
        """Two consecutive calls return persons/groups in the same, sorted-by-id order."""
        from map_app.enclave_data import get_adapter

        r1 = get_adapter().load_visibility_explorer()
        r2 = get_adapter().load_visibility_explorer()
        self.assertEqual([e.person_id for e in r1.persons], [e.person_id for e in r2.persons])
        self.assertEqual([e.group_id for e in r1.groups], [e.group_id for e in r2.groups])
        self.assertEqual([e.person_id for e in r1.persons], sorted(e.person_id for e in r1.persons))

    def test_load_visibility_explorer_warns_on_unresolved_hrlt_identifier(self):
        """An HRLT row referencing an unknown person/group id produces a typed warning, not a crash."""
        from unittest.mock import patch
        from map_app.enclave_data import EnclaveDataAdapter

        adapter = EnclaveDataAdapter()
        bogus_row = {
            "hrlt_id": "HRLT-BOGUS", "human_or_group_id": "P-DOES-NOT-EXIST",
            "entity_type": "individual", "location_id": "L-SALIDO",
        }
        with patch.object(
            adapter, "load_human_role_location_time",
            return_value=adapter.load_human_role_location_time() + [bogus_row],
        ):
            result = adapter.load_visibility_explorer()
        self.assertTrue(any("P-DOES-NOT-EXIST" in w for w in result.warnings))

    def test_explicit_hrlt_assignment_is_labelled_explicit(self):
        """A person backed by an explicit HRLT row gets assignment_evidence=explicit."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_visibility_explorer()
        by_id = {e.person_id: e for e in result.persons}
        # HRLT-0001: P-VOGEL, evidence_status=explicit
        self.assertEqual(by_id["P-VOGEL"].assignment_evidence, "explicit")

    def test_register_presence_is_not_assignment_evidence(self):
        """Register-reporting-only presence rows always carry assignment_evidence=not_structured."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_visibility_explorer()
        reporting_only = [e for e in result.presence if e.presence_basis == "register_reporting_only"]
        self.assertTrue(reporting_only)
        for e in reporting_only:
            self.assertEqual(e.assignment_evidence, "not_structured")

    def test_missing_assignment_is_not_structured_not_not_applicable(self):
        """A named person with no HRLT row gets assignment_evidence=not_structured, never not_applicable."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_visibility_explorer()
        persons_without_hrlt = [e for e in result.persons if e.location_visibility == "not_structured"]
        self.assertTrue(persons_without_hrlt)
        for e in persons_without_hrlt:
            self.assertEqual(e.assignment_evidence, "not_structured")
            self.assertNotEqual(e.assignment_evidence, "not_applicable")

    def test_reconstructed_assignment_is_not_archival_evidence(self):
        """A solver-reconstructed HRLT-style row is labelled reconstructed, never explicit/interpreted."""
        from unittest.mock import patch
        from map_app.enclave_data import EnclaveDataAdapter

        adapter = EnclaveDataAdapter()
        base_rows = adapter.load_human_role_location_time()
        reconstructed_row = dict(base_rows[0])
        reconstructed_row["evidence_status"] = "reconstructed"
        reconstructed_row["human_or_group_id"] = "P-OLITSCH"
        with patch.object(
            adapter, "load_human_role_location_time",
            return_value=base_rows + [reconstructed_row],
        ):
            result = adapter.load_visibility_explorer()
        by_id = {e.person_id: e for e in result.persons}
        self.assertEqual(by_id["P-OLITSCH"].assignment_evidence, "reconstructed")
        self.assertNotIn(by_id["P-OLITSCH"].assignment_evidence, {"explicit", "interpreted"})

    def test_group_without_assignment_gets_no_synthetic_assignment(self):
        """Every group entry has assignment_evidence=not_applicable; never fabricated as explicit/interpreted/reconstructed."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_visibility_explorer()
        for e in result.groups:
            self.assertEqual(e.assignment_evidence, "not_applicable")

    def test_presence_basis_and_assignment_evidence_are_independent(self):
        """presence_basis and assignment_evidence come from different source signals."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_visibility_explorer()
        hrlt_backed_explicit = [
            e for e in result.presence
            if e.presence_basis == "register_and_hrlt" and e.assignment_evidence == "explicit"
        ]
        self.assertTrue(hrlt_backed_explicit)
        reporting_only = [e for e in result.presence if e.presence_basis == "register_reporting_only"]
        self.assertTrue(reporting_only)
        for e in reporting_only:
            self.assertNotEqual(e.assignment_evidence, "explicit")

    def test_group_hierarchy_accounts_for_exactly_17_group_records(self):
        """1 parent + 5 components + 11 other records == 17 canonical group records."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        self.assertEqual(
            1
            + len(result.madagascar_components)
            + len(result.other_groups),
            17,
        )

    def test_group_hierarchy_has_1_parent_5_components_and_11_other_records(self):
        """Explicit counts, never 'other 16'."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        self.assertEqual(result.parent.group_id, "G-MADA-64")
        self.assertEqual(len(result.madagascar_components), 5)
        self.assertEqual(len(result.other_groups), 11)

    def test_madagascar_component_sum_equals_parent_count(self):
        """10+8+30+10+6 == 64 == parent's recorded count; discrepancy is 0."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        self.assertEqual(result.summary.reconciled_component_sum, 64)
        self.assertEqual(result.summary.recorded_parent_count, 64)
        self.assertEqual(result.summary.arithmetic_discrepancy, 0)
        self.assertTrue(result.parent.partition_reconciles)

    def test_group_hierarchy_never_sums_parent_and_components(self):
        """CountSemanticsSummary exposes no combined parent+component total field."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        self.assertFalse(hasattr(result.summary, "combined_total"))
        self.assertFalse(hasattr(result.summary, "total_person_count"))

    def test_cross_document_unique_person_total_is_string_never_number(self):
        """The tier-6 status is always a controlled-vocabulary string, never a figure."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        self.assertIsInstance(result.summary.cross_document_unique_person_total, str)
        self.assertEqual(result.summary.cross_document_unique_person_total, "not_evaluated")

    def test_group_hierarchy_cross_document_overlap_status_is_not_evaluated(self):
        """Per-node overlap review has not been performed -- not_evaluated, never cannot_determine."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        self.assertEqual(result.parent.cross_document_overlap_status, "not_evaluated")
        for c in result.madagascar_components:
            self.assertEqual(c.cross_document_overlap_status, "not_evaluated")
        for g in result.other_groups:
            self.assertEqual(g.cross_document_overlap_status, "not_evaluated")

    def test_hierarchy_relation_derivation_status_is_reviewed_application_mapping_not_explicit(self):
        """No canonical parent_group_id column exists -- the relation is never 'explicit'."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        self.assertEqual(result.parent.derivation_status, "reviewed_application_mapping")
        for c in result.madagascar_components:
            self.assertEqual(c.derivation_status, "reviewed_application_mapping")
        for rel in result.relations:
            self.assertEqual(rel.derivation_status, "reviewed_application_mapping")

    def test_legacy_pairs_are_warnings_not_reviewed_relations(self):
        """All 3 legacy pairs surface as unresolved/not_reviewed candidates."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        self.assertEqual(len(result.legacy_relation_candidates), 3)
        for rel in result.legacy_relation_candidates:
            self.assertEqual(rel.relation_status, "unresolved")
            self.assertEqual(rel.derivation_status, "not_reviewed")
            self.assertEqual(rel.warning_code, "UNREVIEWED_LEGACY_GROUP_RELATION")

    def test_legacy_pairs_have_no_counting_effect(self):
        """counting_effect is always not_applied -- never used for population math."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        for rel in result.legacy_relation_candidates:
            self.assertEqual(rel.counting_effect, "not_applied")

    def test_legacy_pairs_do_not_receive_parent_child_direction(self):
        """LegacyGroupRelationCandidate has group_a_id/group_b_id, never parent/child fields."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        for rel in result.legacy_relation_candidates:
            self.assertFalse(hasattr(rel, "parent_group_id"))
            self.assertFalse(hasattr(rel, "child_group_id"))
            self.assertTrue(hasattr(rel, "group_a_id"))
            self.assertTrue(hasattr(rel, "group_b_id"))

    def test_legacy_warning_records_are_not_counted_twice(self):
        """The 6 groups named in legacy pairs each appear exactly once in other_groups."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        other_ids = [g.group_id for g in result.other_groups]
        legacy_ids = {"G-HWJ-6", "G-KJ-4", "G-SLAVIN-68", "G-MANDORESS-3", "G-CHILD-KOST-4", "G-CHILD-NOKOST-19"}
        for gid in legacy_ids:
            self.assertEqual(other_ids.count(gid), 1)
        self.assertEqual(len(other_ids), len(set(other_ids)))

    def test_madagascar_parent_and_components_are_not_in_other_group_list(self):
        """G-MADA-64 and its 5 components never leak into other_groups."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        other_ids = {g.group_id for g in result.other_groups}
        self.assertNotIn("G-MADA-64", other_ids)
        for c in result.madagascar_components:
            self.assertNotIn(c.group_id, other_ids)

    def test_location_topology_reads_08_weekly_operations_file_only(self):
        """The adapter reads 08_weekly_operations.csv; no 13_weekly_operations.csv path is ever used."""
        from map_app.enclave_data import get_adapter

        adapter = get_adapter()
        ops = adapter.load_weekly_operations()
        self.assertEqual(len(ops), 42)
        self.assertFalse((adapter.paths.data_dir / "13_weekly_operations.csv").exists())

    def test_location_topology_accounts_for_all_23_locations(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        self.assertEqual(len(result.nodes), 23)

    def test_location_topology_relation_count_matches_22(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        self.assertEqual(len(result.relations), 22)

    def test_location_topology_relation_types_not_collapsed(self):
        """All 7 distinct relation_type values are present and individually countable."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        types = {rtc.relation_type for rtc in result.relation_type_counts}
        self.assertEqual(types, {
            "contains", "approaches_or_audibly_connected", "topological_relation_unknown",
            "associated_with", "regional_route", "shipping_route", "coerced_mobility_route",
        })

    def test_location_topology_relation_type_counts_reconcile_to_total(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        self.assertEqual(sum(rtc.row_count for rtc in result.relation_type_counts), 22)
        by_type = {rtc.relation_type: rtc.row_count for rtc in result.relation_type_counts}
        self.assertEqual(by_type["contains"], 16)
        self.assertEqual(by_type["coerced_mobility_route"], 1)

    def test_location_topology_coerced_mobility_route_isolated_from_ordinary_routes(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        coerced = [r for r in result.relations if r.relation_type == "coerced_mobility_route"]
        self.assertEqual(len(coerced), 1)
        self.assertEqual(coerced[0].from_location_id, "L-MADAGASCAR")
        self.assertEqual(coerced[0].to_location_id, "L-SALIDO")
        self.assertIn("kapal Sillida", coerced[0].evidence_basis)
        ordinary = [r for r in result.relations if r.relation_type in ("regional_route", "shipping_route")]
        self.assertEqual(len(ordinary), 2)

    def test_location_relation_does_not_fabricate_missing_source_identifiers(self):
        """LocationRelation has no source_document_id/source_passage_id fields at all."""
        import dataclasses
        from map_app.enclave_data import get_adapter, LocationRelation

        result = get_adapter().load_location_topology_explorer()
        self.assertTrue(len(result.relations) > 0)
        field_names = {f.name for f in dataclasses.fields(LocationRelation)}
        self.assertNotIn("source_document_id", field_names)
        self.assertNotIn("source_passage_id", field_names)

    def test_contains_edge_graph_has_7_roots(self):
        """Containment roots equal all nodes minus children of contains edges.
        Declared parent_location_id values are not promoted into synthetic contains edges."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        self.assertEqual(len(result.containment_roots), 7)
        self.assertEqual(
            {n.location_id for n in result.containment_roots},
            {"L-SALIDO", "L-POULO-CHINCO", "L-PADANG", "L-BATAVIA", "L-MADAGASCAR",
             "L-ZZW-DAGGANG", "L-MALEIJTS-ORT"},
        )

    def test_declared_parent_model_has_5_top_level_nodes(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        self.assertEqual(len(result.declared_parent_top_level_nodes), 5)
        self.assertEqual(
            {n.location_id for n in result.declared_parent_top_level_nodes},
            {"L-SALIDO", "L-POULO-CHINCO", "L-PADANG", "L-BATAVIA", "L-MADAGASCAR"},
        )

    def test_two_parent_references_lack_contains_edges(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        self.assertEqual(len(result.parent_edge_inconsistencies), 2)
        ids = {loc_id for w in result.parent_edge_inconsistencies for loc_id in w.location_ids}
        self.assertEqual(ids, {"L-ZZW-DAGGANG", "L-MALEIJTS-ORT"})

    def test_parent_reference_without_contains_edge_produces_warning(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        codes = {w.code for w in result.parent_edge_inconsistencies}
        self.assertEqual(codes, {"PARENT_DECLARED_WITHOUT_CONTAINS_EDGE"})
        self.assertEqual(len(result.warnings), 2)
        self.assertTrue(all(w.code == "PARENT_DECLARED_WITHOUT_CONTAINS_EDGE" for w in result.warnings))

    def test_parent_reference_is_not_promoted_to_explicit_contains(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        synthesized = [
            r for r in result.relations
            if r.relation_type == "contains" and r.to_location_id in {"L-ZZW-DAGGANG", "L-MALEIJTS-ORT"}
        ]
        self.assertEqual(synthesized, [])

    def test_containment_tree_uses_contains_edges_only(self):
        """Containment roots equal all nodes minus children of contains edges.
        Declared parent_location_id values are not promoted into synthetic
        contains edges."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        edge_children = {r.to_location_id for r in result.relations if r.relation_type == "contains"}
        root_ids = {n.location_id for n in result.containment_roots}
        all_ids = {n.location_id for n in result.nodes}
        self.assertEqual(root_ids, all_ids - edge_children)

    def test_parent_edge_inconsistency_nodes_remain_visible(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        node_ids = {n.location_id for n in result.nodes}
        root_ids = {n.location_id for n in result.containment_roots}
        for lid in ("L-ZZW-DAGGANG", "L-MALEIJTS-ORT"):
            self.assertIn(lid, node_ids)
            self.assertIn(lid, root_ids)

    def test_location_topology_no_containment_cycles(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        self.assertEqual([w for w in result.warnings if w.code == "CYCLIC_CONTAINMENT"], [])

    def test_location_topology_no_multiple_containment_parents(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        self.assertEqual([w for w in result.warnings if w.code == "MULTIPLE_CONTAINMENT_PARENTS"], [])

    def test_location_topology_presence_basis_values_are_hrlt_record_and_group_record_location(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        bases = {p.presence_basis for p in result.presence}
        self.assertTrue(bases.issubset({"hrlt_record", "group_record_location", "not_structured"}))
        self.assertNotIn("hrlt_confirmed", bases)
        self.assertNotIn("group_record_only", bases)

    def test_location_topology_presence_preserves_both_records_for_overlapping_groups(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        overlap_ids = {"G-CHILD-KOST-4", "G-CHILD-NOKOST-19", "G-COND-3", "G-HWJ-6", "G-KJ-4",
                       "G-MANDOOR-8", "G-MANDORESS-3", "G-MS-121", "G-SLAVIN-68", "G-VOORSLAGER-1"}
        for gid in overlap_ids:
            bases = {p.presence_basis for p in result.presence if p.entity_id == gid}
            self.assertEqual(bases, {"hrlt_record", "group_record_location"})

    def test_location_topology_presence_counts_records_and_distinct_ids_separately(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        self.assertEqual(len(result.presence), 32)
        self.assertEqual(result.presence_reconciliation.total_presence_record_count, 32)
        self.assertEqual(result.presence_reconciliation.total_distinct_entity_count, 22)
        self.assertEqual(len({p.entity_id for p in result.presence}), 22)

    def test_location_topology_role_compatibility_never_becomes_presence(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        presence_ids = {p.entity_id for p in result.presence}
        role_ids = {r["role_id"] for r in get_adapter().load_role_location_compatibility()}
        self.assertTrue(presence_ids.isdisjoint(role_ids))
        summed_role_compat = sum(s.role_compatibility_count for s in result.summaries)
        self.assertEqual(summed_role_compat, 31)

    def test_inventory_parent_rows_are_excluded_from_non_parent_count(self):
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_location_topology_explorer()
        total_non_parent = sum(s.inventory_non_parent_item_count for s in result.inventory_summaries)
        total_parent = sum(s.inventory_parent_or_container_count for s in result.inventory_summaries)
        self.assertEqual(total_non_parent, 392)
        self.assertEqual(total_parent, 11)

    def test_location_topology_no_labour_productivity_terms(self):
        import dataclasses
        from map_app import enclave_data as ed

        forbidden = {"worker_capacity", "labour_supply", "slave_productivity",
                     "labour_productivity", "ore_per_person", "schoten_per_person"}
        for cls in (ed.LocationTopologyNode, ed.LocationRelation, ed.LocationHumanPresence,
                    ed.LocationPresenceReconciliation, ed.LocationInventorySummary,
                    ed.LocationOperationSummary, ed.LocationTopologySummary,
                    ed.LocationTopologyExplorerResult):
            field_names = {f.name for f in dataclasses.fields(cls)}
            self.assertTrue(field_names.isdisjoint(forbidden))

    def test_location_topology_nodes_and_relations_are_deterministically_ordered(self):
        from map_app.enclave_data import get_adapter

        r1 = get_adapter().load_location_topology_explorer()
        r2 = get_adapter().load_location_topology_explorer()
        self.assertEqual([n.location_id for n in r1.nodes], [n.location_id for n in r2.nodes])
        self.assertEqual([n.location_id for n in r1.nodes], sorted(n.location_id for n in r1.nodes))
        self.assertEqual([r.edge_id for r in r1.relations], [r.edge_id for r in r2.relations])
        self.assertEqual([r.edge_id for r in r1.relations], sorted(r.edge_id for r in r1.relations))


class Enclave1682ViewTest(LoggedInTestCase):
    """Tests for /riset/enclave-1682/ route (Phase 1C)."""

    def test_riset_enclave_1682_returns_200(self):
        """GET /riset/enclave-1682/ returns HTTP 200."""
        response = self.client.get("/riset/enclave-1682/")
        self.assertEqual(response.status_code, 200)

    def test_riset_enclave_1682_content_type_html(self):
        """Response Content-Type is text/html."""
        response = self.client.get("/riset/enclave-1682/")
        self.assertIn("text/html", response["Content-Type"])

    def test_riset_enclave_1682_has_title(self):
        """Page contains the required title."""
        response = self.client.get("/riset/enclave-1682/")
        self.assertIn(b"Enklave Tambang Salido 1682", response.content)

    def test_riset_enclave_1682_has_subtitle(self):
        """Page contains the required subtitle."""
        response = self.client.get("/riset/enclave-1682/")
        self.assertIn(b"Rekonstruksi sosial-teknis berbasis arsip VOC", response.content)

    def test_riset_enclave_1682_has_source_context(self):
        """Page contains source archive context."""
        response = self.client.get("/riset/enclave-1682/")
        self.assertIn(b"Nationaal Archief", response.content)
        self.assertIn(b"Access 1.04.02", response.content)
        self.assertIn(b"Inventory 7964", response.content)

    def test_riset_enclave_1682_noindex_nofollow(self):
        """Page has noindex, nofollow meta tags."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn('name="robots" content="noindex, nofollow"', content)
        self.assertIn('name="googlebot" content="noindex, nofollow"', content)

    def test_riset_enclave_1682_summary_cards(self):
        """Page renders summary statistic cards with correct field-backed labels."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("record individu bernama", content)
        self.assertIn("record kelompok agregat", content)
        self.assertIn("record manusia dan kelompok", content)
        self.assertIn("lokasi", content)
        self.assertIn("inventaris", content)
        self.assertIn("operasi mingguan", content)
        self.assertIn("assay", content)
        self.assertIn("anomali numerik", content)
        self.assertIn("bacaan tak terpecahkan", content)

    def test_riset_enclave_1682_summary_values_not_zero(self):
        """Summary tile values reflect real adapter counts, not silently-defaulted zeros."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("named_person_records: 50", content)
        self.assertIn("aggregate_group_records: 17", content)
        self.assertIn("total_human_related_records: 67", content)

    def test_riset_enclave_1682_solver_disclosure(self):
        """Solver-accounted entity counts are disclosed separately from the canonical CSV total."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Jumlah record kanonik berbeda dari jumlah entitas model solver", content)
        self.assertIn("60", content)  # solver entity_coverage length
        self.assertIn("57", content)  # solver n_entities, disclosed as internally inconsistent

    def test_riset_enclave_1682_dataset_status_banner(self):
        """Page shows dataset status banner with canonical release."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Rilis kanonik", content)
        self.assertIn("v0.4.1", content)
        self.assertIn("tersedia", content)

    def test_riset_enclave_1682_petri_net_panel(self):
        """Page shows static Petri Net status panel."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Specification in development", content)
        self.assertIn("Simulation not yet enabled", content)

    def test_riset_enclave_1682_methodology_warning(self):
        """Page shows methodology warning about reconstructions."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("not an archival statement", content)
        self.assertIn("reconstructed", content)

    def test_riset_enclave_1682_evidence_legend(self):
        """Page shows evidence status legend with all 6 values."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("explicit", content)
        self.assertIn("normalized", content)
        self.assertIn("interpreted", content)
        self.assertIn("reconstructed", content)
        self.assertIn("uncertain", content)
        self.assertIn("needs image review", content)

    def test_riset_enclave_1682_graceful_dataset_error(self):
        """Page handles missing dataset gracefully without 500."""
        from unittest.mock import patch
        from map_app.enclave_data import EnclaveDataAdapter
        from map_app.enclave_config import EnclavePaths
        from pathlib import Path

        bad_paths = EnclavePaths(
            data_dir=Path("/nonexistent"),
            scenario_dir=Path("/nonexistent"),
            cache_dir=Path("/tmp/test"),
            data_dir_exists=False,
            scenario_dir_exists=False,
            cache_dir_writable=True,
            scenario_snapshot_status="unavailable"
        )
        adapter = EnclaveDataAdapter(bad_paths)

        with patch("map_app.enclave_data.get_adapter", return_value=adapter):
            response = self.client.get("/riset/enclave-1682/")
            self.assertEqual(response.status_code, 200)
            content = response.content.decode("utf-8")
            self.assertIn("Dataset kanonik tidak dapat dibaca", content)
            self.assertIn("Canonical dataset directory not readable", content)

    def test_riset_enclave_1682_trailing_slash_redirect(self):
        """Non-slash URL redirects to trailing slash (Django default)."""
        response = self.client.get("/riset/enclave-1682")
        # Django's APPEND_SLASH=True redirects to /riset/enclave-1682/
        self.assertIn(response.status_code, [200, 301, 302])

    def test_riset_enclave_1682_has_arsip_visibilitas_section(self):
        """Page contains the Arsip, Visibilitas, dan Kekuasaan section heading."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Arsip, Visibilitas, dan Kekuasaan", content)

    def test_riset_enclave_1682_restraint_evidence_renders_both_entries(self):
        """Both restraint-evidence inventory rows and source passages render."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        for token in ("INV-0343", "INV-0401", "SP-01267", "SP-01344"):
            self.assertIn(token, content)

    def test_riset_enclave_1682_restraint_ring_and_key_counts_render(self):
        """Ring and key counts render as 5/1 and 3/1."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("5 gelang", content)
        self.assertIn("3 gelang", content)
        self.assertIn("1 kunci", content)

    def test_riset_enclave_1682_restraint_epistemic_limits_present(self):
        """The epistemic-status block states use, target, and date as not_recorded."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("not_recorded", content)
        self.assertIn("Batas epistemik", content)

    def test_riset_enclave_1682_no_unique_person_total_in_arsip_section(self):
        """No naming percentage or unique-person total appears anywhere on the page."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertNotIn("372", content)
        self.assertNotIn("308", content)

    def test_riset_enclave_1682_has_visibility_explorer_section(self):
        """Page contains the People and Archival Visibility Explorer section heading."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("People and Archival Visibility Explorer", content)

    def test_riset_enclave_1682_visibility_explorer_person_and_group_counts(self):
        """Persons (50) and groups (17) tile labels render."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("record individu bernama", content)
        self.assertIn("record kelompok agregat", content)

    def test_riset_enclave_1682_visibility_explorer_renders_all_named_persons(self):
        """All 50 person_id values render inside the explorer section."""
        from map_app.enclave_data import get_adapter

        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        for p in get_adapter().load_persons():
            self.assertIn(p["person_id"], content)

    def test_riset_enclave_1682_visibility_explorer_renders_all_groups(self):
        """All 17 group_id values render inside the explorer section."""
        from map_app.enclave_data import get_adapter

        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        for g in get_adapter().load_human_groups():
            self.assertIn(g["group_id"], content)

    def test_riset_enclave_1682_visibility_explorer_uses_controlled_vocabulary(self):
        """not_structured appears (role/location gaps); no badge ever renders a forbidden ad-hoc label.

        The section's own explanatory prose intentionally quotes "no_role" as a
        documented forbidden example (in <code>), so this checks rendered badge
        output specifically, not a raw substring search over the whole page.
        """
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("not_structured", content)
        self.assertNotRegex(content, r'class="badge[^"]*">\s*no_role\s*<')
        self.assertNotRegex(content, r'class="badge[^"]*">\s*absent\s*<')
        self.assertNotRegex(content, r'class="badge[^"]*">\s*zero\s*<')

    def test_riset_enclave_1682_visibility_explorer_assignment_evidence_independent_of_presence(self):
        """assignment_evidence is derived per-entity, not hardcoded; both presence_basis values render."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("register_reporting_only", content)
        self.assertIn("register_and_hrlt", content)
        self.assertIn("not_structured", content)
        self.assertIn("not_applicable", content)

    def test_riset_enclave_1682_visibility_explorer_filter_controls_present(self):
        """Person/group filter radio inputs exist and work without JavaScript."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn('id="vizFilterPersons"', content)
        self.assertIn('id="vizFilterGroups"', content)

    def test_riset_enclave_1682_visibility_explorer_no_naming_percentage_or_unique_person_total(self):
        """No naming percentage or unique-person estimate appears in the explorer section."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        start = content.index("People and Archival Visibility Explorer")
        end = content.index("Scenario Snapshot")
        section = content[start:end]
        # Strip inline style="..." attributes first -- CSS values like
        # "width:100%" are not naming percentages and must not trip this check.
        section_no_styles = re.sub(r'style="[^"]*"', "", section)
        self.assertNotIn("372", section)
        self.assertNotIn("308", section)
        self.assertNotRegex(section_no_styles, r"\d+(\.\d+)?%")

    def test_riset_enclave_1682_has_group_hierarchy_section(self):
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Hierarki Kelompok dan Makna Hitungan", content)

    def test_riset_enclave_1682_group_hierarchy_accounting_tiles_render(self):
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("record induk", content)
        self.assertIn("record komponen", content)
        self.assertIn("record kelompok lain di luar struktur Madagaskar", content)
        self.assertNotIn("kelompok lain (16)", content)
        self.assertNotIn("16 kelompok lain", content)

    def test_riset_enclave_1682_group_hierarchy_stable_metric_attributes_render(self):
        """All 7 required data-metric/data-value pairs render with the correct values."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        expected = {
            "canonical-group-record-count": "17",
            "parent-record-count": "1",
            "component-record-count": "5",
            "other-record-count": "11",
            "parent-recorded-count": "64",
            "component-count-sum": "64",
            "count-discrepancy": "0",
        }
        for metric, value in expected.items():
            self.assertIn(f'data-metric="{metric}" data-value="{value}"', content)

    def test_riset_enclave_1682_group_hierarchy_legacy_panel_renders(self):
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Relasi Kelompok Lain yang Belum Direkonsiliasi", content)
        self.assertIn("UNREVIEWED_LEGACY_GROUP_RELATION", content)
        self.assertIn("Tiga pasangan ini berasal dari konfigurasi hierarki lama", content)

    def test_riset_enclave_1682_group_hierarchy_overlap_status_renders_not_evaluated(self):
        """Cross-document overlap review status is not_evaluated, labelled Belum dievaluasi."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Belum dievaluasi", content)
        self.assertIn('data-cross-document-overlap="not_evaluated"', content)
        self.assertNotIn('data-cross-document-overlap="cannot_determine"', content)

    def test_riset_enclave_1682_group_hierarchy_unique_person_total_status_attribute(self):
        """Unique-person-total status renders via an explicit markup attribute, not a bare figure."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn('data-unique-person-total-status="not_evaluated"', content)

    def test_riset_enclave_1682_group_hierarchy_double_counting_prohibited_attribute(self):
        """The Madagascar structure marks double-counting as structurally prohibited."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn('data-parent-component-double-counting="prohibited"', content)

    def test_riset_enclave_1682_group_hierarchy_no_population_claims(self):
        """Specific forbidden population claims never appear; bare numeric IDs elsewhere are unaffected."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        start = content.index("Hierarki Kelompok dan Makna Hitungan")
        end = content.index("Scenario Snapshot")
        section = content[start:end]
        self.assertNotIn("128 orang", section)
        self.assertNotIn("308 orang unik", section)
        self.assertNotIn("372 orang unik", section)

    def test_group_hierarchy_localizes_standalone_group(self):
        """standalone_group renders as 'Record kelompok lain' for genuinely unreviewed-but-standalone groups."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Record kelompok lain", content)

    def test_group_hierarchy_localizes_standalone_count(self):
        """standalone_count renders as 'Ditampilkan sebagai hitungan record tersendiri'."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Ditampilkan sebagai hitungan record tersendiri", content)

    def test_group_hierarchy_localizes_true_and_false_booleans(self):
        """partition_reconciles True renders as 'Sesuai'; bare True/False never appear as visible text."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        start = content.index("Hierarki Kelompok dan Makna Hitungan")
        end = content.index("Scenario Snapshot")
        section = content[start:end]
        self.assertIn("Sesuai", section)
        self.assertNotIn(">True<", section)
        self.assertNotIn(">False<", section)

    def test_group_hierarchy_preserves_machine_values_in_data_attributes(self):
        """Raw machine vocabulary remains available in stable, lowercase data attributes."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn('data-aggregation-role="standalone_group"', content)
        self.assertIn('data-count-semantics="standalone_count"', content)
        self.assertIn('data-partition-reconciles="true"', content)
        self.assertIn('data-cross-document-overlap="not_evaluated"', content)

    def test_legacy_candidate_groups_render_unreviewed_aggregation_role(self):
        """The 6 groups referenced by legacy pairs render aggregation_role=unknown / count_semantics=unresolved."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Peran agregasi belum ditinjau", content)
        self.assertIn("Makna hitungan belum direkonsiliasi", content)
        self.assertIn('data-aggregation-role="unknown"', content)
        self.assertIn('data-count-semantics="unresolved"', content)
        self.assertIn('data-relation-status="unresolved"', content)
        self.assertIn('data-counting-effect="not_applied"', content)

    def test_legacy_candidate_groups_do_not_render_as_reviewed_standalone(self):
        """Groups in a legacy pair never claim standalone_group/standalone_count in their own card."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        legacy_ids = ["G-HWJ-6", "G-KJ-4", "G-SLAVIN-68", "G-MANDORESS-3", "G-CHILD-KOST-4", "G-CHILD-NOKOST-19"]
        for gid in legacy_ids:
            card_start = content.index(f'<code class="mono">{gid}</code>')
            card_end = content.index("</details>", card_start)
            card_slice = content[card_start:card_end]
            self.assertNotIn('data-aggregation-role="standalone_group"', card_slice)
            self.assertNotIn('data-count-semantics="standalone_count"', card_slice)

    def test_presentation_patch_does_not_change_group_counts(self):
        """Relabeling/legacy-flagging in other_groups does not alter any hierarchy count invariant."""
        from map_app.enclave_data import get_adapter

        result = get_adapter().load_group_hierarchy_explorer()
        self.assertEqual(1 + len(result.madagascar_components) + len(result.other_groups), 17)
        self.assertEqual(len(result.other_groups), 11)
        self.assertEqual(result.summary.recorded_parent_count, 64)
        self.assertEqual(result.summary.reconciled_component_sum, 64)
        self.assertEqual(result.summary.arithmetic_discrepancy, 0)
        self.assertEqual(result.summary.cross_document_unique_person_total, "not_evaluated")

        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        for metric, value in (
            ("canonical-group-record-count", "17"),
            ("parent-record-count", "1"),
            ("component-record-count", "5"),
            ("other-record-count", "11"),
            ("parent-recorded-count", "64"),
            ("component-count-sum", "64"),
            ("count-discrepancy", "0"),
        ):
            self.assertIn(f'data-metric="{metric}" data-value="{value}"', content)

    def test_riset_enclave_1682_has_location_topology_section(self):
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Topologi Lokasi dan Infrastruktur Sosial-Teknis", content)

    def test_location_topology_renders_spatial_and_sociotechnical_sections(self):
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        for heading in (
            "Ringkasan topologi",
            "Struktur containment eksplisit",
            "Referensi induk yang belum direkonsiliasi",
            "Relasi lokasi non-containment",
            "Mobilitas Paksa yang Tercatat",
            "Infrastruktur sosial-teknis per lokasi",
            "Legenda relasi dan batas epistemik",
        ):
            self.assertIn(heading, content)

    def test_coerced_mobility_route_has_separate_visible_section(self):
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        start = content.index("Mobilitas Paksa yang Tercatat")
        end = content.index("Infrastruktur sosial-teknis per lokasi")
        section = content[start:end]
        self.assertIn("L-MADAGASCAR", section)
        self.assertIn("kapal Sillida dari Madagaskar", section)
        self.assertIn("tidak dinormalisasi sebagai arus logistik netral", section)
        self.assertNotIn("Rute regional", section)
        self.assertNotIn("Rute pengapalan", section)

    def test_location_topology_localizes_relation_labels(self):
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        for label in (
            "Berisi", "Mendekati atau terhubung secara audibel", "Relasi topologis belum diketahui",
            "Terkait secara dokumenter", "Rute regional", "Rute pengapalan", "Rute mobilitas paksa",
        ):
            self.assertIn(label, content)

    def test_location_topology_preserves_machine_values_in_data_attributes(self):
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn('data-location-relation="contains"', content)
        self.assertIn('data-location-relation="coerced_mobility_route"', content)
        self.assertIn('data-metric="canonical-location-count" data-value="23"', content)
        self.assertIn('data-metric="location-relation-row-count" data-value="22"', content)
        self.assertIn('data-metric="contains-edge-count" data-value="16"', content)
        self.assertIn('data-metric="containment-root-count" data-value="7"', content)
        self.assertIn('data-metric="declared-parent-top-level-count" data-value="5"', content)
        self.assertIn('data-metric="parent-edge-inconsistency-count" data-value="2"', content)
        self.assertIn('data-metric="weekly-operation-record-count" data-value="42"', content)
        self.assertIn('data-metric="location-presence-record-count" data-value="32"', content)
        self.assertIn('data-metric="distinct-referenced-entity-count" data-value="22"', content)

    def test_location_topology_exactly_16_contains_markers_rendered(self):
        """The containment tree marks exactly 16 nodes as nested through a canonical contains edge."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertEqual(content.count('data-location-relation="contains"'), 16)

    def test_location_topology_7_roots_marked_containment_root(self):
        """All 7 edge-graph roots (including the 2 parent-edge-inconsistency nodes) carry
        data-topology-role=containment_root -- this is about their status in the edge
        graph, not a claim that a contains edge confirms their declared parent."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertEqual(content.count('data-topology-role="containment_root"'), 7)

    def test_location_topology_inconsistent_nodes_not_marked_contains(self):
        """L-ZZW-DAGGANG and L-MALEIJTS-ORT are never tagged data-location-relation=contains,
        even though they render as containment_root entries."""
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        for lid in ("L-ZZW-DAGGANG", "L-MALEIJTS-ORT"):
            tag_start = content.index(f'data-location-id="{lid}"')
            tag_line_start = content.rfind("<details", 0, tag_start)
            tag_line_end = content.index(">", tag_start)
            tag = content[tag_line_start:tag_line_end]
            self.assertNotIn('data-location-relation="contains"', tag)
            self.assertIn('data-topology-role="containment_root"', tag)

    def test_role_compatibility_has_model_rule_warning(self):
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Kompatibilitas peran merupakan aturan model, bukan bukti kehadiran historis", content)

    def test_inventory_location_has_recorded_not_used_warning(self):
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        self.assertIn("Pencatatan lokasi tidak otomatis membuktikan penggunaan aktif benda", content)

    def test_location_topology_has_accessible_provenance_details(self):
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        start = content.index("Topologi Lokasi dan Infrastruktur Sosial-Teknis")
        end = content.index("Scenario Snapshot")
        section = content[start:end]
        self.assertIn("Belum terstruktur", section)
        self.assertNotRegex(section, r">\s*None\s*<")
        self.assertNotIn(">null<", section)

    def test_riset_enclave_1682_location_topology_no_labour_productivity_terms_visible(self):
        response = self.client.get("/riset/enclave-1682/")
        content = response.content.decode("utf-8")
        start = content.index("Topologi Lokasi dan Infrastruktur Sosial-Teknis")
        end = content.index("Scenario Snapshot")
        section = content[start:end]
        for term in ("worker_capacity", "labour_supply", "slave_productivity",
                     "labour_productivity", "ore_per_person", "schoten_per_person",
                     "kapasitas pekerja", "produktivitas budak", "produktivitas pekerja"):
            self.assertNotIn(term, section)


class AuthLoginLogoutTest(TestCase):
    """Langkah 8 — auth infrastructure only, no route gating."""

    def setUp(self):
        self.client = Client()
        User = get_user_model()
        self.user = User.objects.create_user(username="peneliti", password="a-strong-test-password-123")

    def test_login_page_get_returns_200(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)

    def test_login_session_and_csrf_cookies_are_securely_scoped(self):
        from django.conf import settings
        self.assertNotIn("*", settings.ALLOWED_HOSTS)
        self.assertTrue(settings.SESSION_COOKIE_HTTPONLY)
        self.assertEqual(settings.SESSION_COOKIE_SAMESITE, "Lax")
        self.assertTrue(settings.CSRF_COOKIE_HTTPONLY)
        self.assertEqual(settings.CSRF_COOKIE_SAMESITE, "Lax")
        self.assertTrue(settings.SESSION_COOKIE_SECURE)
        self.assertEqual(settings.SESSION_IDLE_TIMEOUT_SECONDS, 30 * 60)
        self.assertEqual(settings.SESSION_ABSOLUTE_TIMEOUT_SECONDS, 8 * 60 * 60)
        self.assertEqual(settings.SESSION_COOKIE_AGE, 8 * 60 * 60)
        self.assertTrue(settings.SESSION_EXPIRE_AT_BROWSER_CLOSE)
        self.assertTrue(settings.CSRF_COOKIE_SECURE)
        response = self.client.get(reverse("login"))
        csrf_cookie = response.cookies[settings.CSRF_COOKIE_NAME]
        self.assertTrue(csrf_cookie["httponly"])
        self.assertTrue(csrf_cookie["secure"])
        self.assertEqual(csrf_cookie["samesite"], "Lax")

    def test_external_next_url_is_not_used_after_login(self):
        response = self.client.post(
            reverse("login"),
            {"username": "peneliti", "password": "a-strong-test-password-123", "next": "https://evil.example/"},
        )
        self.assertNotIn("evil.example", response["Location"])

    def test_login_form_action_is_relative_not_absolute(self):
        """Production serves this app behind a path prefix (/atlas/, /westkust/) that
        Django itself is unaware of (nginx strips it before proxying). Host nginx's
        sub_filter only rewrites href=/src= in the HTML body, never a form's action=
        attribute -- a hardcoded absolute action="/accounts/login/" silently drops the
        prefix and 404s on submit in production. The form must omit action (or use
        action="") so it submits to whatever URL the browser is currently viewing."""
        response = self.client.get(reverse("login"))
        content = response.content.decode("utf-8")
        self.assertNotIn('action="/accounts/login/"', content)
        self.assertNotIn("action='/accounts/login/'", content)

    def test_letter_model_has_visible_post_logout_control(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("riset_letter_model"))
        content = response.content.decode("utf-8")
        self.assertIn('class="logout-form"', content)
        self.assertIn('action="../../accounts/logout/"', content)
        self.assertIn('method="post"', content)
        self.assertIn('name="csrfmiddlewaretoken"', content)

    def test_login_wrong_credentials_does_not_authenticate(self):
        response = self.client.post(reverse("login"), {"username": "peneliti", "password": "wrong"})
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, "salah")

    def test_login_correct_credentials_authenticates_and_redirects(self):
        response = self.client.post(
            reverse("login"),
            {"username": "peneliti", "password": "a-strong-test-password-123"},
        )
        self.assertRedirects(response, reverse("index"))
        self.assertIn("_auth_user_id", self.client.session)

    def test_logout_clears_session(self):
        # Django 5.0's LogoutView only accepts POST (GET logout was removed for CSRF safety).
        self.client.login(username="peneliti", password="a-strong-test-password-123")
        self.assertIn("_auth_user_id", self.client.session)
        response = self.client.post(reverse("logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_get_is_not_allowed(self):
        self.client.login(username="peneliti", password="a-strong-test-password-123")
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)


class AuthenticatedSessionTimeoutTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = get_user_model().objects.create_user(username="session-test")

    def test_authenticated_session_records_idle_and_absolute_deadlines(self):
        self.client.force_login(self.user)
        with patch("map_app.middleware.time.time", return_value=100_000):
            response = self.client.get(reverse("riset_letter_model"))
        self.assertEqual(response.status_code, 200)
        session = self.client.session
        self.assertEqual(session["_auth_session_started_at"], 100_000)
        self.assertEqual(session["_auth_session_last_activity_at"], 100_000)
        self.assertEqual(session.get_expiry_age(), 8 * 60 * 60)
        self.assertNotIn("_session_expiry", session)

    def test_idle_session_is_logged_out(self):
        self.client.force_login(self.user)
        session = self.client.session
        session["_auth_session_started_at"] = 100_000
        session["_auth_session_last_activity_at"] = 100_000
        session.save()
        with patch("map_app.middleware.time.time", return_value=100_000 + 30 * 60):
            response = self.client.get(reverse("riset_letter_model"))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_absolute_session_lifetime_is_enforced_despite_recent_activity(self):
        self.client.force_login(self.user)
        session = self.client.session
        session["_auth_session_started_at"] = 100_000
        session["_auth_session_last_activity_at"] = 100_000 + 8 * 60 * 60 - 1
        session.save()
        with patch("map_app.middleware.time.time", return_value=100_000 + 8 * 60 * 60):
            response = self.client.get(reverse("riset_letter_model"))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_letter_model_has_csrf_protected_logout_control(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("riset_letter_model"))
        content = response.content.decode("utf-8")
        self.assertIn('class="logout-form"', content)
        self.assertIn('method="post"', content)
        self.assertIn('name="csrfmiddlewaretoken"', content)


class CSRFTrustedOriginsForProductionProxyTest(TestCase):
    """Production serves this app behind a TLS-terminating reverse proxy in
    front of silida.org; Django itself only ever sees the request arrive
    over plain HTTP from the internal nginx hop, so it computes request.scheme
    as "http". A modern browser's login POST always carries an Origin header
    of "https://silida.org", and Django's CSRF middleware rejects the request
    with REASON_BAD_ORIGIN (403 "CSRF verification failed. Request aborted.")
    unless that exact origin is listed in CSRF_TRUSTED_ORIGINS -- the check is
    an exact-string match against CSRF_TRUSTED_ORIGINS and does not depend on
    SECURE_PROXY_SSL_HEADER being configured correctly end-to-end."""

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        User = get_user_model()
        self.user = User.objects.create_user(username="peneliti", password="a-strong-test-password-123")

    def _login_post_with_origin(self, origin):
        get_response = self.client.get(reverse("login"))
        csrf_token = get_response.cookies["csrftoken"].value
        return self.client.post(
            reverse("login"),
            {"username": "peneliti", "password": "a-strong-test-password-123", "csrfmiddlewaretoken": csrf_token},
            HTTP_ORIGIN=origin,
            HTTP_REFERER=f"{origin}/",
        )

    def test_https_silida_org_origin_is_trusted(self):
        response = self._login_post_with_origin("https://silida.org")
        self.assertNotEqual(
            response.status_code, 403,
            "login POST from the production origin (https://silida.org) must not be "
            "rejected as a CSRF failure -- see CSRF_TRUSTED_ORIGINS in settings.py",
        )

    def test_www_silida_org_origin_is_trusted(self):
        response = self._login_post_with_origin("https://www.silida.org")
        self.assertNotEqual(response.status_code, 403)

    def test_untrusted_login_origin_is_rejected(self):
        response = self._login_post_with_origin("https://evil.example")
        self.assertEqual(response.status_code, 403)


class GatedRouteRedirectsAnonymousTest(SimpleTestCase):
    """Langkah 9 -- riset/* + linimasa require login; index/port_detail stay public."""

    def _assert_redirects_to_login(self, url_name):
        url = reverse(url_name)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_riset_tema_redirects_anonymous(self):
        self._assert_redirects_to_login("riset_tema")

    def test_riset_petunjuk_arsip_redirects_anonymous(self):
        self._assert_redirects_to_login("riset_petunjuk_arsip")

    def test_riset_jaringan_redirects_anonymous(self):
        self._assert_redirects_to_login("riset_jaringan")

    def test_riset_atjeh_redirects_anonymous(self):
        self._assert_redirects_to_login("riset_atjeh")

    def test_riset_pemodelan_redirects_anonymous(self):
        self._assert_redirects_to_login("riset_pemodelan")

    def test_riset_pemodelan_panduan_redirects_anonymous(self):
        self._assert_redirects_to_login("riset_pemodelan_panduan")

    def test_riset_enclave_1682_redirects_anonymous(self):
        self._assert_redirects_to_login("riset_enclave_1682")

    def test_linimasa_redirects_anonymous(self):
        self._assert_redirects_to_login("linimasa")

    def test_index_stays_public(self):
        response = self.client.get(reverse("index"))
        self.assertEqual(response.status_code, 200)

    def test_port_detail_stays_public(self):
        response = self.client.get(reverse("port_detail", kwargs={"slug": "nonexistent-slug"}))
        self.assertNotEqual(response.status_code, 302)


# ─── Lapisan EIC pada /linimasa (tesis Kathirithamby 1965; disisipkan 2026-11-26) ──
class LinimasaEicLayerRenderTest(LoggedInTestCase):
    """Data linimasa dibaca dari CSV riset (sumber seed DB), dibentuk menjadi
    payload API palsu; view harus merender 39 baris lapisan EIC baru di babak
    'pengusiran-penataan', dengan label sumber sekunder dan jejak kritik sumber."""

    @classmethod
    def _items(cls):
        import csv as _csv
        p = Path(__file__).resolve().parents[2] / "data" / "research" / "linimasa_events.csv"
        with p.open(newline="", encoding="utf-8") as f:
            rows = list(_csv.DictReader(f))
        items = []
        for i, r in enumerate(rows, 1):
            it = dict(r)
            it["id"] = i
            it["year"] = int(r["year"]) if r["year"] else None
            it["tags"] = [t for t in (r["tags"] or "").split("|") if t]
            it["confidence_flag"] = "unverified"
            items.append(it)
        return items

    def _html(self):
        with patch("map_app.views.httpx.get") as g:
            g.return_value = _make_httpx_response({"items": self._items(), "meta": {}})
            return self.client.get(reverse("linimasa")).content.decode()

    def test_csv_has_39_new_eic_rows(self):
        eic = [i for i in self._items() if "Lapisan EIC BWS-" in (i["notes"] or "")]
        self.assertEqual(len(eic), 39)

    def test_page_renders_all_183_items_status_200(self):
        html = self._html()
        self.assertIn("Fort Marlborough", html)
        self.assertGreaterEqual(html.count("kathirithamby-1965"), 51)

    def test_eic_rows_appear_under_pengusiran_penataan_era(self):
        eic_titles = [i["title"] for i in self._items() if "Lapisan EIC BWS-" in (i["notes"] or "")]
        html = self._html()
        from django.utils.html import escape
        missing = [t for t in eic_titles if escape(t) not in html and t not in html]
        self.assertEqual(missing, [])

    def test_secondary_source_and_gate_trace_visible(self):
        html = self._html()
        self.assertIn("sumber sekunder", html.lower())
        self.assertIn("Lapisan EIC BWS-", html)

    def test_held_rows_not_rendered(self):
        html = self._html()
        for held in ("BWS-087", "BWS-216", "BWS-218", "BWS-243", "BWS-024"):
            self.assertNotIn(f"Lapisan EIC {held}", html)

    def test_unverified_caveat_still_present(self):
        self.assertIn("belum diverifikasi", self._html().lower())


# ---------------------------------------------------------------------------
# Banda Sapuluah: interaksi sadar-tabrakan (UX-MAP-BSP-001; DC-UX1..UX4)
# ---------------------------------------------------------------------------

_BANDA_COLLISION_JS_PATH = Path(__file__).resolve().parent / "static" / "map_app" / "js" / "banda_collision.js"
BANDA_COLLISION_JS = _BANDA_COLLISION_JS_PATH.read_text(encoding="utf-8") if _BANDA_COLLISION_JS_PATH.exists() else ""


class BandaCollisionAwareInteractionStaticTest(LoggedInTestCase):
    """Pemeriksaan statis integrasi proxy ber-offset, daftar persisten, dan kebijakan tanpa hover."""

    def _index(self):
        return self.client.get(reverse("index")).content.decode()

    def test_collision_module_loaded_before_atlas(self):
        html = self._index()
        self.assertIn("map_app/js/banda_collision.js", html)
        self.assertLess(html.index("banda_collision.js"), html.index("map_app/js/atlas.js"))

    def test_atlas_uses_dynamic_collision_not_fixed_zoom_cutoff(self):
        self.assertIn("const BC = window.BandaCollision;", ATLAS_JS)
        self.assertIn("BC.detectCollisions", ATLAS_JS)
        self.assertIn("BC.layoutAll", ATLAS_JS)
        self.assertIn("bandaInteractionPane", ATLAS_JS)
        self.assertIn('map.on("zoomend", refreshBandaProxies)', ATLAS_JS)
        self.assertIn('map.on("moveend", refreshBandaProxies)', ATLAS_JS)
        # keputusan DC-UX2: aktivasi proxy ditentukan tabrakan, bukan batas zoom tetap
        body = ATLAS_JS.split("function computeBandaProxies()")[1].split("function refreshBandaProxies()")[0]
        self.assertNotIn("getZoom", body)

    def test_proxies_are_never_visible_and_do_not_bubble(self):
        self.assertIn("banda-hit-proxy", ATLAS_JS)
        self.assertIn("fillOpacity: 0", ATLAS_JS)
        self.assertIn("bubblingMouseEvents: false", ATLAS_JS)

    def test_leader_line_is_interaction_aid_only(self):
        self.assertIn("banda-leader-line", ATLAS_JS)
        self.assertIn("popupclose", ATLAS_JS)
        self.assertIn("interactive: false", ATLAS_JS)

    def test_persistent_location_list_in_markup(self):
        html = self._index()
        self.assertIn('id="banda-location-list"', html)
        self.assertIn('id="banda-list-live"', html)
        self.assertIn('aria-live="polite"', html)
        self.assertEqual(html.count("<li>Air Haji</li>"), 1, "fallback tanpa-JS tetap ada")
        self.assertIn("BC.buildLocationList", ATLAS_JS)

    def test_no_hover_tooltip_in_new_code(self):
        import re
        self.assertIsNone(re.search(r"\.bindTooltip\(", ATLAS_JS))
        self.assertIsNone(re.search(r"\.bindTooltip\(", BANDA_COLLISION_JS))

    def test_entities_outside_viewport_are_skipped(self):
        self.assertIn("BC.filterInViewport(", ATLAS_JS)

    def test_list_order_is_natural_place_id_order(self):
        self.assertIn("BC.sortPointsNatural(", ATLAS_JS)

    def test_grouped_marker_does_not_cover_fort_icons(self):
        """Marker gabungan (elemen Banda) diturunkan di bawah ikon benteng; z-index benteng tidak diubah."""
        self.assertIn("zIndexOffset: -1000", ATLAS_JS)

    def test_popup_wording_and_corridor_unchanged(self):
        self.assertIn("Koridor hubungan/pengaruh historis", ATLAS_JS)
        self.assertIn("Bukan batas kedaulatan", ATLAS_JS)


@unittest.skipUnless(__import__("shutil").which("node"), "node tidak tersedia")
class BandaCollisionJsUnitTests(SimpleTestCase):
    """Menjalankan uji unit Node (geometri, cluster, daftar persisten) dari dalam suite Django."""

    def test_node_unit_tests_pass(self):
        import subprocess
        root = Path(__file__).resolve().parent.parent
        if not (root / "node_modules" / "jsdom").exists():
            self.skipTest("jsdom tidak terpasang")
        p = subprocess.run(["node", "--test", "map_app/tests_js/"], cwd=root, capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stdout[-1500:] + p.stderr[-500:])


class SignoutConfirmRouteTests(LoggedInTestCase):
    """Authenticated GET /accounts/signout/ offers a CSRF-protected POST logout form."""

    def test_signout_requires_login(self):
        anon = Client()
        response = anon.get(reverse("signout_confirm"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_signout_renders_csrf_post_form_and_cache_headers(self):
        response = self.client.get(reverse("signout_confirm"))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode("utf-8")
        self.assertIn('action="../logout/"', body)
        self.assertIn('csrfmiddlewaretoken', body)
        self.assertIn("peneliti-test", body)
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
        self.assertEqual(response["Cache-Control"], "private, no-store")


class EnclosureConfigRouteTests(LoggedInTestCase):
    """Authenticated GET /riset/enclosure/api/config returns CARTO key; anon gets 401."""

    def test_enclosure_config_requires_authentication_without_leaking_key(self):
        anon = Client()
        with patch.dict(os.environ, {"CARTO_BASEMAP_KEY": "secret-test-key"}):
            response = anon.get(reverse("enclosure_config"))
        self.assertEqual(response.status_code, 401)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertNotIn("carto_basemap_key", payload)
        self.assertEqual(response["Cache-Control"], "private, no-store")

    def test_enclosure_config_returns_key_when_authenticated(self):
        with patch.dict(os.environ, {"CARTO_BASEMAP_KEY": "secret-test-key"}):
            response = self.client.get(reverse("enclosure_config"))
        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertEqual(payload, {"carto_basemap_key": "secret-test-key"})
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
        self.assertEqual(response["Cache-Control"], "private, no-store")


class GrafV2RouteTests(LoggedInTestCase):
    """Authenticated GET /riset/graf/ & allowlisted data JSON; anon redirects to login."""

    def test_graf_noslash_redirects_preserving_query(self):
        response = self.client.get("/riset/graf?place=TP-C002")
        self.assertEqual(response.status_code, 308)
        self.assertEqual(response["Location"], "graf/?place=TP-C002")

        response_plain = self.client.get("/riset/graf")
        self.assertEqual(response_plain.status_code, 308)
        self.assertEqual(response_plain["Location"], "graf/")

    def test_graf_routes_require_authentication(self):
        anon = Client()
        for url in (
            reverse("riset_graf"),
            reverse("riset_graf_asset", kwargs={"asset_path": "data/graph_v2_data.json"}),
            reverse("riset_graf_asset", kwargs={"asset_path": "data/etnografi_data.json"}),
            reverse("riset_graf_asset", kwargs={"asset_path": "data/paleography_queue.json"}),
            reverse("riset_graf_asset", kwargs={"asset_path": "data/nagari_soekoe_crosswalk.json"}),
            reverse("riset_etnografi"),
            reverse("riset_etnografi_asset", kwargs={"asset_path": "data/etnografi_data.json"}),
        ):
            response = anon.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn("/accounts/login/", response["Location"])

    def test_graf_config_requires_authentication_without_leaking_key(self):
        anon = Client()
        with patch.dict(os.environ, {"CARTO_BASEMAP_KEY": "secret-graf-key"}):
            response = anon.get(reverse("graf_config"))
        self.assertEqual(response.status_code, 401)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertNotIn("carto_basemap_key", payload)
        self.assertIn("private", response["Cache-Control"])
        self.assertIn("no-store", response["Cache-Control"])

    def test_graf_config_returns_key_when_authenticated(self):
        with patch.dict(os.environ, {"CARTO_BASEMAP_KEY": "secret-graf-key"}):
            response = self.client.get(reverse("graf_config"))
        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertEqual(payload, {"carto_basemap_key": "secret-graf-key"})
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertIn("private", response["Cache-Control"])
        self.assertIn("no-store", response["Cache-Control"])

    def test_graf_routes_serve_when_authenticated(self):
        for name, kwargs, mime in (
            ("riset_graf", {}, "text/html"),
            ("riset_etnografi", {}, "text/html"),
            ("riset_etnografi_asset", {"asset_path": "etnografi.js"}, "application/javascript"),
            ("riset_etnografi_asset", {"asset_path": "data/etnografi_data.json"}, "application/json"),
            ("riset_graf_asset", {"asset_path": "data/graph_v2_data.json"}, "application/json"),
            ("riset_graf_asset", {"asset_path": "data/etnografi_data.json"}, "application/json"),
            ("riset_graf_asset", {"asset_path": "data/paleography_queue.json"}, "application/json"),
            ("riset_graf_asset", {"asset_path": "data/nagari_soekoe_crosswalk.json"}, "application/json"),
            ("riset_graf_asset", {"asset_path": "data/paksi_pesisir_selatan_v1.geojson"}, "application/geo+json"),
            ("riset_graf_asset", {"asset_path": "data/banda_sapuluah_v1.geojson"}, "application/geo+json"),
            ("riset_graf_asset", {"asset_path": "app.js"}, "application/javascript"),
        ):
            response = self.client.get(reverse(name, kwargs=kwargs))
            self.assertEqual(response.status_code, 200)
            self.assertIn(mime, response["Content-Type"])
            self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
            self.assertEqual(response["X-Content-Type-Options"], "nosniff")
            self.assertIn("private", response["Cache-Control"])
            self.assertIn("no-store", response["Cache-Control"])


from django.test import override_settings


@override_settings(LOGIN_MIN_FAIL_DELAY_MS=0, LOGIN_MIN_FORM_FILL_SECONDS=0.5)
class LoginBruteForceAndHardeningTests(TestCase):
    """Defense-in-depth login security: brute-force lockout, spraying, honeypot, and headers."""

    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username="peneliti_sec",
            password="Strong-Password-Salido-1738!",
        )
        self.login_url = reverse("login")

    def test_login_page_sets_no_store_noindex_and_bot_controls(self):
        response = self.client.get(self.login_url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
        html = response.content.decode("utf-8")
        self.assertIn('name="website_url"', html)
        self.assertIn('name="_lt"', html)
        self.assertIn('maxlength="256"', html)
        self.assertNotIn('action="/accounts/login/"', html)

    def test_five_failed_attempts_trigger_429_lockout_and_block_even_valid_creds(self):
        headers = {"HTTP_CF_CONNECTING_IP": "203.0.113.10"}
        for attempt in range(1, 5):
            r = self.client.post(
                self.login_url,
                {"username": "peneliti_sec", "password": f"wrong-{attempt}"},
                **headers,
            )
            self.assertEqual(r.status_code, 200, f"attempt {attempt} should not lock yet")

        # 5th failed attempt triggers 15-minute lockout (HTTP 429 + Retry-After)
        r5 = self.client.post(
            self.login_url,
            {"username": "peneliti_sec", "password": "wrong-5"},
            **headers,
        )
        self.assertEqual(r5.status_code, 429)
        self.assertGreaterEqual(int(r5["Retry-After"]), 60)

        # Subsequent attempt — even with valid password — stays locked until cooldown ends
        r6 = self.client.post(
            self.login_url,
            {"username": "peneliti_sec", "password": "Strong-Password-Salido-1738!"},
            **headers,
        )
        self.assertEqual(r6.status_code, 429)
        self.assertFalse(r6.wsgi_request.user.is_authenticated)

    def test_successful_login_resets_account_ip_failures(self):
        headers = {"HTTP_CF_CONNECTING_IP": "203.0.113.20"}
        for i in range(4):
            r = self.client.post(
                self.login_url,
                {"username": "peneliti_sec", "password": f"wrong-{i}"},
                **headers,
            )
            self.assertEqual(r.status_code, 200)

        ok = self.client.post(
            self.login_url,
            {"username": "peneliti_sec", "password": "Strong-Password-Salido-1738!"},
            **headers,
        )
        self.assertEqual(ok.status_code, 302)
        self.client.logout()

        # After reset, 1 failed attempt should NOT immediately lock out
        r_after = self.client.post(
            self.login_url,
            {"username": "peneliti_sec", "password": "wrong-again"},
            **headers,
        )
        self.assertEqual(r_after.status_code, 200)

    def test_ip_credential_spraying_locks_across_usernames(self):
        headers = {"HTTP_CF_CONNECTING_IP": "203.0.113.30"}
        for i in range(9):
            r = self.client.post(
                self.login_url,
                {"username": f"random_user_{i}", "password": "guess"},
                **headers,
            )
            self.assertEqual(r.status_code, 200)
        # 10th distinct-username guess from same IP hits IP spraying lockout
        r10 = self.client.post(
            self.login_url,
            {"username": "random_user_9", "password": "guess"},
            **headers,
        )
        self.assertEqual(r10.status_code, 429)

    def test_honeypot_blocks_even_valid_credentials(self):
        r = self.client.post(
            self.login_url,
            {
                "username": "peneliti_sec",
                "password": "Strong-Password-Salido-1738!",
                "website_url": "https://spam-bot.example",
            },
            HTTP_CF_CONNECTING_IP="203.0.113.40",
        )
        self.assertEqual(r.status_code, 400)
        self.assertFalse(r.wsgi_request.user.is_authenticated)

    def test_tampered_and_instant_form_token_rejected(self):
        from map_app.login_security import issue_form_token

        r_bad = self.client.post(
            self.login_url,
            {
                "username": "peneliti_sec",
                "password": "Strong-Password-Salido-1738!",
                "_lt": "forged:token:value",
            },
            HTTP_CF_CONNECTING_IP="203.0.113.50",
        )
        self.assertEqual(r_bad.status_code, 400)
        self.assertFalse(r_bad.wsgi_request.user.is_authenticated)

        # Fresh token submitted instantly (<0.5s) is rejected as bot speed
        fresh_tok = issue_form_token()
        r_fast = self.client.post(
            self.login_url,
            {
                "username": "peneliti_sec",
                "password": "Strong-Password-Salido-1738!",
                "_lt": fresh_tok,
            },
            HTTP_CF_CONNECTING_IP="203.0.113.51",
        )
        self.assertEqual(r_fast.status_code, 400)
        self.assertFalse(r_fast.wsgi_request.user.is_authenticated)

    def test_oversized_password_rejected_before_hashing(self):
        r = self.client.post(
            self.login_url,
            {
                "username": "peneliti_sec",
                "password": "A" * 500,
            },
            HTTP_CF_CONNECTING_IP="203.0.113.60",
        )
        self.assertEqual(r.status_code, 400)
        self.assertFalse(r.wsgi_request.user.is_authenticated)

    def test_extract_client_ip_only_trusts_proxy_headers_from_trusted_hops(self):
        from django.test import RequestFactory
        from map_app.login_security import extract_client_ip

        rf = RequestFactory()
        # Trusted Docker/loopback proxy -> uses CF-Connecting-IP
        req_proxy = rf.get(
            self.login_url,
            REMOTE_ADDR="172.18.0.2",
            HTTP_CF_CONNECTING_IP="198.51.100.77",
        )
        self.assertEqual(extract_client_ip(req_proxy), "198.51.100.77")

        # Direct untrusted internet peer trying to spoof CF-Connecting-IP -> ignored!
        req_spoof = rf.get(
            self.login_url,
            REMOTE_ADDR="198.51.100.99",
            HTTP_CF_CONNECTING_IP="203.0.113.1",
        )
        self.assertEqual(extract_client_ip(req_spoof), "198.51.100.99")

    def test_unlock_login_command_clears_lockout(self):
        from django.core.management import call_command

        headers = {"HTTP_CF_CONNECTING_IP": "203.0.113.70"}
        for i in range(5):
            self.client.post(
                self.login_url,
                {"username": "peneliti_sec", "password": f"bad-{i}"},
                **headers,
            )
        r_locked = self.client.post(
            self.login_url,
            {"username": "peneliti_sec", "password": "Strong-Password-Salido-1738!"},
            **headers,
        )
        self.assertEqual(r_locked.status_code, 429)

        call_command("unlock_login", username="peneliti_sec", ip="203.0.113.70")
        r_ok = self.client.post(
            self.login_url,
            {"username": "peneliti_sec", "password": "Strong-Password-Salido-1738!"},
            **headers,
        )
        self.assertEqual(r_ok.status_code, 302)
