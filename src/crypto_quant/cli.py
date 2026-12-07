"""Windows and Python entry points for the fixed, sealed development experiment."""
import argparse
from pathlib import Path
import subprocess
import sys

from .config import DEV_START_UTC, ROOT, guard_range, load_settings
from .data_collector import atomic_bytes, collect
from .data_quality import prepare

DEV_CUTOFF_UTC = "2024-12-31T23:59:59Z"


def test():
    result = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    print(result.stdout, end="", flush=True)
    atomic_bytes(ROOT / "artifacts" / "verification" / "pytest.txt", result.stdout.encode("utf-8-sig"))
    return result.returncode


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="all", choices=("all", "collect", "verify", "research", "test"))
    parser.add_argument("--start", default=DEV_START_UTC)
    parser.add_argument("--end", default=DEV_CUTOFF_UTC)
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "phase1_snr.yaml")
    args = parser.parse_args(argv)
    start, end = guard_range(args.start, args.end)
    if (start.isoformat(), end.isoformat()) != (DEV_START_UTC.replace("Z", "+00:00"),
                                               DEV_CUTOFF_UTC.replace("Z", "+00:00")):
        parser.error("Phase 1 actions use exactly the fixed 2020–2024 development window")
    config = load_settings(args.config)
    if args.action in ("all", "collect"):
        collect()
    if args.action in ("all", "verify"):
        prepare()
    if args.action in ("all", "test"):
        status = test()
        if status:
            return status
    if args.action in ("all", "research"):
        from .research import run
        run(config)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
