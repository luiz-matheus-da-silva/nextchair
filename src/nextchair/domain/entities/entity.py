"""Base for objects that stay the same object while their data changes."""

from collections.abc import Hashable


class Entity:
    __slots__ = ()

    @property
    def identity(self) -> Hashable:
        raise NotImplementedError

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Entity) or type(other) is not type(self):
            return NotImplemented
        return self.identity == other.identity

    def __hash__(self) -> int:
        return hash((type(self), self.identity))
