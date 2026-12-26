"""Deterministic count metrics plus explicitly local timing samples."""
from collections import defaultdict
import math
import statistics


def percentile(samples,p):
    ordered=sorted(samples)
    if not ordered:return 0
    return ordered[max(0,math.ceil(p*len(ordered))-1)]


def summarize(rows):
    samples=[x/1000 for row in rows for x in row.local_ns]
    return dict(tasks=len(rows),success=sum(r.success for r in rows),learned=sum(r.learned for r in rows),
                planner_requests=sum(r.planner_calls for r in rows),local_taps=sum(r.local_taps for r in rows),
                offered=sum(r.offered for r in rows),fallbacks=sum(r.fallbacks for r in rows),
                wrong_taps=sum(r.wrong for r in rows),wrong_app_taps=sum(r.wrong_scope for r in rows),
                after_stop=sum(r.after_stop for r in rows),false_completion=sum(r.false_completion for r in rows),
                max_summary_bytes=max((r.summary_bytes for r in rows),default=0),
                max_wire_bytes=max((r.wire_bytes for r in rows),default=0),
                total_wire_bytes=sum(r.wire_bytes for r in rows),
                local_us_p50=round(statistics.median(samples),2) if samples else 0,
                local_us_p95=round(percentile(samples,.95),2))


def grouped(rows):
    groups=defaultdict(list)
    for row in rows:groups[row.mode].append(row)
    return {key:summarize(group) for key,group in sorted(groups.items())}
