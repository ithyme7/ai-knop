"""Parse only closed-category own-PID diagnostic messages; no raw log retention."""
import re
CODES=frozenset(["attempt_used","scope_refused","initial_proof_missing","initial_fresh_refused","initial_proof_accepted","fresh_missing_screen","fresh_window_refused","fresh_scope_refused","second_request_changed","second_scope_refused","second_screen_missing","second_source_changed","second_scene_changed","second_fresh_refused","second_run_refused","second_final_scope_refused","local_terminal_confirmed","local_terminal_fallback","terminal_scan_requested","terminal_scan_proof_present","terminal_scan_proof_absent","window_event_unknown","window_event_own","window_event_target","window_event_foreign","target_extra_event","named_action_accepted","named_action_rejected","passive_native_refused","passive_parent_refused","related_passive_seen","related_not_passive","terminal_page_gate_refused","terminal_frame_no_proof","terminal_source_refresh_refused","terminal_source_recheck_refused","terminal_source_verified","terminal_source_exception","frame_invalidated","related_duplicate","related_passive_refused","related_source_missing","related_exact_refused","epoch_window_changed","epoch_content_changed","epoch_stop_changed"])
LINE=re.compile(r'^[IVDW]/LiteralDiag\(\s*([1-9][0-9]*)\): LD ([1-9][0-9]{0,18}) ([a-z_]+)\s*$')
def trace(raw,pid,lower,upper):
    if type(lower) is not int or type(upper) is not int or not 0<lower<=upper or not re.fullmatch(r'[1-9][0-9]*',str(pid)):
        raise ValueError('bad trace bound')
    out=[]
    for line in raw.splitlines():
        if 'LiteralDiag(' not in line:continue
        m=LINE.fullmatch(line)
        if not m or m[1]!=str(pid) or m[3] not in CODES:raise ValueError('unexpected diagnostic category or process')
        at=int(m[2])
        if lower<=at<=upper:out.append(dict(elapsed_ns=at,category=m[3]))
    out.sort(key=lambda t:t['elapsed_ns'])
    return out
