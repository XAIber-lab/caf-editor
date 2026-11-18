import argparse
import base64
import contextlib
import csv
import json
import math
import io
import os
import random
import re
import shutil
import socket
import secrets
import sqlite3
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Dict, List, Tuple

from dotenv import load_dotenv
from openai import OpenAI, BadRequestError
from PIL import Image, ImageFilter
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse


CHART_TYPES = ["pie", "scatter", "line", "bar"]
CATEGORIES = ["DELETE", "EDIT", "GENERATE"]
CELLS = [(category, chart) for category in CATEGORIES for chart in CHART_TYPES]
CHART_UNITS = {
    "pie": "slices",
    "scatter": "points",
    "line": "lines",
    "bar": "bars",
}

CSV_APPEND_LOCK = threading.Lock()
STATUS_WRITE_LOCK = threading.Lock()

# Image model options (OpenAI API, verified on 2026-03-02 from models+pricing docs):
# - gpt-image-1.5
# - gpt-image-1
# - gpt-image-1-mini
# - dall-e-3
# - dall-e-2
#
# Generation price hints at 1024x1024 (USD/image, docs snapshot 2026-03-02):
# - gpt-image-1.5:                      low 0.009, medium 0.034, high 0.133
# - gpt-image-1:                          low 0.011, medium 0.042, high 0.167
# - gpt-image-1-mini:                     low 0.005, medium 0.011, high 0.036
# - dall-e-3:                             standard 0.040 (hd has different pricing)
# - dall-e-2:                             standard 0.020


@dataclass
class PlanStats:
    budget_usd: float
    zero_cost_usd: float
    three_cost_usd: float
    cell_pair_cost_usd: float
    round_cost_usd: float
    budget_limited_rounds: int
    target_limited_rounds: int
    max_full_rounds: int
    total_zero_experiments: int
    total_three_experiments: int
    total_experiments: int
    estimated_spend_usd: float
    leftover_usd: float
    target_images_per_group: int
    limit_reason: str


def log_step(message: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] [bulk] {message}", flush=True)


def build_client() -> OpenAI:
    return OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        project=os.getenv("OPENAI_PROJECT_ID"),
        organization=os.getenv("OPENAI_ORG_ID"),
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Safe bulk runner for zero-shot and three-shot chart editing experiments. "
            "Default mode is plan-only (no API call)."
        )
    )

    parser.add_argument("--dataset-path", default="filtered_dataset")
    parser.add_argument("--prompt-book", default="prompt_book.json")
    parser.add_argument("--output-root", default="bulk_runs")
    parser.add_argument("--run-name", default="")
    parser.add_argument("--manifest-path", default="")
    parser.add_argument(
        "--mode",
        choices=["legacy", "queue"],
        default="legacy",
        help=(
            "Execution engine. 'legacy' is the original single-thread loop with state.json. "
            "'queue' uses a persistent SQLite work queue (safe resume + parallel workers)."
        ),
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Parallel workers (threads). If >1, --mode is forced to 'queue'.",
    )
    parser.add_argument(
        "--queue-db",
        default="",
        help="SQLite queue DB path (queue mode). Default: <run_dir>/work_queue.sqlite",
    )
    parser.add_argument(
        "--refresh-prompts",
        action="store_true",
        help=(
            "Queue mode only: clear cached base/three prompts for incomplete jobs so they are regenerated from the "
            "current --prompt-book (useful after editing prompt templates)."
        ),
    )
    parser.add_argument(
        "--max-job-attempts",
        type=int,
        default=20,
        help="Max attempts per job in queue mode (job-level).",
    )
    parser.add_argument(
        "--retry-error-jobs",
        action="store_true",
        help="Also retry jobs in status=error (queue mode).",
    )
    parser.add_argument(
        "--requeue-stale-minutes",
        type=int,
        default=180,
        help="Requeue running jobs older than this (queue mode, on startup).",
    )
    parser.add_argument(
        "--status-every-seconds",
        type=float,
        default=30.0,
        help="Write <run_dir>/status.json every N seconds (queue mode). Use 0 to disable.",
    )
    parser.add_argument(
        "--serve-status",
        action="store_true",
        help="Serve a token-protected dashboard over HTTP (queue mode) to monitor from phone.",
    )
    parser.add_argument(
        "--serve-bind",
        default="0.0.0.0",
        help="Bind address for status server, e.g. 0.0.0.0 (LAN) or 127.0.0.1 (local only).",
    )
    parser.add_argument("--status-port", type=int, default=8000)
    parser.add_argument(
        "--status-token",
        default="",
        help="Optional shared secret token for the dashboard URL. If empty, a random token is generated.",
    )
    parser.add_argument(
        "--selection-mode",
        choices=["quality", "random", "all"],
        default="random",
        help="How to build the per-chart manifest. 'quality' can be very slow on large datasets.",
    )
    parser.add_argument(
        "--strict-sequential",
        action="store_true",
        help=(
            "Do not wrap around the manifest when the requested position exceeds available images. "
            "This prevents reprocessing the same images when extending runs; cells that run out of images are skipped."
        ),
    )
    parser.add_argument(
        "--round-start",
        type=int,
        default=None,
        help=(
            "Queue mode: starting round/position offset into the per-chart manifest. "
            "Example: --round-start 1200 continues from the 1201st image per chart in strict-sequential runs."
        ),
    )
    parser.add_argument(
        "--continue-from-run",
        default="",
        help=(
            "Queue mode convenience: continue from the next unseen manifest position of a previous run. "
            "Value can be a run name under --output-root, or a path to a run directory. "
            "If set, defaults to: --strict-sequential, --manifest-path <prev>/manifest.json, "
            "and --round-start <prev_round_start + prev_planned_full_rounds> unless you override them."
        ),
    )
    parser.add_argument("--max-images-per-chart", type=int, default=2000)
    parser.add_argument(
        "--images-per-group",
        type=int,
        default=0,
        help=(
            "Target images per (category, chart, method) group. "
            "Example: 10 means 10 zero-shot + 10 three-shot for each category/chart cell. "
            "Use 0 to run only with budget guard."
        ),
    )
    parser.add_argument("--seed", type=int, default=42)

    parser.add_argument("--budget-usd", type=float, default=5000.0)
    parser.add_argument("--zero-cost-usd", type=float, default=0.04167)
    parser.add_argument("--three-cost-usd", type=float, default=-1.0)
    parser.add_argument("--three-multiplier", type=float, default=3.0)

    parser.add_argument("--model-detect", default="gpt-4o-mini")
    parser.add_argument(
        "--model-image",
        default="gpt-image-1.5",
        help="Image model: gpt-image-1.5 | gpt-image-1 | gpt-image-1-mini | dall-e-3 | dall-e-2",
    )
    parser.add_argument(
        "--model-image-size",
        default="1024x1024",
        help="Image output size in WxH format (e.g. 1024x1024, 1536x1024).",
    )
    parser.add_argument(
        "--fallback-image-model",
        default="dall-e-2",
        help="Fallback model if primary model is rejected for image edits by project policy.",
    )
    parser.add_argument(
        "--image-tool-model",
        default="gpt-4.1-mini",
        help="Responses model used to run the image_generation tool.",
    )
    parser.add_argument(
        "--image-quality",
        default="medium",
        choices=["low", "medium", "high", "auto"],
        help="Quality passed to the image_generation tool.",
    )
    parser.add_argument("--detect-cost-per-1k", type=float, default=0.00015)
    parser.add_argument("--max-retries", type=int, default=4)
    parser.add_argument("--retry-base-seconds", type=float, default=2.0)

    parser.add_argument("--execute", action="store_true")
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip interactive Y/N confirmation before execution.",
    )
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Allow writing into an existing run directory without --resume.",
    )
    return parser.parse_args()


def ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


def unix_now() -> int:
    return int(time.time())


def atomic_write_json(path: Path, payload: dict):
    ensure_dir(path.parent)
    with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8", dir=str(path.parent)) as tmp:
        json.dump(payload, tmp, indent=2, ensure_ascii=False)
        tmp.flush()
        os.fsync(tmp.fileno())
        temp_name = tmp.name
    os.replace(temp_name, path)


def atomic_write_text(path: Path, text: str):
    ensure_dir(path.parent)
    with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8", dir=str(path.parent)) as tmp:
        tmp.write(text)
        tmp.flush()
        os.fsync(tmp.fileno())
        temp_name = tmp.name
    os.replace(temp_name, path)


def file_exists_nonempty(path: Path, min_bytes: int = 32) -> bool:
    try:
        return path.exists() and path.stat().st_size >= min_bytes
    except OSError:
        return False


def try_relpath(root_dir: Path, path_str: str) -> str | None:
    if not path_str:
        return None
    try:
        root_resolved = root_dir.resolve()
        p = Path(path_str)
        resolved = p.resolve() if p.is_absolute() else (root_resolved / p).resolve()
        rel = resolved.relative_to(root_resolved)
        return rel.as_posix()
    except Exception:
        return None


def append_csv_row(path: Path, fieldnames: List[str], row: dict):
    ensure_dir(path.parent)
    with CSV_APPEND_LOCK:
        file_exists = path.exists()
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            writer.writerow(row)
            f.flush()
            os.fsync(f.fileno())


def load_prompt_book(prompt_book_path: Path) -> dict:
    with open(prompt_book_path, "r", encoding="utf-8") as f:
        prompts = json.load(f)
    return prompts


def safe_int(value, default_value: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default_value


def parse_json_object(text: str) -> dict:
    if not text:
        return {}
    payload = text.strip()
    try:
        return json.loads(payload)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", payload, flags=re.DOTALL)
        if not match:
            return {}
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return {}


def encode_image(path: Path) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def parse_size(size_str: str) -> Tuple[int, int]:
    match = re.match(r"^(\d+)x(\d+)$", size_str)
    if not match:
        raise ValueError(f"Invalid model image size: {size_str}. Expected WxH, e.g. 1024x1024.")
    return int(match.group(1)), int(match.group(2))


def resample_filter():
    if hasattr(Image, "Resampling"):
        return Image.Resampling.LANCZOS
    return Image.LANCZOS


def prepare_padded_input(image_path: Path, target_size: Tuple[int, int]) -> Tuple[Path, dict]:
    target_w, target_h = target_size
    with Image.open(image_path) as img:
        src_w, src_h = img.size
        rgba = img.convert("RGBA")

        scale = min(target_w / src_w, target_h / src_h)
        fit_w = max(1, int(round(src_w * scale)))
        fit_h = max(1, int(round(src_h * scale)))

        resized = rgba.resize((fit_w, fit_h), resample_filter())
        canvas = Image.new("RGBA", (target_w, target_h), (255, 255, 255, 255))
        left = (target_w - fit_w) // 2
        top = (target_h - fit_h) // 2
        canvas.paste(resized, (left, top))

        with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
            canvas.save(tmp.name, format="PNG")

        metadata = {
            "original_size": (src_w, src_h),
            "crop_box": (left, top, left + fit_w, top + fit_h),
            "target_size": (target_w, target_h),
        }
        return Path(tmp.name), metadata


def restore_original_aspect(edited_png_bytes: bytes, metadata: dict, output_path: Path):
    with Image.open(io.BytesIO(edited_png_bytes)) as edited_img:
        rgba = edited_img.convert("RGBA")
        left, top, right, bottom = metadata["crop_box"]
        cropped = rgba.crop((left, top, right, bottom))
        out_w, out_h = metadata["original_size"]
        restored = cropped.resize((out_w, out_h), resample_filter())
        ensure_dir(output_path.parent)
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=output_path.suffix,
            dir=str(output_path.parent),
        ) as tmp:
            tmp_path = Path(tmp.name)

        try:
            restored.save(tmp_path, format="PNG")
            with open(tmp_path, "r+b") as f:
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, output_path)
        finally:
            with contextlib.suppress(Exception):
                if tmp_path.exists():
                    tmp_path.unlink()


def extract_image_b64_from_response(response) -> str:
    for item in getattr(response, "output", []) or []:
        if getattr(item, "type", None) == "image_generation_call":
            result = getattr(item, "result", None)
            if result:
                return result
    raise RuntimeError("No image_generation_call result returned by Responses API.")


def edit_with_responses_tool(
    client: OpenAI,
    image_path: Path,
    prompt: str,
    image_model: str,
    image_size: str,
    image_tool_model: str,
    image_quality: str,
) -> str:
    image_b64 = encode_image(image_path)
    response = client.responses.create(
        model=image_tool_model,
        tools=[
            {
                "type": "image_generation",
                "action": "edit",
                "model": image_model,
                "size": image_size,
                "output_format": "png",
                "quality": image_quality,
            }
        ],
        input=[
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": prompt},
                    {"type": "input_image", "image_url": f"data:image/png;base64,{image_b64}"},
                ],
            }
        ],
    )
    return extract_image_b64_from_response(response)


def edit_with_legacy_images_endpoint(
    client: OpenAI,
    image_path: Path,
    prompt: str,
    image_model: str,
    image_size: str,
) -> str:
    with open(image_path, "rb") as f:
        result = client.images.edit(
            model=image_model,
            prompt=prompt,
            image=f,
            size=image_size,
            response_format="b64_json",
        )
    return result.data[0].b64_json


def call_with_retry(fn, max_retries: int, base_seconds: float):
    last_exc = None
    for attempt in range(max_retries + 1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if attempt == max_retries:
                break
            sleep_seconds = base_seconds * (2**attempt) + random.uniform(0, 1)
            time.sleep(sleep_seconds)
    raise last_exc


def detect_structure(
    client: OpenAI,
    image_path: Path,
    chart: str,
    model_detect: str,
    max_retries: int,
    retry_base_seconds: float,
) -> Dict[str, int]:
    log_step(f"Detection start | chart={chart} | image={image_path.name}")
    image_b64 = encode_image(image_path)
    unit = CHART_UNITS[chart]

    def _call():
        return client.responses.create(
            model=model_detect,
            input=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": (
                                f"Analyze this {chart} chart and return only valid JSON with keys: "
                                '"total_elements", "target_id". '
                                f'"total_elements" is the number of {unit}. '
                                '"target_id" must be an integer between 1 and total_elements. '
                                "If uncertain, provide your best estimate."
                            ),
                        },
                        {"type": "input_image", "image_url": f"data:image/png;base64,{image_b64}"},
                    ],
                }
            ],
        )

    response = call_with_retry(_call, max_retries=max_retries, base_seconds=retry_base_seconds)
    parsed = parse_json_object(response.output_text)
    tokens = response.usage.total_tokens if response.usage else 0

    total_elements = safe_int(parsed.get("total_elements"), 1)
    target_id = safe_int(parsed.get("target_id"), 1)

    total_elements = max(total_elements, 1)
    target_id = max(min(target_id, total_elements), 1)
    log_step(
        f"Detection done | chart={chart} | tokens={tokens} | total_elements={total_elements} | target_id={target_id}"
    )
    return {
        "total_elements": total_elements,
        "target_id": target_id,
        "detection_tokens": tokens,
    }


def edit_image_once(
    client: OpenAI,
    image_path: Path,
    prompt: str,
    output_path: Path,
    model_image: str,
    model_image_size: str,
    fallback_image_model: str,
    image_tool_model: str,
    image_quality: str,
    max_retries: int,
    retry_base_seconds: float,
):
    target_size = parse_size(model_image_size)
    temp_input_path, metadata = prepare_padded_input(image_path, target_size)
    log_step(
        f"Preprocess done | source={image_path.name} | original={metadata['original_size']} | "
        f"target={metadata['target_size']} | crop_box={metadata['crop_box']}"
    )
    try:
        selected_model = model_image
        used_endpoint = "responses.image_generation"

        def _call_tool():
            return edit_with_responses_tool(
                client=client,
                image_path=temp_input_path,
                prompt=prompt,
                image_model=selected_model,
                image_size=model_image_size,
                image_tool_model=image_tool_model,
                image_quality=image_quality,
            )

        try:
            img_b64 = call_with_retry(_call_tool, max_retries=max_retries, base_seconds=retry_base_seconds)
        except BadRequestError as exc:
            msg = str(exc)
            should_fallback = (
                selected_model != fallback_image_model
                and f"Value must be '{fallback_image_model}'" in msg
            )
            if not should_fallback:
                raise
            log_step(
                f"Model '{selected_model}' not enabled for edit in this project. "
                f"Retry with fallback '{fallback_image_model}'."
            )
            req_id = getattr(exc, "request_id", None)
            if req_id:
                log_step(f"Fallback trigger request_id={req_id}")
            selected_model = fallback_image_model
            if selected_model.startswith("gpt-image-"):
                img_b64 = call_with_retry(_call_tool, max_retries=max_retries, base_seconds=retry_base_seconds)
                used_endpoint = "responses.image_generation"
            else:
                used_endpoint = "images.edit"

                def _call_legacy():
                    return edit_with_legacy_images_endpoint(
                        client=client,
                        image_path=temp_input_path,
                        prompt=prompt,
                        image_model=selected_model,
                        image_size=model_image_size,
                    )

                img_b64 = call_with_retry(_call_legacy, max_retries=max_retries, base_seconds=retry_base_seconds)
    finally:
        if temp_input_path.exists():
            temp_input_path.unlink()

    image_bytes = base64.b64decode(img_b64)
    restore_original_aspect(image_bytes, metadata, output_path)
    log_step(
        f"Postprocess done | output={output_path} | restored_size={metadata['original_size']} | "
        f"model_used={selected_model} | endpoint={used_endpoint}"
    )


def quality_score(image_path: Path) -> float:
    try:
        with Image.open(image_path) as img:
            gray = img.convert("L")
            width, height = gray.size
            total = width * height
            if total == 0:
                return -1.0

            hist = gray.histogram()
            mean = sum(i * hist[i] for i in range(256)) / total
            variance = sum(((i - mean) ** 2) * hist[i] for i in range(256)) / total
            std_norm = min(math.sqrt(max(variance, 0.0)) / 64.0, 1.0)

            entropy = 0.0
            for count in hist:
                if count == 0:
                    continue
                p = count / total
                entropy -= p * math.log2(p)
            entropy_norm = min(entropy / 8.0, 1.0)

            non_white_ratio = sum(hist[:245]) / total
            foreground_balance = 1.0 - min(abs(non_white_ratio - 0.25) / 0.25, 1.0)

            edges = gray.filter(ImageFilter.FIND_EDGES)
            edge_hist = edges.histogram()
            edge_energy = sum(i * edge_hist[i] for i in range(256)) / (255.0 * total)
            edge_energy = min(max(edge_energy, 0.0), 1.0)

            score = (
                0.35 * std_norm
                + 0.30 * entropy_norm
                + 0.20 * edge_energy
                + 0.15 * foreground_balance
            )
            return float(score)
    except Exception:  # noqa: BLE001
        return -1.0


def build_or_load_manifest(
    dataset_path: Path,
    manifest_path: Path,
    selection_mode: str,
    max_images_per_chart: int,
    seed: int,
    resume: bool,
) -> Dict[str, List[str]]:
    if resume and manifest_path.exists():
        with open(manifest_path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        normalized, changed = normalize_manifest_paths(loaded, dataset_path=dataset_path)
        if changed:
            atomic_write_json(manifest_path, normalized)
        return normalized

    rng = random.Random(seed)
    manifest: Dict[str, List[str]] = {}

    def sort_key(p: Path):
        # Prefer numeric ordering when filenames are numeric ids, e.g. 33962.png < 180524.png.
        stem = p.stem
        if stem.isdigit():
            return (0, int(stem), p.name.lower())
        return (1, stem.lower(), p.name.lower())

    for chart in CHART_TYPES:
        chart_dir = dataset_path / chart
        images = [p for p in chart_dir.glob("*.png") if p.is_file()]
        images.sort(key=sort_key)
        if not images:
            raise RuntimeError(f"No images found for chart type '{chart}' in {chart_dir}")

        if selection_mode == "all":
            selected = images
        elif selection_mode == "random":
            shuffled = images[:]
            rng.shuffle(shuffled)
            selected = shuffled
        else:
            scored = [(quality_score(path), path) for path in images]
            scored.sort(key=lambda x: x[0], reverse=True)
            selected = [path for _, path in scored]

        if max_images_per_chart > 0:
            selected = selected[:max_images_per_chart]
        if not selected:
            raise RuntimeError(f"Selection produced zero images for chart '{chart}'")

        # Store paths relative to dataset root so a run directory can be moved across machines.
        manifest[chart] = [path.relative_to(dataset_path).as_posix() for path in selected]

    atomic_write_json(manifest_path, manifest)
    return manifest


def normalize_manifest_paths(manifest: dict, dataset_path: Path) -> Tuple[Dict[str, List[str]], bool]:
    changed = False
    normalized: Dict[str, List[str]] = {}
    for chart in CHART_TYPES:
        items = manifest.get(chart, [])
        if not isinstance(items, list):
            raise RuntimeError(f"Invalid manifest format for chart '{chart}': expected list.")

        new_items: List[str] = []
        for item in items:
            if not isinstance(item, str):
                continue
            p = Path(item)
            if p.is_absolute():
                # If possible, convert absolute paths to dataset-relative paths.
                with contextlib.suppress(Exception):
                    rel = p.relative_to(dataset_path)
                    new_items.append(rel.as_posix())
                    changed = True
                    continue

                if not p.exists():
                    rel_guess = extract_relpath_from_absolute(p, chart=chart)
                    if rel_guess and (dataset_path / rel_guess).exists():
                        new_items.append(rel_guess.as_posix())
                        changed = True
                        continue

                new_items.append(item)
                continue

            normalized_item = p.as_posix()
            if normalized_item != item:
                changed = True
            new_items.append(normalized_item)

        normalized[chart] = new_items

    return normalized, changed


def extract_relpath_from_absolute(absolute_path: Path, chart: str) -> Path | None:
    parts = list(absolute_path.parts)
    for idx, part in enumerate(parts):
        if part.lower() == chart.lower():
            return Path(*parts[idx:])
    return None


def compute_plan(
    budget_usd: float,
    zero_cost_usd: float,
    three_cost_usd: float,
    target_images_per_group: int,
) -> PlanStats:
    cell_pair_cost = zero_cost_usd + three_cost_usd
    if cell_pair_cost <= 0:
        raise ValueError("Invalid costs: zero-cost + three-cost must be > 0.")
    round_cost = len(CELLS) * cell_pair_cost
    budget_limited_rounds = int(budget_usd // round_cost)
    target_limited_rounds = target_images_per_group if target_images_per_group > 0 else budget_limited_rounds
    max_full_rounds = min(budget_limited_rounds, target_limited_rounds)
    total_zero = max_full_rounds * len(CELLS)
    total_three = max_full_rounds * len(CELLS)
    total_experiments = total_zero + total_three
    estimated_spend = max_full_rounds * round_cost
    leftover = budget_usd - estimated_spend
    limit_reason = "target" if target_images_per_group > 0 and target_limited_rounds <= budget_limited_rounds else "budget"
    return PlanStats(
        budget_usd=budget_usd,
        zero_cost_usd=zero_cost_usd,
        three_cost_usd=three_cost_usd,
        cell_pair_cost_usd=cell_pair_cost,
        round_cost_usd=round_cost,
        budget_limited_rounds=budget_limited_rounds,
        target_limited_rounds=target_limited_rounds,
        max_full_rounds=max_full_rounds,
        total_zero_experiments=total_zero,
        total_three_experiments=total_three,
        total_experiments=total_experiments,
        estimated_spend_usd=estimated_spend,
        leftover_usd=leftover,
        target_images_per_group=target_images_per_group,
        limit_reason=limit_reason,
    )


def print_plan(plan: PlanStats):
    print("\n=== BULK PLAN ===")
    print(f"Budget USD: {plan.budget_usd:.2f}")
    print(f"Zero-shot average cost: {plan.zero_cost_usd:.6f}")
    print(f"Three-shot average cost: {plan.three_cost_usd:.6f}")
    print(f"Pair cost per cell (zero+three): {plan.cell_pair_cost_usd:.6f}")
    print(f"Cost per full round (12 cells): {plan.round_cost_usd:.6f}")
    print(f"Budget-limited max rounds: {plan.budget_limited_rounds}")
    if plan.target_images_per_group > 0:
        print(f"Target images per group: {plan.target_images_per_group}")
        print(f"Target-limited max rounds: {plan.target_limited_rounds}")
    print(f"Planned full rounds: {plan.max_full_rounds}")
    print(f"Primary plan limiter: {plan.limit_reason}")
    print(f"Total zero-shot experiments: {plan.total_zero_experiments}")
    print(f"Total three-shot experiments: {plan.total_three_experiments}")
    print(f"Total experiments: {plan.total_experiments}")
    print(f"Estimated spend: {plan.estimated_spend_usd:.2f}")
    print(f"Estimated leftover: {plan.leftover_usd:.2f}")
    print("=================\n")


def init_or_load_state(state_path: Path, run_name: str, plan: PlanStats, resume: bool) -> dict:
    if resume and state_path.exists():
        with open(state_path, "r", encoding="utf-8") as f:
            return json.load(f)

    state = {
        "run_name": run_name,
        "created_at": datetime.now().isoformat(),
        "budget_usd": plan.budget_usd,
        "zero_cost_usd": plan.zero_cost_usd,
        "three_cost_usd": plan.three_cost_usd,
        "spent_estimated_usd": 0.0,
        "round_index": 0,
        "cell_index": 0,
        "chart_positions": {f"{category}|{chart}": 0 for category, chart in CELLS},
        "counts": {
            f"{category}|{chart}|zero": 0 for category, chart in CELLS
        } | {
            f"{category}|{chart}|three": 0 for category, chart in CELLS
        },
        "inflight": None,
    }
    atomic_write_json(state_path, state)
    return state


def pick_image_at_position(
    manifest: Dict[str, List[str]], dataset_path: Path, chart: str, position: int
) -> Path:
    pool = manifest[chart]
    chosen = pool[position % len(pool)]
    chosen_path = Path(chosen)
    if chosen_path.is_absolute():
        return chosen_path
    # Dataset-relative (preferred) for portability across machines.
    return (dataset_path / chosen_path).resolve()


def resolve_source_image_path(dataset_path: Path, chart: str, source_relpath: str) -> Path:
    p = Path(source_relpath)
    if p.is_absolute():
        if p.exists():
            return p
        rel_guess = extract_relpath_from_absolute(p, chart=chart)
        if rel_guess:
            candidate = (dataset_path / rel_guess).resolve()
            if candidate.exists():
                return candidate
        return p
    return (dataset_path / p).resolve()


def safe_worker_id(prefix: str, index: int) -> str:
    host = socket.gethostname() or "host"
    host = re.sub(r"[^A-Za-z0-9_.-]+", "_", host)[:32]
    return f"{prefix}{index}@{host}:{os.getpid()}"


def open_queue_db(db_path: Path) -> sqlite3.Connection:
    ensure_dir(db_path.parent)
    conn = sqlite3.connect(str(db_path), timeout=30, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA busy_timeout=30000;")
    return conn


def init_queue_schema(conn: sqlite3.Connection):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS jobs (
            job_id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_name TEXT NOT NULL,
            category TEXT NOT NULL,
            chart TEXT NOT NULL,
            position INTEGER NOT NULL,
            round_index INTEGER NOT NULL,
            cell_index INTEGER NOT NULL,
            source_relpath TEXT NOT NULL,
            status TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            max_attempts INTEGER NOT NULL DEFAULT 2,
            created_at INTEGER NOT NULL,
            started_at INTEGER,
            updated_at INTEGER NOT NULL,
            worker_id TEXT,
            last_error TEXT,
            detection_json TEXT,
            base_prompt TEXT,
            three_prompt TEXT,
            zero_done INTEGER NOT NULL DEFAULT 0,
            zero_logged INTEGER NOT NULL DEFAULT 0,
            three_done INTEGER NOT NULL DEFAULT 0,
            three_logged INTEGER NOT NULL DEFAULT 0
        );
        """
    )
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_jobs_unique ON jobs(run_name, category, chart, position);"
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(run_name, status, updated_at);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_order ON jobs(run_name, round_index, cell_index);")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS results (
            result_id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL,
            method TEXT NOT NULL,
            row_json TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            UNIQUE(job_id, method),
            FOREIGN KEY(job_id) REFERENCES jobs(job_id) ON DELETE CASCADE
        );
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_results_created ON results(created_at);")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS job_errors (
            error_id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER,
            created_at INTEGER NOT NULL,
            run_name TEXT NOT NULL,
            round_index INTEGER NOT NULL,
            cell_index INTEGER NOT NULL,
            category TEXT NOT NULL,
            chart TEXT NOT NULL,
            error TEXT NOT NULL,
            FOREIGN KEY(job_id) REFERENCES jobs(job_id) ON DELETE SET NULL
        );
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_job_errors_created ON job_errors(created_at);")


def build_desired_jobs(
    run_name: str,
    plan: PlanStats,
    manifest: Dict[str, List[str]],
    max_attempts: int,
    strict_sequential: bool,
    round_start: int = 0,
) -> List[dict]:
    jobs: List[dict] = []
    now = unix_now()
    total_rounds = plan.max_full_rounds
    start = max(0, int(round_start or 0))
    for local_round in range(total_rounds):
        round_index = start + local_round
        for cell_index, (category, chart) in enumerate(CELLS):
            pool = manifest.get(chart) or []
            if not pool:
                raise RuntimeError(f"Manifest missing chart '{chart}'")
            position = round_index
            if strict_sequential:
                if position >= len(pool):
                    continue
                source_relpath = pool[position]
            else:
                source_relpath = pool[position % len(pool)]
            jobs.append(
                {
                    "run_name": run_name,
                    "category": category,
                    "chart": chart,
                    "position": position,
                    "round_index": round_index,
                    "cell_index": cell_index,
                    "source_relpath": source_relpath,
                    "status": "pending",
                    "attempts": 0,
                    "max_attempts": max_attempts,
                    "created_at": now,
                    "updated_at": now,
                }
            )
    return jobs


def upsert_jobs(conn: sqlite3.Connection, jobs: List[dict]) -> int:
    if not jobs:
        return 0
    inserted = 0
    conn.execute("BEGIN IMMEDIATE;")
    try:
        for j in jobs:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO jobs (
                    run_name, category, chart, position, round_index, cell_index, source_relpath,
                    status, attempts, max_attempts, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    j["run_name"],
                    j["category"],
                    j["chart"],
                    j["position"],
                    j["round_index"],
                    j["cell_index"],
                    j["source_relpath"],
                    j["status"],
                    j["attempts"],
                    j["max_attempts"],
                    j["created_at"],
                    j["updated_at"],
                ),
            )
            if cur.rowcount == 1:
                inserted += 1
        conn.execute("COMMIT;")
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    return inserted


def bump_job_max_attempts(conn: sqlite3.Connection, run_name: str, max_attempts: int) -> int:
    if max_attempts <= 0:
        return 0
    now = unix_now()
    conn.execute("BEGIN IMMEDIATE;")
    try:
        cur = conn.execute(
            """
            UPDATE jobs
            SET max_attempts=?,
                updated_at=?
            WHERE run_name=?
              AND max_attempts < ?;
            """,
            (int(max_attempts), now, run_name, int(max_attempts)),
        )
        conn.execute("COMMIT;")
        return int(cur.rowcount or 0)
    except Exception:
        conn.execute("ROLLBACK;")
        raise


def requeue_error_jobs_with_attempts_left(conn: sqlite3.Connection, run_name: str) -> int:
    now = unix_now()
    conn.execute("BEGIN IMMEDIATE;")
    try:
        cur = conn.execute(
            """
            UPDATE jobs
            SET status='pending',
                updated_at=?,
                worker_id=NULL,
                started_at=NULL
            WHERE run_name=?
              AND status='error'
              AND attempts < max_attempts;
            """,
            (now, run_name),
        )
        conn.execute("COMMIT;")
        return int(cur.rowcount or 0)
    except Exception:
        conn.execute("ROLLBACK;")
        raise


def requeue_stale_jobs(conn: sqlite3.Connection, run_name: str, stale_seconds: int) -> int:
    if stale_seconds <= 0:
        return 0
    now = unix_now()
    cutoff = now - stale_seconds
    conn.execute("BEGIN IMMEDIATE;")
    try:
        cur = conn.execute(
            """
            UPDATE jobs
            SET status='pending', worker_id=NULL, started_at=NULL, updated_at=?,
                last_error=COALESCE(last_error, 'stale requeue')
            WHERE run_name=? AND status='running' AND started_at IS NOT NULL AND started_at < ?;
            """,
            (now, run_name, cutoff),
        )
        conn.execute("COMMIT;")
        return int(cur.rowcount or 0)
    except Exception:
        conn.execute("ROLLBACK;")
        raise


def clear_cached_prompts_for_incomplete_jobs(conn: sqlite3.Connection, run_name: str) -> int:
    now = unix_now()
    cur = conn.execute(
        """
        UPDATE jobs
        SET base_prompt=NULL,
            three_prompt=NULL,
            updated_at=?
        WHERE run_name=?
          AND status <> 'done'
          AND (zero_done=0 OR three_done=0);
        """,
        (now, run_name),
    )
    return int(cur.rowcount or 0)


def claim_next_job(conn: sqlite3.Connection, run_name: str, worker_id: str, retry_error_jobs: bool) -> dict | None:
    now = unix_now()
    conn.execute("BEGIN IMMEDIATE;")
    try:
        if retry_error_jobs:
            row = conn.execute(
                """
                SELECT *
                FROM jobs
                WHERE run_name=?
                  AND status IN ('pending', 'error')
                  AND attempts < max_attempts
                ORDER BY round_index ASC, cell_index ASC
                LIMIT 1;
                """,
                (run_name,),
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT *
                FROM jobs
                WHERE run_name=?
                  AND status='pending'
                  AND attempts < max_attempts
                ORDER BY round_index ASC, cell_index ASC
                LIMIT 1;
                """,
                (run_name,),
            ).fetchone()

        if row is None:
            conn.execute("COMMIT;")
            return None

        job_id = int(row["job_id"])
        conn.execute(
            """
            UPDATE jobs
            SET status='running',
                attempts=attempts+1,
                started_at=?,
                updated_at=?,
                worker_id=?
            WHERE job_id=?;
            """,
            (now, now, worker_id, job_id),
        )
        conn.execute("COMMIT;")
        return dict(row)
    except Exception:
        conn.execute("ROLLBACK;")
        raise


def update_job_fields(conn: sqlite3.Connection, job_id: int, fields: dict):
    allowed = {
        "status",
        "started_at",
        "updated_at",
        "worker_id",
        "last_error",
        "detection_json",
        "base_prompt",
        "three_prompt",
        "zero_done",
        "zero_logged",
        "three_done",
        "three_logged",
    }
    assignments = []
    values = []
    fields = dict(fields)
    fields["updated_at"] = unix_now()
    for key, value in fields.items():
        if key not in allowed:
            continue
        assignments.append(f"{key}=?")
        values.append(value)
    if not assignments:
        return
    values.append(job_id)
    sql = f"UPDATE jobs SET {', '.join(assignments)} WHERE job_id=?;"
    conn.execute(sql, tuple(values))


def insert_result(conn: sqlite3.Connection, job_id: int, method: str, row: dict) -> bool:
    now = unix_now()
    payload = json.dumps(row, ensure_ascii=False)
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO results (job_id, method, row_json, created_at)
        VALUES (?, ?, ?, ?);
        """,
        (job_id, method, payload, now),
    )
    return cur.rowcount == 1


def export_results_to_csv(
    conn: sqlite3.Connection,
    run_name: str,
    zero_log_path: Path,
    three_log_path: Path,
    row_fields: List[str],
    last_result_id: int,
    full_export: bool,
) -> int:
    if full_export:
        ensure_dir(zero_log_path.parent)
        with CSV_APPEND_LOCK:
            for path in (zero_log_path, three_log_path):
                with open(path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=row_fields)
                    writer.writeheader()
                    f.flush()
                    os.fsync(f.fileno())
        last_result_id = 0

    rows = conn.execute(
        """
        SELECT r.result_id, r.method, r.row_json
        FROM results r
        JOIN jobs j ON j.job_id = r.job_id
        WHERE j.run_name = ?
          AND r.result_id > ?
        ORDER BY result_id ASC;
        """,
        (run_name, last_result_id),
    ).fetchall()

    if not rows:
        return last_result_id

    max_id = last_result_id
    with CSV_APPEND_LOCK:
        # Open once per export cycle.
        files: dict[str, tuple[Path, object, csv.DictWriter]] = {}
        try:
            for r in rows:
                result_id = int(r["result_id"])
                method = str(r["method"])
                row = json.loads(r["row_json"])
                if method == "zero":
                    path = zero_log_path
                else:
                    path = three_log_path

                if method not in files:
                    file_exists = path.exists() and path.stat().st_size > 0
                    f = open(path, "a", newline="", encoding="utf-8")
                    writer = csv.DictWriter(f, fieldnames=row_fields)
                    if not file_exists:
                        writer.writeheader()
                    files[method] = (path, f, writer)

                files[method][2].writerow(row)
                max_id = max(max_id, result_id)

            for _, f, _ in files.values():
                f.flush()
                os.fsync(f.fileno())
        finally:
            for _, f, _ in files.values():
                with contextlib.suppress(Exception):
                    f.close()

    return max_id


def queue_status_snapshot(
    conn: sqlite3.Connection,
    run_name: str,
    plan: PlanStats,
    workers: int,
    started_at: datetime,
    run_dir: Path,
    budget_usd: float,
    detect_cost_per_1k: float,
    cell_pair_cost_usd: float,
    target_images_per_group: int,
    round_start: int,
    stop_requested_at: float | None,
    paused: bool,
) -> dict:
    by_status = {
        row["status"]: int(row["cnt"])
        for row in conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM jobs WHERE run_name=? GROUP BY status;",
            (run_name,),
        ).fetchall()
    }
    jobs_total = int(
        conn.execute("SELECT COUNT(*) AS cnt FROM jobs WHERE run_name=?;", (run_name,)).fetchone()["cnt"]
    )
    results_zero = int(
        conn.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM results r
            JOIN jobs j ON j.job_id = r.job_id
            WHERE j.run_name=? AND r.method='zero';
            """,
            (run_name,),
        ).fetchone()["cnt"]
    )
    results_three = int(
        conn.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM results r
            JOIN jobs j ON j.job_id = r.job_id
            WHERE j.run_name=? AND r.method='three';
            """,
            (run_name,),
        ).fetchone()["cnt"]
    )
    error_rows = int(
        conn.execute(
            "SELECT COUNT(*) AS cnt FROM job_errors WHERE run_name=?;",
            (run_name,),
        ).fetchone()["cnt"]
    )

    last_job_update_unix = conn.execute(
        "SELECT MAX(updated_at) AS m FROM jobs WHERE run_name=?;",
        (run_name,),
    ).fetchone()["m"]
    last_job_update_at = (
        datetime.fromtimestamp(int(last_job_update_unix)).isoformat() if last_job_update_unix else None
    )

    next_row = conn.execute(
        """
        SELECT job_id, status, attempts, max_attempts, round_index, cell_index, category, chart, position, source_relpath, last_error
        FROM jobs
        WHERE run_name=?
          AND status IN ('pending','error')
          AND attempts < max_attempts
        ORDER BY round_index ASC, cell_index ASC
        LIMIT 1;
        """,
        (run_name,),
    ).fetchone()
    next_job = None
    if next_row is not None:
        next_job = {
            "job_id": int(next_row["job_id"]),
            "status": str(next_row["status"]),
            "attempts": int(next_row["attempts"]),
            "max_attempts": int(next_row["max_attempts"]),
            "round_index": int(next_row["round_index"]),
            "cell_index": int(next_row["cell_index"]),
            "category": str(next_row["category"]),
            "chart_type": str(next_row["chart"]),
            "position": int(next_row["position"]),
            "source_relpath": str(next_row["source_relpath"]),
            "last_error": str(next_row["last_error"] or ""),
        }

    elapsed_seconds = max(0.0, (datetime.now() - started_at).total_seconds())
    done_final_outputs = results_zero + results_three
    done_generated_images = results_zero + (results_three * 3)

    target_total_images = None
    target_total_generated_images = None
    completion_ratio = None
    if target_images_per_group > 0:
        target_total_images = target_images_per_group * len(CELLS) * 2
        target_total_generated_images = target_images_per_group * len(CELLS) * 4
        completion_ratio = done_final_outputs / target_total_images if target_total_images > 0 else 1.0

    image_cost_usd = 0.0
    detection_tokens_total = 0
    try:
        row = conn.execute(
            """
            SELECT SUM(CAST(json_extract(r.row_json,'$.estimated_cost_usd') AS REAL)) AS s
            FROM results r
            JOIN jobs j ON j.job_id = r.job_id
            WHERE j.run_name=?;
            """,
            (run_name,),
        ).fetchone()
        image_cost_usd = float(row["s"] or 0.0)

        row = conn.execute(
            """
            SELECT SUM(CAST(json_extract(r.row_json,'$.detection_tokens') AS INTEGER)) AS t
            FROM results r
            JOIN jobs j ON j.job_id = r.job_id
            WHERE j.run_name=? AND r.method='zero';
            """,
            (run_name,),
        ).fetchone()
        detection_tokens_total = int(row["t"] or 0)
    except sqlite3.OperationalError:
        # JSON1 not available; fallback to Python parsing (dataset sizes are small).
        rows = conn.execute(
            """
            SELECT r.method, r.row_json
            FROM results r
            JOIN jobs j ON j.job_id = r.job_id
            WHERE j.run_name=?;
            """,
            (run_name,),
        ).fetchall()
        for r in rows:
            payload = json.loads(r["row_json"])
            image_cost_usd += float(payload.get("estimated_cost_usd") or 0.0)
            if str(r["method"]) == "zero":
                detection_tokens_total += int(payload.get("detection_tokens") or 0)

    detection_cost_usd = (detection_tokens_total / 1000.0) * float(detect_cost_per_1k)
    total_cost_usd = image_cost_usd + detection_cost_usd
    remaining_budget_usd = float(budget_usd) - total_cost_usd

    latest_outputs: List[dict] = []
    outputs_root = (run_dir / "outputs").resolve()
    latest_rows = conn.execute(
        """
        SELECT r.method, r.row_json
        FROM results r
        JOIN jobs j ON j.job_id = r.job_id
        WHERE j.run_name=?
        ORDER BY r.result_id DESC
        LIMIT 16;
        """,
        (run_name,),
    ).fetchall()
    for r in latest_rows:
        try:
            payload = json.loads(r["row_json"])
        except json.JSONDecodeError:
            continue

        rel = try_relpath(run_dir, str(payload.get("output_path") or ""))
        if not rel:
            continue
        rel_norm = rel.replace("\\", "/")
        if not rel_norm.lower().startswith("outputs/"):
            continue
        fs_path = (run_dir / rel_norm).resolve()
        try:
            fs_path.relative_to(outputs_root)
        except Exception:
            continue

        latest_outputs.append(
            {
                "method": payload.get("method"),
                "category": payload.get("category"),
                "chart_type": payload.get("chart_type"),
                "round_index": payload.get("round_index"),
                "cell_index": payload.get("cell_index"),
                "output_relpath": rel_norm,
                "output_exists": bool(file_exists_nonempty(fs_path)),
            }
        )
        if len(latest_outputs) >= 8:
            break

    recent_errors = []
    for e in conn.execute(
        """
        SELECT created_at, round_index, cell_index, category, chart, error
        FROM job_errors
        WHERE run_name=?
        ORDER BY error_id DESC
        LIMIT 5;
        """,
        (run_name,),
    ).fetchall():
        created_at = datetime.fromtimestamp(int(e["created_at"])).isoformat() if e["created_at"] else None
        recent_errors.append(
            {
                "created_at": created_at,
                "round_index": int(e["round_index"]),
                "cell_index": int(e["cell_index"]),
                "category": str(e["category"]),
                "chart_type": str(e["chart"]),
                "error": str(e["error"]),
            }
        )

    avg_seconds_per_final_output = elapsed_seconds / done_final_outputs if done_final_outputs > 0 else None

    return {
        "timestamp": datetime.now().isoformat(),
        "run_name": run_name,
        "mode": "queue",
        "paused": bool(paused),
        "process": {
            "pid": os.getpid(),
            "hostname": socket.gethostname(),
            "started_at": started_at.isoformat(),
            "stop_requested_at": datetime.fromtimestamp(stop_requested_at).isoformat()
            if stop_requested_at
            else None,
        },
        "workers": workers,
        "elapsed_seconds": round(elapsed_seconds, 3),
        "avg_seconds_per_final_output": round(float(avg_seconds_per_final_output), 3)
        if avg_seconds_per_final_output is not None
        else None,
        "last_job_update_at": last_job_update_at,
        "next_job": next_job,
        "jobs": {
            "total": jobs_total,
            "pending": int(by_status.get("pending", 0)),
            "running": int(by_status.get("running", 0)),
            "done": int(by_status.get("done", 0)),
            "error": int(by_status.get("error", 0)),
        },
        "results": {
            "zero_rows": results_zero,
            "three_rows": results_three,
            "error_rows": error_rows,
            "done_final_outputs": done_final_outputs,
            "done_generated_images": done_generated_images,
            "target_total_final_outputs": target_total_images,
            "target_total_generated_images": target_total_generated_images,
            "completion_ratio": round(float(completion_ratio), 6) if completion_ratio is not None else None,
            "detection_tokens_total": detection_tokens_total,
        },
        "estimated_costs": {
            "image_cost_usd": round(float(image_cost_usd), 6),
            "detection_cost_usd": round(float(detection_cost_usd), 6),
            "total_cost_usd": round(float(total_cost_usd), 6),
            "remaining_budget_usd": round(float(remaining_budget_usd), 6),
            "state_pair_cost_only_usd": round(int(by_status.get("done", 0)) * float(cell_pair_cost_usd), 6),
        },
        "latest_outputs": latest_outputs,
        "recent_errors": recent_errors,
        "plan": {
            "planned_full_rounds": plan.max_full_rounds,
            "target_images_per_group": plan.target_images_per_group,
            "planned_total_jobs": plan.max_full_rounds * len(CELLS),
            "limit_reason": plan.limit_reason,
        },
        "cursor": {
            "round_start": int(max(0, int(round_start or 0))),
            "round_end_exclusive": int(max(0, int(round_start or 0)) + int(plan.max_full_rounds)),
        },
    }


def start_status_server(
    run_dir: Path,
    bind: str,
    port: int,
    token: str,
    stop_event: threading.Event,
    pause_event: threading.Event,
    stop_requested_at_ref: dict,
):
    run_dir = run_dir.resolve()
    status_path = (run_dir / "status.json").resolve()
    outputs_root = (run_dir / "outputs").resolve()
    token_prefix = f"/t/{token}"
    allowed_ext = {".png", ".jpg", ".jpeg", ".webp"}

    def request_stop() -> float:
        if not stop_requested_at_ref.get("ts"):
            stop_requested_at_ref["ts"] = time.time()
        stop_event.set()
        return float(stop_requested_at_ref["ts"])

    def request_pause() -> float:
        pause_event.set()
        return time.time()

    def request_resume() -> float:
        pause_event.clear()
        return time.time()

    def read_status_bytes() -> bytes:
        if not status_path.exists():
            payload = {"ok": False, "error": "status.json not ready yet"}
            return json.dumps(payload, ensure_ascii=False).encode("utf-8")
        return status_path.read_bytes()

    def serve_bytes(handler, content: bytes, content_type: str, status_code: int = 200):
        handler.send_response(status_code)
        handler.send_header("Content-Type", content_type)
        handler.send_header("Content-Length", str(len(content)))
        handler.send_header("Cache-Control", "no-store")
        handler.end_headers()
        handler.wfile.write(content)

    class DashboardHandler(SimpleHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            # Keep logs quiet; status polling is frequent.
            return

        def do_HEAD(self):  # noqa: N802
            # Do not allow inherited SimpleHTTPRequestHandler HEAD behavior (would expose files).
            self.send_error(404)

        def do_OPTIONS(self):  # noqa: N802
            self.send_error(404)

        def do_GET(self):  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path or "/"

            if not path.startswith(token_prefix):
                self.send_error(404)
                return

            sub = path[len(token_prefix) :]
            if sub in ("", "/"):
                html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>AiAM Bulk Dashboard</title>
    <style>
      :root {{
        --bg: #0b0f14;
        --panel: #121826;
        --muted: #9aa4b2;
        --text: #e6edf3;
        --warn: #ffb86c;
        --bad: #ff6b6b;
        --good: #7ee787;
        --line: rgba(255,255,255,0.08);
        --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
        --sans: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif;
      }}
      body {{ margin:0; font-family: var(--sans); background: radial-gradient(1200px 600px at 20% 0%, #18223a 0%, var(--bg) 55%); color: var(--text); }}
      header {{ padding: 18px 16px; border-bottom: 1px solid var(--line); display:flex; gap:12px; align-items: baseline; flex-wrap: wrap; }}
      h1 {{ margin:0; font-size: 18px; letter-spacing: 0.2px; }}
      .muted {{ color: var(--muted); font-size: 13px; }}
      .wrap {{ padding: 14px 12px 28px; max-width: 1100px; margin: 0 auto; }}
      .grid {{ display:grid; grid-template-columns: repeat(12, 1fr); gap: 12px; }}
      .card {{ background: linear-gradient(180deg, rgba(255,255,255,0.04), rgba(255,255,255,0.02)); border: 1px solid var(--line); border-radius: 12px; padding: 12px; }}
      .card h2 {{ margin: 0 0 8px; font-size: 13px; color: var(--muted); font-weight: 600; letter-spacing: 0.15px; }}
      .big {{ font-family: var(--mono); font-size: 18px; }}
      .row {{ display:flex; gap: 12px; flex-wrap: wrap; }}
      .pill {{ font-family: var(--mono); font-size: 12px; padding: 4px 8px; border: 1px solid var(--line); border-radius: 999px; }}
      .pill.good {{ border-color: rgba(126,231,135,0.35); color: var(--good); }}
      .pill.bad {{ border-color: rgba(255,107,107,0.35); color: var(--bad); }}
      .pill.warn {{ border-color: rgba(255,184,108,0.35); color: var(--warn); }}
      button {{ background: #22304d; border: 1px solid rgba(255,255,255,0.12); color: var(--text); padding: 8px 10px; border-radius: 10px; font-family: var(--mono); cursor:pointer; }}
      button:hover {{ background: #2a3a5d; }}
      button:disabled {{ opacity: 0.6; cursor:not-allowed; }}
      .thumbs {{ display:grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }}
      .thumbs a {{ display:block; border-radius: 10px; overflow:hidden; border: 1px solid var(--line); background: rgba(0,0,0,0.25); }}
      .thumbs img {{ width:100%; height: auto; display:block; }}
      .cap {{ font-family: var(--mono); font-size: 11px; color: var(--muted); margin-top: 6px; overflow:hidden; text-overflow: ellipsis; white-space: nowrap; }}
      .err {{ font-family: var(--mono); font-size: 12px; white-space: pre-wrap; color: var(--bad); }}
      @media (max-width: 800px) {{
        .thumbs {{ grid-template-columns: repeat(2, 1fr); }}
      }}
    </style>
  </head>
  <body>
    <header>
      <h1>AiAM Bulk Dashboard</h1>
      <div class="muted" id="subtitle">Loading...</div>
      <div style="margin-left:auto; display:flex; gap:10px; align-items:center;">
        <span class="pill" id="alivePill">...</span>
        <button id="pauseBtn" type="button">PAUSE</button>
        <button id="stopBtn" type="button">STOP (graceful)</button>
      </div>
    </header>

    <div class="wrap">
      <div class="grid">
        <div class="card" style="grid-column: span 6;">
          <h2>Jobs</h2>
          <div class="row">
            <div class="pill">pending: <span class="big" id="jPending">0</span></div>
            <div class="pill">running: <span class="big" id="jRunning">0</span></div>
            <div class="pill">done: <span class="big" id="jDone">0</span></div>
            <div class="pill">error: <span class="big" id="jError">0</span></div>
          </div>
          <div class="muted" style="margin-top:10px;">Last job update: <span id="lastJobUpdate">n/a</span></div>
          <div class="muted">Next: <span class="big" id="nextJob">n/a</span></div>
        </div>

        <div class="card" style="grid-column: span 6;">
          <h2>Results</h2>
          <div class="row">
            <div class="pill">zero rows: <span class="big" id="rZero">0</span></div>
            <div class="pill">three rows: <span class="big" id="rThree">0</span></div>
            <div class="pill warn">errors csv: <span class="big" id="rErr">0</span></div>
          </div>
          <div class="muted" style="margin-top:10px;">
            Completion: <span class="big" id="completion">n/a</span> | avg s/output: <span class="big" id="avgSec">n/a</span>
          </div>
        </div>

        <div class="card" style="grid-column: span 6;">
          <h2>Estimated Costs</h2>
          <div class="row">
            <div class="pill">images: <span class="big" id="cImg">$0</span></div>
            <div class="pill">detect: <span class="big" id="cDet">$0</span></div>
            <div class="pill">total: <span class="big" id="cTot">$0</span></div>
            <div class="pill">remaining: <span class="big" id="cRem">$0</span></div>
          </div>
          <div class="muted" style="margin-top:10px;">detection tokens (zero): <span id="detTokens">0</span></div>
        </div>

        <div class="card" style="grid-column: span 6;">
          <h2>Process</h2>
          <div class="row">
            <div class="pill">pid: <span class="big" id="pid">?</span></div>
            <div class="pill">host: <span class="big" id="host">?</span></div>
            <div class="pill">workers: <span class="big" id="workers">?</span></div>
          </div>
          <div class="muted" style="margin-top:10px;">Last heartbeat: <span id="heartbeat">n/a</span></div>
          <div class="muted">Stop requested: <span id="stopRequested">no</span></div>
          <div class="muted">Paused: <span id="pausedState">no</span></div>
        </div>

        <div class="card" style="grid-column: span 8;">
          <h2>Latest Outputs</h2>
          <div class="thumbs" id="thumbs"></div>
          <div class="muted" style="margin-top:10px;">Images are served only from `outputs/`.</div>
        </div>

        <div class="card" style="grid-column: span 4;">
          <h2>Recent Errors</h2>
          <div id="errors"></div>
        </div>
      </div>
    </div>

    <script>
      const alivePill = document.getElementById('alivePill');
      const pauseBtn = document.getElementById('pauseBtn');
      const stopBtn = document.getElementById('stopBtn');

      function fmtMoney(x) {{
        if (x === null || x === undefined) return 'n/a';
        const n = Number(x);
        if (!isFinite(n)) return 'n/a';
        return '$' + n.toFixed(2);
      }}

      function setPill(state, text) {{
        alivePill.className = 'pill ' + state;
        alivePill.textContent = text;
      }}

      async function requestStop() {{
        stopBtn.disabled = true;
        try {{
          const r = await fetch('api/stop', {{ method: 'POST' }});
          const j = await r.json();
          stopBtn.textContent = j.ok ? 'STOP requested' : 'STOP failed';
        }} catch (e) {{
          stopBtn.textContent = 'STOP failed';
        }}
      }}

      stopBtn.addEventListener('click', requestStop);

      async function togglePause() {{
        pauseBtn.disabled = true;
        const paused = pauseBtn.dataset.paused === 'true';
        const endpoint = paused ? 'api/resume' : 'api/pause';
        try {{
          const r = await fetch(endpoint, {{ method: 'POST' }});
          const j = await r.json();
          if (j.ok) {{
            pauseBtn.dataset.paused = j.paused ? 'true' : 'false';
            pauseBtn.textContent = j.paused ? 'RESUME' : 'PAUSE';
          }} else {{
            pauseBtn.textContent = 'PAUSE failed';
          }}
        }} catch (e) {{
          pauseBtn.textContent = 'PAUSE failed';
        }} finally {{
          setTimeout(() => {{ pauseBtn.disabled = false; }}, 800);
        }}
      }}

      pauseBtn.addEventListener('click', togglePause);

      function render(status) {{
        const ts = status.timestamp ? new Date(status.timestamp).getTime() : null;
        const now = Date.now();
        const ageSec = ts ? (now - ts) / 1000.0 : null;

        document.getElementById('subtitle').textContent = status.run_name ? ('run=' + status.run_name) : 'run=?';
        document.getElementById('heartbeat').textContent = status.timestamp || 'n/a';
        document.getElementById('lastJobUpdate').textContent = status.last_job_update_at || 'n/a';

        if (status.paused) {{
          const a = (ageSec !== null) ? (ageSec.toFixed(0) + 's') : '';
          setPill('warn', 'PAUSED ' + a);
        }} else if (ageSec !== null && ageSec < 90) setPill('good', 'ALIVE ' + ageSec.toFixed(0) + 's');
        else if (ageSec !== null) setPill('warn', 'STALE ' + ageSec.toFixed(0) + 's');
        else setPill('bad', 'NO DATA');

        const jobs = status.jobs || {{}};
        document.getElementById('jPending').textContent = jobs.pending ?? 0;
        document.getElementById('jRunning').textContent = jobs.running ?? 0;
        document.getElementById('jDone').textContent = jobs.done ?? 0;
        document.getElementById('jError').textContent = jobs.error ?? 0;
        const next = status.next_job;
        document.getElementById('nextJob').textContent = next
          ? `${{next.category}}/${{next.chart_type}} pos=${{next.position}} r${{next.round_index}} c${{next.cell_index}} (${{next.status}} ${{next.attempts}}/${{next.max_attempts}})`
          : 'none';

        const res = status.results || {{}};
        document.getElementById('rZero').textContent = res.zero_rows ?? 0;
        document.getElementById('rThree').textContent = res.three_rows ?? 0;
        document.getElementById('rErr').textContent = res.error_rows ?? 0;
        document.getElementById('detTokens').textContent = res.detection_tokens_total ?? 0;

        const comp = res.completion_ratio;
        document.getElementById('completion').textContent = (comp === null || comp === undefined) ? 'n/a' : ((comp * 100).toFixed(1) + '%');
        document.getElementById('avgSec').textContent = status.avg_seconds_per_final_output === null ? 'n/a' : String(status.avg_seconds_per_final_output);

        const proc = status.process || {{}};
        document.getElementById('pid').textContent = proc.pid ?? '?';
        document.getElementById('host').textContent = proc.hostname ?? '?';
        document.getElementById('workers').textContent = status.workers ?? '?';
        document.getElementById('stopRequested').textContent = proc.stop_requested_at ? proc.stop_requested_at : 'no';
        document.getElementById('pausedState').textContent = status.paused ? 'yes' : 'no';
        pauseBtn.dataset.paused = status.paused ? 'true' : 'false';
        pauseBtn.textContent = status.paused ? 'RESUME' : 'PAUSE';

        const costs = status.estimated_costs || {{}};
        document.getElementById('cImg').textContent = fmtMoney(costs.image_cost_usd);
        document.getElementById('cDet').textContent = fmtMoney(costs.detection_cost_usd);
        document.getElementById('cTot').textContent = fmtMoney(costs.total_cost_usd);
        document.getElementById('cRem').textContent = fmtMoney(costs.remaining_budget_usd);

        const thumbs = document.getElementById('thumbs');
        thumbs.innerHTML = '';
        (status.latest_outputs || []).forEach((it) => {{
          if (!it.output_relpath) return;
          const a = document.createElement('a');
          a.href = 'f/' + encodeURI(it.output_relpath);
          a.target = '_blank';
          const img = document.createElement('img');
          img.loading = 'lazy';
          img.alt = it.output_relpath;
          img.src = 'f/' + encodeURI(it.output_relpath);
          a.appendChild(img);
          const cap = document.createElement('div');
          cap.className = 'cap';
          cap.textContent = `${{it.method}} ${{it.category}}/${{it.chart_type}} r${{it.round_index}} c${{it.cell_index}}`;
          const wrap = document.createElement('div');
          wrap.appendChild(a);
          wrap.appendChild(cap);
          thumbs.appendChild(wrap);
        }});

        const errs = document.getElementById('errors');
        errs.innerHTML = '';
        const recent = status.recent_errors || [];
        if (recent.length === 0) {{
          errs.innerHTML = '<div class="muted">No recent errors.</div>';
        }} else {{
          recent.forEach((e) => {{
            const div = document.createElement('div');
            div.className = 'err';
            div.textContent = `[${{e.created_at}}] ${{e.category}}/${{e.chart_type}} r${{e.round_index}} c${{e.cell_index}}\\n${{e.error}}`;
            div.style.marginBottom = '10px';
            errs.appendChild(div);
          }});
        }}
      }}

      async function poll() {{
        try {{
          const r = await fetch('api/status', {{ cache: 'no-store' }});
          const j = await r.json();
          render(j);
        }} catch (e) {{
          setPill('bad', 'OFFLINE');
        }}
      }}

      poll();
      setInterval(poll, 3000);
    </script>
  </body>
</html>
"""
                serve_bytes(self, html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if sub == "/api/status":
                serve_bytes(self, read_status_bytes(), "application/json; charset=utf-8")
                return

            if sub == "/api/stop":
                ts = request_stop()
                payload = {"ok": True, "stop_requested_at": ts}
                serve_bytes(self, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")
                return

            if sub == "/api/pause":
                ts = request_pause()
                payload = {"ok": True, "paused": True, "at": ts}
                serve_bytes(self, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")
                return

            if sub == "/api/resume":
                ts = request_resume()
                payload = {"ok": True, "paused": False, "at": ts}
                serve_bytes(self, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")
                return

            if sub.startswith("/f/"):
                rel = unquote(sub[len("/f/") :]).lstrip("/").replace("\\", "/")
                rel_path = Path(rel)
                # Only allow outputs/ to be served.
                abs_path = (run_dir / rel_path).resolve()
                try:
                    abs_path.relative_to(outputs_root)
                except Exception:
                    self.send_error(404)
                    return
                if abs_path.suffix.lower() not in allowed_ext or not abs_path.is_file():
                    self.send_error(404)
                    return
                data = abs_path.read_bytes()
                ctype = "image/png" if abs_path.suffix.lower() == ".png" else "application/octet-stream"
                serve_bytes(self, data, ctype)
                return

            self.send_error(404)

        def do_POST(self):  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path or "/"
            if not path.startswith(token_prefix):
                self.send_error(404)
                return
            sub = path[len(token_prefix) :]
            if sub == "/api/stop":
                ts = request_stop()
                payload = {"ok": True, "stop_requested_at": ts}
                serve_bytes(self, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")
                return
            if sub == "/api/pause":
                ts = request_pause()
                payload = {"ok": True, "paused": True, "at": ts}
                serve_bytes(self, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")
                return
            if sub == "/api/resume":
                ts = request_resume()
                payload = {"ok": True, "paused": False, "at": ts}
                serve_bytes(self, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")
                return
            self.send_error(404)

    server = ThreadingHTTPServer((bind, port), DashboardHandler)

    def _serve():
        with contextlib.suppress(Exception):
            server.serve_forever(poll_interval=0.5)

    thread = threading.Thread(target=_serve, name="status-http", daemon=True)
    thread.start()
    return server


THREAD_LOCAL = threading.local()


def get_thread_client() -> OpenAI:
    client = getattr(THREAD_LOCAL, "client", None)
    if client is None:
        client = build_client()
        THREAD_LOCAL.client = client
    return client


def queue_counts_state(conn: sqlite3.Connection, run_name: str, cell_pair_cost_usd: float) -> dict:
    counts: Dict[str, int] = (
        {f"{category}|{chart}|zero": 0 for category, chart in CELLS}
        | {f"{category}|{chart}|three": 0 for category, chart in CELLS}
    )

    rows = conn.execute(
        """
        SELECT j.category AS category, j.chart AS chart, r.method AS method, COUNT(*) AS cnt
        FROM results r
        JOIN jobs j ON j.job_id = r.job_id
        WHERE j.run_name=?
        GROUP BY j.category, j.chart, r.method;
        """,
        (run_name,),
    ).fetchall()
    for r in rows:
        key = f"{r['category']}|{r['chart']}|{r['method']}"
        counts[key] = int(r["cnt"])

    done_pairs = int(
        conn.execute(
            "SELECT COUNT(*) AS cnt FROM jobs WHERE run_name=? AND status='done';",
            (run_name,),
        ).fetchone()["cnt"]
    )
    return {
        "counts": counts,
        "spent_estimated_usd": float(done_pairs) * float(cell_pair_cost_usd),
    }


def fill_prompt(template: str, total_elements: int, target_id: int) -> str:
    prompt = template.replace("<N>", str(total_elements))
    prompt = prompt.replace("<X>", str(target_id))
    return prompt


def build_paths(
    run_dir: Path,
    method: str,
    category: str,
    chart: str,
    source_image_name: str,
    round_index: int,
    cell_index: int,
) -> Dict[str, Path]:
    out_dir = run_dir / "outputs" / method / category / chart
    ensure_dir(out_dir)

    source_stem = Path(source_image_name).stem
    run_id = f"r{round_index:05d}_c{cell_index:02d}_{source_stem}"

    return {
        "original": out_dir / f"{run_id}_original.png",
        "output": out_dir / f"{run_id}_{method}.png",
        "prompt": out_dir / f"{run_id}_prompt.txt",
    }


def save_prompt(prompt: str, prompt_path: Path):
    atomic_write_text(prompt_path, prompt)


def three_intermediate_paths(final_output_path: Path) -> List[Path]:
    return [
        final_output_path.with_name(f"{final_output_path.stem}_shot1{final_output_path.suffix}"),
        final_output_path.with_name(f"{final_output_path.stem}_shot2{final_output_path.suffix}"),
    ]


def run_zero_experiment(
    client: OpenAI,
    source_image_path: Path,
    prompt: str,
    paths: Dict[str, Path],
    model_image: str,
    model_image_size: str,
    fallback_image_model: str,
    image_tool_model: str,
    image_quality: str,
    max_retries: int,
    retry_base_seconds: float,
):
    log_step(f"Zero-shot start | source={source_image_path.name}")

    if not file_exists_nonempty(paths["original"]):
        ensure_dir(paths["original"].parent)
        shutil.copy2(source_image_path, paths["original"])
        log_step(f"Zero-shot original saved: {paths['original']}")
    else:
        log_step(f"Zero-shot original exists: {paths['original']}")

    if not file_exists_nonempty(paths["output"]):
        edit_image_once(
            client=client,
            image_path=source_image_path,
            prompt=prompt,
            output_path=paths["output"],
            model_image=model_image,
            model_image_size=model_image_size,
            fallback_image_model=fallback_image_model,
            image_tool_model=image_tool_model,
            image_quality=image_quality,
            max_retries=max_retries,
            retry_base_seconds=retry_base_seconds,
        )
        log_step(f"Zero-shot output saved: {paths['output']}")
    else:
        log_step(f"Zero-shot output exists: {paths['output']}")

    if not file_exists_nonempty(paths["prompt"], min_bytes=8):
        save_prompt(prompt, paths["prompt"])
        log_step(f"Zero-shot prompt saved: {paths['prompt']}")
    else:
        log_step(f"Zero-shot prompt exists: {paths['prompt']}")


def run_three_experiment(
    client: OpenAI,
    source_image_path: Path,
    base_prompt: str,
    paths: Dict[str, Path],
    model_image: str,
    model_image_size: str,
    fallback_image_model: str,
    image_tool_model: str,
    image_quality: str,
    max_retries: int,
    retry_base_seconds: float,
) -> List[Path]:
    log_step(f"Three-shot start | source={source_image_path.name}")

    if not file_exists_nonempty(paths["original"]):
        ensure_dir(paths["original"].parent)
        shutil.copy2(source_image_path, paths["original"])
        log_step(f"Three-shot original saved: {paths['original']}")
    else:
        log_step(f"Three-shot original exists: {paths['original']}")

    prompts = []
    for shot in range(1, 4):
        shot_prompt = (
            f"Shot {shot}/3.\n"
            "Apply the following instruction exactly and keep all constraints.\n\n"
            f"{base_prompt}"
        )
        prompts.append(shot_prompt)

    intermediate_paths = three_intermediate_paths(paths["output"])

    if file_exists_nonempty(paths["output"]):
        log_step(f"Three-shot final output exists: {paths['output']}")
    else:
        current_input = source_image_path
        for shot in range(1, 4):
            if shot < 3:
                next_output = intermediate_paths[shot - 1]
            else:
                next_output = paths["output"]

            if file_exists_nonempty(next_output):
                log_step(f"Three-shot pass {shot}/3 exists: {next_output}")
            else:
                log_step(f"Three-shot pass {shot}/3 start")
                edit_image_once(
                    client=client,
                    image_path=current_input,
                    prompt=prompts[shot - 1],
                    output_path=next_output,
                    model_image=model_image,
                    model_image_size=model_image_size,
                    fallback_image_model=fallback_image_model,
                    image_tool_model=image_tool_model,
                    image_quality=image_quality,
                    max_retries=max_retries,
                    retry_base_seconds=retry_base_seconds,
                )
                log_step(f"Three-shot pass {shot}/3 saved: {next_output}")
            current_input = next_output

    if not file_exists_nonempty(paths["prompt"], min_bytes=8):
        save_prompt("\n\n".join(prompts), paths["prompt"])
        log_step(f"Three-shot prompt saved: {paths['prompt']}")
    else:
        log_step(f"Three-shot prompt exists: {paths['prompt']}")

    return intermediate_paths


def build_log_row(
    run_name: str,
    category: str,
    chart: str,
    method: str,
    source_image_path: Path,
    paths: Dict[str, Path],
    prompt: str,
    detection: dict,
    round_index: int,
    cell_index: int,
    estimated_cost: float,
    image_calls: int,
    intermediate_paths: List[Path] | None = None,
):
    if intermediate_paths is None:
        intermediate_paths = []
    return {
        "timestamp": datetime.now().isoformat(),
        "run_name": run_name,
        "round_index": round_index,
        "cell_index": cell_index,
        "category": category,
        "chart_type": chart,
        "method": method,
        "source_image_name": source_image_path.name,
        "source_image_path": str(source_image_path),
        "original_image_path": str(paths["original"]),
        "output_path": str(paths["output"]),
        "prompt_path": str(paths["prompt"]),
        "prompt_length_chars": len(prompt),
        "prompt_text": prompt,
        "intermediate_output_paths": ";".join(str(p) for p in intermediate_paths),
        "total_elements": detection["total_elements"],
        "target_id": detection["target_id"],
        "detection_tokens": detection["detection_tokens"],
        "image_calls": image_calls,
        "estimated_cost_usd": estimated_cost,
        "status": "ok",
        "error": "",
    }


def all_groups_reached(counts: Dict[str, int], target_images_per_group: int) -> bool:
    if target_images_per_group <= 0:
        return False
    for category, chart in CELLS:
        key = f"{category}|{chart}"
        if safe_int(counts.get(f"{key}|zero"), 0) < target_images_per_group:
            return False
        if safe_int(counts.get(f"{key}|three"), 0) < target_images_per_group:
            return False
    return True


def summarize_counts(counts: Dict[str, int]) -> dict:
    by_category = {category: {"zero": 0, "three": 0, "total": 0} for category in CATEGORIES}
    by_chart = {chart: {"zero": 0, "three": 0, "total": 0} for chart in CHART_TYPES}
    by_cell = {}
    min_group_count = None
    max_group_count = None

    total_zero = 0
    total_three = 0
    for category, chart in CELLS:
        key = f"{category}|{chart}"
        zero_count = safe_int(counts.get(f"{key}|zero"), 0)
        three_count = safe_int(counts.get(f"{key}|three"), 0)
        total = zero_count + three_count

        by_cell[key] = {"zero": zero_count, "three": three_count, "total": total}

        by_category[category]["zero"] += zero_count
        by_category[category]["three"] += three_count
        by_category[category]["total"] += total

        by_chart[chart]["zero"] += zero_count
        by_chart[chart]["three"] += three_count
        by_chart[chart]["total"] += total

        total_zero += zero_count
        total_three += three_count

        for value in (zero_count, three_count):
            if min_group_count is None or value < min_group_count:
                min_group_count = value
            if max_group_count is None or value > max_group_count:
                max_group_count = value

    return {
        "total_zero": total_zero,
        "total_three": total_three,
        "total_images": total_zero + total_three,
        "by_category": by_category,
        "by_chart": by_chart,
        "by_cell": by_cell,
        "min_group_count": min_group_count if min_group_count is not None else 0,
        "max_group_count": max_group_count if max_group_count is not None else 0,
        "group_imbalance": (max_group_count - min_group_count)
        if min_group_count is not None and max_group_count is not None
        else 0,
    }


def read_csv_metrics(path: Path, token_field: str = "", image_calls_field: str = "") -> dict:
    metrics = {"rows": 0, "tokens": 0, "image_calls": 0}
    if not path.exists():
        return metrics

    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            metrics["rows"] += 1
            if token_field:
                metrics["tokens"] += safe_int(row.get(token_field), 0)
            if image_calls_field:
                metrics["image_calls"] += safe_int(row.get(image_calls_field), 0)
    return metrics


def progress_snapshot(counts: Dict[str, int], target_images_per_group: int) -> dict:
    totals = summarize_counts(counts)
    done_zero = totals["total_zero"]
    done_three = totals["total_three"]
    done_final_outputs = totals["total_images"]
    done_generated_images = done_zero + (done_three * 3)

    snapshot = {
        "done_zero": done_zero,
        "done_three": done_three,
        "done_final_outputs": done_final_outputs,
        "done_generated_images": done_generated_images,
        "target_zero": None,
        "target_three": None,
        "target_final_outputs": None,
        "target_generated_images": None,
        "remaining_final_outputs": None,
        "remaining_generated_images": None,
        "completion_ratio": None,
    }

    if target_images_per_group > 0:
        target_zero = target_images_per_group * len(CELLS)
        target_three = target_images_per_group * len(CELLS)
        target_final_outputs = target_zero + target_three
        target_generated_images = target_zero + (target_three * 3)

        snapshot["target_zero"] = target_zero
        snapshot["target_three"] = target_three
        snapshot["target_final_outputs"] = target_final_outputs
        snapshot["target_generated_images"] = target_generated_images
        snapshot["remaining_final_outputs"] = max(0, target_final_outputs - done_final_outputs)
        snapshot["remaining_generated_images"] = max(0, target_generated_images - done_generated_images)
        snapshot["completion_ratio"] = (
            done_final_outputs / target_final_outputs if target_final_outputs > 0 else 1.0
        )

    return snapshot


def format_elapsed(elapsed_seconds: float) -> str:
    total_seconds = max(0, int(round(elapsed_seconds)))
    hours, rem = divmod(total_seconds, 3600)
    minutes, seconds = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def build_run_summary(
    run_name: str,
    plan: PlanStats,
    state: dict,
    zero_log_path: Path,
    three_log_path: Path,
    error_log_path: Path,
    budget_usd: float,
    zero_cost_usd: float,
    three_cost_usd: float,
    detect_cost_per_1k: float,
    started_at: datetime,
    ended_at: datetime,
    elapsed_seconds: float,
) -> dict:
    zero_metrics = read_csv_metrics(
        zero_log_path,
        token_field="detection_tokens",
        image_calls_field="image_calls",
    )
    three_metrics = read_csv_metrics(three_log_path, image_calls_field="image_calls")
    error_metrics = read_csv_metrics(error_log_path)

    zero_rows = zero_metrics["rows"]
    three_rows = three_metrics["rows"]
    error_rows = error_metrics["rows"]
    detection_tokens_total = zero_metrics["tokens"]
    generated_image_calls_total = zero_metrics["image_calls"] + three_metrics["image_calls"]

    image_cost_estimated = (zero_rows * zero_cost_usd) + (three_rows * three_cost_usd)
    detection_cost_estimated = (detection_tokens_total / 1000.0) * detect_cost_per_1k
    total_cost_estimated = image_cost_estimated + detection_cost_estimated

    counts_summary = summarize_counts(state.get("counts", {}))
    produced_final_outputs = zero_rows + three_rows
    avg_seconds_per_final_output = (
        elapsed_seconds / produced_final_outputs if produced_final_outputs > 0 else 0.0
    )
    avg_seconds_per_generated_image = (
        elapsed_seconds / generated_image_calls_total if generated_image_calls_total > 0 else 0.0
    )

    target_total_images = None
    target_total_generated_images = None
    if plan.target_images_per_group > 0:
        target_total_images = plan.target_images_per_group * len(CELLS) * 2
        target_total_generated_images = plan.target_images_per_group * len(CELLS) * 4

    return {
        "run_name": run_name,
        "started_at": started_at.isoformat(),
        "ended_at": ended_at.isoformat(),
        "elapsed_seconds": round(elapsed_seconds, 3),
        "elapsed_hhmmss": format_elapsed(elapsed_seconds),
        "avg_seconds_per_final_output": round(avg_seconds_per_final_output, 3),
        "avg_seconds_per_generated_image": round(avg_seconds_per_generated_image, 3),
        "budget_usd": budget_usd,
        "estimated_costs": {
            "image_cost_usd": round(image_cost_estimated, 6),
            "detection_cost_usd": round(detection_cost_estimated, 6),
            "total_cost_usd": round(total_cost_estimated, 6),
            "remaining_budget_usd": round(budget_usd - total_cost_estimated, 6),
            "state_pair_cost_only_usd": round(float(state.get("spent_estimated_usd", 0.0)), 6),
        },
        "plan": {
            "target_images_per_group": plan.target_images_per_group,
            "budget_limited_rounds": plan.budget_limited_rounds,
            "target_limited_rounds": plan.target_limited_rounds,
            "planned_full_rounds": plan.max_full_rounds,
            "planned_total_experiments": plan.total_experiments,
            "limit_reason": plan.limit_reason,
        },
        "outputs": {
            "zero_rows": zero_rows,
            "three_rows": three_rows,
            "total_final_outputs": produced_final_outputs,
            "total_generated_images": generated_image_calls_total,
            "error_rows": error_rows,
            "detection_tokens_total": detection_tokens_total,
            "target_total_final_outputs": target_total_images,
            "target_total_generated_images": target_total_generated_images,
            "target_completion_ratio": round(produced_final_outputs / target_total_images, 6)
            if target_total_images
            else None,
        },
        "results": counts_summary,
    }


def print_run_summary(summary: dict):
    log_step("=== RUN SUMMARY ===")
    log_step(
        f"Elapsed={summary['elapsed_hhmmss']} ({summary['elapsed_seconds']:.3f}s) | "
        f"avg_per_final_output={summary['avg_seconds_per_final_output']:.3f}s | "
        f"avg_per_generated_image={summary['avg_seconds_per_generated_image']:.3f}s"
    )
    log_step(
        f"Outputs | zero={summary['outputs']['zero_rows']} | three={summary['outputs']['three_rows']} | "
        f"final_outputs={summary['outputs']['total_final_outputs']} | "
        f"generated_images={summary['outputs']['total_generated_images']} | "
        f"errors={summary['outputs']['error_rows']}"
    )
    log_step(
        f"Estimated cost USD | images={summary['estimated_costs']['image_cost_usd']:.6f} | "
        f"detection={summary['estimated_costs']['detection_cost_usd']:.6f} | "
        f"total={summary['estimated_costs']['total_cost_usd']:.6f} | "
        f"remaining={summary['estimated_costs']['remaining_budget_usd']:.6f}"
    )
    log_step(
        f"Group balance | min={summary['results']['min_group_count']} | "
        f"max={summary['results']['max_group_count']} | "
        f"delta={summary['results']['group_imbalance']}"
    )

    for category in CATEGORIES:
        item = summary["results"]["by_category"][category]
        log_step(
            f"Category {category} | zero={item['zero']} | three={item['three']} | total={item['total']}"
        )

    for chart in CHART_TYPES:
        item = summary["results"]["by_chart"][chart]
        log_step(f"Chart {chart} | zero={item['zero']} | three={item['three']} | total={item['total']}")

    log_step("===================")


def run_queue_mode(
    args,
    plan: PlanStats,
    three_cost_usd: float,
    dataset_path: Path,
    run_dir: Path,
    manifest: Dict[str, List[str]],
    prompt_book: dict,
    zero_log_path: Path,
    three_log_path: Path,
    error_log_path: Path,
):
    row_fields = [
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
    error_fields = ["timestamp", "run_name", "round_index", "cell_index", "category", "chart_type", "error"]

    queue_db = Path(args.queue_db).resolve() if args.queue_db else (run_dir / "work_queue.sqlite")
    conn = open_queue_db(queue_db)
    try:
        init_queue_schema(conn)
        other_runs = [
            str(r["run_name"])
            for r in conn.execute(
                "SELECT DISTINCT run_name FROM jobs WHERE run_name <> ? LIMIT 5;",
                (args.run_name,),
            ).fetchall()
        ]
        if other_runs and not args.force:
            raise RuntimeError(
                f"Queue DB already contains other runs {other_runs}. "
                "Use a per-run DB (default) or pass --force if this is intentional."
            )
        desired_jobs = build_desired_jobs(
            run_name=args.run_name,
            plan=plan,
            manifest=manifest,
            max_attempts=args.max_job_attempts,
            strict_sequential=bool(args.strict_sequential),
            round_start=int(max(0, int(args.round_start or 0))),
        )
        inserted = upsert_jobs(conn, desired_jobs)
        if inserted:
            log_step(f"Queue: inserted {inserted} new jobs (total_desired={len(desired_jobs)})")

        bumped = bump_job_max_attempts(conn, run_name=args.run_name, max_attempts=int(args.max_job_attempts))
        if bumped:
            log_step(f"Queue: updated max_attempts for {bumped} jobs")

        requeued_errors = requeue_error_jobs_with_attempts_left(conn, run_name=args.run_name)
        if requeued_errors:
            log_step(f"Queue: requeued {requeued_errors} error jobs (attempts < max_attempts)")

        # On resume, be aggressive in requeuing jobs left 'running' by a crash/power loss.
        # This avoids "stuck" work items when the old process is gone.
        stale_seconds = max(0, int(args.requeue_stale_minutes * 60))
        if bool(getattr(args, "resume", False)) and stale_seconds > 0:
            stale_seconds = 1
        stale = requeue_stale_jobs(
            conn,
            run_name=args.run_name,
            stale_seconds=stale_seconds,
        )
        if stale:
            log_step(f"Queue: requeued {stale} stale running jobs")

        if bool(getattr(args, "refresh_prompts", False)):
            refreshed = clear_cached_prompts_for_incomplete_jobs(conn, run_name=args.run_name)
            if refreshed:
                log_step(
                    f"Queue: cleared cached prompts for {refreshed} incomplete jobs "
                    "(will regenerate from current prompt book)"
                )
    finally:
        conn.close()

    execution_started_at = datetime.now()
    stop_event = threading.Event()
    stop_requested_at_ref = {"ts": None}
    pause_event = threading.Event()

    status_path = run_dir / "status.json"

    if args.serve_status:
        token = (args.status_token or "").strip() or secrets.token_urlsafe(18)
        _server = start_status_server(
            run_dir=run_dir,
            bind=str(args.serve_bind),
            port=int(args.status_port),
            token=token,
            stop_event=stop_event,
            pause_event=pause_event,
            stop_requested_at_ref=stop_requested_at_ref,
        )
        bind_display = str(args.serve_bind)
        host_hint = "<LAN-IP>" if bind_display in ("0.0.0.0", "::") else bind_display
        log_step(f"Dashboard: http://{host_hint}:{args.status_port}/t/{token}/")

    def monitor_loop():
        nonlocal execution_started_at
        monitor_conn = open_queue_db(queue_db)
        last_exported = 0
        try:
            last_exported = export_results_to_csv(
                monitor_conn,
                run_name=args.run_name,
                zero_log_path=zero_log_path,
                three_log_path=three_log_path,
                row_fields=row_fields,
                last_result_id=0,
                full_export=True,
            )
        except Exception as exc:  # noqa: BLE001
            log_step(f"Monitor export init failed: {exc}")

        last_status_write = 0.0
        export_interval = 5.0
        while not stop_event.is_set():
            now_t = time.time()
            try:
                if args.status_every_seconds > 0 and (now_t - last_status_write) >= args.status_every_seconds:
                    snapshot = queue_status_snapshot(
                        monitor_conn,
                        run_name=args.run_name,
                        plan=plan,
                        workers=args.workers,
                        started_at=execution_started_at,
                        run_dir=run_dir,
                        budget_usd=args.budget_usd,
                        detect_cost_per_1k=args.detect_cost_per_1k,
                        cell_pair_cost_usd=plan.cell_pair_cost_usd,
                        target_images_per_group=args.images_per_group,
                        round_start=int(max(0, int(args.round_start or 0))),
                        stop_requested_at=stop_requested_at_ref.get("ts"),
                        paused=pause_event.is_set(),
                    )
                    with STATUS_WRITE_LOCK:
                        atomic_write_json(status_path, snapshot)
                    last_status_write = now_t

                if (now_t - (last_status_write if args.status_every_seconds > 0 else 0.0)) >= 0.0:
                    if export_interval > 0:
                        last_exported = export_results_to_csv(
                            monitor_conn,
                            run_name=args.run_name,
                            zero_log_path=zero_log_path,
                            three_log_path=three_log_path,
                            row_fields=row_fields,
                            last_result_id=last_exported,
                            full_export=False,
                        )
            except Exception as exc:  # noqa: BLE001
                log_step(f"Monitor loop error: {exc}")

            stop_event.wait(1.0)
        with contextlib.suppress(Exception):
            export_results_to_csv(
                monitor_conn,
                run_name=args.run_name,
                zero_log_path=zero_log_path,
                three_log_path=three_log_path,
                row_fields=row_fields,
                last_result_id=last_exported,
                full_export=False,
            )
        monitor_conn.close()

    monitor_thread = threading.Thread(target=monitor_loop, name="queue-monitor", daemon=True)
    monitor_thread.start()

    def worker_loop(worker_index: int):
        worker_id = safe_worker_id("w", worker_index)
        worker_conn = open_queue_db(queue_db)
        try:
            while not stop_event.is_set():
                if pause_event.is_set():
                    stop_event.wait(0.5)
                    continue
                job = claim_next_job(
                    worker_conn,
                    run_name=args.run_name,
                    worker_id=worker_id,
                    retry_error_jobs=bool(args.retry_error_jobs),
                )
                if job is None:
                    return

                job_id = int(job["job_id"])
                category = str(job["category"])
                chart = str(job["chart"])
                round_index = int(job["round_index"])
                cell_index = int(job["cell_index"])
                source_relpath = str(job["source_relpath"])

                try:
                    client = get_thread_client()
                    source_image_path = resolve_source_image_path(dataset_path, chart=chart, source_relpath=source_relpath)
                    prompt_template = prompt_book[category][chart]

                    detection = None
                    detection_json = job.get("detection_json")
                    if detection_json:
                        with contextlib.suppress(Exception):
                            detection = json.loads(detection_json)

                    if not detection:
                        log_step(
                            f"Queue job detect | job_id={job_id} round={round_index} cell={cell_index} "
                            f"{category}/{chart} image={source_image_path.name}"
                        )
                        detection = detect_structure(
                            client=client,
                            image_path=source_image_path,
                            chart=chart,
                            model_detect=args.model_detect,
                            max_retries=args.max_retries,
                            retry_base_seconds=args.retry_base_seconds,
                        )
                        base_prompt = fill_prompt(
                            prompt_template,
                            detection["total_elements"],
                            detection["target_id"],
                        )
                        three_prompt = (
                            f"Shot 1/3.\nApply the following instruction exactly and keep all constraints.\n\n{base_prompt}\n\n"
                            f"Shot 2/3.\nApply the following instruction exactly and keep all constraints.\n\n{base_prompt}\n\n"
                            f"Shot 3/3.\nApply the following instruction exactly and keep all constraints.\n\n{base_prompt}"
                        )
                        update_job_fields(
                            worker_conn,
                            job_id,
                            {
                                "detection_json": json.dumps(detection, ensure_ascii=False),
                                "base_prompt": base_prompt,
                                "three_prompt": three_prompt,
                            },
                        )
                    else:
                        had_base = bool((job.get("base_prompt") or "").strip())
                        had_three = bool((job.get("three_prompt") or "").strip())
                        base_prompt = job.get("base_prompt") or fill_prompt(
                            prompt_template,
                            detection["total_elements"],
                            detection["target_id"],
                        )
                        three_prompt = job.get("three_prompt") or (
                            f"Shot 1/3.\nApply the following instruction exactly and keep all constraints.\n\n{base_prompt}\n\n"
                            f"Shot 2/3.\nApply the following instruction exactly and keep all constraints.\n\n{base_prompt}\n\n"
                            f"Shot 3/3.\nApply the following instruction exactly and keep all constraints.\n\n{base_prompt}"
                        )
                        if (not had_base) or (not had_three):
                            update_job_fields(
                                worker_conn,
                                job_id,
                                {"base_prompt": base_prompt, "three_prompt": three_prompt},
                            )

                    zero_paths = build_paths(
                        run_dir=run_dir,
                        method="zero",
                        category=category,
                        chart=chart,
                        source_image_name=source_image_path.name,
                        round_index=round_index,
                        cell_index=cell_index,
                    )
                    three_paths = build_paths(
                        run_dir=run_dir,
                        method="three",
                        category=category,
                        chart=chart,
                        source_image_name=source_image_path.name,
                        round_index=round_index,
                        cell_index=cell_index,
                    )

                    if not int(job.get("zero_done") or 0):
                        run_zero_experiment(
                            client=client,
                            source_image_path=source_image_path,
                            prompt=base_prompt,
                            paths=zero_paths,
                            model_image=args.model_image,
                            model_image_size=args.model_image_size,
                            fallback_image_model=args.fallback_image_model,
                            image_tool_model=args.image_tool_model,
                            image_quality=args.image_quality,
                            max_retries=args.max_retries,
                            retry_base_seconds=args.retry_base_seconds,
                        )
                        update_job_fields(worker_conn, job_id, {"zero_done": 1})

                    if not int(job.get("zero_logged") or 0):
                        zero_row = build_log_row(
                            run_name=args.run_name,
                            category=category,
                            chart=chart,
                            method="zero",
                            source_image_path=source_image_path,
                            paths={k: Path(v) for k, v in zero_paths.items()},
                            prompt=base_prompt,
                            detection=detection,
                            round_index=round_index,
                            cell_index=cell_index,
                            estimated_cost=args.zero_cost_usd,
                            image_calls=1,
                            intermediate_paths=[],
                        )
                        inserted_row = insert_result(worker_conn, job_id=job_id, method="zero", row=zero_row)
                        if inserted_row:
                            update_job_fields(worker_conn, job_id, {"zero_logged": 1})
                        else:
                            update_job_fields(worker_conn, job_id, {"zero_logged": 1})

                    intermediate_paths = three_intermediate_paths(three_paths["output"])
                    if not int(job.get("three_done") or 0):
                        intermediate_paths = run_three_experiment(
                            client=client,
                            source_image_path=source_image_path,
                            base_prompt=base_prompt,
                            paths=three_paths,
                            model_image=args.model_image,
                            model_image_size=args.model_image_size,
                            fallback_image_model=args.fallback_image_model,
                            image_tool_model=args.image_tool_model,
                            image_quality=args.image_quality,
                            max_retries=args.max_retries,
                            retry_base_seconds=args.retry_base_seconds,
                        )
                        update_job_fields(worker_conn, job_id, {"three_done": 1})

                    if not int(job.get("three_logged") or 0):
                        three_row = build_log_row(
                            run_name=args.run_name,
                            category=category,
                            chart=chart,
                            method="three",
                            source_image_path=source_image_path,
                            paths={k: Path(v) for k, v in three_paths.items()},
                            prompt=three_prompt,
                            detection=detection,
                            round_index=round_index,
                            cell_index=cell_index,
                            estimated_cost=three_cost_usd,
                            image_calls=3,
                            intermediate_paths=intermediate_paths,
                        )
                        inserted_row = insert_result(worker_conn, job_id=job_id, method="three", row=three_row)
                        if inserted_row:
                            update_job_fields(worker_conn, job_id, {"three_logged": 1})
                        else:
                            update_job_fields(worker_conn, job_id, {"three_logged": 1})

                    update_job_fields(worker_conn, job_id, {"status": "done"})
                    log_step(
                        f"Queue job done | job_id={job_id} round={round_index} cell={cell_index} {category}/{chart}"
                    )

                except Exception as exc:  # noqa: BLE001
                    err = str(exc)
                    append_csv_row(
                        error_log_path,
                        error_fields,
                        {
                            "timestamp": datetime.now().isoformat(),
                            "run_name": args.run_name,
                            "round_index": round_index,
                            "cell_index": cell_index,
                            "category": category,
                            "chart_type": chart,
                            "error": err,
                        },
                    )
                    worker_conn.execute(
                        """
                        INSERT INTO job_errors (job_id, created_at, run_name, round_index, cell_index, category, chart, error)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                        """,
                        (
                            job_id,
                            unix_now(),
                            args.run_name,
                            round_index,
                            cell_index,
                            category,
                            chart,
                            err,
                        ),
                    )
                    # If retries remain, put back to pending. Otherwise keep as error.
                    attempt_row = worker_conn.execute(
                        "SELECT attempts, max_attempts FROM jobs WHERE job_id=?;",
                        (job_id,),
                    ).fetchone()
                    attempts = int(attempt_row["attempts"])
                    max_attempts = int(attempt_row["max_attempts"])
                    next_status = "pending" if attempts < max_attempts else "error"
                    update_job_fields(worker_conn, job_id, {"status": next_status, "last_error": err})
                    log_step(
                        f"Queue job error | job_id={job_id} round={round_index} cell={cell_index} {category}/{chart}: {err}"
                    )

        finally:
            with contextlib.suppress(Exception):
                worker_conn.close()

    workers = max(1, int(args.workers))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(worker_loop, i) for i in range(workers)]
        for fut in futures:
            with contextlib.suppress(Exception):
                fut.result()

    stop_event.set()
    monitor_thread.join(timeout=5.0)

    # Final export and summary.
    final_conn = open_queue_db(queue_db)
    try:
        export_results_to_csv(
            final_conn,
            run_name=args.run_name,
            zero_log_path=zero_log_path,
            three_log_path=three_log_path,
            row_fields=row_fields,
            last_result_id=0,
            full_export=True,
        )
        queue_state = queue_counts_state(final_conn, run_name=args.run_name, cell_pair_cost_usd=plan.cell_pair_cost_usd)
    finally:
        final_conn.close()

    execution_ended_at = datetime.now()
    elapsed_seconds = max(0.0, (execution_ended_at - execution_started_at).total_seconds())

    run_summary = build_run_summary(
        run_name=args.run_name,
        plan=plan,
        state=queue_state,
        zero_log_path=zero_log_path,
        three_log_path=three_log_path,
        error_log_path=error_log_path,
        budget_usd=args.budget_usd,
        zero_cost_usd=args.zero_cost_usd,
        three_cost_usd=three_cost_usd,
        detect_cost_per_1k=args.detect_cost_per_1k,
        started_at=execution_started_at,
        ended_at=execution_ended_at,
        elapsed_seconds=elapsed_seconds,
    )
    summary_path = run_dir / "run_summary.json"
    atomic_write_json(summary_path, run_summary)
    log_step("Queue run finished safely.")
    log_step(f"Run directory: {run_dir}")
    log_step(f"Queue DB: {queue_db}")
    log_step(f"Status file: {status_path}")
    log_step(f"Zero log: {zero_log_path}")
    log_step(f"Three log: {three_log_path}")
    log_step(f"Error log: {error_log_path}")
    log_step(f"Summary log: {summary_path}")
    print_run_summary(run_summary)


def main():
    load_dotenv()
    args = parse_args()
    if args.images_per_group < 0:
        raise ValueError("--images-per-group must be >= 0.")
    random.seed(args.seed)
    log_step(
        f"Run init | execute={args.execute} | dataset={args.dataset_path} | output_root={args.output_root} | "
        f"images_per_group={args.images_per_group} | round_start={(args.round_start or 0)} | "
        f"model_detect={args.model_detect} | model_image={args.model_image} | "
        f"model_image_size={args.model_image_size} | fallback_image_model={args.fallback_image_model} | "
        f"image_tool_model={args.image_tool_model} | image_quality={args.image_quality} | "
        f"project_id={os.getenv('OPENAI_PROJECT_ID')} | org_id={os.getenv('OPENAI_ORG_ID')} | seed={args.seed}"
    )

    three_cost_usd = args.three_cost_usd
    if three_cost_usd <= 0:
        three_cost_usd = args.zero_cost_usd * args.three_multiplier

    plan = compute_plan(
        budget_usd=args.budget_usd,
        zero_cost_usd=args.zero_cost_usd,
        three_cost_usd=three_cost_usd,
        target_images_per_group=args.images_per_group,
    )
    print_plan(plan)

    if not args.run_name:
        args.run_name = datetime.now().strftime("bulk_%Y%m%d_%H%M%S")

    dataset_path = Path(args.dataset_path).resolve()
    # Safety guard: avoid accidentally running the expensive bulk experiment on the tiny test dataset.
    if dataset_path.name.lower() == "dataset_test_20" or "dataset_test_20" in {p.lower() for p in dataset_path.parts}:
        raise RuntimeError(
            "Refusing to run bulk on 'dataset_test_20'. Use --dataset-path filtered_dataset (required)."
        )
    output_root = Path(args.output_root).resolve()

    def _try_load_json(path: Path) -> dict | None:
        try:
            if path.exists():
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception:
            return None
        return None

    # Continuation helper: derive the next unseen round_start from a previous run.
    if (args.continue_from_run or "").strip():
        prev_ref = (args.continue_from_run or "").strip()
        prev_dir = Path(prev_ref)
        if not prev_dir.exists():
            prev_dir = output_root / prev_ref
        prev_dir = prev_dir.resolve()
        if not prev_dir.exists():
            raise RuntimeError(f"--continue-from-run not found: {prev_ref} (resolved to {prev_dir})")

        prev_cfg = _try_load_json(prev_dir / "run_config.json") or {}
        prev_status = _try_load_json(prev_dir / "status.json") or {}
        prev_summary = _try_load_json(prev_dir / "run_summary.json") or {}

        prev_round_start = safe_int(prev_cfg.get("round_start"), 0)
        prev_planned = None
        with contextlib.suppress(Exception):
            prev_planned = safe_int((prev_status.get("plan") or {}).get("planned_full_rounds"), None)
        if prev_planned is None:
            with contextlib.suppress(Exception):
                prev_planned = safe_int((prev_summary.get("plan") or {}).get("planned_full_rounds"), None)
        if prev_planned is None:
            prev_planned = safe_int(prev_cfg.get("images_per_group"), 0)

        if args.round_start is None:
            args.round_start = int(prev_round_start + int(prev_planned or 0))

        # Force strict-sequential for safe continuation (no wrap).
        args.strict_sequential = True

        # Reuse the exact same manifest ordering unless the user explicitly overrides --manifest-path.
        if not (args.manifest_path or "").strip():
            args.manifest_path = str((prev_dir / "manifest.json").resolve())

    run_dir = output_root / args.run_name

    effective_mode = args.mode
    if args.workers and args.workers > 1:
        effective_mode = "queue"

    if run_dir.exists():
        has_contents = any(run_dir.iterdir())
        if has_contents and not args.resume and not args.force:
            raise RuntimeError(
                f"Run directory already exists: {run_dir}. Use --resume to continue or --force to overwrite."
            )
    ensure_dir(run_dir)

    # Manifest handling: if user points --manifest-path to an existing file (often from a previous run),
    # copy it into this run directory so we never overwrite the original ordering by accident.
    requested_manifest_path = Path(args.manifest_path).resolve() if (args.manifest_path or "").strip() else None
    run_manifest_path = (run_dir / "manifest.json").resolve()
    manifest_load_existing = bool(args.resume)
    if requested_manifest_path is not None and requested_manifest_path.exists():
        if requested_manifest_path.resolve() != run_manifest_path:
            ensure_dir(run_dir)
            shutil.copy2(str(requested_manifest_path), str(run_manifest_path))
        manifest_path = run_manifest_path
        manifest_load_existing = True
    else:
        manifest_path = requested_manifest_path if requested_manifest_path is not None else run_manifest_path
    state_path = run_dir / "state.json"
    config_path = run_dir / "run_config.json"

    zero_log_path = run_dir / "zero_results.csv"
    three_log_path = run_dir / "three_results.csv"
    error_log_path = run_dir / "errors.csv"

    prompt_book = load_prompt_book(Path(args.prompt_book).resolve())
    manifest = build_or_load_manifest(
        dataset_path=dataset_path,
        manifest_path=manifest_path,
        selection_mode=args.selection_mode,
        max_images_per_chart=args.max_images_per_chart,
        seed=args.seed,
        resume=manifest_load_existing,
    )
    log_step(f"Manifest ready: {manifest_path}")

    run_config = {
        "run_name": args.run_name,
        "dataset_path": str(dataset_path),
        "prompt_book": str(Path(args.prompt_book).resolve()),
        "output_root": str(output_root),
        "run_dir": str(run_dir),
        "manifest_path": str(manifest_path),
        "selection_mode": args.selection_mode,
        "max_images_per_chart": args.max_images_per_chart,
        "images_per_group": args.images_per_group,
        "round_start": int(max(0, int(args.round_start or 0))),
        "seed": args.seed,
        "strict_sequential": bool(args.strict_sequential),
        "mode": effective_mode,
        "workers": args.workers,
        "queue_db": str((Path(args.queue_db).resolve() if args.queue_db else (run_dir / "work_queue.sqlite"))),
        "refresh_prompts": bool(getattr(args, "refresh_prompts", False)),
        "max_job_attempts": args.max_job_attempts,
        "retry_error_jobs": args.retry_error_jobs,
        "requeue_stale_minutes": args.requeue_stale_minutes,
        "status_every_seconds": args.status_every_seconds,
        "serve_status": args.serve_status,
        "status_port": args.status_port,
        "budget_usd": args.budget_usd,
        "zero_cost_usd": args.zero_cost_usd,
        "three_cost_usd": three_cost_usd,
        "model_detect": args.model_detect,
        "model_image": args.model_image,
        "model_image_size": args.model_image_size,
        "fallback_image_model": args.fallback_image_model,
        "image_tool_model": args.image_tool_model,
        "image_quality": args.image_quality,
        "max_retries": args.max_retries,
        "retry_base_seconds": args.retry_base_seconds,
        "execute": args.execute,
    }
    atomic_write_json(config_path, run_config)
    log_step(f"Run config saved: {config_path}")

    if not args.execute:
        log_step("Plan-only mode: no API call performed.")
        log_step(f"Manifest saved at: {manifest_path}")
        log_step(f"Run config saved at: {config_path}")
        log_step("Use --execute to start (you will get an interactive Y/N confirmation).")
        log_step("Use --execute --yes to skip confirmation.")
        return

    if not args.yes:
        print("\n=== EXECUTION CONFIRMATION ===")
        print(f"Run name: {args.run_name}")
        print(f"Dataset: {dataset_path}")
        print(f"Output root: {run_dir}")
        print(
            f"Planned max experiments: {plan.total_experiments} "
            f"({plan.total_zero_experiments} zero-shot + {plan.total_three_experiments} three-shot)"
        )
        print(f"Estimated max spend in this run: ${plan.estimated_spend_usd:.2f}")
        print(f"Budget cap: ${args.budget_usd:.2f}")
        print("==============================")
        confirm = input("Proceed with execution? Type Y to continue: ").strip().upper()
        if confirm != "Y":
            log_step("Execution aborted by user.")
            return

    load_dotenv()

    if effective_mode == "queue":
        log_step(f"Execution mode confirmed (queue), workers={max(1, int(args.workers))}.")
        run_queue_mode(
            args=args,
            plan=plan,
            three_cost_usd=three_cost_usd,
            dataset_path=dataset_path,
            run_dir=run_dir,
            manifest=manifest,
            prompt_book=prompt_book,
            zero_log_path=zero_log_path,
            three_log_path=three_log_path,
            error_log_path=error_log_path,
        )
        return

    client = build_client()
    log_step("Execution mode confirmed, API client initialized.")
    execution_started_at = datetime.now()
    execution_start_perf = time.perf_counter()

    state = init_or_load_state(state_path, args.run_name, plan, resume=args.resume)
    progress = progress_snapshot(state["counts"], args.images_per_group)
    if args.images_per_group > 0:
        log_step(
            "Progress init | "
            f"final_outputs={progress['done_final_outputs']}/{progress['target_final_outputs']} "
            f"(remaining={progress['remaining_final_outputs']}) | "
            f"generated_images={progress['done_generated_images']}/{progress['target_generated_images']} "
            f"(remaining={progress['remaining_generated_images']})"
        )
    else:
        log_step(
            "Progress init | "
            f"final_outputs={progress['done_final_outputs']} | "
            f"generated_images={progress['done_generated_images']}"
        )

    row_fields = [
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

    error_fields = ["timestamp", "run_name", "round_index", "cell_index", "category", "chart_type", "error"]

    full_round_cost = plan.round_cost_usd
    cell_pair_cost = plan.cell_pair_cost_usd

    while True:
        try:
            inflight = state.get("inflight")

            if inflight is None:
                if all_groups_reached(state["counts"], args.images_per_group):
                    log_step(
                        "Group target reached for all category/chart groups "
                        f"(target={args.images_per_group}). Stopping safely."
                    )
                    break

                round_index = state["round_index"]
                cell_index = state["cell_index"]

                if cell_index == 0:
                    if state["spent_estimated_usd"] + full_round_cost > args.budget_usd:
                        log_step("Budget guard reached before starting a new full round. Stopping safely.")
                        break

                if state["spent_estimated_usd"] + cell_pair_cost > args.budget_usd:
                    log_step("Budget guard reached before starting next cell pair. Stopping safely.")
                    break

                category, chart = CELLS[cell_index]
                key = f"{category}|{chart}"
                position = state["chart_positions"][key]
                source_image_path = pick_image_at_position(manifest, dataset_path, chart, position)
                prompt_template = prompt_book[category][chart]
                log_step(
                    f"Cell start | round={round_index} cell={cell_index} category={category} chart={chart} "
                    f"image={source_image_path.name} position={position}"
                )

                detection = detect_structure(
                    client=client,
                    image_path=source_image_path,
                    chart=chart,
                    model_detect=args.model_detect,
                    max_retries=args.max_retries,
                    retry_base_seconds=args.retry_base_seconds,
                )

                base_prompt = fill_prompt(
                    prompt_template,
                    detection["total_elements"],
                    detection["target_id"],
                )
                three_prompt = (
                    f"Shot 1/3.\nApply the following instruction exactly and keep all constraints.\n\n{base_prompt}\n\n"
                    f"Shot 2/3.\nApply the following instruction exactly and keep all constraints.\n\n{base_prompt}\n\n"
                    f"Shot 3/3.\nApply the following instruction exactly and keep all constraints.\n\n{base_prompt}"
                )

                zero_paths = build_paths(
                    run_dir=run_dir,
                    method="zero",
                    category=category,
                    chart=chart,
                    source_image_name=source_image_path.name,
                    round_index=round_index,
                    cell_index=cell_index,
                )
                three_paths = build_paths(
                    run_dir=run_dir,
                    method="three",
                    category=category,
                    chart=chart,
                    source_image_name=source_image_path.name,
                    round_index=round_index,
                    cell_index=cell_index,
                )

                state["inflight"] = {
                    "round_index": round_index,
                    "cell_index": cell_index,
                    "category": category,
                    "chart": chart,
                    "chart_position": position,
                    "source_image_path": str(source_image_path),
                    "base_prompt": base_prompt,
                    "three_prompt": three_prompt,
                    "detection": detection,
                    "zero_paths": {k: str(v) for k, v in zero_paths.items()},
                    "three_paths": {k: str(v) for k, v in three_paths.items()},
                    "zero_done": False,
                    "three_done": False,
                    "zero_logged": False,
                    "three_logged": False,
                    "pair_accounted": False,
                }
                atomic_write_json(state_path, state)
                inflight = state["inflight"]

            round_index = inflight["round_index"]
            cell_index = inflight["cell_index"]
            category = inflight["category"]
            chart = inflight["chart"]
            source_image_path = Path(inflight["source_image_path"])
            base_prompt = inflight["base_prompt"]
            three_prompt = inflight["three_prompt"]
            detection = inflight["detection"]
            zero_paths = {k: Path(v) for k, v in inflight["zero_paths"].items()}
            three_paths = {k: Path(v) for k, v in inflight["three_paths"].items()}

            if not inflight["zero_done"]:
                run_zero_experiment(
                    client=client,
                    source_image_path=source_image_path,
                    prompt=base_prompt,
                    paths=zero_paths,
                    model_image=args.model_image,
                    model_image_size=args.model_image_size,
                    fallback_image_model=args.fallback_image_model,
                    image_tool_model=args.image_tool_model,
                    image_quality=args.image_quality,
                    max_retries=args.max_retries,
                    retry_base_seconds=args.retry_base_seconds,
                )
                inflight["zero_done"] = True
                atomic_write_json(state_path, state)

            if not inflight["zero_logged"]:
                zero_row = build_log_row(
                    run_name=args.run_name,
                    category=category,
                    chart=chart,
                    method="zero",
                    source_image_path=source_image_path,
                    paths=zero_paths,
                    prompt=base_prompt,
                    detection=detection,
                    round_index=round_index,
                    cell_index=cell_index,
                    estimated_cost=args.zero_cost_usd,
                    image_calls=1,
                    intermediate_paths=[],
                )
                append_csv_row(zero_log_path, row_fields, zero_row)
                inflight["zero_logged"] = True
                atomic_write_json(state_path, state)

            intermediate_paths = three_intermediate_paths(three_paths["output"])
            if not inflight["three_done"]:
                intermediate_paths = run_three_experiment(
                    client=client,
                    source_image_path=source_image_path,
                    base_prompt=base_prompt,
                    paths=three_paths,
                    model_image=args.model_image,
                    model_image_size=args.model_image_size,
                    fallback_image_model=args.fallback_image_model,
                    image_tool_model=args.image_tool_model,
                    image_quality=args.image_quality,
                    max_retries=args.max_retries,
                    retry_base_seconds=args.retry_base_seconds,
                )
                inflight["three_done"] = True
                atomic_write_json(state_path, state)

            if not inflight["three_logged"]:
                three_row = build_log_row(
                    run_name=args.run_name,
                    category=category,
                    chart=chart,
                    method="three",
                    source_image_path=source_image_path,
                    paths=three_paths,
                    prompt=three_prompt,
                    detection=detection,
                    round_index=round_index,
                    cell_index=cell_index,
                    estimated_cost=three_cost_usd,
                    image_calls=3,
                    intermediate_paths=intermediate_paths,
                )
                append_csv_row(three_log_path, row_fields, three_row)
                inflight["three_logged"] = True
                atomic_write_json(state_path, state)

            if not inflight["pair_accounted"]:
                key = f"{category}|{chart}"
                state["counts"][f"{key}|zero"] += 1
                state["counts"][f"{key}|three"] += 1
                state["spent_estimated_usd"] += cell_pair_cost
                state["chart_positions"][key] = inflight["chart_position"] + 1
                state["cell_index"] += 1
                if state["cell_index"] >= len(CELLS):
                    state["cell_index"] = 0
                    state["round_index"] += 1
                inflight["pair_accounted"] = True
                atomic_write_json(state_path, state)

            state["inflight"] = None
            atomic_write_json(state_path, state)

            log_step(
                f"Cell complete | round={round_index} cell={cell_index} category={category} chart={chart} "
                f"spent={state['spent_estimated_usd']:.2f}/{args.budget_usd:.2f}"
            )
            progress = progress_snapshot(state["counts"], args.images_per_group)
            if args.images_per_group > 0:
                log_step(
                    "Progress | "
                    f"final_outputs={progress['done_final_outputs']}/{progress['target_final_outputs']} "
                    f"({(progress['completion_ratio'] * 100):.1f}%) "
                    f"remaining={progress['remaining_final_outputs']} | "
                    f"generated_images={progress['done_generated_images']}/{progress['target_generated_images']} "
                    f"remaining={progress['remaining_generated_images']}"
                )
            else:
                log_step(
                    "Progress | "
                    f"final_outputs={progress['done_final_outputs']} | "
                    f"generated_images={progress['done_generated_images']}"
                )

        except Exception as exc:  # noqa: BLE001
            inflight = state.get("inflight")
            if inflight:
                round_index = inflight["round_index"]
                cell_index = inflight["cell_index"]
                category = inflight["category"]
                chart = inflight["chart"]
            else:
                round_index = state["round_index"]
                cell_index = state["cell_index"]
                category, chart = CELLS[cell_index]

            append_csv_row(
                error_log_path,
                error_fields,
                {
                    "timestamp": datetime.now().isoformat(),
                    "run_name": args.run_name,
                    "round_index": round_index,
                    "cell_index": cell_index,
                    "category": category,
                    "chart_type": chart,
                    "error": str(exc),
                },
            )
            atomic_write_json(state_path, state)
            log_step(f"ERROR stop at round={round_index}, cell={cell_index}: {exc}")
            log_step(
                f"Resume with: python {Path(__file__).name} --execute --resume --run-name {args.run_name}"
            )
            break

    execution_ended_at = datetime.now()
    elapsed_seconds = max(0.0, time.perf_counter() - execution_start_perf)

    run_summary = build_run_summary(
        run_name=args.run_name,
        plan=plan,
        state=state,
        zero_log_path=zero_log_path,
        three_log_path=three_log_path,
        error_log_path=error_log_path,
        budget_usd=args.budget_usd,
        zero_cost_usd=args.zero_cost_usd,
        three_cost_usd=three_cost_usd,
        detect_cost_per_1k=args.detect_cost_per_1k,
        started_at=execution_started_at,
        ended_at=execution_ended_at,
        elapsed_seconds=elapsed_seconds,
    )
    summary_path = run_dir / "run_summary.json"
    atomic_write_json(summary_path, run_summary)

    log_step("Run finished safely.")
    log_step(f"Run directory: {run_dir}")
    log_step(f"State file: {state_path}")
    log_step(f"Zero log: {zero_log_path}")
    log_step(f"Three log: {three_log_path}")
    log_step(f"Error log: {error_log_path}")
    log_step(f"Summary log: {summary_path}")
    print_run_summary(run_summary)


if __name__ == "__main__":
    main()
