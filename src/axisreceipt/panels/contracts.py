from dataclasses import dataclass

from axisreceipt.alignment.estimates import wrap_signed


@dataclass(frozen=True)
class Pair:
    item: str
    predicted: int
    observed: int
    tolerance: int
    predicted_revision: int
    reference_revision: int

    @property
    def offset(self):
        return self.observed - self.predicted

    @property
    def signed_offset(self):
        return wrap_signed(self.offset)

    def document(self):
        return {
            "item": self.item,
            "prediction_angle": self.predicted,
            "reference_angle": self.observed,
            "tolerance": self.tolerance,
            "prediction_revision": self.predicted_revision,
            "reference_revision": self.reference_revision,
            "display_offset": self.offset,
            "signed_offset": self.signed_offset,
        }


@dataclass(frozen=True)
class Panel:
    cell: str
    head: str
    pairs: tuple
    live: tuple
    missing: dict

    def support(self, minimum):
        count = len(self.pairs)
        if not count:
            return "no_reference"
        return "supported" if count >= minimum else "low_support"

    def document(self, minimum):
        return {
            "cell": self.cell,
            "head": self.head,
            "support": self.support(minimum),
            "references": len(self.pairs),
            "samples": [sample.document() for sample in self.pairs],
            "pending_live_items": len(self.live),
            "unverified_anchors": self.missing,
        }
