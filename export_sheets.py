import argparse
import contextlib
import csv
import json
import sqlite3
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, Tuple


@dataclass(frozen=True)
class Window:
    start: datetime
    end: datetime


def parse_dt(s: str) -> datetime:
    # CSV timestamps and run_summary fields are ISO 8601 (no timezone).
    return datetime.fromisoformat(s)


def fmt_decimal_it(x: float, ndigits: int = 2) -> str:
    return f"{x:.{ndigits}f}".replace(".", ",")


def ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def iter_csv_rows(path: Path) -> Iterator[Dict[str, str]]:
    if not path.exists():
        return
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            yield row


def safe_float(s: str) -> float:
    try:
        return float(s)
    except Exception:
        return 0.0


def group_key(row: Dict[str, str]) -> Tuple[str, str, str]:
    # (category, chart_type, method)
    return (row.get("category", ""), row.get("chart_type", ""), row.get("method", ""))


def aggregate_results(
    run_dir: Path, window: Window | None = None
) -> Tuple[int, float, Dict[Tuple[str, str, str], Tuple[int, float]]]:
    """
    Returns:
      total_rows, total_cost, group[(category, chart, method)] = (rows, cost)
    """
    total_rows = 0
    total_cost = 0.0
    groups: Dict[Tuple[str, str, str], Tuple[int, float]] = {}

    for csv_name in ("zero_results.csv", "three_results.csv"):
        for row in iter_csv_rows(run_dir / csv_name):
            ts = row.get("timestamp", "")
            if not ts:
                continue
            if window is not None:
                t = parse_dt(ts)
                if t < window.start or t > window.end:
                    continue

            total_rows += 1
            cost = safe_float(row.get("estimated_cost_usd", "0"))
            total_cost += cost
            k = group_key(row)
            c, s = groups.get(k, (0, 0.0))
            groups[k] = (c + 1, s + cost)

    return total_rows, total_cost, groups


def aggregate_errors(run_dir: Path, window: Window | None = None) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for row in iter_csv_rows(run_dir / "errors.csv"):
        ts = row.get("timestamp", "")
        if not ts:
            continue
        if window is not None:
            t = parse_dt(ts)
            if t < window.start or t > window.end:
                continue
        msg = (row.get("error", "") or "").strip()
        if not msg:
            msg = "<empty>"
        counts[msg] = counts.get(msg, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))

def find_queue_db(run_dir: Path, run_cfg: Dict[str, Any]) -> Path | None:
    p = None
    try:
        q = (run_cfg.get("queue_db") or "").strip()
        if q:
            p = Path(q)
    except Exception:
        p = None
    if p is None:
        p = run_dir / "work_queue.sqlite"
    return p if p.exists() else None


def _epoch_range(window: Window | None) -> Tuple[int | None, int | None]:
    if window is None:
        return None, None
    return int(window.start.timestamp()), int(window.end.timestamp())


def aggregate_queue_results(
    queue_db: Path,
    run_name: str,
    window: Window | None,
) -> Tuple[int, float, Dict[Tuple[str, str, str], Tuple[int, float]], int, int, int]:
    """
    Returns:
      total_rows, total_cost, groups[(category, chart, method)] = (rows, cost),
      unique_jobs, unique_source_images, detection_tokens_dedup
    """
    start_ep, end_ep = _epoch_range(window)
    total_rows = 0
    total_cost = 0.0
    groups: Dict[Tuple[str, str, str], Tuple[int, float]] = {}
    job_ids: set[int] = set()
    src_keys: set[str] = set()
    det_by_job: Dict[int, int] = {}

    con = sqlite3.connect(str(queue_db))
    con.row_factory = sqlite3.Row
    try:
        if start_ep is None:
            cur = con.execute(
                """
                SELECT r.job_id, r.method, r.row_json, r.created_at,
                       j.category, j.chart, j.source_relpath
                FROM results r
                JOIN jobs j ON j.job_id = r.job_id
                WHERE j.run_name = ?;
                """,
                (run_name,),
            )
        else:
            cur = con.execute(
                """
                SELECT r.job_id, r.method, r.row_json, r.created_at,
                       j.category, j.chart, j.source_relpath
                FROM results r
                JOIN jobs j ON j.job_id = r.job_id
                WHERE j.run_name = ?
                  AND r.created_at >= ?
                  AND r.created_at <= ?;
                """,
                (run_name, start_ep, end_ep),
            )
        for row in cur:
            total_rows += 1
            job_id = int(row["job_id"])
            job_ids.add(job_id)
            cat = str(row["category"])
            chart = str(row["chart"])
            method = str(row["method"])
            src_keys.add(f"{chart}/{row['source_relpath']}")

            payload = row["row_json"]
            try:
                d = json.loads(payload)
            except Exception:
                d = {}

            cost = 0.0
            try:
                cost = float(d.get("estimated_cost_usd") or 0.0)
            except Exception:
                cost = 0.0
            total_cost += cost
            k = (cat, chart, method)
            c, s = groups.get(k, (0, 0.0))
            groups[k] = (c + 1, s + cost)

            try:
                dt = int(float(d.get("detection_tokens") or 0))
            except Exception:
                dt = 0
            prev = det_by_job.get(job_id)
            if prev is None or dt > prev:
                det_by_job[job_id] = dt
    finally:
        con.close()

    return total_rows, total_cost, groups, len(job_ids), len(src_keys), sum(det_by_job.values())


def aggregate_queue_errors(queue_db: Path, run_name: str, window: Window | None) -> Dict[str, int]:
    start_ep, end_ep = _epoch_range(window)
    con = sqlite3.connect(str(queue_db))
    con.row_factory = sqlite3.Row
    try:
        # job_errors table exists in queue-mode DBs created by bulk_zero_three_safe.py
        if start_ep is None:
            rows = con.execute(
                "SELECT error, COUNT(*) c FROM job_errors WHERE run_name=? GROUP BY error ORDER BY c DESC;",
                (run_name,),
            ).fetchall()
        else:
            rows = con.execute(
                """
                SELECT error, COUNT(*) c
                FROM job_errors
                WHERE run_name=?
                  AND created_at >= ?
                  AND created_at <= ?
                GROUP BY error
                ORDER BY c DESC;
                """,
                (run_name, start_ep, end_ep),
            ).fetchall()
        out: Dict[str, int] = {}
        for r in rows:
            msg = (str(r["error"]) or "").strip() or "<empty>"
            out[msg] = int(r["c"] or 0)
        return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))
    except sqlite3.OperationalError:
        # Fallback for older DBs without job_errors.
        return {}
    finally:
        con.close()


def detection_tokens_dedup(run_dir: Path, window: Window | None) -> Tuple[int, int]:
    """
    Returns (unique_jobs, detection_tokens_sum) where detection tokens are deduped per (round_index, cell_index).
    """
    det_by_job: Dict[Tuple[int, int], int] = {}
    for csv_name in ("zero_results.csv", "three_results.csv"):
        for row in iter_csv_rows(run_dir / csv_name):
            ts = row.get("timestamp", "")
            if not ts:
                continue
            if window is not None:
                t = parse_dt(ts)
                if t < window.start or t > window.end:
                    continue
            try:
                k = (int(row.get("round_index") or 0), int(row.get("cell_index") or 0))
            except Exception:
                continue
            dt = int(float(row.get("detection_tokens") or 0))
            prev = det_by_job.get(k)
            if prev is None or dt > prev:
                det_by_job[k] = dt
    return len(det_by_job), sum(det_by_job.values())


def unique_source_images(run_dir: Path, window: Window | None) -> int:
    s: set[str] = set()
    for csv_name in ("zero_results.csv", "three_results.csv"):
        for row in iter_csv_rows(run_dir / csv_name):
            ts = row.get("timestamp", "")
            if not ts:
                continue
            if window is not None:
                t = parse_dt(ts)
                if t < window.start or t > window.end:
                    continue
            sp = (row.get("source_image_path") or "").strip()
            if sp:
                s.add(sp)
    return len(s)

def pick_session_window(run_dir: Path, run_summary: Dict[str, Any], run_cfg: Dict[str, Any]) -> Window | None:
    # Prefer status.json for the latest started process window.
    sp = run_dir / "status.json"
    if sp.exists():
        with contextlib.suppress(Exception):
            s = json.loads(sp.read_text(encoding="utf-8"))
            proc = s.get("process") or {}
            st = proc.get("started_at")
            en = s.get("last_job_update_at") or s.get("timestamp")
            if st and en:
                return Window(start=parse_dt(str(st)), end=parse_dt(str(en)))

    st = run_summary.get("started_at")
    en = run_summary.get("ended_at")
    if st and en:
        with contextlib.suppress(Exception):
            return Window(start=parse_dt(str(st)), end=parse_dt(str(en)))
    return None


def load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    ap = argparse.ArgumentParser(description="Export Sheets-friendly CSV summaries for bulk_runs.")
    ap.add_argument("--bulk-runs-dir", default="bulk_runs")
    ap.add_argument("--out-dir", default=str(Path("bulk_runs") / "_sheets"))
    ap.add_argument("--run-name", default="", help="If set, also writes per-run breakdown CSVs for this run.")
    args = ap.parse_args()

    bulk_runs_dir = Path(args.bulk_runs_dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    ensure_dir(out_dir)

    # Discover runs (prefer run_summary.json, but still include runs with CSV/config so the mega CSV is complete).
    runs: list[Path] = []
    for p in bulk_runs_dir.iterdir():
        if not p.is_dir():
            continue
        if p.name.startswith("_"):
            continue
        if (p / "run_summary.json").exists() or (p / "run_config.json").exists() or (p / "zero_results.csv").exists() or (
            p / "three_results.csv"
        ).exists():
            runs.append(p)
    runs.sort(
        key=lambda p: (
            (p / "run_summary.json").stat().st_mtime if (p / "run_summary.json").exists() else p.stat().st_mtime
        ),
        reverse=True,
    )

    summary_rows: list[dict[str, str]] = []
    breakdown_rows: list[dict[str, str]] = []
    errors_rows: list[dict[str, str]] = []
    mega_rows: list[dict[str, str]] = []

    for run_dir in runs:
        has_summary = (run_dir / "run_summary.json").exists()
        run_summary: Dict[str, Any] = load_json(run_dir / "run_summary.json") if has_summary else {}
        run_cfg = load_json(run_dir / "run_config.json") if (run_dir / "run_config.json").exists() else {}

        run_name = str(run_summary.get("run_name") or run_cfg.get("run_name") or run_dir.name)
        queue_db = find_queue_db(run_dir, run_cfg)
        session_win = pick_session_window(run_dir, run_summary, run_cfg)

        # Use the latest known session window for started/ended; totals are computed separately.
        started_at = session_win.start.isoformat() if session_win else ""
        ended_at = session_win.end.isoformat() if session_win else ""
        elapsed = ""
        if session_win:
            sec = max(0.0, session_win.end.timestamp() - session_win.start.timestamp())
            hh = int(sec // 3600)
            mm = int((sec % 3600) // 60)
            ss = int(sec % 60)
            elapsed = f"{hh:02d}:{mm:02d}:{ss:02d}"
        workers = str(run_cfg.get("workers") or "")
        mode = str(run_cfg.get("mode") or "")
        images_per_group = str(run_cfg.get("images_per_group") or "")
        strict_seq = "TRUE" if bool(run_cfg.get("strict_sequential")) else "FALSE"

        # Totals: prefer queue DB (most accurate/current), fall back to run_summary for legacy runs.
        if queue_db is not None:
            total_final, outputs_cost, total_groups, _uniq_jobs, _uniq_sources, det_tokens = aggregate_queue_results(
                queue_db, run_name, window=None
            )
            # Method counts to estimate generated images (three-shot produces 3 images).
            zero_rows = 0
            three_rows = 0
            for (_cat, _chart, method), (cnt, _cost) in total_groups.items():
                if method == "zero":
                    zero_rows += cnt
                elif method == "three":
                    three_rows += cnt
            total_gen = int(zero_rows + 3 * three_rows)

            # Error rows from DB if available; else fallback to errors.csv
            err_map = aggregate_queue_errors(queue_db, run_name, window=None)
            if not err_map:
                err_map = aggregate_errors(run_dir, window=None)
            err_rows = int(sum(err_map.values()))

            # Detection cost per 1k: infer from status.json if present, else default 0.00015
            det_cost_per_1k = 0.00015
            sp = run_dir / "status.json"
            if sp.exists():
                with contextlib.suppress(Exception):
                    s = json.loads(sp.read_text(encoding="utf-8"))
                    dt_total = int((s.get("results") or {}).get("detection_tokens_total") or 0)
                    dc_total = float((s.get("estimated_costs") or {}).get("detection_cost_usd") or 0.0)
                    if dt_total > 0 and dc_total > 0:
                        det_cost_per_1k = dc_total * 1000.0 / dt_total
            det_cost = (det_tokens / 1000.0) * det_cost_per_1k
            est_total = outputs_cost + det_cost
        else:
            est_total = float(((run_summary.get("estimated_costs") or {}).get("total_cost_usd") or 0.0)) if has_summary else 0.0
            outputs = run_summary.get("outputs") or {}
            results = run_summary.get("results") or {}

            # Support both queue-mode (total_final_outputs/total_generated_images) and older summaries (total_images).
            zero_rows = int(outputs.get("zero_rows") or (results.get("total_zero") or 0))
            three_rows = int(outputs.get("three_rows") or (results.get("total_three") or 0))
            total_final = int(outputs.get("total_final_outputs") or outputs.get("total_images") or (zero_rows + three_rows) or 0)
            total_gen = int(outputs.get("total_generated_images") or (zero_rows + (3 * three_rows)) or 0)

            err_rows = int(outputs.get("error_rows") or 0)
            det_tokens = int(outputs.get("detection_tokens_total") or 0)
            total_groups = {}

        cost_per_final = (est_total / total_final) if total_final else 0.0
        cost_per_gen = (est_total / total_gen) if total_gen else 0.0

        summary_rows.append(
            {
                "run_name": run_name,
                "started_at": started_at,
                "ended_at": ended_at,
                "elapsed_hhmmss": elapsed,
                "workers": workers,
                "mode": mode,
                "images_per_group": images_per_group,
                "strict_sequential": strict_seq,
                "total_final_outputs": str(total_final),
                "total_generated_images": str(total_gen),
                "error_rows": str(err_rows),
                "detection_tokens_total": str(det_tokens),
                "estimated_total_cost_usd": fmt_decimal_it(est_total, 2),
                "estimated_cost_per_final_output_usd": fmt_decimal_it(cost_per_final, 6),
                "estimated_cost_per_generated_image_usd": fmt_decimal_it(cost_per_gen, 6),
            }
        )

        # Totals breakdown (counts only): prefer totals from queue DB; fall back to run_summary.
        if total_groups:
            by_cat_counts: Dict[str, Dict[str, int]] = {}
            by_chart_counts: Dict[str, Dict[str, int]] = {}
            for (cat, chart, method), (cnt, _cost) in total_groups.items():
                bc = by_cat_counts.setdefault(cat, {"zero": 0, "three": 0, "total": 0})
                bch = by_chart_counts.setdefault(chart, {"zero": 0, "three": 0, "total": 0})
                if method in ("zero", "three"):
                    bc[method] += int(cnt)
                    bch[method] += int(cnt)
                bc["total"] += int(cnt)
                bch["total"] += int(cnt)
            for cat, v in sorted(by_cat_counts.items()):
                breakdown_rows.append(
                    {
                        "run_name": run_name,
                        "scope": "total",
                        "dimension": "category",
                        "key": str(cat),
                        "zero": str(v["zero"]),
                        "three": str(v["three"]),
                        "total": str(v["total"]),
                    }
                )
            for chart, v in sorted(by_chart_counts.items()):
                breakdown_rows.append(
                    {
                        "run_name": run_name,
                        "scope": "total",
                        "dimension": "chart",
                        "key": str(chart),
                        "zero": str(v["zero"]),
                        "three": str(v["three"]),
                        "total": str(v["total"]),
                    }
                )
        else:
            res = run_summary.get("results") or {}
            by_cat = res.get("by_category") or {}
            for cat, v in by_cat.items():
                breakdown_rows.append(
                    {
                        "run_name": run_name,
                        "scope": "total",
                        "dimension": "category",
                        "key": str(cat),
                        "zero": str(int((v or {}).get("zero") or 0)),
                        "three": str(int((v or {}).get("three") or 0)),
                        "total": str(int((v or {}).get("total") or 0)),
                    }
                )
            by_chart = res.get("by_chart") or {}
            for chart, v in by_chart.items():
                breakdown_rows.append(
                    {
                        "run_name": run_name,
                        "scope": "total",
                        "dimension": "chart",
                        "key": str(chart),
                        "zero": str(int((v or {}).get("zero") or 0)),
                        "three": str(int((v or {}).get("three") or 0)),
                        "total": str(int((v or {}).get("total") or 0)),
                    }
                )

        # Errors: top 20 messages for total window.
        if queue_db is not None:
            errs = aggregate_queue_errors(queue_db, run_name, window=None) or aggregate_errors(run_dir, window=None)
        else:
            errs = aggregate_errors(run_dir, window=None)
        for msg, c in list(errs.items())[:20]:
            errors_rows.append(
                {
                    "run_name": run_name,
                    "scope": "total",
                    "error": msg,
                    "count": str(c),
                }
            )

        # Mega rows: run-level and cell-level (total, and session if we have a window).
        window = session_win

        def err_class_counts(err_map: Dict[str, int]) -> Tuple[int, int, int, int]:
            total = sum(err_map.values())
            e429 = 0
            enoimg = 0
            eother = 0
            for msg, c in err_map.items():
                m = msg.lower()
                if "error code: 429" in m or "rate limit" in m:
                    e429 += c
                elif "no image_generation_call result returned" in m:
                    enoimg += c
                else:
                    eother += c
            return total, e429, enoimg, eother

        def det_cost_per_1k_from_summary() -> float:
            # Prefer status.json (most up-to-date for queue runs), then run_summary.json, else default constant.
            sp = run_dir / "status.json"
            if sp.exists():
                with contextlib.suppress(Exception):
                    s = json.loads(sp.read_text(encoding="utf-8"))
                    dt_total = int((s.get("results") or {}).get("detection_tokens_total") or 0)
                    dc_total = float((s.get("estimated_costs") or {}).get("detection_cost_usd") or 0.0)
                    if dt_total > 0 and dc_total > 0:
                        return dc_total * 1000.0 / dt_total
            if has_summary:
                est = run_summary.get("estimated_costs") or {}
                dt_total = int((run_summary.get("outputs") or {}).get("detection_tokens_total") or 0)
                dc_total = float(est.get("detection_cost_usd") or 0.0)
                if dt_total > 0 and dc_total > 0:
                    return dc_total * 1000.0 / dt_total
            return 0.00015

        det_cost_per_1k = det_cost_per_1k_from_summary()

        def val_str(v: Any) -> str:
            return "" if v is None else str(v)

        run_level_common = {
            "run_name": run_name,
            "dataset_path": val_str(run_cfg.get("dataset_path")),
            "selection_mode": val_str(run_cfg.get("selection_mode")),
            "max_images_per_chart": val_str(run_cfg.get("max_images_per_chart")),
            "images_per_group": val_str(run_cfg.get("images_per_group")),
            "strict_sequential": strict_seq,
            "workers": val_str(run_cfg.get("workers")),
            "mode": val_str(run_cfg.get("mode")),
            "model_detect": val_str(run_cfg.get("model_detect")),
            "model_image": val_str(run_cfg.get("model_image")),
            "image_tool_model": val_str(run_cfg.get("image_tool_model")),
            "image_quality": val_str(run_cfg.get("image_quality")),
            "zero_cost_usd": fmt_decimal_it(float(run_cfg.get("zero_cost_usd") or 0.0), 5)
            if run_cfg.get("zero_cost_usd") is not None
            else "",
            "three_cost_usd": fmt_decimal_it(float(run_cfg.get("three_cost_usd") or 0.0), 5)
            if run_cfg.get("three_cost_usd") is not None
            else "",
            "session_started_at": started_at,
            "session_ended_at": ended_at,
            "elapsed_hhmmss": elapsed,
        }

        def add_scope(scope: str, win: Window | None):
            # Aggregations: prefer queue DB when available; fall back to CSV.
            if queue_db is not None:
                final_outputs, outputs_cost, groups, unique_jobs, uniq_src, det_toks = aggregate_queue_results(
                    queue_db, run_name, window=win
                )
                err_map = aggregate_queue_errors(queue_db, run_name, window=win) or aggregate_errors(run_dir, window=win)
            else:
                final_outputs, outputs_cost, groups = aggregate_results(run_dir, window=win)
                err_map = aggregate_errors(run_dir, window=win)
                unique_jobs, det_toks = detection_tokens_dedup(run_dir, window=win)
                uniq_src = unique_source_images(run_dir, window=win)
            err_total, err_429, err_noimg, err_other = err_class_counts(err_map)

            # Derive method counts.
            zero_cnt = 0
            three_cnt = 0
            for (_cat, _chart, method), (cnt, _cost) in groups.items():
                if method == "zero":
                    zero_cnt += cnt
                elif method == "three":
                    three_cnt += cnt

            gen_images = zero_cnt + 3 * three_cnt
            det_cost = (det_toks / 1000.0) * det_cost_per_1k
            total_cost = outputs_cost + det_cost

            mega_rows.append(
                {
                    **run_level_common,
                    "scope": scope,
                    "record_type": "run",
                    "category": "",
                    "chart": "",
                    "method": "",
                    "final_outputs": str(final_outputs),
                    "zero_final_outputs": str(zero_cnt),
                    "three_final_outputs": str(three_cnt),
                    "generated_images_est": str(gen_images),
                    "unique_jobs": str(unique_jobs),
                    "unique_source_images": str(uniq_src),
                    "detection_tokens": str(det_toks),
                    "detection_cost_usd": fmt_decimal_it(det_cost, 2),
                    "outputs_cost_usd": fmt_decimal_it(outputs_cost, 2),
                    "estimated_total_cost_usd": fmt_decimal_it(total_cost, 2),
                    "estimated_cost_per_final_output_usd": fmt_decimal_it((total_cost / final_outputs) if final_outputs else 0.0, 6),
                    "error_total": str(err_total),
                    "error_429": str(err_429),
                    "error_no_image_call": str(err_noimg),
                    "error_other": str(err_other),
                }
            )

            for (cat, chart, method), (cnt, cost) in sorted(groups.items()):
                mega_rows.append(
                    {
                        **run_level_common,
                        "scope": scope,
                        "record_type": "cell",
                        "category": cat,
                        "chart": chart,
                        "method": method,
                        "final_outputs": str(cnt),
                        "zero_final_outputs": "",
                        "three_final_outputs": "",
                        "generated_images_est": "",
                        "unique_jobs": "",
                        "unique_source_images": "",
                        "detection_tokens": "",
                        "detection_cost_usd": "",
                        "outputs_cost_usd": fmt_decimal_it(cost, 2),
                        "estimated_total_cost_usd": "",
                        "estimated_cost_per_final_output_usd": fmt_decimal_it((cost / cnt) if cnt else 0.0, 6),
                        "error_total": "",
                        "error_429": "",
                        "error_no_image_call": "",
                        "error_other": "",
                    }
                )

        add_scope("total", None)
        if window is not None:
            add_scope("session", window)

    # Write summary_runs_it.csv
    summary_path = out_dir / "summary_runs_it.csv"
    with summary_path.open("w", encoding="utf-8", newline="") as f:
        fields = [
            "run_name",
            "started_at",
            "ended_at",
            "elapsed_hhmmss",
            "workers",
            "mode",
            "images_per_group",
            "strict_sequential",
            "total_final_outputs",
            "total_generated_images",
            "error_rows",
            "detection_tokens_total",
            "estimated_total_cost_usd",
            "estimated_cost_per_final_output_usd",
            "estimated_cost_per_generated_image_usd",
        ]
        w = csv.DictWriter(f, fieldnames=fields, delimiter=";")
        w.writeheader()
        w.writerows(summary_rows)

    # Write breakdown_cat_method_it.csv (counts only; by category + by chart)
    breakdown_path = out_dir / "breakdown_cat_method_it.csv"
    with breakdown_path.open("w", encoding="utf-8", newline="") as f:
        fields = ["run_name", "scope", "dimension", "key", "zero", "three", "total"]
        w = csv.DictWriter(f, fieldnames=fields, delimiter=";")
        w.writeheader()
        w.writerows(breakdown_rows)

    # Write errors_summary_it.csv
    errors_path = out_dir / "errors_summary_it.csv"
    with errors_path.open("w", encoding="utf-8", newline="") as f:
        fields = ["run_name", "scope", "count", "error"]
        w = csv.DictWriter(f, fieldnames=fields, delimiter=";")
        w.writeheader()
        w.writerows(errors_rows)

    mega_path = out_dir / "mega_all_runs_finegrained_it.csv"
    with mega_path.open("w", encoding="utf-8", newline="") as f:
        mega_fields = [
            "run_name",
            "scope",
            "record_type",
            "session_started_at",
            "session_ended_at",
            "elapsed_hhmmss",
            "dataset_path",
            "selection_mode",
            "max_images_per_chart",
            "images_per_group",
            "strict_sequential",
            "workers",
            "mode",
            "model_detect",
            "model_image",
            "image_tool_model",
            "image_quality",
            "zero_cost_usd",
            "three_cost_usd",
            "category",
            "chart",
            "method",
            "final_outputs",
            "zero_final_outputs",
            "three_final_outputs",
            "generated_images_est",
            "unique_jobs",
            "unique_source_images",
            "detection_tokens",
            "detection_cost_usd",
            "outputs_cost_usd",
            "estimated_total_cost_usd",
            "estimated_cost_per_final_output_usd",
            "error_total",
            "error_429",
            "error_no_image_call",
            "error_other",
        ]
        w = csv.DictWriter(f, fieldnames=mega_fields, delimiter=";")
        w.writeheader()
        w.writerows(mega_rows)

    # One-sheet export: merge mega + breakdown + error messages into a single wide table.
    one_sheet_path = out_dir / "one_sheet_all_it.csv"
    one_fields = list(mega_fields) + [
        "breakdown_dimension",
        "breakdown_key",
        "breakdown_zero",
        "breakdown_three",
        "breakdown_total",
        "error_message",
        "error_count",
    ]
    blank = {k: "" for k in one_fields}
    one_rows: list[dict[str, str]] = []

    for r in mega_rows:
        row = dict(blank)
        row.update(r)
        one_rows.append(row)

    for b in breakdown_rows:
        row = dict(blank)
        row["run_name"] = b.get("run_name", "")
        row["scope"] = b.get("scope", "")
        row["record_type"] = "breakdown"
        row["breakdown_dimension"] = b.get("dimension", "")
        row["breakdown_key"] = b.get("key", "")
        row["breakdown_zero"] = b.get("zero", "")
        row["breakdown_three"] = b.get("three", "")
        row["breakdown_total"] = b.get("total", "")
        one_rows.append(row)

    for e in errors_rows:
        row = dict(blank)
        row["run_name"] = e.get("run_name", "")
        row["scope"] = e.get("scope", "")
        row["record_type"] = "error_message"
        row["error_message"] = e.get("error", "")
        row["error_count"] = e.get("count", "")
        one_rows.append(row)

    with one_sheet_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=one_fields, delimiter=";")
        w.writeheader()
        w.writerows(one_rows)
    print(f"Wrote: {one_sheet_path}")

    # Optional: per-run detailed breakdown (cost + counts) for total vs session window.
    if args.run_name:
        run_dir = bulk_runs_dir / args.run_name
        if not run_dir.exists():
            raise SystemExit(f"Run not found: {run_dir}")

        run_cfg = load_json(run_dir / "run_config.json") if (run_dir / "run_config.json").exists() else {}
        has_summary = (run_dir / "run_summary.json").exists()
        run_summary: Dict[str, Any] = load_json(run_dir / "run_summary.json") if has_summary else {}
        queue_db = find_queue_db(run_dir, run_cfg)
        w = pick_session_window(run_dir, run_summary, run_cfg)

        if queue_db is not None:
            total_rows, total_cost, total_groups, total_unique_jobs, total_unique_sources, total_det_tokens = aggregate_queue_results(
                queue_db, args.run_name, window=None
            )
            if w is not None:
                sess_rows, sess_cost, sess_groups, sess_unique_jobs, sess_unique_sources, sess_det_tokens = (
                    aggregate_queue_results(queue_db, args.run_name, window=w)
                )
            else:
                sess_rows, sess_cost, sess_groups, sess_unique_jobs, sess_unique_sources, sess_det_tokens = (
                    0,
                    0.0,
                    {},
                    0,
                    0,
                    0,
                )
        else:
            total_rows, total_cost, total_groups = aggregate_results(run_dir, window=None)
            if w is not None:
                sess_rows, sess_cost, sess_groups = aggregate_results(run_dir, window=w)
                sess_unique_jobs, sess_det_tokens = detection_tokens_dedup(run_dir, window=w)
                sess_unique_sources = unique_source_images(run_dir, window=w)
            else:
                sess_rows, sess_cost, sess_groups, sess_unique_jobs, sess_det_tokens, sess_unique_sources = 0, 0.0, {}, 0, 0, 0

        # Infer detection cost per 1k: prefer status.json (queue), else run_summary, else default.
        det_cost_per_1k = 0.00015
        sp = run_dir / "status.json"
        if sp.exists():
            with contextlib.suppress(Exception):
                s = json.loads(sp.read_text(encoding="utf-8"))
                dt_total = int((s.get("results") or {}).get("detection_tokens_total") or 0)
                dc_total = float((s.get("estimated_costs") or {}).get("detection_cost_usd") or 0.0)
                if dt_total > 0 and dc_total > 0:
                    det_cost_per_1k = dc_total * 1000.0 / dt_total
        elif has_summary:
            est = run_summary.get("estimated_costs") or {}
            dt_total = int((run_summary.get("outputs") or {}).get("detection_tokens_total") or 0)
            dc_total = float(est.get("detection_cost_usd") or 0.0)
            if dt_total > 0 and dc_total > 0:
                det_cost_per_1k = dc_total * 1000.0 / dt_total

        sess_det_cost = (sess_det_tokens / 1000.0) * det_cost_per_1k
        sess_total_cost = sess_cost + sess_det_cost

        # Session breakdown helpers (counts + cost) by method and by (method, category).
        sess_method_counts: Dict[str, int] = {}
        sess_method_costs: Dict[str, float] = {}
        sess_cat_counts: Dict[Tuple[str, str], int] = {}
        sess_cat_costs: Dict[Tuple[str, str], float] = {}
        sess_categories: set[str] = set()
        for (cat, _chart, method), (cnt, cost) in sess_groups.items():
            sess_categories.add(cat)
            sess_method_counts[method] = sess_method_counts.get(method, 0) + cnt
            sess_method_costs[method] = sess_method_costs.get(method, 0.0) + cost
            k = (method, cat)
            sess_cat_counts[k] = sess_cat_counts.get(k, 0) + cnt
            sess_cat_costs[k] = sess_cat_costs.get(k, 0.0) + cost

        detail_path = out_dir / f"run_{args.run_name}_by_cat_chart_method_it.csv"
        with detail_path.open("w", encoding="utf-8", newline="") as f:
            fields = [
                "run_name",
                "scope",
                "category",
                "chart",
                "method",
                "final_outputs",
                "estimated_cost_usd",
                "estimated_cost_per_output_usd",
            ]
            wr = csv.DictWriter(f, fieldnames=fields, delimiter=";")
            wr.writeheader()
            for scope, groups in (("total", total_groups), ("session", sess_groups)):
                for (cat, chart, method), (cnt, cost) in sorted(groups.items()):
                    wr.writerow(
                        {
                            "run_name": args.run_name,
                            "scope": scope,
                            "category": cat,
                            "chart": chart,
                            "method": method,
                            "final_outputs": str(cnt),
                            "estimated_cost_usd": fmt_decimal_it(cost, 2),
                            "estimated_cost_per_output_usd": fmt_decimal_it((cost / cnt) if cnt else 0.0, 6),
                        }
                    )

        # Convenience exports to avoid accidental double-counting by summing both scopes.
        detail_total_path = out_dir / f"run_{args.run_name}_by_cat_chart_method_TOTAL_it.csv"
        with detail_total_path.open("w", encoding="utf-8", newline="") as f:
            fields = [
                "run_name",
                "category",
                "chart",
                "method",
                "final_outputs",
                "estimated_cost_usd",
                "estimated_cost_per_output_usd",
            ]
            wr = csv.DictWriter(f, fieldnames=fields, delimiter=";")
            wr.writeheader()
            for (cat, chart, method), (cnt, cost) in sorted(total_groups.items()):
                wr.writerow(
                    {
                        "run_name": args.run_name,
                        "category": cat,
                        "chart": chart,
                        "method": method,
                        "final_outputs": str(cnt),
                        "estimated_cost_usd": fmt_decimal_it(cost, 2),
                        "estimated_cost_per_output_usd": fmt_decimal_it((cost / cnt) if cnt else 0.0, 6),
                    }
                )

        detail_session_path = out_dir / f"run_{args.run_name}_by_cat_chart_method_SESSION_it.csv"
        with detail_session_path.open("w", encoding="utf-8", newline="") as f:
            fields = [
                "run_name",
                "category",
                "chart",
                "method",
                "final_outputs",
                "estimated_cost_usd",
                "estimated_cost_per_output_usd",
            ]
            wr = csv.DictWriter(f, fieldnames=fields, delimiter=";")
            wr.writeheader()
            for (cat, chart, method), (cnt, cost) in sorted(sess_groups.items()):
                wr.writerow(
                    {
                        "run_name": args.run_name,
                        "category": cat,
                        "chart": chart,
                        "method": method,
                        "final_outputs": str(cnt),
                        "estimated_cost_usd": fmt_decimal_it(cost, 2),
                        "estimated_cost_per_output_usd": fmt_decimal_it((cost / cnt) if cnt else 0.0, 6),
                    }
                )

        session_path = out_dir / f"run_{args.run_name}_session_overview_it.csv"
        with session_path.open("w", encoding="utf-8", newline="") as f:
            # Keep a stable column order for common categories, and then append any unexpected ones.
            preferred_cats = ["DELETE", "EDIT", "GENERATE"]
            extra_cats = sorted([c for c in sess_categories if c not in preferred_cats])
            cats_order = [c for c in preferred_cats if c in sess_categories] + extra_cats

            fields = [
                "run_name",
                "session_started_at",
                "session_ended_at",
                "session_final_outputs",
                "session_outputs_cost_usd",
                "session_unique_jobs",
                "session_unique_source_images",
                "session_detection_tokens",
                "session_detection_cost_usd",
                "session_estimated_total_cost_usd",
                "session_estimated_cost_per_output_usd",  # total/outputs
                "session_zero_final_outputs",
                "session_zero_cost_usd",
                "session_three_final_outputs",
                "session_three_cost_usd",
            ]
            for cat in cats_order:
                fields.append(f"session_zero_{cat}_final_outputs")
                fields.append(f"session_three_{cat}_final_outputs")
                fields.append(f"session_zero_{cat}_cost_usd")
                fields.append(f"session_three_{cat}_cost_usd")

            wr = csv.DictWriter(f, fieldnames=fields, delimiter=";")
            wr.writeheader()
            row: Dict[str, str] = {
                "run_name": args.run_name,
                "session_started_at": (w.start.isoformat() if w is not None else ""),
                "session_ended_at": (w.end.isoformat() if w is not None else ""),
                "session_final_outputs": str(sess_rows),
                "session_outputs_cost_usd": fmt_decimal_it(sess_cost, 2),
                "session_unique_jobs": str(sess_unique_jobs),
                "session_unique_source_images": str(sess_unique_sources),
                "session_detection_tokens": str(sess_det_tokens),
                "session_detection_cost_usd": fmt_decimal_it(sess_det_cost, 2),
                "session_estimated_total_cost_usd": fmt_decimal_it(sess_total_cost, 2),
                "session_estimated_cost_per_output_usd": fmt_decimal_it(
                    (sess_total_cost / sess_rows) if sess_rows else 0.0, 6
                ),
                "session_zero_final_outputs": str(sess_method_counts.get("zero", 0)),
                "session_zero_cost_usd": fmt_decimal_it(sess_method_costs.get("zero", 0.0), 2),
                "session_three_final_outputs": str(sess_method_counts.get("three", 0)),
                "session_three_cost_usd": fmt_decimal_it(sess_method_costs.get("three", 0.0), 2),
            }
            for cat in cats_order:
                row[f"session_zero_{cat}_final_outputs"] = str(sess_cat_counts.get(("zero", cat), 0))
                row[f"session_three_{cat}_final_outputs"] = str(sess_cat_counts.get(("three", cat), 0))
                row[f"session_zero_{cat}_cost_usd"] = fmt_decimal_it(sess_cat_costs.get(("zero", cat), 0.0), 2)
                row[f"session_three_{cat}_cost_usd"] = fmt_decimal_it(sess_cat_costs.get(("three", cat), 0.0), 2)
            wr.writerow(row)

        # Session errors (top 50).
        if queue_db is not None and w is not None:
            sess_errs = aggregate_queue_errors(queue_db, args.run_name, window=w) or aggregate_errors(run_dir, window=w)
        elif w is not None:
            sess_errs = aggregate_errors(run_dir, window=w)
        else:
            sess_errs = {}
        sess_err_path = out_dir / f"run_{args.run_name}_session_errors_top_it.csv"
        with sess_err_path.open("w", encoding="utf-8", newline="") as f:
            fields = ["run_name", "scope", "count", "error"]
            wr = csv.DictWriter(f, fieldnames=fields, delimiter=";")
            wr.writeheader()
            for msg, c in list(sess_errs.items())[:50]:
                wr.writerow({"run_name": args.run_name, "scope": "session", "count": str(c), "error": msg})

    print(f"Wrote: {summary_path}")
    print(f"Wrote: {breakdown_path}")
    print(f"Wrote: {errors_path}")
    print(f"Wrote: {mega_path}")
    if args.run_name:
        print(f"Wrote: {out_dir / f'run_{args.run_name}_by_cat_chart_method_it.csv'}")
        print(f"Wrote: {out_dir / f'run_{args.run_name}_by_cat_chart_method_TOTAL_it.csv'}")
        print(f"Wrote: {out_dir / f'run_{args.run_name}_by_cat_chart_method_SESSION_it.csv'}")
        print(f"Wrote: {out_dir / f'run_{args.run_name}_session_overview_it.csv'}")
        print(f"Wrote: {out_dir / f'run_{args.run_name}_session_errors_top_it.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
