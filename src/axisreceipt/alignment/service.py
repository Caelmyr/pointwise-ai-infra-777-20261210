from collections import Counter

from axisreceipt.alignment.estimates import (
    align_head,
    diagnostics,
    head_spread,
    machine_window,
)
from axisreceipt.panels.service import samples


class Alignment:
    def __init__(self, schedule, groups):
        self._plan = schedule.plan
        self._heads = {}
        self._cells = {}
        for cell in self._plan.cells:
            panels = groups.cell(cell)
            results = tuple(
                align_head(
                    panel,
                    self._plan.minimum_references,
                    self._plan.max_trim,
                    self._plan.max_width,
                )
                for panel in panels
            )
            self._heads[cell] = results
            records = samples(panels)
            self._cells[cell] = {
                "heads": [
                    result.document(machine_window(self._plan.max_trim))
                    for result in results
                ],
                "trace": diagnostics(records),
            }

    def state(self, cell):
        results = self._heads.get(cell, ())
        if not results:
            return "no_enabled_head"
        held = next(
            (result.status for result in results if result.status != "ready"),
            None,
        )
        return held if held is not None else "ready"

    def head(self, cell, head):
        for result in self._heads.get(cell, ()):
            if result.head == head:
                return result
        return None

    def head_results(self, cell):
        return self._heads.get(cell, ())

    def trim(self, cell, head):
        result = self.head(cell, head)
        return result.trim if result is not None else None

    def cell(self, cell):
        results = self._heads.get(cell, ())
        states = dict(Counter(result.status for result in results))
        return {
            "cell": cell,
            "mode": self.state(cell),
            "head_states": states,
            "head_trims": {result.head: result.trim for result in results},
            **self._cells[cell],
            "head_spread": head_spread(self._cells[cell]["heads"]),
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
