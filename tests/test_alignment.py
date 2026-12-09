from fractions import Fraction
from itertools import permutations

from axisreceipt.alignment.estimates import diagnostics, stats
from axisreceipt.panels.contracts import Pair
from support import Fixture


class TestAlignment(Fixture):
    def test_opening_diagnostics_capture_both_visible_errors(self):
        self.demo()
        seam = self.cell("alignment", "seam")
        cross = self.cell("alignment", "cross")
        self.assertEqual((seam["mode"], cross["mode"]), ("trim_limit", "ready"))
        self.assertEqual(cross["applied_trim"], 0)
        self.assertEqual(len(cross["plan_comparison"]["outside_display_tolerance"]), 4)

    def test_empty_anchor_set_does_not_invent_zero(self):
        self.demo()
        quiet = self.cell("alignment", "quiet")
        self.assertIsNone(quiet["applied_trim"])
        self.assertIsNone(quiet["old_offset"]["signed_mean"])
        self.assertEqual(quiet["mode"], "no_reference")

    def test_signed_mean_keeps_exact_denominator(self):
        pairs = [Pair("a", 0, 8, 1, 1, 1), Pair("b", 0, 9, 1, 1, 1)]
        result = stats(pairs)
        self.assertEqual(result.average, Fraction(17, 2))
        self.assertEqual(result.adjustment(), 8)

    def test_limit_uses_exact_value_before_rounding(self):
        pairs = [Pair("a", 0, 15001, 1, 1, 1), Pair("b", 0, 15000, 1, 1, 1)]
        result = stats(pairs)
        self.assertEqual(result.adjustment(), 15000)
        self.assertEqual(result.assess(2, 15000), "trim_limit")
        self.assertEqual(stats(pairs[1:]).assess(1, 15000), "ready")

    def test_reference_order_keeps_same_metric(self):
        samples = [
            Pair("a", 200, 290, 2, 1, 1),
            Pair("b", 100, 280, 4, 1, 1),
            Pair("c", 220, 330, 0, 1, 1),
        ]
        expected = stats(samples)
        for order in permutations(samples):
            self.assertEqual(stats(order), expected)

    def test_display_seam_and_half_turn_have_separate_evidence(self):
        samples = [Pair("a", 359999, 0, 2, 1, 1), Pair("b", 0, 180000, 4, 1, 1)]
        trace = diagnostics(samples)
        self.assertEqual(trace["exceed_half_turn"], ["a"])
        self.assertEqual(trace["exact_half_turn"], ["b"])
