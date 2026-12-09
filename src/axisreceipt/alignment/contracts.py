from dataclasses import dataclass


@dataclass(frozen=True)
class Interval:
    """Inclusive integer interval of trim values on the unwrapped angle line."""

    low: int
    high: int

    @property
    def width(self):
        return self.high - self.low

    def document(self):
        return {"low": self.low, "high": self.high, "width": self.width}


@dataclass(frozen=True)
class HeadAlignment:
    head: str
    references: int
    support: str
    status: str
    feasible: Interval | None
    allowed: Interval | None
    trim: int | None
    incompatible_items: tuple
    outside_tolerance: tuple
    largest_excess: int | None
    signed_offsets: tuple
    legacy: dict

    @property
    def ready(self):
        return self.status == "ready"

    def document(self, machine_window):
        return {
            "head": self.head,
            "support": self.support,
            "status": self.status,
            "references": self.references,
            "signed_offsets": list(self.signed_offsets),
            "feasible_interval": self.feasible.document()
            if self.feasible is not None
            else None,
            "machine_window": machine_window.document(),
            "allowed_interval": self.allowed.document()
            if self.allowed is not None
            else None,
            "applied_trim": self.trim,
            "trim_basis": "floor_midpoint" if self.trim is not None else None,
            "incompatible_references": list(self.incompatible_items),
            "proof": {
                "evaluated": self.trim is not None,
                "outside_display_tolerance": list(self.outside_tolerance),
                "largest_excess": self.largest_excess,
            },
            "legacy_display_offset": self.legacy,
        }
