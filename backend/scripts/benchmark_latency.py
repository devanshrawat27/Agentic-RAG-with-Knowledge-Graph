"""Latency benchmark: ingestion + baseline retrieval/generation.

Every stage is timed with `time.perf_counter()` and none of the pipeline logic
is changed: the query stages are captured by wrapping the retrieval and LLM
factory calls that `app.rag.baseline` already uses.

1. Ingestion - document loading & chunking, embedding & Qdrant insert, and the
   total per document (with pages/chunks processed).
2. Queries   - 5 sample questions through `answer_baseline`; the first is a
   warm-up and is excluded from the summary averages.

Run from `backend/` with the local stack up (Qdrant + embeddings + LLM):

    python scripts/benchmark_latency.py
    python scripts/benchmark_latency.py --skip-ingest
    python scripts/benchmark_latency.py --user-id 7 --docs ../sample_docs

Ends with a mean / max / P95 table for every stage, ready for the evaluation
section of the report.
"""

import argparse
import hashlib
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.benchmark import TRACKER, record
from app.core.config import get_settings
from app.core.vectorstore import delete_document
from app.ingestion.loader import SUPPORTED_EXTENSIONS
from app.ingestion.pipeline import prepare_document
from app.rag.baseline import answer_baseline

QUERIES = [
    "What is the initial term of the Master Service Agreement?",
    "How many days notice must Northwind give to prevent automatic renewal?",
    "What is the annual fee and how often is Acme Data Systems invoiced?",
    "How long do confidentiality obligations survive after termination?",
    "What service credit is owed if availability drops below 99.9%?",
]


class QueryState:
    """Shared between the runner and the timing hooks."""

    def __init__(self) -> None:
        self.warmup = True
        self.last: dict[str, float] = {}


def install_query_hooks(state: QueryState) -> None:
    """Time retrieval and generation inside `answer_baseline`.

    The hooks record into TRACKER (tagged warm-up while the first query runs)
    and stash the raw values so the runner can print a per-query table.
    """
    import app.rag.baseline as baseline

    original_retrieve = baseline.retrieve_vector
    original_factory = baseline.get_llm_with_fallback

    def timed_retrieve(*args, **kwargs):
        start = time.perf_counter()
        try:
            return original_retrieve(*args, **kwargs)
        finally:
            value = time.perf_counter() - start
            record("query.retrieval", value, unit="ms", warmup=state.warmup)
            state.last["retrieval"] = value * 1000

    class TimedLLM:
        def __init__(self, llm):
            self._llm = llm

        def invoke(self, *args, **kwargs):
            start = time.perf_counter()
            try:
                return self._llm.invoke(*args, **kwargs)
            finally:
                value = time.perf_counter() - start
                record("query.generation", value, unit="s", warmup=state.warmup)
                state.last["generation"] = value

        def __getattr__(self, name):
            return getattr(self._llm, name)

    def timed_factory(**kwargs):
        return TimedLLM(original_factory(**kwargs))

    baseline.retrieve_vector = timed_retrieve
    baseline.get_llm_with_fallback = timed_factory


def bench_doc_id(filename: str) -> str:
    """Deterministic doc id so re-runs overwrite instead of duplicating."""
    digest = hashlib.sha1(filename.lower().encode("utf-8")).hexdigest()
    return "bench" + digest[:8]


def collect_docs(docs_dir: Path) -> list[tuple[Path, str]]:
    if not docs_dir.is_dir():
        raise SystemExit(f"Documents directory not found: {docs_dir}")
    docs = [
        (path, bench_doc_id(path.name))
        for path in sorted(docs_dir.iterdir())
        if path.suffix.lower() in SUPPORTED_EXTENSIONS
    ]
    if not docs:
        raise SystemExit(f"No supported documents in {docs_dir}")
    return docs


def run_ingestion(docs: list[tuple[Path, str]], user_id: int) -> None:
    print(f"\n=== Ingestion ({len(docs)} document(s)) ===")
    for path, doc_id in docs:
        # Drop any leftovers from an earlier run so the counts stay honest.
        delete_document(user_id, doc_id)
        print(f"\n[bench] {path.name}")
        try:
            prepare_document(user_id, path.name, path.read_bytes(), doc_id=doc_id)
        except Exception as exc:  # noqa: BLE001 - fail fast, nothing to query without it
            raise SystemExit(
                f"Ingestion failed for {path.name}: {exc}\n"
                "Is Qdrant running and are the embedding credentials set?"
            ) from exc


def run_queries(
    user_id: int, doc_ids: list[str], state: QueryState
) -> list[dict]:
    print(f"\n=== Queries ({len(QUERIES)}, first one is warm-up) ===")
    rows: list[dict] = []
    for index, question in enumerate(QUERIES, start=1):
        state.warmup = index == 1
        state.last = {}
        label = "warm-up, excluded from summary" if state.warmup else "measured"
        print(f"\n[bench] query {index}/{len(QUERIES)} ({label})")
        print(f"[bench]   {question}")

        start = time.perf_counter()
        try:
            result = answer_baseline(user_id, question, doc_ids=doc_ids)
        except Exception as exc:  # noqa: BLE001 - keep the rest of the run
            print(f"[bench] query failed: {exc}")
            rows.append(
                {
                    "index": index,
                    "question": question,
                    "warmup": state.warmup,
                    "retrieval_ms": None,
                    "generation_s": None,
                    "end_to_end_s": None,
                }
            )
            continue

        total = time.perf_counter() - start
        record("query.end_to_end", total, unit="s", warmup=state.warmup)
        rows.append(
            {
                "index": index,
                "question": question,
                "warmup": state.warmup,
                "retrieval_ms": state.last.get("retrieval"),
                "generation_s": state.last.get("generation"),
                "end_to_end_s": total,
                "answer": " ".join((result.get("answer") or "").split())[:70],
            }
        )
    return rows


def print_query_table(rows: list[dict]) -> None:
    print("\n=== Per-query latency ===")
    header = (
        f"{'#':>2} {'Warm-up':<8} {'Retrieval (ms)':>15} "
        f"{'Generation (s)':>15} {'End-to-end (s)':>15}  Question"
    )
    print(header)
    print("-" * len(header))
    for row in rows:
        retrieval = (
            f"{row['retrieval_ms']:.1f}" if row["retrieval_ms"] is not None else "-"
        )
        generation = (
            f"{row['generation_s']:.3f}"
            if row["generation_s"] is not None
            else "-"
        )
        end_to_end = (
            f"{row['end_to_end_s']:.3f}" if row["end_to_end_s"] is not None else "-"
        )
        question = " ".join(row["question"].split())
        if len(question) > 46:
            question = question[:43] + "..."
        print(
            f"{row['index']:>2} {'yes' if row['warmup'] else 'no':<8} "
            f"{retrieval:>15} {generation:>15} {end_to_end:>15}  {question}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--user-id",
        type=int,
        default=1,
        help="user to benchmark as (its Qdrant collection is used)",
    )
    parser.add_argument(
        "--docs",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "sample_docs",
        help="directory of documents to ingest",
    )
    parser.add_argument(
        "--skip-ingest",
        action="store_true",
        help="reuse documents already stored under the deterministic bench ids",
    )
    args = parser.parse_args()

    settings = get_settings()
    print("=== Latency benchmark ===")
    print(
        f"embeddings={settings.embedding_provider}  llm={settings.llm_provider}  "
        f"qdrant={settings.qdrant_url}  user_id={args.user_id}"
    )

    docs = collect_docs(args.docs)
    doc_ids = [doc_id for _, doc_id in docs]

    if args.skip_ingest:
        print(f"\n[bench] skipping ingest for {len(docs)} document(s)")
    else:
        run_ingestion(docs, args.user_id)

    state = QueryState()
    install_query_hooks(state)
    rows = run_queries(args.user_id, doc_ids, state)

    print_query_table(rows)
    TRACKER.print_summary("Latency summary (mean / max / P95, warm-up excluded)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
