import argparse
import csv
import json
import sqlite3
from datetime import datetime
from pathlib import Path

# Rewrites per-run CSV logs from the queue SQLite DB.
# Useful after a crash / hard stop: the DB is the source of truth.


ROW_FIELDS = [
    "timestamp",
    "run_name",
    "round_index",
    "cell_index",
    "category",
    "chart_type",
    "method",
    "source_image_name",
    "source_image_path",
    "original_image_path",
    "output_path",
    "prompt_path",
    "prompt_length_chars",
    "prompt_text",
    "intermediate_output_paths",
    "total_elements",
    "target_id",
    "detection_tokens",
    "image_calls",
    "estimated_cost_usd",
    "status",
    "error",
]

ERROR_FIELDS = ["timestamp", "run_name", "round_index", "cell_index", "category", "chart_type", "error"]


def load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def _ts_from_epoch(epoch: int | None) -> str:
    if not epoch:
        return ""
    return datetime.fromtimestamp(int(epoch)).isoformat()


def export_results(queue_db: Path, run_name: str, run_dir: Path) -> None:
    zero_path = run_dir / "zero_results.csv"
    three_path = run_dir / "three_results.csv"
    ensure_dir(run_dir)

    for path in (zero_path, three_path):
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=ROW_FIELDS)
            w.writeheader()

    con = sqlite3.connect(str(queue_db))
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            """
            SELECT r.method, r.row_json
            FROM results r
            JOIN jobs j ON j.job_id = r.job_id
            WHERE j.run_name = ?
            ORDER BY r.result_id ASC;
            """,
            (run_name,),
        ).fetchall()
        for r in rows:
            method = str(r["method"])
            try:
                payload = json.loads(r["row_json"])
            except Exception:
                payload = {}
            out = zero_path if method == "zero" else three_path
            with open(out, "a", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=ROW_FIELDS)
                w.writerow(payload)

        # Force a checkpoint so the files represent a stable state on disk.
        con.execute("PRAGMA wal_checkpoint(FULL);")
    finally:
        con.close()


def export_errors(queue_db: Path, run_name: str, run_dir: Path) -> None:
    error_path = run_dir / "errors.csv"
    ensure_dir(run_dir)
    with open(error_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ERROR_FIELDS)
        w.writeheader()

    con = sqlite3.connect(str(queue_db))
    con.row_factory = sqlite3.Row
    try:
        # Prefer queue DB job_errors (source of truth).
        rows = con.execute(
            """
            SELECT created_at, run_name, round_index, cell_index, category, chart, error
            FROM job_errors
            WHERE run_name=?
            ORDER BY error_id ASC;
            """,
            (run_name,),
        ).fetchall()
        for r in rows:
            row = {
                "timestamp": _ts_from_epoch(r["created_at"]),
                "run_name": str(r["run_name"] or run_name),
                "round_index": int(r["round_index"]),
                "cell_index": int(r["cell_index"]),
                "category": str(r["category"]),
                "chart_type": str(r["chart"]),
                "error": str(r["error"]),
            }
            with open(error_path, "a", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=ERROR_FIELDS)
                w.writerow(row)

        con.execute("PRAGMA wal_checkpoint(FULL);")
    finally:
        con.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Rebuild run CSV logs from queue SQLite DB.")
    ap.add_argument("--run-dir", required=True, help="Path to bulk_runs/<run_name> directory.")
    args = ap.parse_args()

    run_dir = Path(args.run_dir).resolve()
    cfg_path = run_dir / "run_config.json"
    if not cfg_path.exists():
        raise SystemExit(f"Missing run_config.json in: {run_dir}")

    cfg = load_json(cfg_path)
    run_name = str(cfg.get("run_name") or run_dir.name)
    queue_db = Path(str(cfg.get("queue_db") or (run_dir / "work_queue.sqlite"))).resolve()
    if not queue_db.exists():
        raise SystemExit(f"Missing queue DB: {queue_db}")

    export_results(queue_db=queue_db, run_name=run_name, run_dir=run_dir)
    export_errors(queue_db=queue_db, run_name=run_name, run_dir=run_dir)
    print(f"Wrote: {run_dir / 'zero_results.csv'}")
    print(f"Wrote: {run_dir / 'three_results.csv'}")
    print(f"Wrote: {run_dir / 'errors.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

