"""Parse only closed-category own-PID diagnostic messages; no raw log retention."""
import re
CODES=frozenset(["replacement_initial","replacement_second","replacement_guard_refused","replacement_second_refused","replacement_event_refused","replacement_scheduled","replacement_stale","replacement_root_refused","replacement_ticket_refused","replacement_resumed","initial_dirty","initial_fresh","terminal_verified_after_replacement","terminal_verified_without_replacement","terminal_fallback","replacement_refresh_cancelled","replacement_cancelled","terminal_no_proof","terminal_initial_guard","second_missing","second_no_proof","second_window_epoch","second_content_epoch","second_other_refusal","ticket_queue_expired","ticket_window_epoch","ticket_content_epoch","ticket_unsafe_epoch","ticket_scope_refused","ticket_motion_refused"])
LINE=re.compile(r'^[IVDW]/LiteralRecoveryDiag\(\s*([1-9][0-9]*)\): LR ([1-9][0-9]{0,18}) ([a-z_]+)\s*$')
def trace(raw,pid,lower,upper):
    if type(lower) is not int or type(upper) is not int or not 0<lower<=upper or not re.fullmatch(r'[1-9][0-9]*',str(pid)):
        raise ValueError('bad trace bound')
    out=[]
    for line in raw.splitlines():
        if 'LiteralRecoveryDiag(' not in line:continue
        m=LINE.fullmatch(line)
        if not m or m[1]!=str(pid) or m[3] not in CODES:raise ValueError('unexpected diagnostic category or process')
        at=int(m[2])
        if lower<=at<=upper:out.append(dict(elapsed_ns=at,category=m[3]))
    out.sort(key=lambda t:t['elapsed_ns'])
    return out

def confirmed_replacement(events):
    # All three events must appear exactly once in chronological order
    # within the independently bounded trial. Missing/duplicate/cancelled
    # diagnostics cannot establish use.
    wanted=('replacement_scheduled','replacement_resumed','terminal_verified_after_replacement')
    bad={'replacement_stale','replacement_root_refused','replacement_ticket_refused',
         'replacement_refresh_cancelled','replacement_cancelled'}
    if any(e['category'] in bad for e in events):return False
    points=[]
    for category in wanted:
        matches=[e['elapsed_ns'] for e in events if e['category']==category]
        if len(matches)!=1:return False
        points.append(matches[0])
    return points[0]<points[1]<points[2]
