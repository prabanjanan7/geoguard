"""Measure peak resident memory after importing backend dependencies.

Render free instances have 512 MB. Run this after each phase adds a dependency:

    python scripts/measure_rss.py backend.main google.adk.agents networkx
"""

import importlib
import resource
import sys
import time
from pathlib import Path

# Allow `python scripts/measure_rss.py` from the repo root without installing the package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def peak_rss_mb() -> float:
    """Return peak RSS of this process in MB (Linux reports KiB)."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def main(modules: list[str]) -> None:
    """Import each module in turn and print cumulative peak RSS.

    Args:
        modules: Dotted module names to import.
    """
    print(f"{'baseline':<32} {peak_rss_mb():7.1f} MB")
    for name in modules:
        start = time.perf_counter()
        importlib.import_module(name)
        took = time.perf_counter() - start
        print(f"{name:<32} {peak_rss_mb():7.1f} MB  (+{took:.2f}s)")


if __name__ == "__main__":
    main(sys.argv[1:] or ["backend.main"])
