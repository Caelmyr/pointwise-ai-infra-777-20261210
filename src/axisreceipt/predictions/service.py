from collections import defaultdict

from axisreceipt.predictions.catalog import (
    active_set,
    assemble,
    evidence_summary,
    lineage,
    relocation,
)


class Roster:
    def __init__(self, schedule, predictions):
        self._schedule = schedule
        visible = active_set(schedule, predictions)
        self._revision_chain = lineage(visible)
        self._candidates = tuple(assemble(schedule, visible))
        self._by_item = {row.module.item: row for row in self._candidates}
        self._cells = defaultdict(list)
        self._heads = defaultdict(list)
        for row in self._candidates:
            self._cells[row.module.cell].append(row)
            self._heads[row.module.cell, row.module.head].append(row)

    def get(self, item):
        return self._by_item.get(item)

    def candidates(self, cell, head):
        return tuple(
            row.module for row in self._heads.get((cell, head), ()) if row.usable
        )

    def cell(self, cell):
        rows = self._cells.get(cell, ())
        return {
            "cell": cell,
            **evidence_summary(rows),
            "items": [
                {**row.document(), "revisions": self._revision_chain[row.module.item]}
                for row in rows
            ],
        }

    def report(self):
        cells = sorted(set(self._schedule.plan.cells) | set(self._cells))
        return {
            **evidence_summary(self._candidates),
            "cells": [self.cell(cell) for cell in cells],
            "moves": relocation(self._revision_chain),
            "revision_items": sum(len(x) > 1 for x in self._revision_chain.values()),
        }
