#!/usr/bin/env python3
"""Analyze auto-client logs and compute request durations.

This script scans a log file for lines containing one of:
  [UPLOAD], [SEARCH], [DOWNLOAD]
then looks forward for the first subsequent line containing:
  -> Response:

It computes the wall-clock duration between the operation line timestamp
and the response line timestamp, and aggregates durations by:
  - operation type (UPLOAD/SEARCH/DOWNLOAD)
  - file extension (for UPLOAD/DOWNLOAD only)

Failed requests are excluded from timing statistics, but the script will
count and report how many requests failed vs succeeded.

Usage:
  python3 analyze_request_timings.py remote_logs/client_*.log
  python3 analyze_request_timings.py remote_logs/client_54.151.0.141_8123.log

Notes:
- Timestamps must be in the format: YYYY-mm-dd HH:MM:SS,mmm
- If operations overlap (multiple starts before a response), the script
  will mark earlier ones as incomplete and continue.
"""

from __future__ import annotations

import argparse
import glob
import os
import re
import statistics
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional

_TS_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3})\s+-\s+(?P<msg>.*)$"
)
_OP_RE = re.compile(r"\[(?P<op>UPLOAD|SEARCH|DOWNLOAD)\]")


@dataclass(frozen=True)
class Timing:
    op: str
    seconds: float
    start_ts: datetime
    end_ts: datetime
    file_name: Optional[str] = None
    file_ext: Optional[str] = None


@dataclass
class ParseStats:
    incomplete: int = 0
    failed_total: int = 0
    succeeded_total: int = 0
    failed_by_op: dict[str, int] = None  # type: ignore[assignment]
    succeeded_by_op: dict[str, int] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.failed_by_op is None:
            self.failed_by_op = {}
        if self.succeeded_by_op is None:
            self.succeeded_by_op = {}


_DETAIL_RE = re.compile(r"[\"']detail[\"']\s*:")


def _parse_ts(line: str) -> Optional[tuple[datetime, str]]:
    match = _TS_RE.match(line.rstrip("\n"))
    if not match:
        return None

    ts_str = match.group("ts")
    msg = match.group("msg")
    ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S,%f")
    return ts, msg


def _extract_file_for_op(
    op: str, msg: str
) -> tuple[Optional[str], Optional[str]]:
    if op == "UPLOAD":
        # Example: "  [UPLOAD] Uploading sample_files/image.jpg to c1/t1"
        m = re.search(r"Uploading\s+(?P<path>\S+)", msg)
        if not m:
            return None, None
        name = os.path.basename(m.group("path"))
        ext = Path(name).suffix.lower() or None
        return name, ext

    if op == "DOWNLOAD":
        # Example: "  [DOWNLOAD] Downloading random file: foo.txt"
        m = re.search(r"Downloading.*?:\s*(?P<name>.+)$", msg)
        if not m:
            return None, None
        name = m.group("name").strip().strip("\"'")
        name = os.path.basename(name)
        ext = Path(name).suffix.lower() or None
        return name, ext

    return None, None


def _extract_response_payload(msg: str) -> str:
    # Example: "    -> Response: {\"detail\":\"Failed ...\"}"
    _, _, tail = msg.partition("-> Response:")
    return tail.strip()


def _is_failed_response_payload(payload: str) -> bool:
    # From the provided logs, failures consistently look like:
    #   -> Response: {"detail":"Failed ..."}
    # (successful search often looks like: -> Response: [""])
    if not payload:
        return False
    if _DETAIL_RE.search(payload):
        return True
    lowered = payload.lower()
    if "failed to" in lowered:
        return True
    return False


def parse_timings(lines: Iterable[str]) -> tuple[list[Timing], ParseStats]:
    timings: list[Timing] = []
    stats = ParseStats()

    pending_op: Optional[str] = None
    pending_start_ts: Optional[datetime] = None
    pending_file_name: Optional[str] = None
    pending_file_ext: Optional[str] = None

    for raw in lines:
        parsed = _parse_ts(raw)
        if parsed is None:
            continue
        ts, msg = parsed

        # Start markers
        op_match = _OP_RE.search(msg)
        if op_match:
            # If we already had a pending operation with no response yet,
            # treat it as incomplete and replace it.
            if pending_op is not None:
                stats.incomplete += 1

            pending_op = op_match.group("op")
            pending_start_ts = ts
            pending_file_name, pending_file_ext = _extract_file_for_op(
                pending_op, msg
            )
            continue

        # Response markers
        if (
            "-> Response:" in msg
            and pending_op is not None
            and pending_start_ts is not None
        ):
            delta = (ts - pending_start_ts).total_seconds()
            payload = _extract_response_payload(msg)
            if _is_failed_response_payload(payload):
                stats.failed_total += 1
                stats.failed_by_op[pending_op] = (
                    stats.failed_by_op.get(pending_op, 0) + 1
                )
            else:
                stats.succeeded_total += 1
                stats.succeeded_by_op[pending_op] = (
                    stats.succeeded_by_op.get(pending_op, 0) + 1
                )
                timings.append(
                    Timing(
                        op=pending_op,
                        seconds=delta,
                        start_ts=pending_start_ts,
                        end_ts=ts,
                        file_name=pending_file_name,
                        file_ext=pending_file_ext,
                    )
                )
            pending_op = None
            pending_start_ts = None
            pending_file_name = None
            pending_file_ext = None

    if pending_op is not None:
        stats.incomplete += 1

    return timings, stats


def _fmt_seconds(x: float) -> str:
    if x < 1:
        return f"{x * 1000:.0f}ms"
    return f"{x:.3f}s"


def _summarize_group(title: str, values: list[float]) -> str:
    values_sorted = sorted(values)
    n = len(values_sorted)
    mean = statistics.fmean(values_sorted)
    p50 = statistics.median(values_sorted)
    vmin = values_sorted[0]
    vmax = values_sorted[-1]
    return (
        f"{title}: n={n} avg={_fmt_seconds(mean)} "
        f"p50={_fmt_seconds(p50)} min={_fmt_seconds(vmin)} max={_fmt_seconds(vmax)}"
    )


def summarize(timings: list[Timing]) -> str:
    by_op: dict[str, list[float]] = {}
    by_op_ext: dict[tuple[str, str], list[float]] = {}

    for t in timings:
        by_op.setdefault(t.op, []).append(t.seconds)

        if t.op in {"UPLOAD", "DOWNLOAD"}:
            ext = t.file_ext or "<noext>"
            by_op_ext.setdefault((t.op, ext), []).append(t.seconds)

    lines: list[str] = []

    for op in ("UPLOAD", "SEARCH", "DOWNLOAD"):
        values = by_op.get(op)
        if not values:
            continue
        lines.append(_summarize_group(op, values))

        if op in {"UPLOAD", "DOWNLOAD"}:
            # deterministic ordering by ext
            for (op2, ext), vals in sorted(
                by_op_ext.items(), key=lambda kv: (kv[0][0], kv[0][1])
            ):
                if op2 != op:
                    continue
                lines.append("  " + _summarize_group(f"{op} {ext}", vals))

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compute request durations from auto-client logs."
    )
    parser.add_argument(
        "paths",
        nargs="+",
        help="Log file path(s) or globs (e.g. remote_logs/client_*.log)",
    )
    args = parser.parse_args()

    expanded: list[str] = []
    for p in args.paths:
        matches = glob.glob(p)
        if matches:
            expanded.extend(matches)
        else:
            expanded.append(p)

    all_timings: list[Timing] = []
    total_stats = ParseStats()

    for path in expanded:
        p = Path(path)
        if not p.exists():
            print(f"Skipping missing file: {path}")
            continue

        with p.open("r", encoding="utf-8", errors="replace") as f:
            timings, stats = parse_timings(f)

        total_stats.incomplete += stats.incomplete
        total_stats.failed_total += stats.failed_total
        total_stats.succeeded_total += stats.succeeded_total
        for k, v in stats.failed_by_op.items():
            total_stats.failed_by_op[k] = (
                total_stats.failed_by_op.get(k, 0) + v
            )
        for k, v in stats.succeeded_by_op.items():
            total_stats.succeeded_by_op[k] = (
                total_stats.succeeded_by_op.get(k, 0) + v
            )
        all_timings.extend(timings)

    total_with_response = (
        total_stats.failed_total + total_stats.succeeded_total
    )
    if not all_timings:
        if total_with_response:
            print("No successful timings found (all matched requests failed).")
        else:
            print("No timings found.")

        if total_stats.succeeded_total or total_stats.failed_total:
            print(
                f"Requests with responses: {total_with_response} "
                f"(succeeded={total_stats.succeeded_total}, failed={total_stats.failed_total})"
            )
            for op in ("UPLOAD", "SEARCH", "DOWNLOAD"):
                s = total_stats.succeeded_by_op.get(op, 0)
                f_ = total_stats.failed_by_op.get(op, 0)
                if s or f_:
                    print(f"  {op}: succeeded={s}, failed={f_}")

        if total_stats.incomplete:
            print(f"Incomplete operations: {total_stats.incomplete}")

        # If we matched any requests (even if all failed), exit 0 so the
        # script can still be used in pipelines.
        return 0 if total_with_response else 1

    print(summarize(all_timings))
    if total_stats.succeeded_total or total_stats.failed_total:
        print(
            f"Requests with responses: {total_with_response} "
            f"(succeeded={total_stats.succeeded_total}, failed={total_stats.failed_total})"
        )
        for op in ("UPLOAD", "SEARCH", "DOWNLOAD"):
            s = total_stats.succeeded_by_op.get(op, 0)
            f_ = total_stats.failed_by_op.get(op, 0)
            if s or f_:
                print(f"  {op}: succeeded={s}, failed={f_}")

    if total_stats.incomplete:
        print(f"Incomplete operations: {total_stats.incomplete}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
