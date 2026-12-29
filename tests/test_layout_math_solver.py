"""Uji kontrak eksperimen pemodelan matematis layout Ranji (PCHIP, VPSC, igraph Sugiyama, 3D Stress+KDTree)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/adat_viz"))
import layout_math_solver as M  # noqa: E402


class LayoutMathSolverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rep = M.run_all()

    def test_time_warp_strictly_monotone_and_expands_dense_decade(self):
        rows = {r["alpha"]: r for r in self.rep["exp1_time_warping"]}
        for r in rows.values():
            self.assertTrue(r["strictly_monotone"])
            self.assertGreater(r["min_dy_per_year"], 0.0)
        self.assertGreater(rows[0.65]["share_1705_1717_pct"], rows[0.0]["share_1705_1717_pct"] * 2.0)

    def test_2d_vpsc_and_igraph_zero_overlaps_and_fewer_crossings(self):
        for suite in ("padang_non_isolates", "kin_forest_94", "salido_all", "full_non_isolates_301"):
            s = self.rep["exp2_2d_layouts"][suite]
            self.assertEqual(s["scipy_barycenter_vpsc"]["card_overlaps"], 0, suite)
            self.assertEqual(s["igraph_component_sugiyama"]["card_overlaps"], 0, suite)
        self.assertEqual(self.rep["exp2_2d_layouts"]["padang_non_isolates"]["igraph_component_sugiyama"]["edge_crossings"], 0)
        self.assertEqual(self.rep["exp2_2d_layouts"]["kin_forest_94"]["igraph_component_sugiyama"]["edge_crossings"], 0)
        self.assertLessEqual(self.rep["exp2_2d_layouts"]["salido_all"]["igraph_component_sugiyama"]["edge_crossings"], 1)
        self.assertLess(self.rep["exp2_2d_layouts"]["full_non_isolates_301"]["igraph_component_sugiyama"]["edge_crossings"], 60)

    def test_3d_stress_kdtree_achieves_zero_collisions(self):
        e3 = self.rep["exp3_3d_layout"]
        self.assertGreater(e3["v1_linear_spiral"]["collisions_3d"], 100)
        self.assertEqual(e3["v2_warped_stress_kdtree"]["collisions_3d"], 0)
        self.assertGreaterEqual(e3["v2_warped_stress_kdtree"]["min_pair_dist_3d"], 2.39)

    def test_decomposition_reduces_initial_visual_load(self):
        d = self.rep["exp4_decomposition"]
        self.assertGreater(d["visual_load_reduction_pct"], 25.0)
        self.assertLess(d["stratum_c_super_nodes"], d["stratum_c_isolates_raw"])


if __name__ == "__main__":
    unittest.main()
