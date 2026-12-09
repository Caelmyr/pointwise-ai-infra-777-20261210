from dataclasses import dataclass
from fractions import Fraction


def rational(value):
    if value is None:
        return None
    return {"numerator": value.numerator, "denominator": value.denominator}


@dataclass(frozen=True)
class Offset:
    count: int
    total: int
    low: int | None
    high: int | None
    agreeing: int | None

    @property
    def average(self):
        return Fraction(self.total, self.count) if self.count else None

    @property
    def spread(self):
        return self.high - self.low if self.count else None

    def adjustment(self):
        return round(self.average) if self.average is not None else None

    def document(self):
        return {
            "samples": self.count,
            "signed_mean": rational(self.average),
            "display_low": self.low,
            "display_high": self.high,
            "display_span": self.spread,
            "supports_rounded_offset": self.agreeing,
        }

    def assess(self, minimum, max_trim):
        if not self.count:
            return "no_reference"
        if self.count < minimum:
            return "low_support"
        if abs(self.average) > max_trim:
            return "trim_limit"
        return "ready"
