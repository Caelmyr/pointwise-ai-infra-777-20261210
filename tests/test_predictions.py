from support import Fixture


class TestPredictions(Fixture):
    def setUp(self):
        super().setUp()
        self.item = self.record("module", item="seam-a-m0")
        self.desk.ingest([self.record("head", cell="seam"), self.item])

    def module(self, name="opening"):
        return self.desk.module(self.item["item"], name)["module"]

    def test_multiple_full_turns_preserve_display_angle(self):
        later = {**self.item, "revision": 2, "angle": self.item["angle"] - 720000}
        self.desk.ingest([later])
        self.freeze()
        self.assertEqual(self.module()["display_angle"], self.item["angle"])
        self.assertLess(self.module()["angle"], 0)

    def test_old_revision_arriving_last_keeps_current_prediction(self):
        self.desk.ingest(
            [
                {**self.item, "revision": 3, "received": 30, "angle": 500},
                {**self.item, "revision": 2, "received": 50, "angle": 1200},
            ]
        )
        self.freeze()
        self.assertEqual(self.module()["angle"], 500)
        self.assertEqual([x["revision"] for x in self.module()["revisions"]], [1, 2, 3])

    def test_other_model_does_not_replace_prediction(self):
        self.desk.ingest(
            [{**self.item, "revision": 2, "model": "angle-r2", "angle": 500}]
        )
        self.freeze()
        self.assertEqual(self.module()["model"], "angle-r1")
        self.assertEqual(self.module()["revision"], 1)

    def test_moved_item_only_occupies_current_head(self):
        self.desk.ingest(
            [
                self.record("head", cell="cross"),
                {**self.item, "revision": 2, "cell": "cross"},
            ]
        )
        self.freeze()
        (move,) = self.page("predictions")["moves"]
        self.assertEqual(move["original"], ["seam", "a"])
        self.assertEqual(move["current"], ["cross", "a"])
        self.assertEqual(self.cell("predictions", "seam")["eligible"], 0)
        self.assertEqual(self.cell("predictions", "cross")["eligible"], 1)

    def test_retired_item_is_traceable_but_has_no_work(self):
        self.desk.ingest([{**self.item, "revision": 2, "state": "retired"}])
        self.freeze()
        self.assertEqual(self.module()["disposition"], "retired")
        self.assertEqual(len(self.module()["revisions"]), 2)
        self.assertIsNone(self.desk.module(self.item["item"], "opening")["ticket"])

    def test_future_prediction_only_visible_in_later_report(self):
        self.desk.ingest([{**self.item, "revision": 2, "received": 81, "angle": 1000}])
        self.freeze()
        self.freeze("later", cutoff=81)
        self.assertEqual(self.module()["angle"], 359500)
        self.assertEqual(self.module("later")["angle"], 1000)
