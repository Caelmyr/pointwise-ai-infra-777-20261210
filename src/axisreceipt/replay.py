from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc

from axisreceipt.codec import Conflict, Invalid, decode
from axisreceipt.workbench import Desk


def read(path):
    return decode(Path(path).read_bytes())


def events(path):
    with Path(path).open("rb") as payload:
        for line in payload:
            if line.strip():
                yield decode(line)


def demo(desk, folder):
    arrived = desk.ingest(events(folder / "initial.ndjson"))
    baseline = desk.evaluate(read(folder / "opening.json"))
    if desk.status()["active"] is None:
        desk.publish({"name": "opening", "prior": None})
    followup = desk.ingest(events(folder / "revised.ndjson"))
    later = desk.evaluate(read(folder / "followup.json"))
    return {
        "arrived": arrived,
        "opening": baseline,
        "correction": followup,
        "followup": later,
        "state": desk.status(),
    }


def corpus(count):
    base = {"shift": "day", "revision": 1}
    cells = ["west", "south", "east"]
    heads = ["wide", "tight"]
    events = [
        {
            "kind": "head",
            **base,
            "received": 1,
            "cell": cell,
            "head": head,
            "state": "enabled",
            "desk": "metrology",
        }
        for cell in cells
        for head in heads
    ]
    for index in range(count):
        angle = (1807 * index) % 360000
        item = f"m{index:08d}"
        anchor = index % 4 != 2
        events.append(
            {
                "kind": "module",
                **base,
                "model": "angle-r1",
                "item": item,
                "angle": angle,
                "role": "anchor" if anchor else "live",
                "cell": cells[index % 3],
                "head": heads[(index // 3) % 2],
                "received": 5,
                "state": "active",
            }
        )
        if anchor:
            events.append(
                {
                    "kind": "reading",
                    **base,
                    "model": "angle-r1",
                    "item": item,
                    "angle": (angle + 2000 + index % 7) % 360000,
                    "prediction_revision": 1,
                    "head_revision": 1,
                    "tolerance": 1200,
                    "metrologist": "testbench",
                    "received": 9,
                    "state": "verified",
                }
            )
    plan = {
        "name": "load",
        "shift": "day",
        "model": "angle-r1",
        "cells": cells,
        "cutoff": 200,
        "minimum_references": 4,
        "max_trim": 15000,
        "max_width": 2400,
    }
    return plan, events


def bench(count, reps):
    if not 1 <= count <= 60_000 or not 1 <= reps <= 20:
        raise Invalid("sample size or repeat count out of range")
    plan, batch = corpus(count)
    durations, peaks = [], []
    for _ in range(reps):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "bench.sqlite"
            tracemalloc.start()
            try:
                start = perf_counter()
                desk = Desk(path)
                desk.ingest(batch)
                receipt = desk.evaluate(plan)
                desk.publish({"name": receipt["name"], "prior": None})
                active = Desk(path).export()
                if active["manifest"]["sha256"] != receipt["sha256"]:
                    raise Conflict("snapshot changed after reopening")
                durations.append(perf_counter() - start)
                peaks.append(tracemalloc.get_traced_memory()[1])
            finally:
                tracemalloc.stop()
    p95 = sorted(durations)[(95 * reps + 99) // 100 - 1]
    return {
        "modules": count,
        "events": len(batch),
        "p95_s": p95,
        "peak_bytes": max(peaks),
        "modules_per_second_p95": count / p95,
        "runs_s": durations,
    }


def fuzz(trials, seed):
    if not 1 <= trials <= 200:
        raise Invalid("invalid trial count")
    plan, canonical = corpus(53)
    rng = Random(seed)
    digest = None
    sizes = []
    for _ in range(trials):
        order = canonical[:]
        rng.shuffle(order)
        size = rng.randrange(2, 22)
        sizes.append(size)
        with TemporaryDirectory() as folder:
            desk = Desk(Path(folder) / "replay.sqlite")
            for start in range(0, len(order), size):
                batch = order[start : start + size]
                desk.ingest(batch)
                if desk.ingest(batch)["replayed"] != len(batch):
                    raise Conflict("replay was counted as new")
            current = desk.evaluate(plan)["sha256"]
            if digest is not None and digest != current:
                raise Conflict("reordered chunks changed the receipt")
            digest = current
    return {"seed": seed, "trials": trials, "widths": sizes, "sha256": digest}
