from collections import Counter, defaultdict

from axisreceipt.codec import newest
from axisreceipt.predictions.contracts import Candidate


def active_set(schedule, arrivals):
    return [
        row
        for row in arrivals
        if schedule.in_time(row) and row.model == schedule.plan.model
    ]


def status(schedule, row):
    head = schedule.status(row.cell, row.head)
    if head != "enabled":
        return head
    return "eligible" if row.state == "active" else "retired"


def assemble(schedule, rows):
    return [
        Candidate(row, status(schedule, row))
        for row in newest(rows, lambda row: row.item)
    ]


def lineage(rows):
    history = defaultdict(list)
    for row in sorted(rows, key=lambda row: (row.item, row.revision)):
        history[row.item].append(
            {
                "revision": row.revision,
                "cell": row.cell,
                "head": row.head,
                "angle": row.angle,
                "received": row.received,
                "state": row.state,
            }
        )
    return dict(history)


def evidence_summary(rows):
    dispositions = Counter(row.disposition for row in rows)
    usable = [row.module for row in rows if row.usable]
    roles = Counter(row.role for row in usable)
    angles = [row.display_angle for row in usable]
    return {
        "predictions": len(rows),
        "eligible": len(usable),
        "roles": dict(roles),
        "dispositions": dict(dispositions),
        "smallest_display_angle": min(angles, default=None),
        "largest_display_angle": max(angles, default=None),
    }


def relocation(history):
    moves = []
    for item, records in history.items():
        old, current = records[0], records[-1]
        origin = (old["cell"], old["head"])
        destination = (current["cell"], current["head"])
        if origin != destination:
            moves.append(
                {
                    "item": item,
                    "original": origin,
                    "current": destination,
                    "revision": current["revision"],
                }
            )
    return moves
