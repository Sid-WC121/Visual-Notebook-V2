"""Transform macro-categories: ops that produce a new column or
reshape the table without aggregating rows.

Sub-modules: data (cleanup), text (string), datetime, arithmetic, derive.
"""

from .arithmetic import OPS as ARITHMETIC_OPS
from .data import OPS as DATA_OPS
from .datetime import OPS as DATETIME_OPS
from .derive import OPS as DERIVE_OPS
from .text import OPS as TEXT_OPS

OPS = [*DATA_OPS, *TEXT_OPS, *DATETIME_OPS, *ARITHMETIC_OPS, *DERIVE_OPS]
