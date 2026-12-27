from trace_prefix import trace,confirmed_replay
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
print('8 independent prefix trace controls')
