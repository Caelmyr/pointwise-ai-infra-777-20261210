from axisreceipt.codec import Conflict, Invalid
from support import Fixture


class TestPlans(Fixture):
    def test_duplicate_cell_configuration_rejected(self):
        with self.assertRaises(Invalid):
            self.freeze(cells=["seam", "seam"])

    def test_limits_reject_invalid_machine_values(self):
        for key, bad in (
            ("max_trim", 75001),
            ("max_width", -1),
            ("minimum_references", False),
        ):
            with self.subTest(key=key), self.assertRaises(Invalid):
                self.freeze(**{key: bad})

    def test_unrequested_cell_is_absent_from_orders(self):
        self.desk.ingest(
            [self.record("head", cell="seam"), self.record("head", cell="cross")]
        )
        self.freeze(cells=["cross"])
        self.assertEqual([r["cell"] for r in self.page("handover")["cells"]], ["cross"])
        self.assertEqual(self.page("plan")["limits"]["max_trim_mdeg"], 15000)

    def test_cutoff_changes_only_named_plan_head_state(self):
        open_head = self.record("head", cell="seam")
        self.desk.ingest(
            [open_head, {**open_head, "received": 81, "revision": 2, "state": "paused"}]
        )
        self.freeze()
        self.freeze("next", cutoff=81)
        self.assertEqual(self.cell("plan", "seam")["head_states"], {"enabled": 1})
        self.assertEqual(
            self.cell("plan", "seam", "next")["head_states"], {"paused": 1}
        )
        (transition,) = self.page("plan", "next")["head_transitions"]
        self.assertEqual(
            (transition["previous"], transition["current"]), ("enabled", "paused")
        )

    def test_same_name_cannot_replace_frozen_machine_geometry(self):
        old = self.freeze()
        with self.assertRaises(Conflict):
            self.freeze(max_width=500)
        later = self.freeze("tight", max_width=500)
        self.assertNotEqual(old["plan_sha256"], later["plan_sha256"])

    def test_cells_reordered_on_input_keep_same_plan(self):
        same = self.freeze(cells=["seam", "cross"])
        self.assertEqual(self.freeze(cells=["cross", "seam"]), same)
