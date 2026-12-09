from hashlib import sha256

from axisreceipt.alignment.service import Alignment
from axisreceipt.archive.contracts import Frozen, Input, Publish
from axisreceipt.archive.service import Ledger
from axisreceipt.codec import Invalid, Missing, identifier, stable
from axisreceipt.handover import service as handover
from axisreceipt.handover.contracts import Filter
from axisreceipt.panels.service import Panels
from axisreceipt.plans.contracts import Head, Plan
from axisreceipt.plans.service import Schedule
from axisreceipt.predictions.contracts import Module
from axisreceipt.predictions.service import Roster
from axisreceipt.references.contracts import Reading
from axisreceipt.references.service import Bench

RECORDS = {cls.kind: cls.read for cls in (Head, Module, Reading)}
PAGES = ("plan", "predictions", "references", "panels", "alignment", "handover")


def parse(row):
    kind = row.get("kind") if isinstance(row, dict) else None
    if not isinstance(kind, str) or kind not in RECORDS:
        raise Invalid("unknown manufacturing record")
    return RECORDS[kind](row)


class Desk:
    def __init__(self, path):
        self.ledger = Ledger(path)

    def ingest(self, rows):
        return self.ledger.load(Input.from_model(parse(row)) for row in rows)

    def evaluate(self, request):
        plan = Plan.read(request)
        evidence = {kind: [] for kind in RECORDS}
        digest = sha256()
        for row in self.ledger.scan(plan.shift, plan.cutoff):
            item = parse(row)
            evidence[item.kind].append(item)
            digest.update((stable(row) + "\n").encode())
        schedule = Schedule(plan, evidence["head"])
        roster = Roster(schedule, evidence["module"])
        references = Bench(schedule, roster, evidence["reading"])
        panels = Panels(schedule, roster, references)
        alignment = Alignment(schedule, panels)
        sheet = {
            "schema": 1,
            "plan": schedule.report(),
            "predictions": roster.report(),
            "references": references.report(),
            "panels": panels.report(),
            "alignment": alignment.report(),
            "handover": handover.freeze(schedule, panels, alignment),
            "source_sha256": digest.hexdigest(),
        }
        return handover.receipt(self.ledger.store(Frozen.from_body(sheet)))

    def publish(self, request):
        return self.ledger.publish(Publish.read(request))

    def snapshot(self, name=None):
        return self.ledger.read(identifier(name, "name") if name is not None else None)

    def report(self, page, name=None):
        if page not in PAGES:
            raise Missing(f"unknown report page {page}")
        saved = self.snapshot(name)
        return {
            "name": saved["name"],
            "sha256": saved["sha256"],
            "data": saved["body"][page],
        }

    def module(self, item, name=None):
        token = identifier(item, "item")
        saved = self.snapshot(name)
        body = saved["body"]
        for cell in body["predictions"]["cells"]:
            row = next((row for row in cell["items"] if row["item"] == token), None)
            if row is None:
                continue
            tickets = (
                ticket
                for group in body["handover"]["cells"]
                if group["cell"] == cell["cell"]
                for ticket in group["tickets"]
            )
            return {
                "manifest": handover.receipt(saved),
                "module": row,
                "reference": body["references"]["rows"].get(token),
                "ticket": next(
                    (ticket for ticket in tickets if ticket["item"] == token), None
                ),
            }
        raise Missing(f"no module {token}")

    def queue(self, name=None, filters=None):
        return handover.page(self.snapshot(name), Filter.read(filters or {}))

    def export(self, name=None):
        return handover.export(self.snapshot(name))

    def verify(self, name=None):
        return {"verified": True, **handover.receipt(self.snapshot(name))}

    def compare(self, before, after):
        return handover.compare(self.snapshot(before), self.snapshot(after))

    def status(self):
        return self.ledger.status()
