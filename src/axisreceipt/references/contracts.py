from dataclasses import asdict, dataclass

from axisreceipt.codec import identifier, integer, obj, one_of
from axisreceipt.predictions.contracts import TURN


@dataclass(frozen=True)
class Reading:
    kind = "reading"
    shift: str
    model: str
    item: str
    revision: int
    received: int
    prediction_revision: int
    head_revision: int
    angle: int
    tolerance: int
    metrologist: str
    state: str

    @classmethod
    def read(cls, raw):
        obj(
            raw,
            (
                "kind",
                "shift",
                "model",
                "item",
                "revision",
                "received",
                "prediction_revision",
                "head_revision",
                "angle",
                "tolerance",
                "metrologist",
                "state",
            ),
        )
        return cls(
            identifier(raw["shift"], "shift"),
            identifier(raw["model"], "model"),
            identifier(raw["item"], "item"),
            integer(raw["revision"], "revision", 1),
            integer(raw["received"], "received"),
            integer(raw["prediction_revision"], "prediction_revision", 1),
            integer(raw["head_revision"], "head_revision", 1),
            integer(raw["angle"], "angle", -(10**12), 10**12),
            integer(raw["tolerance"], "tolerance", 0, 75000),
            identifier(raw["metrologist"], "metrologist"),
            one_of(raw["state"], "state", ("verified", "withdrawn", "pending")),
        )

    @property
    def display_angle(self):
        return self.angle % TURN

    def identity(self):
        return self.shift, self.kind, self.model, self.item, self.revision

    def document(self):
        return {"kind": self.kind, **asdict(self)}


@dataclass(frozen=True)
class Evidence:
    row: Reading
    disposition: str

    @property
    def usable(self):
        return self.disposition == "verified"

    def document(self):
        return {
            "reading": self.row.document(),
            "display_angle": self.row.display_angle,
            "disposition": self.disposition,
        }
