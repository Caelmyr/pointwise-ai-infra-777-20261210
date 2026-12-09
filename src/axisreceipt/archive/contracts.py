from dataclasses import dataclass

from axisreceipt.codec import fingerprint, identifier, obj, stable


@dataclass(frozen=True)
class Input:
    uid: str
    shift: str
    received: int
    payload: str

    @classmethod
    def from_model(cls, row):
        return cls(
            stable(row.identity()), row.shift, row.received, stable(row.document())
        )


@dataclass(frozen=True)
class Frozen:
    name: str
    sha: str
    payload: str

    @classmethod
    def from_body(cls, body):
        return cls(body["plan"]["name"], fingerprint(body), stable(body))


@dataclass(frozen=True)
class Publish:
    name: str
    prior: str | None

    @classmethod
    def read(cls, data):
        obj(data, ("name", "prior"))
        prior = data["prior"]
        return cls(
            identifier(data["name"], "name"),
            identifier(prior, "prior") if prior is not None else None,
        )
