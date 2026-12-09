from axisreceipt.codec import Conflict
from axisreceipt.replay import read
from support import DATA, Fixture, PLAN, ROWS, UPDATE


class TestDeliveryAndHistory(Fixture):
    def publish_followup(self):
        self.desk.ingest([UPDATE])
        self.desk.evaluate(read(DATA / "followup.json"))
        self.desk.publish({"name": "followup", "prior": "opening"})

    def test_opening_uses_only_independently_supported_head(self):
        self.demo(publish=True)
        known = self.desk.module("violet-known-m0", "opening")["ticket"]
        pending = self.desk.module("violet-pending-m0", "opening")["ticket"]
        self.assertEqual(known["route"], "assemble")
        self.assertEqual((pending["route"], pending["reason"]),
                         ("remeasure", "low_support"))
        cell = self.cell("handover", "violet", "opening")
        (gap,) = cell["followup"]
        self.assertEqual(
            (gap["head"], gap["status"], gap["pending_anchor_ids"]),
            ("pending", "low_support", ["violet-pending-waiting"]),
        )

    def test_late_reference_releases_new_assembly_order_at_followup(self):
        self.demo(publish=True)
        self.publish_followup()
        ticket = self.desk.module("violet-pending-m0", "followup")["ticket"]
        self.assertEqual(
            (ticket["route"], ticket["reason"], ticket["trim"], ticket["setting"]),
            ("assemble", "ready", 3000, 12000),
        )
        followup = self.cell("handover", "violet", "followup")
        self.assertEqual(followup["followup"], [])

    def test_rollback_cold_reads_opening_without_late_reference(self):
        self.demo(publish=True)
        opening = self.desk.export("opening")
        self.publish_followup()
        self.desk.publish({"name": "opening", "prior": "followup"})
        self.assertEqual(self.desk.export("opening"), opening)
        ticket = self.desk.module("violet-pending-m0", "opening")["ticket"]
        self.assertEqual(ticket["route"], "remeasure")
        panel = next(
            head
            for head in self.cell("panels", "violet", "opening")["heads"]
            if head["head"] == "pending"
        )
        self.assertEqual(
            panel["unverified_anchors"],
            {"violet-pending-waiting": "not_measured"},
        )

    def test_reasons_remain_distinct_and_queryable(self):
        self.demo(publish=True)
        expected = {
            "quiet-a-m0": "no_reference",
            "violet-pending-m0": "low_support",
            "cross-a-m0": "outside_trim_window",
        }
        for item, reason in expected.items():
            ticket = self.desk.module(item, "opening")["ticket"]
            self.assertEqual((ticket["route"], ticket["reason"]),
                             ("remeasure", reason))

    def test_seam_orders_carry_usable_setting_and_basis(self):
        self.demo(publish=True)
        head = next(
            head
            for head in self.cell("alignment", "seam", "opening")["heads"]
        )
        self.assertEqual(head["trim_basis"], "floor_midpoint")
        self.assertIsNotNone(head["allowed_interval"])
        for item in ("seam-a-m0", "seam-a-m1"):
            ticket = self.desk.module(item, "opening")["ticket"]
            self.assertEqual(ticket["setting"],
                             (ticket["input_angle"] + ticket["trim"]) % 360000)

    def test_frozen_opening_cannot_absorb_late_evidence(self):
        first = self.demo(publish=True)
        self.desk.ingest([UPDATE])
        # Same name, same cutoff 80: late evidence is outside the window and
        # the frozen opening is reproduced byte for byte.
        self.assertEqual(
            self.desk.evaluate({**PLAN, "name": "opening"}), first
        )
        # Same name with a different cutoff would change the frozen sheet.
        with self.assertRaises(Conflict):
            self.desk.evaluate({**PLAN, "name": "opening", "cutoff": 90})
        self.assertEqual(self.desk.export("opening")["manifest"]["sha256"],
                         first["sha256"])


class TestIncompatiblePanel(Fixture):
    def _head(self, cell):
        base = {"shift": "day", "revision": 1, "model": "angle-r1"}
        events = [
            {"kind": "head", "shift": "day", "revision": 1, "received": 1,
             "cell": cell, "head": "a", "state": "enabled",
             "desk": "metrology"},
        ]
        # Three anchors whose verified readings point at mutually exclusive
        # directions (arcs too far apart to share any whole-turn overlap).
        for index, angle in enumerate((0, 40000, 90000)):
            item = f"{cell}-a{index}"
            events.append(
                {"kind": "module", **base, "received": 2, "cell": cell,
                 "head": "a", "item": item, "angle": 0, "role": "anchor",
                 "state": "active"}
            )
            events.append(
                {"kind": "reading", **base, "received": 3, "item": item,
                 "angle": angle, "prediction_revision": 1, "head_revision": 1,
                 "tolerance": 100, "metrologist": "bench-1",
                 "state": "verified"}
            )
        events.append(
            {"kind": "module", **base, "received": 2, "cell": cell, "head": "a",
             "item": f"{cell}-live", "angle": 12000, "role": "live",
             "state": "active"}
        )
        self.desk.ingest(events)
        self.freeze()

    def test_mutually_exclusive_references_block_assembly(self):
        self._head("seam")
        head = next(
            head for head in self.cell("alignment", "seam")["heads"]
            if head["head"] == "a"
        )
        self.assertEqual(head["status"], "incompatible_references")
        self.assertEqual(head["incompatible_references"],
                         ["seam-a1", "seam-a2"])
        ticket = self.desk.module("seam-live", "opening")["ticket"]
        self.assertEqual((ticket["route"], ticket["reason"]),
                         ("remeasure", "incompatible_references"))
