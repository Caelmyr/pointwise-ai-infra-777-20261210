from support import Fixture, UPDATE


class TestReferences(Fixture):
    def setUp(self):
        super().setUp()
        self.item = "seam-a-a0"
        self.base = self.record("reading", item=self.item)
        self.desk.ingest(
            [self.record("head", cell="seam"), self.record("module", item=self.item)]
        )

    def scope(self, name="opening"):
        return self.desk.module(self.item, name)["reference"]

    def test_wrong_head_revision_is_not_accepted(self):
        self.desk.ingest([{**self.base, "head_revision": 2}])
        self.freeze()
        self.assertEqual(self.scope()["disposition"], "head_revision_changed")

    def test_wrong_prediction_revision_is_not_accepted(self):
        self.desk.ingest([{**self.base, "prediction_revision": 2}])
        self.freeze()
        self.assertEqual(self.scope()["disposition"], "prediction_revision_changed")

    def test_pending_or_preliminary_reference_is_excluded(self):
        self.desk.ingest([{**self.base, "state": "pending"}])
        self.freeze()
        self.desk.ingest([{**self.base, "revision": 2, "received": 9}])
        self.freeze("next")
        self.assertEqual(self.scope()["disposition"], "pending")
        self.assertEqual(self.scope("next")["disposition"], "predates_prediction")
        self.assertEqual(self.page("references", "next")["accepted"], 0)

    def test_other_model_does_not_replace_reference(self):
        self.desk.ingest(
            [
                self.base,
                {**self.base, "revision": 2, "model": "angle-r2", "state": "withdrawn"},
            ]
        )
        self.freeze()
        self.assertTrue(self.scope()["reading"]["revision"] == 1)
        self.assertEqual(self.scope()["disposition"], "verified")

    def test_future_reference_cannot_change_old_snapshot(self):
        self.desk.ingest([self.base])
        first = self.freeze()
        self.desk.ingest([{**self.base, "revision": 2, "received": 90, "angle": 500}])
        self.freeze("next", cutoff=90)
        self.assertEqual(self.freeze(), first)
        self.assertEqual(self.scope()["reading"]["angle"], 1000)
        self.assertEqual(self.scope("next")["reading"]["angle"], 500)
        (correction,) = self.page("references", "next")["changes"]
        self.assertTrue(correction["changed_angle"])

    def test_unknown_module_reading_keeps_trace(self):
        self.desk.ingest([{**self.base, "item": "missing"}])
        self.freeze()
        self.assertEqual(self.page("references")["orphans"], ["missing"])
