from dataclasses import asdict, dataclass

from axisreceipt.codec import identifier, integer, obj, one_of

TURN = 360_000


@dataclass(frozen=True)
class Module:
    kind = "module"
    shift: str
    item: str
    model: str
    revision: int
    received: int
    cell: str
    head: str
    angle: int
    role: str
    state: str

    @classmethod
    def read(cls, raw):
        obj(
            raw,
            (
                "kind",
                "shift",
                "item",
                "model",
                "revision",
                "received",
                "cell",
                "head",
                "angle",
                "role",
                "state",
            ),
        )
        return cls(
            identifier(raw["shift"], "shift"),
            identifier(raw["item"], "item"),
            identifier(raw["model"], "model"),
            integer(raw["revision"], "revision", 1),
            integer(raw["received"], "received"),
            identifier(raw["cell"], "cell"),
            identifier(raw["head"], "head"),
            integer(raw["angle"], "angle", -(10**12), 10**12),
            one_of(raw["role"], "role", ("anchor", "live")),
            one_of(raw["state"], "state", ("active", "retired")),
        )

    @property
    def display_angle(self):
        return self.angle % TURN

    def identity(self):
        return self.shift, self.kind, self.model, self.item, self.revision

    def document(self):
        return {"kind": self.kind, **asdict(self)}


@dataclass(frozen=True)
class Candidate:
    module: Module
    disposition: str

    @property
    def usable(self):
        return self.disposition == "eligible"

    def document(self):
        return {
            **self.module.document(),
            "disposition": self.disposition,
            "display_angle": self.module.display_angle,
        }
