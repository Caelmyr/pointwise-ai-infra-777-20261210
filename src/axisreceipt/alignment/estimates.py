from fractions import Fraction

from axisreceipt.alignment.contracts import Offset
from axisreceipt.predictions.contracts import TURN


def stats(pairs):
    if not pairs:
        return Offset(0, 0, None, None, None)
    offsets = [reference.offset for reference in pairs]
    total = sum(offsets)
    applied = round(Fraction(total, len(offsets)))
    agreeing = sum(
        abs(reference.offset - applied) <= reference.tolerance for reference in pairs
    )
    return Offset(len(offsets), total, min(offsets), max(offsets), agreeing)


def profile(panel, minimum, max_trim):
    value = stats(panel.pairs)
    return {
        "head": panel.head,
        "support": panel.support(minimum),
        "linear_status": value.assess(minimum, max_trim),
        "display_offset": value.document(),
        "live_items": len(panel.live),
    }


def display_seams(pairs):
    over_half = []
    far = []
    for row in pairs:
        offset = row.offset
        if abs(offset) > TURN // 2:
            over_half.append(row.item)
        if abs(offset) == TURN // 2:
            far.append(row.item)
    return {"exceed_half_turn": over_half, "exact_half_turn": far}


def diagnostics(pairs):
    tolerance = [row.tolerance for row in pairs]
    negative = sum(row.offset < 0 for row in pairs)
    positive = sum(row.offset > 0 for row in pairs)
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


def proof_at(pairs, trim):
    if trim is None:
        return {
            "evaluated": False,
            "outside_display_tolerance": [],
            "largest_excess": None,
        }
    outside = []
    excess = 0
    for sample in pairs:
        distance = abs(sample.offset - trim) - sample.tolerance
        if distance > 0:
            outside.append(sample.item)
            excess = max(excess, distance)
    return {
        "evaluated": True,
        "outside_display_tolerance": outside,
        "largest_excess": excess,
    }


def head_spread(rows):
    allowed, held = [], []
    references_by_head = {}
    for row in rows:
        if row["linear_status"] == "ready":
            allowed.append(row["head"])
        else:
            held.append(row["head"])
        references_by_head[row["head"]] = row["display_offset"]["samples"]
    return {
        "head_diagnostics_ready": allowed,
        "head_diagnostics_held": held,
        "references_by_head": references_by_head,
    }
