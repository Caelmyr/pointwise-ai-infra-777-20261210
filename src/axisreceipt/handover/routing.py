from collections import Counter

from axisreceipt.handover.contracts import Ticket
from axisreceipt.predictions.contracts import TURN


def route(schedule, module, reason, trim, position):
    chosen = "remeasure" if trim is None else "assemble"
    setting = None if trim is None else (module.display_angle + trim) % TURN
    desk = schedule.get(module.cell, module.head).desk
    return Ticket(
        module.item,
        module.cell,
        module.head,
        desk,
        chosen,
        reason,
        trim,
        module.display_angle,
        setting,
        module.revision,
        position,
    ).document()


def work(schedule, panels, alignment):
    rows = []
    for panel in panels:
        result = alignment.head(panel.cell, panel.head)
        reason = result.status
        trim = result.trim
        position = len(rows)
        for module in sorted(panel.live, key=lambda row: (row.received, row.item)):
            position += 1
            rows.append(route(schedule, module, reason, trim, position))
    return rows


def needs_check(panels, alignment, minimum):
    rows = []
    for panel in panels:
        result = alignment.head(panel.cell, panel.head)
        if result.status == "ready":
            continue
        rows.append(
            {
                "head": panel.head,
                "status": result.status,
                "support": panel.support(minimum),
                "available": len(panel.pairs),
                "required": minimum,
                "pending_anchor_ids": list(panel.missing),
                "live_count": len(panel.live),
                "incompatible_references": list(result.incompatible_items),
            }
        )
    return rows


def summary(rows):
    routes = Counter(row["route"] for row in rows)
    desks = Counter(row["desk"] for row in rows)
    heads = Counter(row["head"] for row in rows)
    return {
        "items": len(rows),
        "route_counts": dict(routes),
        "desk_counts": dict(desks),
        "head_counts": dict(heads),
    }


def counts_by_desk(tickets):
    summary = {}
    for ticket in tickets:
        desk = summary.setdefault(
            ticket["desk"],
            {"assemble": 0, "remeasure": 0, "first_position": ticket["position"]},
        )
        desk[ticket["route"]] += 1
    return dict(sorted(summary.items()))


def window(tickets):
    active = [row["setting"] for row in tickets if row["route"] == "assemble"]
    return {
        "first_ticket": tickets[0]["item"] if tickets else None,
        "last_ticket": tickets[-1]["item"] if tickets else None,
        "min_setting": min(active, default=None),
        "max_setting": max(active, default=None),
    }
