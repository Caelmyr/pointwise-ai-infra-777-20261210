from itertools import permutations

from axisreceipt.alignment.contracts import Interval
from axisreceipt.alignment.estimates import (
    align_head,
    circular_distance,
    choose_trim,
    clip,
    feasible_arc,
    diagnostics,
    machine_window,
    wrap_signed,
)
from axisreceipt.panels.contracts import Pair, Panel
from support import Fixture

WINDOW = machine_window(15000)
PLAN_TRIM = 15000
PLAN_WIDTH = 2400


def panel(head, pairs, live=()):
    return Panel("cell", head, tuple(pairs), tuple(live), {})


class TestSharedDisplayZero(Fixture):
    def test_whole_turn_shifts_share_a_signed_direction(self):
        for value in (2000, 2000 + 360000, 2000 - 720000):
            self.assertEqual(wrap_signed(value), 2000)
        self.assertEqual(wrap_signed(-358000), 2000)
        self.assertEqual(wrap_signed(179000), 179000)
        self.assertEqual(wrap_signed(-179000), -179000)
        self.assertEqual(wrap_signed(180000), 180000)
        self.assertEqual(wrap_signed(-180000), 180000)

    def test_circular_distance_never_takes_the_long_way_round(self):
        self.assertEqual(circular_distance(359000, -1000), 0)
        self.assertEqual(circular_distance(-179000, 179000), 2000)

    def test_opening_seam_offsets_fold_to_one_direction(self):
        self.demo()
        seam = self.cell("alignment", "seam")
        (head,) = seam["heads"]
        self.assertEqual(
            [row["signed_offset"] for row in head["signed_offsets"]],
            [2000, 2000, 2000],
        )

    def test_legacy_raw_offsets_remain_on_frozen_sheet(self):
        self.demo()
        seam = self.cell("alignment", "seam")
        legacy = seam["heads"][0]["legacy_display_offset"]
        self.assertEqual(legacy["display_low"], -358000)
        self.assertEqual(legacy["display_high"], 2000)
        self.assertEqual(legacy["signed_mean"], {"numerator": -238000, "denominator": 1})


class TestHeadAlignment(Fixture):
    def head_result(self, key, cell=None):
        section = self.cell("alignment", cell or key)
        return next(row for row in section["heads"] if row["head"] == "a")

    def test_seam_assembles_with_real_trim_in_new_coordinates(self):
        self.demo()
        head = self.head_result("seam")
        self.assertEqual(head["status"], "ready")
        self.assertEqual(head["applied_trim"], 2000)
        self.assertEqual(head["allowed_interval"], {"low": 1000, "high": 3000, "width": 2000})
        self.assertEqual(head["proof"]["outside_display_tolerance"], [])
        for item in ("seam-a-m0", "seam-a-m1"):
            ticket = self.desk.module(item, "opening")["ticket"]
            self.assertEqual(ticket["route"], "assemble")
            self.assertEqual(ticket["trim"], 2000)
            self.assertEqual(
                ticket["setting"], (ticket["input_angle"] + 2000) % 360000
            )

    def test_half_turn_opposite_signs_are_not_averaged_into_zero(self):
        self.demo()
        head = self.head_result("cross")
        self.assertEqual(head["status"], "outside_trim_window")
        self.assertIsNone(head["applied_trim"])
        self.assertEqual(head["allowed_interval"], None)
        self.assertEqual(head["feasible_interval"]["low"], 179800)
        self.assertEqual(head["feasible_interval"]["high"], 180200)
        for item in ("cross-a-m0", "cross-a-m1"):
            ticket = self.desk.module(item, "opening")["ticket"]
            self.assertEqual(ticket["route"], "remeasure")
            self.assertEqual(ticket["reason"], "outside_trim_window")
            self.assertEqual(ticket["head"], "a")

    def test_real_zero_compensation_still_assembles(self):
        self.demo()
        head = self.head_result("level")
        self.assertEqual(head["status"], "ready")
        self.assertEqual(head["applied_trim"], 0)
        ticket = self.desk.module("level-a-m0", "opening")["ticket"]
        self.assertEqual((ticket["route"], ticket["setting"]), ("assemble", 3300))

    def test_missing_and_short_reference_sets_keep_reasons_apart(self):
        self.demo()
        self.assertEqual(self.head_result("quiet")["status"], "no_reference")
        self.assertEqual(self.desk.module("quiet-a-m0", "opening")["ticket"]["reason"], "no_reference")
        violet = self.cell("alignment", "violet")
        pending = next(row for row in violet["heads"] if row["head"] == "pending")
        self.assertEqual(pending["status"], "low_support")
        self.assertEqual(
            self.desk.module("violet-pending-m0", "opening")["ticket"]["reason"], "low_support"
        )


class TestIntervalGeometry:
    def test_arc_intersection_unrolls_whole_turns(self):
        pairs = [
            Pair("a0", 359000, 1000, 1000, 1, 1),
            Pair("a1", 358500, 500, 1000, 1, 1),
            Pair("a2", 40000, 42000, 1000, 1, 1),
        ]
        arc, incompatible = feasible_arc(pairs)
        self.assertEqual(incompatible, ())
        self.assertEqual((arc.low, arc.high), (1000, 3000))

    def test_half_turn_arcs_intersect_on_the_circle_but_leave_the_window(self):
        pairs = [
            Pair("a0", 1000, 180000, 1200, 1, 1),
            Pair("a1", 180000, 1000, 1200, 1, 1),
            Pair("a2", 5000, 184000, 1200, 1, 1),
            Pair("a3", 186000, 7000, 1200, 1, 1),
        ]
        arc, incompatible = feasible_arc(pairs)
        self.assertEqual(incompatible, ())
        self.assertIsNone(clip(arc, WINDOW))
        self.assertEqual((arc.low, arc.high), (179800, 180200))

    def test_disjoint_tolerance_arcs_are_incompatible(self):
        pairs = [
            Pair("a", 0, 0, 100, 1, 1),
            Pair("b", 0, 40000, 100, 1, 1),
            Pair("c", 0, 90000, 100, 1, 1),
        ]
        arc, incompatible = feasible_arc(pairs)
        self.assertIsNone(arc)
        self.assertEqual(incompatible, ("b", "c"))
        result = align_head(panel("h", pairs), 3, PLAN_TRIM, PLAN_WIDTH)
        self.assertEqual(result.status, "incompatible_references")

    def test_interval_wider_than_threshold_is_held(self):
        pairs = [Pair("a", 0, 0, 2000, 1, 1), Pair("b", 0, 100, 2000, 1, 1)]
        result = align_head(panel("h", pairs), 2, PLAN_TRIM, 100)
        self.assertEqual(result.status, "wide_interval")
        self.assertIsNone(result.trim)
        self.assertEqual(result.allowed.width, 4000)
        self.assertIsNone(choose_trim(result.allowed, 100))
        self.assertEqual(choose_trim(result.allowed, 4000), -950)

    def test_equal_bounds_and_exact_threshold_width_are_usable(self):
        point = Interval(1000, 1000)
        self.assertEqual(choose_trim(point, 0), 1000)
        pairs = [Pair("a", 0, 1000, 1200, 1, 1), Pair("b", 0, 1000, 1200, 1, 1)]
        result = align_head(panel("h", pairs), 2, PLAN_TRIM, 0)
        self.assertEqual(result.status, "ready")
        self.assertEqual(result.trim, 1000)

    def test_window_edges_are_inclusive(self):
        pairs = [Pair("a", 0, 15000, 0, 1, 1), Pair("b", 0, 15000, 0, 1, 1)]
        result = align_head(panel("h", pairs), 2, PLAN_TRIM, PLAN_WIDTH)
        self.assertEqual(result.status, "ready")
        self.assertEqual(result.trim, 15000)
        self.assertEqual(result.allowed.high, 15000)

    def test_rearangement_and_full_turn_equivalents_keep_same_result(self):
        base = [
            Pair("a", 359000, 1000, 1000, 1, 1),
            Pair("b", 1000, 3000, 800, 1, 1),
            Pair("c", 180000, 183000, 1200, 1, 1),
        ]
        expected = feasible_arc(base)[0]
        for order in permutations(base):
            arc, incompatible = feasible_arc(order)
            self.assertEqual(incompatible, ())
            self.assertEqual((arc.low, arc.high), (expected.low, expected.high))
        shifted = [
            Pair(p.item, p.predicted + 720000, p.observed + 720000, p.tolerance, 1, 1)
            for p in base
        ]
        arc, _ = feasible_arc(shifted)
        self.assertEqual((arc.low, arc.high), (expected.low, expected.high))

    def test_half_turn_signs_remain_separate_diagnostics(self):
        samples = [Pair("a", 359999, 0, 2, 1, 1), Pair("b", 0, 180000, 4, 1, 1)]
        trace = diagnostics(samples)
        self.assertEqual(trace["exceed_half_turn"], ["a"])
        self.assertEqual(trace["exact_half_turn"], ["b"])
