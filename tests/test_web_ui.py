from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


class WhiteBlockWebUITests(unittest.TestCase):
    def test_frontend_files_exist(self):
        for filename in (
            "index.html",
            "styles.css",
            "search.css",
            "map-context.css",
            "runtime-config.js",
            "app.js",
            "live-data.js",
            "api-adapter.js",
            "map-fix.js",
        ):
            self.assertTrue((WEB / filename).exists(), f"Missing web/{filename}")

    def test_core_views_are_present(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        for view in ("find", "discover", "network", "evidence"):
            self.assertIn(f'data-view-panel="{view}"', html)
        self.assertIn('class="mobile-nav"', html)
        self.assertIn('id="map"', html)
        self.assertIn('id="parking-list"', html)

    def test_shared_project_palette_is_preserved(self):
        css = (WEB / "styles.css").read_text(encoding="utf-8").upper()
        for color in ("#07110D", "#0B1712", "#0E1D17", "#1E3229", "#EDF7F1", "#8FA39A", "#78E6AA", "#52D98D", "#C8F56B"):
            self.assertIn(color, css)

    def test_find_view_does_not_ship_demo_parking_values(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        js = (WEB / "app.js").read_text(encoding="utf-8")
        self.assertIn("let parkingData = [];", js)
        self.assertNotIn("City Centre West", js)
        self.assertNotIn("River Quarter", js)
        self.assertNotIn("South Mall", js)
        self.assertNotIn("North Gate", js)
        self.assertIn("No demo availability values are used", html)
        self.assertIn('<script src="./live-data.js"></script>', html)
        self.assertNotIn(">214<", html)
        self.assertNotIn(">92%<", html)

    def test_live_snapshot_contract(self):
        js = (WEB / "live-data.js").read_text(encoding="utf-8")
        self.assertIn("./data/parking_snapshot.json", js)
        self.assertIn("NEARBY_RADIUS_KM", js)
        self.assertIn("confidenceBasis", js)
        self.assertIn("source + freshness + completeness", js)
        self.assertIn("No demo availability values are being substituted", js)
        self.assertIn("whiteblock:data-ready", js)

    def test_api_first_contract(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        config = (WEB / "runtime-config.js").read_text(encoding="utf-8")
        adapter = (WEB / "api-adapter.js").read_text(encoding="utf-8")
        self.assertIn('<script src="./runtime-config.js"></script>', html)
        self.assertIn('<script src="./api-adapter.js"></script>', html)
        self.assertIn("apiBaseUrl", config)
        self.assertIn("/v1/parking/nearby", adapter)
        self.assertIn("snapshot-fallback", adapter)
        self.assertIn("include_restricted", adapter)
        self.assertIn("whiteblock:data-ready", adapter)

    def test_ireland_address_autocomplete_contract(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        js = (WEB / "app.js").read_text(encoding="utf-8")
        map_js = (WEB / "map-fix.js").read_text(encoding="utf-8")
        self.assertIn('id="destination-suggestions"', html)
        self.assertIn('aria-autocomplete="list"', html)
        self.assertIn('id="ireland-overview-button"', html)
        self.assertIn("Ireland Coverage View", map_js)
        self.assertIn("https://photon.komoot.io/api/", js)
        self.assertIn('code === "IE"', js)
        self.assertIn("IRELAND_BOUNDS", js)
        self.assertIn("isInCorkPilot", js)

    def test_map_context_layers_and_street_view_contract(self):
        js = (WEB / "map-fix.js").read_text(encoding="utf-8")
        css = (WEB / "map-context.css").read_text(encoding="utf-8")
        self.assertIn("map-context.css", js)
        self.assertIn("tiles.openfreemap.org/styles/dark", js)
        self.assertIn("maplibre-gl@5", js)
        self.assertIn("maplibreGL", js)
        self.assertIn("tile.openstreetmap.org", js)  # emergency fallback only
        self.assertIn("tile.opentopomap.org", js)
        self.assertIn("World_Imagery", js)
        self.assertIn('label: "Hybrid"', js)
        self.assertIn("World_Hybrid_Overlay", js)
        self.assertIn('label: "Street"', js)
        self.assertIn('kind: "vector"', js)
        self.assertIn('label: "Terrain"', js)
        self.assertIn('label: "Satellite"', js)
        self.assertIn("Street View", js)
        self.assertIn("map_action=pano", js)
        self.assertIn("ResizeObserver", js)
        self.assertIn("invalidateSize", js)
        self.assertIn("focusSelectedParking", js)
        self.assertIn("renderCoverageTint", js)
        self.assertNotIn("loadGuidanceIntelligenceLayer();\n  void activateStreetVector();", js)
        self.assertIn('mapEl.dataset.basemapOwner = "map-engine-v3"', js)
        self.assertIn("whiteblock:data-ready", js)
        self.assertNotIn("activeTileLayer.redraw", js)
        self.assertIn("wb-map-layer-button", css)
        self.assertIn("wb-map-more-button", js)
        self.assertIn("wb-map-layer-menu", js)
        self.assertIn("wb-map-layer-menu", css)
        self.assertIn("wb-map-hybrid", css)
        self.assertIn("wb-map-satellite", css)
        self.assertIn("wb-map-terrain", css)


    def test_mobile_map_has_useful_vertical_space(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        css = (WEB / "styles.css").read_text(encoding="utf-8")
        self.assertIn('href="./styles.css?v=20261021-1"', html)
        self.assertIn("#map { height:460px; }", css)
        self.assertIn("#map { height:480px; }", css)

    def test_parking_universe_phase_15_is_exposed_in_discover(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        js = (WEB / "parking-universe.js").read_text(encoding="utf-8")
        css = (WEB / "parking-universe.css").read_text(encoding="utf-8")
        self.assertIn('id="parking-universe-coverage"', html)
        self.assertIn('parking-universe.css?v=20261221-1', html)
        self.assertIn('parking-universe.js?v=20261221-1', html)
        self.assertIn("./data/parking_universe_coverage.json", js)
        self.assertIn("programme_readiness_score", js)
        self.assertIn("universe_evidence_records", js)
        self.assertIn("ready_to_integrate_sources", js)
        self.assertIn("not yet canonical/recommendable", js)
        self.assertIn(".universe-evidence-stat", css)
        self.assertIn("evidence_review", js)
        self.assertIn("review_queue", js)
        self.assertIn("not literal real-world completeness", js)
        self.assertIn(".universe-region-grid", css)

    def test_mobile_alignment_contracts(self):
        discover_css = (WEB / "discover.css").read_text(encoding="utf-8")
        settlement = (WEB / "dublin-settlement-integration.js").read_text(encoding="utf-8")
        restriction = (WEB / "dublin-restriction-integration.js").read_text(encoding="utf-8")
        self.assertIn("overflow-wrap: anywhere", discover_css)
        self.assertIn(".dublin-evidence-row--settlement", discover_css)
        self.assertIn(".dublin-evidence-row--restriction", discover_css)
        self.assertIn('class="dublin-evidence-row dublin-evidence-row--settlement"', settlement)
        self.assertIn('class="dublin-evidence-row dublin-evidence-row--restriction"', restriction)


if __name__ == "__main__":
    unittest.main()
