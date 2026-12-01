#!/usr/bin/env python3
"""Google Forms Auto Filler — command line entry point."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from surveyfill.cli import main  # noqa: E402

BANNER = r"""
  ___  ___   ___   ___ _    ___   ___ ___  ___ __  __ ___
 / __|/ _ \ / _ \ / __| |  | __| | __/ _ \| _ \  \/  / __|
| (_ | (_) | (_) | (_ | |__| _|  | _| (_) |   / |\/| \__ \
 \___|\___/ \___/ \___|____|___| |_| \___/|_|_\_|  |_|___/
                fill · submit · repeat        © Adam-ZS
"""


if __name__ == "__main__":
    raise SystemExit(main(banner=BANNER, app="Google Forms · Auto Filler 2.0"))
