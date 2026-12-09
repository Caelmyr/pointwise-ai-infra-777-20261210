from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from axisreceipt.replay import events, read
from axisreceipt.workbench import Desk

DATA = Path(__file__).resolve().parents[1] / "sample_data"
ROWS = tuple(events(DATA / "initial.ndjson"))
(UPDATE,) = tuple(events(DATA / "revised.ndjson"))
PLAN = read(DATA / "opening.json")


class Fixture(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "cases.sqlite"
        self.desk = Desk(self.path)

    def freeze(self, name="opening", **changes):
        return self.desk.evaluate({**PLAN, "name": name, **changes})

    def page(self, section, name="opening"):
        return self.desk.report(section, name)["data"]

    def cell(self, section, key, name="opening"):
        return next(
            row for row in self.page(section, name)["cells"] if row["cell"] == key
        )

    def record(self, kind, **lookup):
        return next(
            row
            for row in ROWS
            if row["kind"] == kind and all(row.get(k) == v for k, v in lookup.items())
        )

    def demo(self, publish=False):
        self.desk.ingest(ROWS)
        first = self.freeze()
        if publish:
            self.desk.publish({"name": "opening", "prior": None})
        return first
