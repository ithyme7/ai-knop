from trace_prefix import trace,confirmed_replay,confirmed_reobserve,confirmed_offer_recheck
codes=('cached_offer','claim_ok','replay_receipt_ok','named_receipt_ok','publish_ok')
lines='\n'.join(f'I/LiteralPrefixDiag( 42): LP {10+i} {code}' for i,code in enumerate(codes))
assert confirmed_replay(trace(lines,42,10,14),1)
assert not confirmed_replay(trace(lines,42,11,14),1)
assert not confirmed_replay(trace(lines,42,10,13),1)
assert not confirmed_replay(trace(lines,42,10,14),2)
assert not confirmed_replay(trace(lines+'\nI/LiteralPrefixDiag( 42): LP 15 claim_refused',42,10,15),1)
for bad in ('I/LiteralPrefixDiag( 43): LP 10 cached_offer','I/LiteralPrefixDiag( 42): LP 10 arbitrary_private','I/LiteralPrefixDiag( 42): LP 10 cached_offer raw text'):
    try:trace(bad,42,10,14)
    except ValueError:pass
    else:raise AssertionError('unbound category accepted')
retry=('reobserve_scheduled','reobserve_scan_started','reobserve_accepted')
r='\n'.join(f'I/LiteralPrefixDiag( 42): LP {10+i} {code}' for i,code in enumerate(retry))
assert confirmed_reobserve(trace(r,42,10,12))
assert not confirmed_reobserve(trace(r,42,11,12))
assert not confirmed_reobserve(trace(r,42,10,11))
assert not confirmed_reobserve(trace(r+'\nI/LiteralPrefixDiag( 42): LP 13 reobserve_scan_refused',42,10,13))
assert not confirmed_reobserve(trace(r+'\nI/LiteralPrefixDiag( 42): LP 13 reobserve_accepted',42,10,13))
seq=('cached_offer','offer_recheck_current','offer_recheck_scheduled','offer_recheck_scan_started','offer_recheck_accepted','claim_ok','replay_receipt_ok','named_receipt_ok','publish_ok')
events=[dict(elapsed_ns=10+i,category=code) for i,code in enumerate(seq)]
assert confirmed_offer_recheck(events,1)
for i in range(len(events)):
    assert not confirmed_offer_recheck(events[:i]+events[i+1:],1)
for code in ('offer_recheck_expired_or_refused','offer_recheck_ticket_refused','offer_recheck_start_refused','offer_recheck_scan_refused','offer_recheck_accepted'):
    assert not confirmed_offer_recheck(events+[dict(elapsed_ns=20,category=code)],1)
bad=[dict(x) for x in events];bad[4]['elapsed_ns']=16
assert not confirmed_offer_recheck(bad,1)
two=seq[:7]+seq
two_events=[dict(elapsed_ns=10+i,category=code) for i,code in enumerate(two)]
assert confirmed_offer_recheck(two_events,2)
assert not confirmed_offer_recheck(two_events,1)
duplicate=[dict(e) for e in two_events];duplicate[8]['elapsed_ns']=11
assert not confirmed_offer_recheck(duplicate,2)
print('32 independent prefix trace controls')

from trace_prefix import confirmed_late_named
codes=('reobserve_scheduled','reobserve_scan_started','reobserve_accepted','cached_offer','claim_ok','replay_receipt_ok','late_named_scheduled','late_named_scan_started','late_named_accepted','named_receipt_ok','publish_ok')
late=[dict(category=c,elapsed_ns=i+1) for i,c in enumerate(codes)]
assert confirmed_late_named(late,1)
for i in range(len(late)):
    assert not confirmed_late_named(late[:i]+late[i+1:],1)
for i in (0,1,2,6,7,8):
    assert not confirmed_late_named(late+[late[i]],1)
for c in ('late_named_ticket_refused','late_named_start_refused','late_named_scan_refused'):
    assert not confirmed_late_named(late+[dict(category=c,elapsed_ns=8)],1)
assert not confirmed_late_named([dict(e,elapsed_ns=3) if e['category']=='late_named_accepted' else e for e in late],1)
print('Late named mechanism mutations',len(late)+6+3+1)
