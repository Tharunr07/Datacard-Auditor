"""Standard-library names that Python 3.10, the oldest supported version, does not have.

Import ``UTC`` and ``StrEnum`` from here rather than from ``datetime`` and ``enum``.
"""

from __future__ import annotations

import sys
from datetime import timezone
from enum import Enum

UTC = timezone.utc

if sys.version_info >= (3, 11):
    from enum import StrEnum
else:

    class StrEnum(str, Enum):
        """The parts of :class:`enum.StrEnum` this project uses."""

        __str__ = str.__str__
        __format__ = str.__format__


__all__ = ["UTC", "StrEnum"]
