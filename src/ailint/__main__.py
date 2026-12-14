"""Allow running ailint as `python -m ailint`."""

from __future__ import annotations

import sys

from ailint.cli import main

sys.exit(main())
