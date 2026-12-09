from __future__ import annotations

import sys


def main() -> int:
    from .ui import run_suite

    return run_suite(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
