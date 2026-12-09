from axisreceipt.codec import fingerprint
from axisreceipt.handover.routing import (
    counts_by_desk,
    needs_check,
    summary,
    window,
    work,
)


def freeze(schedule, panels, alignment):
    cells = []
    for cell in schedule.plan.cells:
        data = panels.cell(cell)
        rows = work(schedule, data, alignment)
        cells.append(
            {
                "cell": cell,
                "mode": alignment.state(cell),
                "head_states": [
                    {
                        "head": result.head,
                        "status": result.status,
                        "references": result.references,
                        "trim": result.trim,
                        "allowed_interval": result.allowed.document()
                        if result.allowed is not None
                        else None,
                    }
                    for result in alignment.head_results(cell)
                ],
                "tickets": rows,
                "summary": summary(rows),
                "desk_load": counts_by_desk(rows),
                "queue_span": window(rows),
                "followup": needs_check(
                    data, alignment, schedule.plan.minimum_references
                ),
            }
        )
    return {"cells": cells}


def receipt(saved):
    plan = saved["body"]["plan"]
    return {
        "name": saved["name"],
        "sha256": saved["sha256"],
        "plan_sha256": plan["fingerprint"],
        "source_sha256": saved["body"]["source_sha256"],
        "cutoff": plan["plan"]["cutoff"],
        "model": plan["plan"]["model"],
    }


def export(saved):
    cells = saved["body"]["handover"]["cells"]
    return {
        "manifest": {**receipt(saved), "tickets_sha256": fingerprint(cells)},
        "cells": cells,
    }


def page(saved, criteria):
    tickets = [
        row
        for cell in saved["body"]["handover"]["cells"]
        for row in cell["tickets"]
        if criteria.selects(row)
    ]
    limit = criteria.after + criteria.limit
    return {
        "name": saved["name"],
        "sha256": saved["sha256"],
        "tickets": tickets[criteria.after : limit],
        "after": limit if limit < len(tickets) else None,
    }


def compare(before, after):
    old, new = (
        {row["cell"]: row for row in saved["body"]["handover"]["cells"]}
        for saved in (before, after)
    )
    return {
        "before": receipt(before),
        "after": receipt(after),
        "changed": [
            {"cell": key, "before": old.get(key), "after": new.get(key)}
            for key in sorted(old.keys() | new.keys())
            if old.get(key) != new.get(key)
        ],
    }
