import time

from app.core.benchmark import LatencyTracker
from app.ingestion.loader import count_pages


def test_summary_excludes_warmup_samples():
    tracker = LatencyTracker()
    tracker.record("query.retrieval", 0.100, unit="ms", warmup=True, echo=False)
    tracker.record("query.retrieval", 0.020, unit="ms", echo=False)
    tracker.record("query.retrieval", 0.040, unit="ms", echo=False)

    stats = tracker.stats("query.retrieval")

    assert stats["n"] == 2
    assert stats["unit"] == "ms"
    assert stats["mean"] == 30.0
    assert stats["max"] == 40.0


def test_stats_are_reported_in_the_stage_unit():
    tracker = LatencyTracker()
    tracker.record("query.end_to_end", 1.5, unit="s", echo=False)
    tracker.record("query.end_to_end", 2.5, unit="s", echo=False)

    stats = tracker.stats("query.end_to_end")

    assert stats["mean"] == 2.0
    assert stats["max"] == 2.5
    assert stats["mean"] <= stats["p95"] <= stats["max"]


def test_p95_falls_back_to_max_for_one_sample():
    tracker = LatencyTracker()
    tracker.record("ingest.total", 0.5, echo=False)

    stats = tracker.stats("ingest.total")

    assert stats["n"] == 1
    assert stats["p95"] == stats["max"] == 0.5


def test_timed_records_elapsed_time():
    tracker = LatencyTracker()
    with tracker.timed("stage", echo=False):
        time.sleep(0.01)

    stats = tracker.stats("stage")

    assert stats is not None
    assert stats["max"] >= 0.01


def test_summary_table_lists_every_stage():
    tracker = LatencyTracker()
    tracker.record("ingest.load_chunk", 0.1, echo=False)
    tracker.record("query.retrieval", 0.05, unit="ms", echo=False)

    table = tracker.summary_table()

    assert "ingest.load_chunk" in table
    assert "query.retrieval" in table
    assert "Mean" in table and "P95" in table


def test_summary_table_handles_empty_tracker():
    assert "(no samples recorded)" in LatencyTracker().summary_table()


def test_count_pages_is_none_for_text_and_broken_files():
    assert count_pages("notes.txt", b"hello") is None
    assert count_pages("broken.pdf", b"not really a pdf") is None
