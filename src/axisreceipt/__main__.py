import argparse
from pathlib import Path
import sqlite3
import sys

from axisreceipt.codec import Missing, stable
from axisreceipt.replay import bench, demo, events, fuzz, read
from axisreceipt.transport import serve
from axisreceipt.workbench import PAGES, Desk


def parser():
    top = argparse.ArgumentParser(prog="axisreceipt")
    top.add_argument("--db", default="assembly.sqlite")
    commands = top.add_subparsers(dest="command", required=True)
    for name in ("queue", "export", "verify", "module", "report"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--name")
        if name == "module":
            cmd.add_argument("item")
        if name == "report":
            cmd.add_argument("page", choices=PAGES)
    commands.add_parser("status")
    for name in ("ingest", "evaluate"):
        commands.add_parser(name).add_argument("path")
    change = commands.add_parser("publish")
    change.add_argument("name")
    change.add_argument("--prior")
    diff = commands.add_parser("compare")
    diff.add_argument("before")
    diff.add_argument("after")
    commands.add_parser("demo").add_argument(
        "--samples",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "sample_data",
    )
    measurement = commands.add_parser("bench")
    measurement.add_argument("--modules", type=int, default=1000)
    measurement.add_argument("--reps", type=int, default=5)
    check = commands.add_parser("fuzz")
    check.add_argument("--trials", type=int, default=12)
    check.add_argument("--seed", type=int, default=529)
    server = commands.add_parser("serve")
    server.add_argument("--host", default="127.0.0.1")
    server.add_argument("--port", type=int, default=18454)
    return top


def execute(options):
    command = options.command
    if command == "bench":
        return bench(options.modules, options.reps)
    if command == "fuzz":
        return fuzz(options.trials, options.seed)
    desk = Desk(options.db)
    if command == "serve":
        with serve(desk, options.host, options.port) as listening:
            listening.serve_forever()
        return None
    if command == "demo":
        return demo(desk, options.samples)
    if command == "ingest":
        return desk.ingest(events(options.path))
    if command == "evaluate":
        return desk.evaluate(read(options.path))
    if command == "publish":
        return desk.publish({"name": options.name, "prior": options.prior})
    if command == "module":
        return desk.module(options.item, options.name)
    if command == "report":
        return desk.report(options.page, options.name)
    if command == "compare":
        return desk.compare(options.before, options.after)
    if command == "status":
        return desk.status()
    return getattr(desk, command)(options.name)


def main():
    try:
        result = execute(parser().parse_args())
    except (ValueError, Missing, OSError, sqlite3.Error) as error:
        print(stable({"error": str(error)}), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 0
    if result is not None:
        print(stable(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
