"""Latency benchmarking helpers built on `time.perf_counter()`.

Stages are recorded in seconds internally and reported in whatever unit fits
the stage (retrieval in milliseconds, LLM generation in seconds). A sample can
be flagged as a warm-up: it is still printed, but left out of the mean / max /
P95 summary, because the first query of a run pays for cold caches and model
connections and would skew the average.

Output is printed rather than logged so timings show up both in the API console
and when `scripts/benchmark_latency.py` is run from a terminal.
"""

import statistics
import time
from contextlib import contextmanager

# Samples are always stored in seconds; only the display/report unit varies.
_UNIT_FACTOR = {"s": 1.0, "ms": 1000.0, "us": 1e6, "µs": 1e6}


def _to_unit(seconds: float, unit: str) -> float:
    return seconds * _UNIT_FACTOR.get(unit, 1.0)


def _p95(values: list[float]) -> float:
    """95th percentile; falls back to the max for a single sample."""
    if len(values) < 2:
        return max(values)
    # n=20 cut points -> the last one is the 95th percentile. "inclusive"
    # interpolates within [min, max] instead of extrapolating past the max.
    return statistics.quantiles(values, n=20, method="inclusive")[-1]


class LatencyTracker:
    """Collects per-stage samples and renders a mean / max / P95 summary."""

    def __init__(self) -> None:
        self._samples: dict[str, dict[str, list[float]]] = {}
        self._units: dict[str, str] = {}

    def reset(self) -> None:
        self._samples.clear()
        self._units.clear()

    def record(
        self,
        stage: str,
        seconds: float,
        unit: str = "s",
        warmup: bool = False,
        echo: bool = True,
    ) -> float:
        entry = self._samples.setdefault(stage, {"measured": [], "warmup": []})
        entry["warmup" if warmup else "measured"].append(seconds)
        self._units.setdefault(stage, unit)
        if echo:
            marker = " (warm-up, excluded from summary)" if warmup else ""
            shown = _to_unit(seconds, unit)
            print(f"[latency] {stage:<26} {shown:>10.4f} {unit}{marker}")
        return seconds

    @contextmanager
    def timed(
        self,
        stage: str,
        unit: str = "s",
        warmup: bool = False,
        echo: bool = True,
    ):
        start = time.perf_counter()
        try:
            yield
        finally:
            self.record(stage, time.perf_counter() - start, unit, warmup, echo)

    def stages(self) -> list[str]:
        """Stage names in the order they were first recorded."""
        return list(self._samples)

    def stats(self, stage: str) -> dict | None:
        """Mean / max / P95 for a stage, or None when nothing was recorded.

        Warm-up-only stages are reported from their warm-up samples so a
        single-query run still prints a row instead of silently vanishing.
        """
        entry = self._samples.get(stage)
        if not entry:
            return None
        values = entry["measured"] or entry["warmup"]
        if not values:
            return None
        unit = self._units.get(stage, "s")
        return {
            "stage": stage,
            "unit": unit,
            "n": len(values),
            "mean": _to_unit(statistics.fmean(values), unit),
            "max": _to_unit(max(values), unit),
            "p95": _to_unit(_p95(values), unit),
        }

    def summary_table(
        self, title: str = "Latency summary (mean / max / P95)"
    ) -> str:
        rows = [
            stats
            for stats in (self.stats(stage) for stage in self.stages())
            if stats is not None
        ]
        header = (
            f"{'Stage':<26} {'Unit':<7} {'n':>4} "
            f"{'Mean':>11} {'Max':>11} {'P95':>11}"
        )
        lines = [title, header, "-" * len(header)]
        for row in rows:
            lines.append(
                f"{row['stage']:<26} {row['unit']:<7} {row['n']:>4} "
                f"{row['mean']:>11.4f} {row['max']:>11.4f} {row['p95']:>11.4f}"
            )
        if not rows:
            lines.append("(no samples recorded)")
        return "\n".join(lines)

    def print_summary(self, title: str = "Latency summary (mean / max / P95)") -> None:
        print()
        print(self.summary_table(title))


TRACKER = LatencyTracker()

timed = TRACKER.timed
record = TRACKER.record
print_summary = TRACKER.print_summary
