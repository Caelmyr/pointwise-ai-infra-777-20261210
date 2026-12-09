from collections import Counter

from axisreceipt.alignment.estimates import (
    diagnostics,
    head_spread,
    profile,
    proof_at,
    stats,
)
from axisreceipt.panels.service import samples


class Alignment:
    def __init__(self, schedule, groups):
        self._plan = schedule.plan
        self._pooled = {}
        self._details = {}
        for cell in self._plan.cells:
            panels = groups.cell(cell)
            records = samples(panels)
            self._pooled[cell] = stats(records)
            self._details[cell] = {
                "heads": [
                    profile(panel, self._plan.minimum_references, self._plan.max_trim)
                    for panel in panels
                ],
                "trace": diagnostics(records),
                "plan_comparison": proof_at(records, self.trim(cell)),
            }

    def state(self, cell):
        return self._pooled[cell].assess(
            self._plan.minimum_references, self._plan.max_trim
        )

    def trim(self, cell):
        return self._pooled[cell].adjustment() if self.state(cell) == "ready" else None

    def cell(self, cell):
        return {
            "cell": cell,
            "mode": self.state(cell),
            "old_offset": self._pooled[cell].document(),
            "applied_trim": self.trim(cell),
            **self._details[cell],
            "head_spread": head_spread(self._details[cell]["heads"]),
        }

    def report(self):
        rows = [self.cell(cell) for cell in self._plan.cells]
        return {
            "cells": rows,
            "states": dict(Counter(row["mode"] for row in rows)),
            "minimum_references": self._plan.minimum_references,
            "max_trim": self._plan.max_trim,
            "requested_width": self._plan.max_width,
        }
