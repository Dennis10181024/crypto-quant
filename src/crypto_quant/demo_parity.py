"""Run the read-only independent shadow replay and write parity_report.md."""
import argparse
from pathlib import Path

from .execution.live_runner import DB_DEFAULT
from .execution.parity_reconciler import OUT, compare, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DB_DEFAULT)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    result = report(compare(args.db), args.out)
    print(f"{result['gate']} · {args.out.resolve()}", flush=True)
    return 1 if result["gate"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
