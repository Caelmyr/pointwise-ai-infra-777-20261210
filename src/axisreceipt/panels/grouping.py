from collections import Counter

from axisreceipt.panels.contracts import Pair, Panel


def build(cell, head, candidates, references):
    live, anchors = [], []
    unavailable = {}
    for module in candidates:
        if module.role == "live":
            live.append(module)
            continue
        reference = references.get(module.item)
        if reference is None:
            unavailable[module.item] = "not_measured"
        elif not reference.usable:
            unavailable[module.item] = reference.disposition
        else:
            proof = reference.row
            anchors.append(
                Pair(
                    module.item,
                    module.display_angle,
                    proof.display_angle,
                    proof.tolerance,
                    module.revision,
                    proof.revision,
                )
            )
    return Panel(cell, head, tuple(anchors), tuple(live), unavailable)


def counts(panels, minimum):
    state = Counter(panel.support(minimum) for panel in panels)
    return {
        "enabled_heads": len(panels),
        "reference_count": sum(len(p.pairs) for p in panels),
        "live_count": sum(len(p.live) for p in panels),
        "support_counts": dict(state),
        "unavailable_anchors": sum(len(p.missing) for p in panels),
    }


def angles(rows):
    rows = tuple(rows)
    return {
        "distinct_model_display_angles": len({p.predicted for p in rows}),
        "distinct_lab_display_angles": len({p.observed for p in rows}),
        "smallest_lab_tolerance": min((p.tolerance for p in rows), default=None),
        "largest_lab_tolerance": max((p.tolerance for p in rows), default=None),
    }


def flow(panels):
    types = Counter(row for panel in panels for row in panel.missing.values())
    return {
        "excluded_reference_states": dict(types),
        "heads_with_pending_live": sum(bool(p.live) for p in panels),
        "heads_with_reference": sum(bool(p.pairs) for p in panels),
    }


def input_coverage(panel, minimum):
    count = len(panel.pairs)
    measured = len(panel.missing) + count
    return {
        "reference_targets": measured,
        "measured_usable": count,
        "remaining_to_minimum": max(minimum - count, 0),
        "unmeasured_targets": sum(
            value == "not_measured" for value in panel.missing.values()
        ),
        "smallest_live_angle": min(
            (row.display_angle for row in panel.live), default=None
        ),
        "largest_live_angle": max(
            (row.display_angle for row in panel.live), default=None
        ),
    }


def coverage_cells(panels, minimum):
    qualified = [panel for panel in panels if panel.support(minimum) == "supported"]
    qualified_items = sum(len(panel.live) for panel in qualified)
    all_items = sum(len(panel.live) for panel in panels)
    return {
        "fully_supported_heads": len(qualified),
        "live_on_supported_heads": qualified_items,
        "live_on_under_supported_heads": all_items - qualified_items,
        "heads_missing_every_reference": sum(not panel.pairs for panel in panels),
    }
