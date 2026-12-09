from fractions import Fraction

from axisreceipt.alignment.contracts import HeadAlignment, Interval
from axisreceipt.predictions.contracts import TURN

HALF = TURN // 2


def wrap_signed(value):
    """Map an angular difference to the shared signed display zero.

    Adding or removing any whole turn must keep the physical direction, so
    every offset is folded into ``(-180000, 180000]``. An exact half turn is
    kept positive; callers never average the two opposite half-turn signs.
    """
    folded = value % TURN
    if folded > HALF:
        folded -= TURN
    return folded


def circular_distance(value, trim):
    return abs(wrap_signed(value - trim))


def machine_window(max_trim):
    return Interval(-max_trim, max_trim)


def _arc(pair):
    offset = wrap_signed(pair.offset)
    return Interval(offset - pair.tolerance, offset + pair.tolerance)


def feasible_arc(pairs):
    """Intersect circular tolerance arcs on the unwrapped integer line.

    Each verified reference permits every trim whose signed circular distance
    to its observed offset is within its tolerance. The arcs are whole-turn
    periodic, so every reference after the first is shifted by the unique
    whole turn that overlaps the running interval. Sorting the inputs makes
    the result independent of ingestion order and reference rearrangement.
    """
    ordered = tuple(sorted(pairs, key=lambda pair: pair.item))
    first = _arc(ordered[0])
    low, high = first.low, first.high
    incompatible = []
    for pair in ordered[1:]:
        arc = _arc(pair)
        matched = None
        for shift in (-TURN, 0, TURN):
            shifted = Interval(arc.low + shift, arc.high + shift)
            if shifted.low <= high and low <= shifted.high:
                matched = shifted
                break
        if matched is None:
            incompatible.append(pair.item)
            continue
        low = max(low, matched.low)
        high = min(high, matched.high)
    if incompatible:
        return None, tuple(incompatible)
    return Interval(low, high), ()


def clip(interval, window):
    low = max(interval.low, window.low)
    high = min(interval.high, window.high)
    if low > high:
        return None
    return Interval(low, high)


def choose_trim(interval, max_width):
    """A usable interval is no wider than the charter threshold (inclusive)."""
    if interval is None or interval.width > max_width:
        return None
    return (interval.low + interval.high) // 2


def tolerance_proof(pairs, trim):
    if trim is None:
        return (), None
    outside = []
    excess = None
    for pair in pairs:
        distance = circular_distance(pair.offset, trim) - pair.tolerance
        if distance > 0:
            outside.append(pair.item)
            excess = distance if excess is None else max(excess, distance)
    return tuple(outside), excess


def legacy_offset(pairs):
    """Raw, un-wrapped display statistics retained to explain old dispatch."""
    if not pairs:
        return {
            "samples": 0,
            "signed_mean": None,
            "display_low": None,
            "display_high": None,
            "display_span": None,
            "supports_rounded_offset": None,
        }
    offsets = [pair.offset for pair in pairs]
    total = sum(offsets)
    average = Fraction(total, len(offsets))
    applied = round(average)
    agreeing = sum(
        abs(pair.offset - applied) <= pair.tolerance for pair in pairs
    )
    low, high = min(offsets), max(offsets)
    return {
        "samples": len(offsets),
        "signed_mean": {
            "numerator": average.numerator,
            "denominator": average.denominator,
        },
        "display_low": low,
        "display_high": high,
        "display_span": high - low,
        "supports_rounded_offset": agreeing,
    }


def align_head(panel, minimum, max_trim, max_width):
    pairs = tuple(sorted(panel.pairs, key=lambda pair: pair.item))
    window = machine_window(max_trim)
    legacy = legacy_offset(pairs)
    signed = tuple(
        {
            "item": pair.item,
            "signed_offset": wrap_signed(pair.offset),
            "tolerance": pair.tolerance,
        }
        for pair in pairs
    )
    count = len(pairs)
    support = panel.support(minimum)
    if count == 0:
        return HeadAlignment(
            panel.head, count, support, "no_reference", None, None, None,
            (), (), None, tuple(signed), legacy
        )
    if count < minimum:
        return HeadAlignment(
            panel.head, count, support, "low_support", None, None, None,
            (), (), None, tuple(signed), legacy
        )
    arc, incompatible = feasible_arc(pairs)
    if arc is None:
        return HeadAlignment(
            panel.head, count, support, "incompatible_references", None, None,
            None, incompatible, (), None, tuple(signed), legacy
        )
    allowed = clip(arc, window)
    if allowed is None:
        return HeadAlignment(
            panel.head, count, support, "outside_trim_window", arc, None, None,
            (), (), None, tuple(signed), legacy
        )
    trim = choose_trim(allowed, max_width)
    if trim is None:
        return HeadAlignment(
            panel.head, count, support, "wide_interval", arc, allowed, None,
            (), (), None, tuple(signed), legacy
        )
    outside, excess = tolerance_proof(pairs, trim)
    return HeadAlignment(
        panel.head, count, support, "ready", arc, allowed, trim, (),
        outside, excess, tuple(signed), legacy
    )


def display_seams(pairs):
    over_half, exact_half = [], []
    for row in pairs:
        offset = row.offset
        if abs(offset) > HALF:
            over_half.append(row.item)
        if abs(offset) == HALF:
            exact_half.append(row.item)
    return {"exceed_half_turn": over_half, "exact_half_turn": exact_half}


def diagnostics(pairs):
    tolerance = [row.tolerance for row in pairs]
    negative = sum(wrap_signed(row.offset) < 0 for row in pairs)
    positive = sum(wrap_signed(row.offset) > 0 for row in pairs)
    return {
        "display_sign_counts": {
            "negative": negative,
            "positive": positive,
            "zero": len(pairs) - negative - positive,
        },
        "declared_uncertainty": {
            "minimum": min(tolerance, default=None),
            "maximum": max(tolerance, default=None),
        },
        **display_seams(pairs),
    }


def head_spread(rows):
    held, ready = [], []
    references_by_head = {}
    for row in rows:
        (ready if row["status"] == "ready" else held).append(row["head"])
        references_by_head[row["head"]] = row["references"]
    return {
        "head_diagnostics_ready": ready,
        "head_diagnostics_held": held,
        "references_by_head": references_by_head,
    }
