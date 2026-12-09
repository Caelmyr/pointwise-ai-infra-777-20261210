from dataclasses import asdict, dataclass

from axisreceipt.codec import identifier, integer, obj, one_of

ROUTES = ("assemble", "remeasure")


@dataclass(frozen=True)
class Ticket:
    item: str
    cell: str
    head: str
    desk: str
    route: str
    reason: str
    trim: int | None
    input_angle: int
    setting: int | None
    revision: int
    position: int

    def document(self):
        return asdict(self)


@dataclass(frozen=True)
class Filter:
    cell: str | None
    route: str | None
    limit: int
    after: int

    @classmethod
    def read(cls, raw):
        obj(raw, (), ("cell", "route", "limit", "after"))
        return cls(
            identifier(raw["cell"], "cell") if "cell" in raw else None,
            one_of(raw["route"], "route", ROUTES) if "route" in raw else None,
            integer(raw.get("limit", 100), "limit", 1, 200),
            integer(raw.get("after", 0), "after"),
        )

    def selects(self, ticket):
        return (self.cell is None or ticket["cell"] == self.cell) and (
            self.route is None or ticket["route"] == self.route
        )
