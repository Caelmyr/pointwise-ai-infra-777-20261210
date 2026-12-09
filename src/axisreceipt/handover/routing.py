from collections import Counter

from axisreceipt.handover.contracts import Ticket
from axisreceipt.panels.service import backlog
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


def work(schedule, panels, mode, trim):
    return [
        route(schedule, record, mode, trim, index)
        for index, record in enumerate(backlog(panels), 1)
    ]


def needs_check(panels, minimum):
    return [
        {
            "head": panel.head,
            "status": panel.support(minimum),
            "available": len(panel.pairs),
            "pending_anchor_ids": list(panel.missing),
            "live_count": len(panel.live),
        }
        for panel in panels
        if panel.support(minimum) != "supported"
    ]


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
