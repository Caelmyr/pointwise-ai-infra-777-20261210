from collections import Counter, defaultdict

from axisreceipt.codec import fingerprint, newest


def scoped(plan, rows):
    return tuple(
        row
        for row in rows
        if row.cell in plan.cells
        and row.shift == plan.shift
        and row.received <= plan.cutoff
    )


def heads(rows):
    return newest(rows, lambda row: (row.cell, row.head))


def history(rows):
    events = defaultdict(list)
    for row in sorted(rows, key=lambda row: (row.cell, row.head, row.revision)):
        events[row.cell].append(row.document())
    return dict(events)


def by_cell(rows):
    catalog = defaultdict(list)
    for row in rows:
        catalog[row.cell].append(row)
    return dict(catalog)


def inventory(cell, current, events):
    counts = Counter(row.state for row in current)
    desks = {row.desk for row in current}
    return {
        "cell": cell,
        "head_states": dict(counts),
        "responsible_desks": sorted(desks),
        "heads": [row.document() for row in current],
        "revision_count": len(events),
    }


def signature(plan, selected):
    return fingerprint(
        {"plan": plan.document(), "head_versions": [row.document() for row in selected]}
    )


def limits(plan):
    return {
        "minimum_bound_references": plan.minimum_references,
        "max_trim_mdeg": plan.max_trim,
        "max_width_mdeg": plan.max_width,
        "inclusive_cutoff": plan.cutoff,
    }


def status_changes(chronology):
    changes = []
    for cell, events in chronology.items():
        state = {}
        for entry in events:
            head = entry["head"]
            previous = state.get(head)
            if previous is not None and previous["state"] != entry["state"]:
                changes.append(
                    {
                        "cell": cell,
                        "head": head,
                        "previous": previous["state"],
                        "current": entry["state"],
                        "revision": entry["revision"],
                        "received": entry["received"],
                    }
                )
            state[head] = entry
    return changes
