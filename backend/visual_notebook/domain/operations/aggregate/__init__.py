"""Aggregate macro-category: ops that reduce rows or restructure them.

Sub-modules: group (group_by), window (rolling/rank/pct_of_total),
stats (value_counts/describe), reshape (pivot/unpivot).
"""

from .group import OPS as GROUP_OPS
from .reshape import OPS as RESHAPE_OPS
from .stats import OPS as STATS_OPS
from .window import OPS as WINDOW_OPS

# Menu order: group first (most basic), reshape second, then the
# analytical ops (stats + window).
OPS = [*GROUP_OPS, *RESHAPE_OPS, *STATS_OPS, *WINDOW_OPS]
