from dataclasses import asdict, dataclass

from axisreceipt.codec import identifier, identifiers, integer, obj, one_of


@dataclass(frozen=True)
class Plan:
    name: str
    shift: str
    model: str
    cells: tuple
    cutoff: int
    minimum_references: int
    max_trim: int
    max_width: int

    @classmethod
    def read(cls, raw):
        obj(
            raw,
            (
                "name",
                "shift",
                "model",
                "cells",
                "cutoff",
                "minimum_references",
                "max_trim",
                "max_width",
            ),
        )
        return cls(
            identifier(raw["name"], "name"),
            identifier(raw["shift"], "shift"),
            identifier(raw["model"], "model"),
            identifiers(raw["cells"], "cells"),
            integer(raw["cutoff"], "cutoff"),
            integer(raw["minimum_references"], "minimum_references", 1, 1000),
            integer(raw["max_trim"], "max_trim", 0, 75_000),
            integer(raw["max_width"], "max_width", 0, 150_000),
        )

    def document(self):
        return asdict(self)


@dataclass(frozen=True)
class Head:
    kind = "head"
    shift: str
    cell: str
    head: str
    revision: int
    received: int
    state: str
    desk: str

    @classmethod
    def read(cls, raw):
        obj(
            raw,
            ("kind", "shift", "cell", "head", "revision", "received", "state", "desk"),
        )
        return cls(
            identifier(raw["shift"], "shift"),
            identifier(raw["cell"], "cell"),
            identifier(raw["head"], "head"),
            integer(raw["revision"], "revision", 1),
            integer(raw["received"], "received"),
            one_of(raw["state"], "state", ("enabled", "paused")),
            identifier(raw["desk"], "desk"),
        )

    def identity(self):
        return self.shift, self.kind, self.cell, self.head, self.revision

    def document(self):
        return {"kind": self.kind, **asdict(self)}
