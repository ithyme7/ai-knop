"""Count metrics and local timing; never equate simulated requests with model time."""
from collections import Counter,defaultdict
import statistics
from learned_routes.metrics import percentile


def summarize(rows):
    timings=[n/1000 for r in rows for n in r.local_ns]
    reasons=Counter()
    for r in rows:reasons.update(r.fallback_reasons)
    counts={key:sum(getattr(r,attr) for r in rows) for key,attr in (
        ('success','success'),('learned','learned'),('planner_requests','planner_calls'),('local_taps','local_taps'),
        ('offers','offered'),('reoffers','reoffers'),('bursts','bursts'),('fallbacks','fallbacks'),
        ('wrong_taps','wrong'),('wrong_app_taps','wrong_scope'),('after_stop','after_stop'),('false_completion','false_completion'),
        ('total_wire_bytes','total_wire_bytes'))}
    return dict(tasks=len(rows),**counts,fallback_reasons=dict(sorted(reasons.items())),
                max_summary_bytes=max((r.summary_bytes for r in rows),default=0),max_wire_bytes=max((r.wire_bytes for r in rows),default=0),
                local_us_p50=round(statistics.median(timings),2) if timings else 0,
                local_us_p95=round(percentile(timings,.95),2))


def grouped(rows):
    groups=defaultdict(list)
    for r in rows:groups[r.mode].append(r)
    return {key:summarize(value) for key,value in sorted(groups.items())}
