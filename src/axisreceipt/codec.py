from hashlib import sha256
import json
import re


class Invalid(ValueError):
    pass


class Conflict(Invalid):
    pass


class Missing(LookupError):
    pass


def obj(value, required=(), optional=()):
    if not isinstance(value, dict):
        raise Invalid("object required")
    absent = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    if absent or extra:
        raise Invalid(f"fields absent={sorted(absent)} extra={sorted(extra)}")


def identifier(value, name):
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", value
    ):
        raise Invalid(f"invalid {name}")
    return value


def integer(value, name, low=0, high=2**62 - 1):
    if type(value) is not int or not low <= value <= high:
        raise Invalid(f"{name} outside [{low}, {high}]")
    return value


def one_of(value, name, choices):
    if value not in choices:
        raise Invalid(f"invalid {name}")
    return value


def identifiers(value, name):
    if not isinstance(value, list) or not value:
        raise Invalid(f"{name} requires a nonempty list")
    names = tuple(sorted(identifier(s, name) for s in value))
    if len(set(names)) != len(names):
        raise Invalid(f"duplicate {name}")
    return names


def stable(value):
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )


def fingerprint(value):
    return sha256(stable(value).encode()).hexdigest()


def decode(source):
    def dictionary(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise Invalid(f"duplicate JSON field {key}")
            result[key] = value
        return result

    def reject(constant):
        raise Invalid(f"bad number {constant}")

    return json.loads(source, object_pairs_hook=dictionary, parse_constant=reject)


def newest(records, identity):
    found = {}
    for row in records:
        key = identity(row)
        rival = found.get(key)
        if rival is None or rival.revision < row.revision:
            found[key] = row
    return [found[key] for key in sorted(found)]
