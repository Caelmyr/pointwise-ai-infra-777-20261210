from support import Fixture, UPDATE


class TestPanels(Fixture):
    def setUp(self):
        super().setUp()
        self.demo()

    def head(self, cell, key, name="opening"):
        return next(
            panel
            for panel in self.cell("panels", cell, name)["heads"]
            if panel["head"] == key
        )

    def test_no_reference_and_supported_zero_are_distinct(self):
        self.assertEqual(self.head("quiet", "a")["support"], "no_reference")
        level = self.head("level", "a")
        self.assertEqual(level["support"], "supported")
        self.assertEqual([row["display_offset"] for row in level["samples"]], [0, 0, 0])

    def test_head_cannot_borrow_evidence_from_same_cell(self):
        violet = self.cell("panels", "violet")
        self.assertEqual(violet["reference_count"], 5)
        self.assertEqual(violet["support_counts"], {"supported": 1, "low_support": 1})

    def test_live_and_anchors_are_counted_separately(self):
        head = self.head("seam", "a")
        self.assertEqual((head["references"], head["pending_live_items"]), (3, 2))
        self.assertEqual(head["coverage"]["reference_targets"], 3)

    def test_missing_target_remains_traceable_at_cutoff(self):
        pending = self.head("violet", "pending")
        self.assertEqual(
            pending["unverified_anchors"], {"violet-pending-waiting": "not_measured"}
        )
        self.assertEqual(pending["coverage"]["remaining_to_minimum"], 1)

    def test_cutoff_update_supplies_third_bound_reference(self):
        self.desk.ingest([UPDATE])
        self.freeze("next", cutoff=90)
        late = self.head("violet", "pending", "next")
        self.assertEqual(late["support"], "supported")
        witness = next(
            row for row in late["samples"] if row["item"] == "violet-pending-waiting"
        )
        self.assertEqual(
            (witness["prediction_revision"], witness["reference_revision"]), (1, 1)
        )

    def test_invalidated_head_keeps_no_dispatchable_panel(self):
        head = self.record("head", cell="seam")
        self.desk.ingest([{**head, "revision": 2, "received": 81, "state": "paused"}])
        self.freeze("later", cutoff=81)
        self.assertEqual(self.cell("panels", "seam", "later")["heads"], [])
