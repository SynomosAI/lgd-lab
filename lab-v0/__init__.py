"""LGD Lab — a small, inspectable evidence workbench (public prototype).

The existing prototype modules live beside this file.  Expose their directory
on sys.path so the original command-line modules and the packaged entry points
share exactly the same implementation.
"""
from __future__ import annotations

import sys
from pathlib import Path

__version__ = "0.1.0"

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
