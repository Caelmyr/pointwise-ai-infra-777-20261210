from axisreceipt.codec import Invalid, Missing
from axisreceipt.transport import route
from support import Fixture, UPDATE


class TestHandover(Fixture):
    def setUp(self):
        super().setUp()
        self.demo(publish=True)

    def test_real_ticket_carries_actual_machine_setting(self):
        ticket = self.desk.module("cross-a-m0")["ticket"]
        self.assertEqual(
            (ticket["route"], ticket["setting"], ticket["trim"]), ("assemble", 45000, 0)
        )
        seam = self.desk.module("seam-a-m0")["ticket"]
        self.assertEqual(seam["route"], "remeasure")
        self.assertIsNone(seam["setting"])

    def test_anchor_does_not_receive_live_ticket(self):
        self.assertIsNone(self.desk.module("level-a-a0")["ticket"])

    def test_followup_retains_missing_head_and_anchor(self):
        report = self.cell("handover", "violet")
        (row,) = report["followup"]
        self.assertEqual((row["head"], row["status"]), ("pending", "low_support"))
        self.assertEqual(row["pending_anchor_ids"], ["violet-pending-waiting"])

    def test_queue_pages_and_export_share_digest(self):
        a = route(self.desk, "GET", "/queue?cell=seam&limit=1")
        b = route(self.desk, "GET", f'/queue?cell=seam&after={a["after"]}&limit=1')
        output = route(self.desk, "GET", "/export")
        self.assertEqual(
            a["tickets"] + b["tickets"], self.cell("handover", "seam")["tickets"]
        )
        self.assertEqual(a["sha256"], output["manifest"]["sha256"])
        self.assertIsNone(b["after"])

    def test_established_history_unchanged_after_new_receipt(self):
        first = self.desk.export()
        self.desk.ingest([UPDATE])
        self.freeze("followup", cutoff=90)
        self.desk.publish({"name": "followup", "prior": "opening"})
        self.assertEqual(self.desk.export("opening"), first)
        self.assertEqual(
            self.desk.compare("opening", "followup")["changed"][0]["cell"], "violet"
        )
        self.assertTrue(self.desk.verify()["verified"])

    def test_unknown_module_or_duplicate_filter_rejected(self):
        with self.assertRaises(Missing):
            route(self.desk, "GET", "/module?item=absent")
        with self.assertRaises(Invalid):
            route(self.desk, "GET", "/queue?limit=1&limit=2")
