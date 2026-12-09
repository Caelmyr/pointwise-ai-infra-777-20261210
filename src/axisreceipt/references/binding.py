from collections import Counter, defaultdict

from axisreceipt.codec import newest
from axisreceipt.references.contracts import Evidence


def reason(schedule, candidate, row):
    if candidate is None:
        return "unknown_prediction"
    module = candidate.module
    if not candidate.usable or module.role != "anchor":
        return "outside_reference_panel"
    head = schedule.get(module.cell, module.head)
    if row.prediction_revision != module.revision:
        return "prediction_revision_changed"
    if row.head_revision != head.revision:
        return "head_revision_changed"
    if row.received < max(module.received, head.received):
        return "predates_prediction"
    return row.state


def reportable(schedule, rows):
    return [
        row
        for row in rows
        if schedule.in_time(row) and row.model == schedule.plan.model
    ]


def bind(schedule, roster, rows):
    return [
        Evidence(row, reason(schedule, roster.get(row.item), row))
        for row in newest(rows, lambda row: row.item)
    ]


def chronicles(rows):
    history = defaultdict(list)
    for row in sorted(rows, key=lambda row: (row.item, row.revision)):
        history[row.item].append(
            {
                "revision": row.revision,
                "angle": row.angle,
                "tolerance": row.tolerance,
                "state": row.state,
                "received": row.received,
                "head_revision": row.head_revision,
                "prediction_revision": row.prediction_revision,
            }
        )
    return dict(history)


def counts(records):
    states = Counter(row.disposition for row in records)
    labs = Counter(row.row.metrologist for row in records if row.usable)
    return {
        "seen": len(records),
        "accepted": states["verified"],
        "dispositions": dict(states),
        "metrologists": dict(labs),
    }


def changes(history):
    corrected = []
    for item, records in history.items():
        if len(records) <= 1:
            continue
        first, current = records[0], records[-1]
        corrected.append(
            {
                "item": item,
                "original_revision": first["revision"],
                "visible_revision": current["revision"],
                "changed_angle": first["angle"] != current["angle"],
                "changed_binding": first["head_revision"] != current["head_revision"]
                or first["prediction_revision"] != current["prediction_revision"],
                "changed_validity": first["state"] != current["state"],
            }
        )
    return corrected
