"""Opaque local scope. Android must assign these codes, never the model or app label."""
from dataclasses import dataclass


def positive_code(value):
    return type(value) is int and 0 < value <= (1 << 63) - 1


@dataclass(frozen=True, repr=False)
class Scope:
    app: int
    profile: int
    version: int

    def __post_init__(self):
        if not all(positive_code(v) for v in self.key):
            raise ValueError('unknown local scope')

    @property
    def key(self):
        return self.app, self.profile, self.version
