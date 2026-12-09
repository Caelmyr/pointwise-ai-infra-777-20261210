from concurrent.futures import ThreadPoolExecutor
from random import Random
import sqlite3

from axisreceipt.codec import Conflict, Missing
from axisreceipt.replay import corpus
from axisreceipt.workbench import Desk
from support import Fixture, UPDATE


class TestArchive(Fixture):
    def test_revision_conflict_cancels_whole_import(self):
        event = self.record("module", item="seam-a-m1")
        self.desk.ingest([event])
        with self.assertRaises(Conflict):
            self.desk.ingest([{**event, "item": "new"}, {**event, "angle": 30000}])
        self.assertEqual(self.desk.status()["entries"], 1)
        self.assertEqual(self.desk.ingest([event]), {"written": 0, "replayed": 1})

    def test_concurrent_stale_publisher_cannot_override_active(self):
        self.freeze("one")
        self.freeze("two")
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [
                pool.submit(self.desk.publish, {"name": name, "prior": None})
                for name in ("one", "two")
            ]
        self.assertEqual(
            sum(isinstance(result.exception(), Conflict) for result in results), 1
        )
        self.assertEqual(len(self.desk.status()["releases"]), 1)

    def test_last_short_batch_updates_actual_head_counts(self):
        plan, rows = corpus(15)
        self.assertNotEqual(len(rows) % 7, 0)
        for start in range(0, len(rows), 7):
            self.desk.ingest(rows[start : start + 7])
        self.desk.evaluate(plan)
        self.assertEqual(self.page("predictions", "load")["eligible"], 15)
        self.assertEqual(self.desk.status()["entries"], len(rows))

    def test_shuffle_and_duplicate_partition_keeps_full_snapshot(self):
        plan, rows = corpus(27)
        self.desk.ingest(rows)
        needle = self.desk.evaluate(plan)
        alternative = Desk(self.path.with_stem("other"))
        Random(9105).shuffle(rows)
        for start in range(0, len(rows), 9):
            chunk = rows[start : start + 9]
            alternative.ingest(chunk)
            self.assertEqual(alternative.ingest(chunk)["replayed"], len(chunk))
        self.assertEqual(alternative.evaluate(plan), needle)

    def test_reopen_and_rollback_get_original_exact_settings(self):
        self.demo(publish=True)
        first = self.desk.export()
        self.desk.ingest([UPDATE])
        self.freeze("later", cutoff=90, max_trim=1000)
        self.desk.publish({"name": "later", "prior": "opening"})
        reopened = Desk(self.path)
        self.assertEqual(reopened.status()["active"], "later")
        reopened.publish({"name": "opening", "prior": "later"})
        self.assertEqual(reopened.export(), first)
        self.assertEqual(len(reopened.status()["releases"]), 3)

    def test_corrupt_snapshot_fails_and_missing_report_rejected(self):
        with self.assertRaises(Missing):
            self.desk.verify("missing")
        self.freeze()
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE scoresheets SET data='{}' WHERE version='opening'")
        with self.assertRaises(Conflict):
            self.desk.verify("opening")
