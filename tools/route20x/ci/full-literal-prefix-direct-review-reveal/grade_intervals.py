"""Independent observed review timing; no client internals or human latency."""
def review_intervals(journal,report):
    try:
        start=report['submission_clock_ns'];end=start+report['submission_to_observation_ns']
        shown=report['review_observed_clock_ns'];approved=report['review_approval_clock_ns']
        if report['review_seen'] is not True or report['review_approved'] is not True:return None
        if not all(type(v) is int and v>0 for v in (start,shown,approved,end)) or not start<=shown<=approved<=end:return None
        structural=[int(e['elapsed_realtime_ns']) for e in journal if e['kind']=='accepted' and e['row']!='target']
        target=[int(e['elapsed_realtime_ns']) for e in journal if e['kind']=='attempt' and e['row']=='target']
        if len(target)!=1 or not approved<=target[0]<=end:return None
        if structural!=sorted(structural) or any(t<start or t>shown for t in structural):return None
        anchor=structural[-1] if structural else start
        return dict(anchor_to_review_ns=shown-anchor,submission_to_review_ns=shown-start,
                    review_to_observed_approval_ns=approved-shown,observed_approval_to_end_ns=end-approved,
                    structural_count=len(structural))
    except (TypeError,KeyError,ValueError,OverflowError):return None
