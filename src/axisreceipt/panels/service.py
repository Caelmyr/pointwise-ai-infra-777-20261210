from axisreceipt.panels.grouping import (
    angles,
    build,
    counts,
    coverage_cells,
    flow,
    input_coverage,
)


class Panels:
    def __init__(self, schedule, roster, references):
        self._minimum = schedule.plan.minimum_references
        self._groups = {
            cell: tuple(
                build(cell, head, roster.candidates(cell, head), references)
                for head in schedule.heads(cell)
            )
            for cell in schedule.plan.cells
        }

    def cell(self, cell):
        return self._groups[cell]

    def report(self):
        cells = []
        for cell, heads in self._groups.items():
            rows = [
                {
                    **panel.document(self._minimum),
                    "angle_profile": angles(panel.pairs),
                    "coverage": input_coverage(panel, self._minimum),
                }
                for panel in heads
            ]
            cells.append(
                {
                    "cell": cell,
                    **counts(heads, self._minimum),
                    "heads": rows,
                    **flow(heads),
                    "coverage": coverage_cells(heads, self._minimum),
                }
            )
        return {"minimum_references": self._minimum, "cells": cells}


def samples(panels):
    return tuple(sample for head in panels for sample in head.pairs)


def backlog(panels):
    return sorted(
        (module for head in panels for module in head.live),
        key=lambda x: (x.received, x.item),
    )
