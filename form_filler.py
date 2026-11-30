#!/usr/bin/env python3
"""Google Forms Auto Filler — command line entry point."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from surveyfill.cli import main  # noqa: E402

BANNER = r"""
                \       /
                 \ .--./
    ;;          - <o  o>  -            ;;;
                  | -- |              ;;;
    ``            |    |
                  `----'    ````''
oO  oO  oO=====   //  \\    ====Oo  Oo  Oo
                 //    \\
                //      \\
               ||©Adam-ZS||
               ||  ~~~~  ||
             --`'--l---l---'`--
"""


if __name__ == "__main__":
    raise SystemExit(main(banner=BANNER, app="Google Forms · Auto Filler 2.0"))
