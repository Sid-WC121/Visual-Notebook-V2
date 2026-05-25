"""Filter macro-category: row-keeping ops grouped by mechanism.

Sub-modules: basic (equals/in/contains), range (operator-based + legacy
min/max), nulls (4 flavours), composite (AND/OR groups), geo (bbox).
"""

from .basic import OPS as BASIC_OPS
from .composite import OPS as COMPOSITE_OPS
from .geo import OPS as GEO_OPS
from .nulls import OPS as NULLS_OPS
from .range import OPS as RANGE_OPS

# Order matters: this list is what shows up in the menu. Keep ranged
# filter first (most common), then equality/text, then null variants,
# then composite + geo.
OPS = [*RANGE_OPS, *BASIC_OPS, *NULLS_OPS, *COMPOSITE_OPS, *GEO_OPS]
