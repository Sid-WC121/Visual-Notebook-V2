"""History tree for an exploration session.

Each session has one `History`. Users navigate by:
  - `apply(op_fn, description)` — advance from the current state.
  - `goto(state_id)` — move the cursor without modifying the tree.
  - `branch_from(state_id, op_fn, description)` — equivalent to `goto`
    + `apply`; produces a new branch whenever the source state already
    has children.

`State` nodes hold a Polars `LazyFrame` only — never collected data.
Row counts are computed on demand and cached so the history strip can
display "(45k)" without re-evaluating the plan.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Callable

import polars as pl

OpFn = Callable[[pl.LazyFrame], pl.LazyFrame]


@dataclass(eq=False)
class State:
    """A node in the history tree.

    `eq=False` keeps identity-based hashing so `State` instances can be
    placed in sets / used as dict keys without a stable `id` collision
    risk, even if two nodes happen to have the same `description`.
    """

    lf: pl.LazyFrame
    description: str
    parent: "State | None" = None
    children: list["State"] = field(default_factory=list)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    _count_cache: int | None = field(default=None, repr=False)

    @property
    def count(self) -> int:
        """Row count of this state's `LazyFrame`, lazily collected and cached."""
        if self._count_cache is None:
            self._count_cache = int(self.lf.select(pl.len()).collect().item())
        return self._count_cache

    @property
    def is_root(self) -> bool:
        return self.parent is None


class History:
    """Tree of `State` nodes with a single `current` cursor."""

    def __init__(self, root_lf: pl.LazyFrame, root_description: str) -> None:
        self.root: State = State(lf=root_lf, description=root_description)
        self.current: State = self.root
        self._index: dict[str, State] = {self.root.id: self.root}

    def apply(self, op_fn: OpFn, description: str) -> State:
        """Apply `op_fn` to the current state's `LazyFrame`; advance current.

        The resulting state is appended as a child of `current`.
        """
        new_lf = op_fn(self.current.lf)
        child = State(lf=new_lf, description=description, parent=self.current)
        self.current.children.append(child)
        self._index[child.id] = child
        self.current = child
        return child

    def goto(self, state_id: str) -> State:
        """Move `current` to the state with the given id.

        Does not mutate the tree. Raises `KeyError` for unknown ids.
        """
        if state_id not in self._index:
            raise KeyError(f"Unknown state id: {state_id!r}")
        self.current = self._index[state_id]
        return self.current

    def branch_from(self, state_id: str, op_fn: OpFn, description: str) -> State:
        """Goto the given state and apply an op there.

        Equivalent to `goto(state_id)` followed by `apply(op_fn, description)`.
        Convenience for the UI: clicking an old chip and confirming an op
        in one round-trip.
        """
        self.goto(state_id)
        return self.apply(op_fn, description)

    def lineage(self) -> list[State]:
        """Chain of states from root to `current`, inclusive."""
        chain: list[State] = []
        node: State | None = self.current
        while node is not None:
            chain.append(node)
            node = node.parent
        chain.reverse()
        return chain

    def find(self, state_id: str) -> State:
        """Look up a state by id without changing `current`."""
        if state_id not in self._index:
            raise KeyError(f"Unknown state id: {state_id!r}")
        return self._index[state_id]

    def all_states(self) -> list[State]:
        """All states in the tree, depth-first from the root."""
        result: list[State] = []
        stack: list[State] = [self.root]
        while stack:
            node = stack.pop()
            result.append(node)
            stack.extend(reversed(node.children))
        return result
