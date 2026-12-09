from axisreceipt.codec import Conflict, Invalid, Missing, decode, fingerprint
from axisreceipt.archive.storage import connection, current, fetch, setup


class Ledger:
    def __init__(self, path):
        self.path = str(path)
        if self.path == ":memory:":
            raise Invalid("persistent register needs a file")
        setup(self.path)

    def load(self, arrivals):
        new = again = 0
        with connection(self.path, write=True) as db:
            for item in arrivals:
                before = db.execute(
                    "SELECT data FROM batches WHERE key=?", (item.uid,)
                ).fetchone()
                if before is not None:
                    if before["data"] != item.payload:
                        raise Conflict(f"different evidence at {item.uid}")
                    again += 1
                else:
                    db.execute(
                        "INSERT INTO batches VALUES(?,?,?,?)",
                        (item.uid, item.shift, item.received, item.payload),
                    )
                    new += 1
        return {"written": new, "replayed": again}

    def scan(self, shift, cutoff):
        with connection(self.path) as db:
            rows = db.execute(
                "SELECT data FROM batches WHERE shift=? AND clock<=? ORDER BY key",
                (shift, cutoff),
            )
            for row in rows:
                yield decode(row["data"])

    def store(self, sheet):
        with connection(self.path, write=True) as db:
            old = fetch(db, sheet.name)
            if old is None:
                db.execute(
                    "INSERT INTO scoresheets VALUES(?,?,?)",
                    (sheet.name, sheet.sha, sheet.payload),
                )
            elif (old["digest"], old["data"]) != (sheet.sha, sheet.payload):
                raise Conflict(f"frozen report would change: {sheet.name}")
        return {"name": sheet.name, "sha256": sheet.sha, "body": decode(sheet.payload)}

    def read(self, name=None):
        with connection(self.path) as db:
            if name is None:
                name = current(db)
            record = fetch(db, name)
            if record is None:
                raise Missing(f"no report {name}")
            body = decode(record["data"])
            if fingerprint(body) != record["digest"]:
                raise Conflict(f"history mismatch: {name}")
            return {"name": name, "sha256": record["digest"], "body": body}

    def publish(self, command):
        with connection(self.path, write=True) as db:
            active = current(db)
            if active != command.prior:
                raise Conflict(f"active report is {active}")
            report = fetch(db, command.name)
            if report is None:
                raise Missing(f"no report {command.name}")
            if active != command.name:
                db.execute(
                    "INSERT INTO handoffs(previous,version) VALUES(?,?)",
                    (active, command.name),
                )
            return {"name": command.name, "prior": active, "sha256": report["digest"]}

    def status(self):
        with connection(self.path) as db:
            entries = db.execute("SELECT count(*) FROM batches").fetchone()[0]
            sheets = db.execute(
                "SELECT version,digest FROM scoresheets ORDER BY version"
            )
            releases = db.execute(
                "SELECT seq,previous,version FROM handoffs ORDER BY seq"
            )
            return {
                "active": current(db),
                "entries": entries,
                "reports": [dict(row) for row in sheets],
                "releases": [dict(row) for row in releases],
            }
