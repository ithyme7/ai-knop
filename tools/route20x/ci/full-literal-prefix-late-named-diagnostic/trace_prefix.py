"""Categorical own-PID and bounded trial parser; no raw log retention."""
import re
CODES=frozenset(["session_rejected","session_aborted","observe_context_refused","observe_shape_refused","observe_epoch_refused","begin_refused","begin_ok","memory_observe_refused","memory_observe_ok","no_cached_offer","cached_offer","offer_sent_to_original_dispatch","preflight_refused","claim_refused","claim_ok","preflight_ready","receipt_refused","named_receipt_ok","named_receipt_refused","training_receipt_ok","replay_receipt_ok","structural_receipt_refused","publish_ok","publish_refused","native_node_guard","native_click_refused","native_exception","shape_refused","shape_ok","native_foreign","native_invisible","shape_tree_guard","shape_container_guard","shape_leaf_guard","shape_heading_guard","shape_button_guard","shape_finish_guard","scene_missing","scene_unsafe_window","scene_unsafe_content","scene_window_epoch","scene_content_epoch","scene_stop_epoch","scene_root_or_scope","context_policy_or_link","context_task_scope","context_identity","offer_resolution_refused","offer_button_or_scope_refused","offer_permission_refused","preflight_offer_refused","preflight_action_class_refused","preflight_recheck_refused","publish_no_session_or_named","publish_scope_refused","refresh_aborted_session","preflight_context","preflight_scene","preflight_before_missing","preflight_changed_shape","preflight_changed_key","preflight_changed_window","preflight_choice_or_grant","preflight_changed_hit","preflight_duplicate","shape_leaf_flags","shape_leaf_children","shape_leaf_text","shape_leaf_description","shape_finish_invalid","shape_finish_unsafe","shape_finish_incomplete","shape_finish_headings","shape_finish_buttons","reobserve_ticket_refused","reobserve_scheduled","reobserve_start_refused","reobserve_scan_started","reobserve_accepted","reobserve_scan_refused","offer_recheck_expired_or_refused","offer_recheck_current","offer_recheck_ticket_refused","offer_recheck_scheduled","offer_recheck_start_refused","offer_recheck_scan_started","offer_recheck_accepted","offer_recheck_scan_refused","late_named_ticket_refused","late_named_scheduled","late_named_start_refused","late_named_scan_started","late_named_accepted","late_named_scan_refused"])
LINE=re.compile(r'^[IVDW]/LiteralPrefixDiag\(\s*([1-9][0-9]*)\): LP ([1-9][0-9]{0,18}) ([a-z_]+)\s*$')
def trace(raw,pid,lower,upper):
    if type(lower) is not int or type(upper) is not int or not 0<lower<=upper or not re.fullmatch(r'[1-9][0-9]*',str(pid)):
        raise ValueError('bad trace bound')
    out=[]
    for line in raw.splitlines():
        if 'LiteralPrefixDiag(' not in line:continue
        m=LINE.fullmatch(line)
        if not m or m[1]!=str(pid) or m[3] not in CODES:raise ValueError('unexpected diagnostic category or process')
        at=int(m[2])
        if lower<=at<=upper:out.append(dict(elapsed_ns=at,category=m[3]))
    return sorted(out,key=lambda t:t['elapsed_ns'])
def confirmed_replay(events,steps):
    if type(steps) is not int or not 1<=steps<=4:return False
    wanted=('cached_offer','claim_ok','replay_receipt_ok')
    chains=[]
    for code in wanted:
        hits=[e['elapsed_ns'] for e in events if e['category']==code]
        if len(hits)!=steps:return False
        chains.append(hits)
    if any(not a<b<c for a,b,c in zip(*chains)):return False
    if any(chains[2][i]>=chains[0][i+1] for i in range(steps-1)):return False
    named=[e['elapsed_ns'] for e in events if e['category']=='named_receipt_ok']
    publish=[e['elapsed_ns'] for e in events if e['category']=='publish_ok']
    return len(named)==len(publish)==1 and chains[2][-1]<named[0]<publish[0] and not any(
        e['category'] in ('session_rejected','claim_refused','receipt_refused','structural_receipt_refused') for e in events)

def confirmed_reobserve(events):
    wanted=('reobserve_scheduled','reobserve_scan_started','reobserve_accepted')
    hits=[[e['elapsed_ns'] for e in events if e['category']==code] for code in wanted]
    if [len(x) for x in hits]!=[1,1,1] or not hits[0][0]<hits[1][0]<hits[2][0]:return False
    return not any(e['category'] in ('reobserve_start_refused','reobserve_scan_refused') for e in events)

def confirmed_offer_recheck(events,steps):
    # At most one bounded replacement for each original offer. A complete
    # zero-request replay must also prove every observed replacement chain
    # inside a distinct offer's original claim and accepted replay receipt.
    if not confirmed_replay(events,steps):return False
    wanted=('offer_recheck_current','offer_recheck_scheduled','offer_recheck_scan_started','offer_recheck_accepted')
    hits=[[e['elapsed_ns'] for e in events if e['category']==code] for code in wanted]
    n=len(hits[0])
    if not 1<=n<=steps or any(len(x)!=n for x in hits):return False
    offers=[e['elapsed_ns'] for e in events if e['category']=='cached_offer']
    claims=[e['elapsed_ns'] for e in events if e['category']=='claim_ok']
    receipts=[e['elapsed_ns'] for e in events if e['category']=='replay_receipt_ok']
    seen=set()
    for current,scheduled,started,accepted in zip(*hits):
        if not current<scheduled<started<accepted:return False
        matches=[i for i,(o,c,r) in enumerate(zip(offers,claims,receipts)) if o<current<accepted<c<r]
        if len(matches)!=1 or matches[0] in seen:return False
        seen.add(matches[0])
    return len(seen)==n and not any(e['category'] in ('offer_recheck_expired_or_refused','offer_recheck_ticket_refused','offer_recheck_start_refused','offer_recheck_scan_refused') for e in events)

def confirmed_late_named(events,steps):
    """Actual ordinary use, replay receipt, exactly one late chain, then named receipt and publication."""
    if not confirmed_replay(events,steps) or not confirmed_reobserve(events):return False
    wanted=('late_named_scheduled','late_named_scan_started','late_named_accepted')
    hits=[[e['elapsed_ns'] for e in events if e['category']==code] for code in wanted]
    if [len(x) for x in hits]!=[1,1,1]:return False
    ordinary=next(e['elapsed_ns'] for e in events if e['category']=='reobserve_accepted')
    receipts=[e['elapsed_ns'] for e in events if e['category']=='replay_receipt_ok']
    named=next(e['elapsed_ns'] for e in events if e['category']=='named_receipt_ok')
    return max(ordinary,receipts[-1])<hits[0][0]<hits[1][0]<hits[2][0]<named and not any(
        e['category'] in ('late_named_ticket_refused','late_named_start_refused','late_named_scan_refused') for e in events)
