from axisreceipt.plans.scope import (
    by_cell,
    heads,
    history,
    inventory,
    limits,
    scoped,
    signature,
    status_changes,
)


class Schedule:
    def __init__(self, plan, rows):
        self.plan = plan
        inside = scoped(plan, rows)
        self._chosen = tuple(heads(inside))
        self._history = history(inside)
        self._by_cell = by_cell(self._chosen)
        self._keys = {(row.cell, row.head): row for row in self._chosen}

    def in_time(self, row):
        return row.shift == self.plan.shift and row.received <= self.plan.cutoff

    def get(self, cell, head):
        return self._keys.get((cell, head))

    def status(self, cell, head):
        if cell not in self.plan.cells:
            return "outside_plan"
        selected = self.get(cell, head)
        return selected.state if selected else "undeclared_head"

    def heads(self, cell):
        return tuple(
            row.head for row in self._by_cell.get(cell, ()) if row.state == "enabled"
        )

    def report(self):
        return {
            "name": self.plan.name,
            "plan": self.plan.document(),
            "limits": limits(self.plan),
            "fingerprint": signature(self.plan, self._chosen),
            "history": self._history,
            "head_transitions": status_changes(self._history),
            "cells": [
                inventory(
                    cell, self._by_cell.get(cell, ()), self._history.get(cell, ())
                )
                for cell in self.plan.cells
            ],
        }
